"""Connect the upstream lidar simulator and generated adaptation nodes over Redis."""

import argparse
import importlib
import importlib.util
import io
import json
import math
import os
import pickle
import sys
from pathlib import Path

from redis import Redis
from rpclpy.node import Node


SCAN_TOPIC = "/Scan"
SPIN_TOPIC = "/spin_config"
SCAN_PORT = "Port_Control_Control_laserScan"
SPIN_PORT = "Port_Adaptation_Execute_Adaptation_Execute_spinConfig"


class _SpinPlanReader(pickle.Unpickler):
    def find_class(self, module, name):
        if (module, name) in {
            ("rpio_knowledge", SPIN_PORT), ("robo_types", "SpinConfig"), ("robo_types", "Direction"),
        }:
            return super().find_class(module, name)
        raise pickle.UnpicklingError(f"Unexpected class in spin plan: {module}.{name}")


def _import_dashboard(path: Path):
    # The upstream checkout still imports the old RPIO source-tree path.
    manager = importlib.import_module("rpclpy.CommunicationManager")
    sys.modules["rpio.clientLibraries.rpclpy.CommunicationManager"] = manager
    spec = importlib.util.spec_from_file_location("lidar_dashboard", path)
    simulator = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = simulator
    spec.loader.exec_module(simulator)
    return simulator


def load_dashboard(path: Path):
    simulator = _import_dashboard(path)
    # The simulator's wire format uses degrees, but navigation adds the angle
    # to the radian heading returned by atan2.
    handle_spin = simulator.on_spin_config_message

    def on_spin(message):
        try:
            payload = json.loads(message)
            if commands := payload.get("commands"):
                commands[0]["omega"] = math.radians(commands[0].get("omega", 90))
        except (AttributeError, IndexError, KeyError, TypeError, ValueError):
            return
        handle_spin(json.dumps(payload))

    simulator.on_spin_config_message = on_spin
    simulator.initialize_client()
    if simulator.client is None:
        raise RuntimeError("The simulator could not connect to Redis.")
    return simulator


def load_native_dashboard(path: Path, app: Path):
    """Publish the simulator's lidar sequence directly on the modeled platform port."""
    configs = [entry["config"] for entry in json.loads((app / "config.json").read_text()).values()]
    config, port = _port(configs, "messageIn", "Port_Turtlebot_Turtlebot_Platform_lidar")
    sys.path.insert(0, str(app.resolve()))
    source_frame = getattr(importlib.import_module("rpio_knowledge"), port["class"])
    simulator = _import_dashboard(path)
    publisher = Node(config)
    sample_scan = simulator.sim.publish_scan

    def publish_scan():
        # The legacy client is absent in this mode. The upstream method samples
        # the sensor and leaves the original sequence on the simulator.
        sample_scan()
        frame = source_frame(port["scope"])
        frame.value = simulator.sim.lidar_data
        publisher.write_knowledge(frame)
        publisher.publish_message(port["topic"], {"knowledge": frame.name})

    simulator.sim.publish_scan = publish_scan
    Node.start(publisher)
    return simulator, publisher


def dashboard() -> None:
    parser = argparse.ArgumentParser(description="Run the upstream TurtleBot lidar dashboard.")
    parser.add_argument("path", type=Path, help="Path to the upstream dash_turtlebotsim.py file.")
    args = parser.parse_args()
    if not args.path.is_file():
        parser.error(f"Simulator file not found: {args.path}")
    if os.environ.get("TURTLEBOT_NATIVE_LIDAR") == "1":
        simulator, publisher = load_native_dashboard(args.path, Path("output/python"))
        stop = publisher.shutdown
    else:
        simulator = load_dashboard(args.path)
        stop = simulator.client.stop
    try:
        simulator.app.run(
            host=os.environ.get("DASH_HOST", "127.0.0.1"),
            port=int(os.environ.get("DASH_PORT", "8050")),
            debug=False,
        )
    finally:
        stop()


def _port(configs, direction, name):
    matches = [
        (config, entry["property"])
        for config in configs
        for entry in config.get(direction, {}).get("properties", [])
        if entry["property"].get("class") == name
    ]
    if len(matches) != 1:
        raise ValueError(f"Expected one generated {direction} port for {name}, found {len(matches)}.")
    return matches[0]


def _spin_payload(plan):
    # RoboChart expresses angular velocity in radians per second. The upstream
    # dashboard uses the first command's omega as the waypoint sweep angle.
    return {"commands": [
        {"duration": command.duration, "omega": math.degrees(command.omega * command.duration)}
        for command in plan.commands
    ] or [{"duration": 0.0, "omega": 0.0}]}


def _scan_fields(payload):
    increment = float(payload["angle_increment"])
    ranges = [float(value) for value in payload["ranges"]]
    if not math.isfinite(increment) or increment <= 0 or not ranges:
        raise ValueError("A scan needs ranges and a positive finite angle increment.")
    # The simulator starts near -pi. RoboTransform expects the zero-angle
    # sample first, followed by positive and then negative angles.
    zero = round(-float(payload["angle_min"]) / increment) % len(ranges)
    return increment, ranges[zero:] + ranges[:zero]


def bridge(app: Path) -> None:
    configs = [entry["config"] for entry in json.loads((app / "config.json").read_text()).values()]
    config, scan_port = _port(configs, "messageIn", SCAN_PORT)
    spin_config, spin_port = _port(configs, "messageOut", SPIN_PORT)
    sys.path.insert(0, str(app.resolve()))
    from robo_types import LaserScan
    from rpio_knowledge import Port_Control_Control_laserScan

    manager = config["Message_Manager_Config"]
    knowledge = config["Knowledge_Config"]
    if (manager != spin_config["Message_Manager_Config"] or knowledge != spin_config["Knowledge_Config"]
            or manager["protocol"] != "redis" or knowledge["knowledge_type"] != "redis"):
        raise ValueError("The generated scan and spin ports must share Redis message and knowledge settings.")
    with (
        Redis(host=manager["host"], port=manager["port"]) as bus,
        Redis(host=knowledge["host"], port=knowledge["port"], db=knowledge["db"]) as store,
        bus.pubsub(ignore_subscribe_messages=True) as subscriber,
    ):
        spin_topic = spin_port["topic"]
        spin_key = f"{spin_config['Scope']}/{SPIN_PORT}"
        subscriber.subscribe(SCAN_TOPIC, spin_topic)
        print(f"Bridging {SCAN_TOPIC} and {SPIN_TOPIC} via Redis.", flush=True)
        for message in subscriber.listen():
            if message["channel"].decode() == SCAN_TOPIC:
                try:
                    scan = LaserScan(*_scan_fields(json.loads(message["data"])))
                except (KeyError, OverflowError, TypeError, ValueError) as error:
                    print(f"Ignoring invalid lidar scan: {error}", file=sys.stderr)
                    continue
                item = Port_Control_Control_laserScan(scan_port["scope"])
                item.value = scan
                store.set(item.name, pickle.dumps(item))
                bus.publish(scan_port["topic"], json.dumps({"knowledge": item.name}))
            else:
                try:
                    envelope = json.loads(message["data"])
                    if envelope.get("knowledge") != spin_key:
                        raise ValueError("Unexpected spin knowledge key.")
                    record = store.get(spin_key)
                    if record is None:
                        raise ValueError("Missing spin plan in Redis.")
                    payload = _spin_payload(_SpinPlanReader(io.BytesIO(record)).load().value)
                    bus.publish(SPIN_TOPIC, json.dumps(payload, allow_nan=False))
                    print(f"Sent generated spin plan to {SPIN_TOPIC}.", flush=True)
                except (AttributeError, EOFError, TypeError, ValueError, pickle.UnpicklingError) as error:
                    print(f"Ignoring invalid spin plan: {error}", file=sys.stderr)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", type=Path, default=Path("output/python"), help="Generated Python directory.")
    args = parser.parse_args()
    try:
        bridge(args.app)
    except KeyboardInterrupt:
        pass
    except (OSError, ValueError) as error:
        parser.error(str(error))
