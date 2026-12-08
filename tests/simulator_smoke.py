"""Verify that an upstream simulator scan produces a plan the simulator applies."""

import argparse
import json
import math
import subprocess
import sys
import time
from contextlib import ExitStack
from pathlib import Path

from redis import Redis

from turtlebot_validation.simulator import load_dashboard


def stop(process):
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("simulator", type=Path)
    args = parser.parse_args()
    log_dir = Path("output/simulator-smoke")
    log_dir.mkdir(parents=True, exist_ok=True)
    stages = {"processedData", "anomalyFound", "planningCompleted", "planAccepted"}

    with ExitStack() as stack:
        redis = stack.enter_context(Redis())
        redis.ping()
        simulator = load_dashboard(args.simulator)
        stack.callback(simulator.client.stop)
        response = simulator.app.server.test_client().get("/_dash-layout")
        if response.status_code != 200:
            raise RuntimeError("The simulator dashboard did not serve its layout.")
        subscriber = stack.enter_context(redis.pubsub(ignore_subscribe_messages=True))
        subscriber.psubscribe("/spin_config", *(f"*/output/{stage}" for stage in stages))

        commands = {
            "app": [sys.executable, "output/python/main.py"],
            "bridge": [str(Path(sys.executable).with_name("turtlebot-bridge"))],
        }
        processes = []
        for name, command in commands.items():
            log = stack.enter_context((log_dir / f"{name}.log").open("w"))
            process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
            processes.append(process)
            stack.callback(stop, process)

        simulator.sim.lidar_occluded = True
        deadline = time.monotonic() + 30
        next_scan = time.monotonic() + 1
        spin_angle = None
        while time.monotonic() < deadline:
            if any(process.poll() is not None for process in processes):
                raise RuntimeError(f"A process stopped early. See {log_dir}.")
            if spin_angle is None and time.monotonic() >= next_scan:
                simulator.sim.publish_scan()
                next_scan = time.monotonic() + 0.6
            message = subscriber.get_message(timeout=0.1)
            if message:
                topic = message["channel"].decode()
                if topic == "/spin_config":
                    command = json.loads(message["data"])["commands"][0]
                    if command["duration"] > 0:
                        spin_angle = math.radians(command["omega"])
                else:
                    stages.discard(topic.rsplit("/", 1)[-1])
            if (not stages and spin_angle is not None and not simulator.sim.standard_navigation
                    and math.isclose(simulator.sim.angle, spin_angle)):
                print("The generated app accepted a plan and the simulator entered spin mode.")
                return
        raise RuntimeError(f"Spin round trip timed out. Missing stages: {sorted(stages)}. See {log_dir}.")


if __name__ == "__main__":
    main()
