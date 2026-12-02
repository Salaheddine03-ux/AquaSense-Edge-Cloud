import argparse
import csv
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from threading import Event

import paho.mqtt.client as mqtt

DEFAULT_CSV = Path("data/processed/sensor_readings.csv")
DEFAULT_HOST = os.getenv("MQTT_HOST", "127.0.0.1")
DEFAULT_PORT = int(os.getenv("MQTT_PORT", "1883"))
DEFAULT_TOPIC = os.getenv("MQTT_RAW_TOPIC", "water/sensors/raw")
DEFAULT_RATE = float(os.getenv("MQTT_RATE", "100"))
MEASURE_COLUMNS = [
    "DO_mgL",
    "pH",
    "Temperature_C",
    "NH3_mgL",
    "Turbidity_NTU",
    "Salinity_ppt",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Replay AquaSense rows over MQTT.")
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--topic", default=DEFAULT_TOPIC)
    parser.add_argument("--rate", type=float, default=DEFAULT_RATE, help="Messages per second.")
    parser.add_argument("--sensor-count", type=int, default=15, help="Number of pond streams to replay.")
    parser.add_argument("--max-messages", type=int, help="Optional limit for a short demonstration.")
    parser.add_argument("--log-every", type=int, default=100)
    return parser.parse_args()


def available_ponds(csv_path: Path) -> list[str]:
    with csv_path.open("r", newline="", encoding="utf-8-sig") as source:
        return sorted({row["pond_id"] for row in csv.DictReader(source)})


def build_payload(row: dict[str, str], emitted_at: str | None = None) -> dict:
    pond_id = row["pond_id"]
    measurement_time = row["timestamp"]
    return {
        "message_id": f"{pond_id}-{measurement_time.replace(' ', 'T')}",
        "sensor_id": f"sensor-{pond_id}",
        "pond_id": pond_id,
        "measurement_time": measurement_time,
        "emitted_at": emitted_at or datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "measurements": {name: float(row[name]) for name in MEASURE_COLUMNS},
    }


def main() -> None:
    args = parse_args()
    if args.rate <= 0:
        raise SystemExit("--rate must be greater than zero")
    if args.sensor_count <= 0:
        raise SystemExit("--sensor-count must be greater than zero")
    if args.max_messages is not None and args.max_messages <= 0:
        raise SystemExit("--max-messages must be greater than zero")
    if args.log_every <= 0:
        raise SystemExit("--log-every must be greater than zero")
    if not args.csv.is_file():
        raise SystemExit(f"CSV not found: {args.csv}")

    ponds = available_ponds(args.csv)
    if args.sensor_count > len(ponds):
        raise SystemExit(f"Requested {args.sensor_count} sensors but the CSV has {len(ponds)} pond streams")
    selected_ponds = set(ponds[:args.sensor_count])

    connected = Event()
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="aquasense-simulator",
        protocol=mqtt.MQTTv311,
    )

    def on_connect(client, userdata, flags, reason_code, properties):
        if reason_code == 0:
            connected.set()
            print(f"Connected to MQTT broker {args.host}:{args.port}")
        else:
            print(f"Broker connection refused: {reason_code}")

    client.on_connect = on_connect
    client.connect(args.host, args.port, keepalive=30)
    client.loop_start()

    sent = 0
    try:
        if not connected.wait(timeout=10):
            raise TimeoutError("Timed out waiting for MQTT connection")
        with args.csv.open("r", newline="", encoding="utf-8-sig") as source:
            for row in csv.DictReader(source):
                if row["pond_id"] not in selected_ponds:
                    continue
                payload = build_payload(row)
                info = client.publish(
                    args.topic,
                    json.dumps(payload, separators=(",", ":"), ensure_ascii=False),
                    qos=1,
                )
                info.wait_for_publish(timeout=10)
                if not info.is_published():
                    raise TimeoutError(f"Publish timed out for {payload['message_id']}")
                sent += 1
                if sent == 1 or sent % args.log_every == 0:
                    print(f"Published {sent} messages to {args.topic}")
                if args.max_messages is not None and sent >= args.max_messages:
                    break
                time.sleep(1.0 / args.rate)
    finally:
        client.loop_stop()
        client.disconnect()
    print(f"Replay complete: {sent} messages sent")


if __name__ == "__main__":
    main()
