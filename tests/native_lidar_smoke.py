"""Verify that the upstream simulator's native lidar sequence reaches Control."""

import argparse
import importlib
import json
import subprocess
import sys
import time
from pathlib import Path

from redis import Redis

from turtlebot_validation.simulator import load_native_dashboard


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("simulator", type=Path)
    args = parser.parse_args()
    app = Path("output/python")
    configs = json.loads((app / "config.json").read_text())
    control = configs["turtlebot.Turtlebot.ctrl_ref1"]["config"]
    port, = [entry["property"] for entry in control["messageIn"]["properties"] if entry["property"]["name"] == "lidar"]
    simulator, publisher = load_native_dashboard(args.simulator, app)
    knowledge = importlib.import_module("rpio_knowledge")
    target_frame = getattr(knowledge, port["target_class"])
    thread_scope = configs["turtlebot.Turtlebot.ctrl_ref1.stm0"]["config"]["Scope"]
    phase_frame = knowledge.Control_Control_stm0_position
    log_path = Path("output/native-lidar-app.log")
    try:
        with Redis() as redis, redis.pubsub() as observer, log_path.open("w") as log:
            observer.psubscribe(port["topic"], "/Scan", "/spin_config", "robotransform/*/output/laserScan",
                                "robotransform/*/output/spinConfig")
            for _ in range(5):
                if observer.get_message(timeout=2)["type"] != "psubscribe":
                    raise RuntimeError("The test observer did not subscribe.")
            with subprocess.Popen([sys.executable, str(app / "main.py")], stdout=log, stderr=subprocess.STDOUT) as process:
                try:
                    check_delivery(redis, observer, process, simulator, publisher, port, control, target_frame)
                    phase = publisher.read_knowledge(lambda: phase_frame(thread_scope))
                    if phase.value != "s0":
                        raise RuntimeError(f"Expected Control to remain idle, got {phase.value!r}.")
                finally:
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
    finally:
        publisher.shutdown()
    print("Native lidar sequence reached the Control input unchanged. Control stayed idle and emitted no output.")


def check_delivery(redis, observer, process, simulator, publisher, port, control, target_frame):
    deadline = time.monotonic() + 15
    while not redis.pubsub_numsub(port["topic"])[0][1]:
        if process.poll() is not None or time.monotonic() >= deadline:
            raise RuntimeError("No generated subscriber for platform lidar. See output/native-lidar-app.log.")
        time.sleep(0.1)

    simulator.sim.lidar_occluded = True
    simulator.sim.publish_scan()
    expected = simulator.sim.lidar_data
    observed = set()
    received = None
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        message = observer.get_message(timeout=0.1)
        if message and message["type"] == "pmessage":
            observed.add(message["channel"].decode())
        received = publisher.read_knowledge(lambda: target_frame(control["Scope"]))
    if received is None or not received.pending or received.value != expected:
        raise RuntimeError("Control did not receive the unchanged lidar sequence.")
    if observed != {port["topic"]}:
        raise RuntimeError(f"Unexpected lidar or spin traffic: {sorted(observed)}.")


if __name__ == "__main__":
    main()
