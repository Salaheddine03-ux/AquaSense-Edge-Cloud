import json
from pathlib import Path
from time import perf_counter_ns

from .preprocessing import validate_sensor_message


class RuleBasedDetector:
    """Apply Tukey IQR fences calibrated on the normal training period."""

    def __init__(self, thresholds_path: Path):
        with thresholds_path.open("r", encoding="utf-8") as source:
            self.thresholds = json.load(source)
        if self.thresholds.get("method") != "tukey_iqr":
            raise ValueError("Unsupported threshold method")
        self.bounds = self.thresholds.get("features", {})
        if not self.bounds:
            raise ValueError("Threshold file has no feature bounds")

    def process(self, payload: object) -> dict:
        started = perf_counter_ns()
        message = validate_sensor_message(payload)
        violations = []
        for parameter, bounds in self.bounds.items():
            value = message["measurements"][parameter]
            lower = float(bounds["lower"])
            upper = float(bounds["upper"])
            if value < lower or value > upper:
                violations.append({
                    "parameter": parameter,
                    "value": value,
                    "lower_bound": lower,
                    "upper_bound": upper,
                    "direction": "LOW" if value < lower else "HIGH",
                })

        result = {
            "message_id": message["message_id"],
            "sensor_id": message["sensor_id"],
            "pond_id": message["pond_id"],
            "measurement_time": message["measurement_time"],
            "measurements": message["measurements"],
            "status": "ANOMALY" if violations else "NORMAL",
            "anomalous_parameters": violations,
            "method": self.thresholds["method_name"],
            "processing_time_ms": (perf_counter_ns() - started) / 1_000_000,
        }
        return result
