from datetime import datetime
import math

REQUIRED_FIELDS = {
    "message_id",
    "sensor_id",
    "pond_id",
    "measurement_time",
    "emitted_at",
    "measurements",
}
MEASUREMENT_FIELDS = {
    "DO_mgL",
    "pH",
    "Temperature_C",
    "NH3_mgL",
    "Turbidity_NTU",
    "Salinity_ppt",
}
FORBIDDEN_LABEL_FIELDS = {
    "incident_type",
    "ground_truth_tier",
    "ground_truth_rank",
    "actionable_alert",
    "baseline_alert",
    "reasoning_proxy_alert",
    "reasoning_proxy_score",
}
STRING_FIELDS = {"message_id", "sensor_id", "pond_id", "measurement_time", "emitted_at"}


def _parse_timestamp(value: str, field: str, require_timezone: bool) -> None:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise ValueError(f"{field} must be an ISO 8601 timestamp") from error
    if require_timezone and parsed.tzinfo is None:
        raise ValueError(f"{field} must include a timezone")


def validate_sensor_message(payload: object) -> dict:
    """Validate a raw sensor message without clipping or removing outliers."""
    if not isinstance(payload, dict):
        raise ValueError("JSON root must be an object")

    forbidden = FORBIDDEN_LABEL_FIELDS & set(payload)
    if forbidden:
        raise ValueError(f"Evaluation-only fields are forbidden in sensor messages: {sorted(forbidden)}")

    missing = REQUIRED_FIELDS - set(payload)
    if missing:
        raise ValueError(f"Missing message fields: {sorted(missing)}")

    for field in STRING_FIELDS:
        if not isinstance(payload[field], str) or not payload[field].strip():
            raise ValueError(f"{field} must be a non-empty string")
    _parse_timestamp(payload["measurement_time"], "measurement_time", require_timezone=False)
    _parse_timestamp(payload["emitted_at"], "emitted_at", require_timezone=True)

    measurements = payload["measurements"]
    if not isinstance(measurements, dict):
        raise ValueError("measurements must be an object")
    missing_measurements = MEASUREMENT_FIELDS - set(measurements)
    extra_measurements = set(measurements) - MEASUREMENT_FIELDS
    if missing_measurements or extra_measurements:
        raise ValueError(
            f"Invalid measurements; missing={sorted(missing_measurements)}, "
            f"unexpected={sorted(extra_measurements)}"
        )

    clean_measurements = {}
    for field in MEASUREMENT_FIELDS:
        value = measurements[field]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{field} must be numeric")
        numeric_value = float(value)
        if not math.isfinite(numeric_value):
            raise ValueError(f"{field} must be finite")
        clean_measurements[field] = numeric_value

    clean = {field: payload[field] for field in STRING_FIELDS}
    clean["measurements"] = clean_measurements
    return clean
