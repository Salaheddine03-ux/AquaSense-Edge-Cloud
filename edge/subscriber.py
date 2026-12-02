import argparse
import json
import os
import threading
import time
from pathlib import Path

import paho.mqtt.client as mqtt

from .detector import RuleBasedDetector

DEFAULT_HOST = os.getenv("MQTT_HOST", "127.0.0.1")
DEFAULT_PORT = int(os.getenv("MQTT_PORT", "1883"))
DEFAULT_INPUT_TOPIC = os.getenv("MQTT_RAW_TOPIC", "water/sensors/raw")
DEFAULT_PROCESSED_TOPIC = os.getenv("MQTT_PROCESSED_TOPIC", "water/sensors/processed")
DEFAULT_ALERTS_TOPIC = os.getenv("MQTT_ALERTS_TOPIC", "water/alerts")
DEFAULT_THRESHOLDS = Path("models/baseline_thresholds.json")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate and detect anomalies at the Edge.")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--input-topic", default=DEFAULT_INPUT_TOPIC)
    parser.add_argument("--processed-topic", default=DEFAULT_PROCESSED_TOPIC)
    parser.add_argument("--alerts-topic", default=DEFAULT_ALERTS_TOPIC)
    parser.add_argument("--thresholds", type=Path, default=DEFAULT_THRESHOLDS)
    parser.add_argument("--limit", type=int, help="Stop after this many valid sensor messages.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.limit is not None and args.limit <= 0:
        raise SystemExit("--limit must be greater than zero")
    detector = RuleBasedDetector(args.thresholds)
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="aquasense-edge-processor",
        protocol=mqtt.MQTTv311,
    )
    ready = threading.Event()
    finished = threading.Event()
    state = {"valid": 0, "rejected": 0, "alerts": 0}
    pending_publications = []
    publication_lock = threading.Lock()

    def on_connect(client, userdata, flags, reason_code, properties):
        if reason_code != 0:
            print(f"Broker connection refused: {reason_code}")
            return
        result, _ = client.subscribe(args.input_topic, qos=1)
        if result != mqtt.MQTT_ERR_SUCCESS:
            print(f"Could not subscribe to {args.input_topic}: {result}")
            finished.set()
            return
        print(f"Subscribed to {args.input_topic} on {args.host}:{args.port}")

    def on_subscribe(client, userdata, mid, reason_code_list, properties):
        ready.set()

    def publish_result(topic: str, result: dict) -> None:
        info = client.publish(
            topic,
            json.dumps(result, ensure_ascii=False, separators=(",", ":")),
            qos=1,
        )
        if info.rc != mqtt.MQTT_ERR_SUCCESS:
            raise RuntimeError(f"Could not queue result on {topic}: {info.rc}")
        with publication_lock:
            pending_publications.append(info)

    def on_message(client, userdata, message):
        try:
            payload = json.loads(message.payload.decode("utf-8"))
            result = detector.process(payload)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
            state["rejected"] += 1
            print(f"Rejected message on {message.topic}: {error}")
            return
        try:
            publish_result(args.processed_topic, result)
            if result["status"] == "ANOMALY":
                publish_result(args.alerts_topic, result)
                state["alerts"] += 1
            state["valid"] += 1
            print("EDGE_RESULT " + json.dumps(result, ensure_ascii=False, separators=(",", ":")))
        except (RuntimeError, ValueError) as error:
            state["rejected"] += 1
            print(f"Could not forward result: {error}")
            return
        if args.limit is not None and state["valid"] >= args.limit:
            finished.set()

    client.on_connect = on_connect
    client.on_subscribe = on_subscribe
    client.on_message = on_message
    client.connect(args.host, args.port, keepalive=30)
    client.loop_start()
    print("Edge processor is starting")
    try:
        if not ready.wait(timeout=10):
            raise TimeoutError("Timed out waiting for MQTT subscription")
        if args.limit is None:
            print("Edge processor is listening. Press Ctrl+C to stop.")
            while True:
                time.sleep(0.5)
        else:
            finished.wait()
    except KeyboardInterrupt:
        print("Edge processor stopped by user")
    finally:
        with publication_lock:
            outstanding = list(pending_publications)
        for info in outstanding:
            info.wait_for_publish(timeout=10)
        if client.is_connected():
            client.disconnect()
        client.loop_stop()
    print(
        f"Edge summary: valid={state['valid']}, rejected={state['rejected']}, "
        f"alerts={state['alerts']}"
    )


if __name__ == "__main__":
    main()
