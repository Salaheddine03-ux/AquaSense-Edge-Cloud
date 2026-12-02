import argparse
import json
import os
from threading import Event

import paho.mqtt.client as mqtt

DEFAULT_HOST = os.getenv("MQTT_HOST", "127.0.0.1")
DEFAULT_PORT = int(os.getenv("MQTT_PORT", "1883"))
DEFAULT_TOPIC = os.getenv("MQTT_RAW_TOPIC", "water/sensors/raw")
REQUIRED_FIELDS = {"message_id", "sensor_id", "pond_id", "measurement_time", "emitted_at", "measurements"}
REQUIRED_MEASUREMENTS = {"DO_mgL", "pH", "Temperature_C", "NH3_mgL", "Turbidity_NTU", "Salinity_ppt"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Receive AquaSense JSON messages over MQTT.")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--topic", default=DEFAULT_TOPIC)
    parser.add_argument("--limit", type=int, help="Stop after this many valid messages.")
    return parser.parse_args()


def validate_payload(payload: object) -> None:
    if not isinstance(payload, dict):
        raise ValueError("JSON root must be an object")
    missing = REQUIRED_FIELDS - set(payload)
    if missing:
        raise ValueError(f"Missing fields: {sorted(missing)}")
    measurements = payload["measurements"]
    if not isinstance(measurements, dict):
        raise ValueError("measurements must be an object")
    missing_measurements = REQUIRED_MEASUREMENTS - set(measurements)
    if missing_measurements:
        raise ValueError(f"Missing measurements: {sorted(missing_measurements)}")
    if any(not isinstance(measurements[name], (int, float)) for name in REQUIRED_MEASUREMENTS):
        raise ValueError("All sensor measurements must be numeric")


def main() -> None:
    args = parse_args()
    if args.limit is not None and args.limit <= 0:
        raise SystemExit("--limit must be greater than zero")

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="aquasense-subscriber",
        protocol=mqtt.MQTTv311,
    )
    received = {"count": 0}
    connected = Event()

    def on_connect(client, userdata, flags, reason_code, properties):
        if reason_code != 0:
            print(f"Broker connection refused: {reason_code}")
            return
        result, _ = client.subscribe(args.topic, qos=1)
        if result != mqtt.MQTT_ERR_SUCCESS:
            print(f"Could not subscribe to {args.topic}: {result}")
            client.disconnect()
            return
        connected.set()
        print(f"Subscribed to {args.topic} on {args.host}:{args.port}")

    def on_message(client, userdata, message):
        try:
            payload = json.loads(message.payload.decode("utf-8"))
            validate_payload(payload)
            received["count"] += 1
            print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
            print(f"Rejected message on {message.topic}: {error}")
            return
        if args.limit is not None and received["count"] >= args.limit:
            client.disconnect()

    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(args.host, args.port, keepalive=30)
    print("Waiting for MQTT messages. Press Ctrl+C to stop.")
    try:
        client.loop_forever()
    except KeyboardInterrupt:
        print("Subscriber stopped by user")
    finally:
        if client.is_connected():
            client.disconnect()
    print(f"Valid messages received: {received['count']}")


if __name__ == "__main__":
    main()
