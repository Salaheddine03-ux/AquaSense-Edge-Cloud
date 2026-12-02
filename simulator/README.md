# MQTT simulation demo

The publisher replays `data/processed/sensor_readings.csv` one row at a time. It publishes only sensor readings; evaluation labels are kept in `data/processed/evaluation_labels.csv` and are not sent to the detector.

## Local demo

Start a local Mosquitto broker in terminal 1:

```powershell
mosquitto -c .\config\mosquitto.conf -v
```

Start the subscriber in terminal 2:

```powershell
.\.venv\Scripts\python.exe .\simulator\subscriber.py --limit 5
```

Publish five messages in terminal 3:

```powershell
.\.venv\Scripts\python.exe .\simulator\publisher.py --sensor-count 15 --rate 100 --max-messages 5
```

For a full replay, omit `--max-messages`. At 100 messages per second, the 10,800-row dataset takes about 108 seconds to replay. Use the same dataset, sensor count and rate for each architecture scenario.

The default broker is `127.0.0.1:1883` and the raw topic is `water/sensors/raw`. Override them with `--host`, `--port` and `--topic`, or set `MQTT_HOST`, `MQTT_PORT` and `MQTT_RAW_TOPIC`. The `--rate` option sets messages per second. `--sensor-count` selects that many pond streams in sorted pond order; use 15 to replay the full dataset.

The sample broker config listens only on loopback and enables anonymous access for this local demonstration. Do not expose that configuration to a public or shared network.
