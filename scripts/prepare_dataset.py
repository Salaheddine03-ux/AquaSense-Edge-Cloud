from pathlib import Path
import pandas as pd

SOURCE = Path("data/raw/AquaSense_Dataset.csv")
OUTPUT_DIR = Path("data/processed")
MEASURE_COLUMNS = [
    "DO_mgL",
    "pH",
    "Temperature_C",
    "NH3_mgL",
    "Turbidity_NTU",
    "Salinity_ppt",
]
TIME_COLUMNS = ["pond_id", "timestamp", "day", "hour_of_day"]
LABEL_COLUMNS = [
    "incident_type",
    "ground_truth_tier",
    "ground_truth_rank",
    "actionable_alert",
    "baseline_alert",
    "reasoning_proxy_alert",
    "reasoning_proxy_score",
]


def main() -> None:
    df = pd.read_csv(SOURCE)
    required = TIME_COLUMNS + MEASURE_COLUMNS + LABEL_COLUMNS
    missing_columns = sorted(set(required) - set(df.columns))
    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")

    key = ["pond_id", "timestamp"]
    if df.duplicated(key).any():
        raise ValueError("Duplicate pond_id/timestamp keys found")
    if df[MEASURE_COLUMNS].isna().any().any():
        raise ValueError("Missing sensor measurements found")
    if df["ground_truth_tier"].isna().any():
        raise ValueError("Missing ground-truth tiers found")

    sensor = df[TIME_COLUMNS + MEASURE_COLUMNS]
    labels = df[key + LABEL_COLUMNS]
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    sensor.to_csv(OUTPUT_DIR / "sensor_readings.csv", index=False)
    labels.to_csv(OUTPUT_DIR / "evaluation_labels.csv", index=False)

    print(f"Rows prepared: {len(df)}")
    print(f"Sensor file columns ({len(sensor.columns)}): {', '.join(sensor.columns)}")
    print(f"Label file columns ({len(labels.columns)}): {', '.join(labels.columns)}")
    print(f"Sensor columns overlap with labels: {bool(set(MEASURE_COLUMNS) & set(LABEL_COLUMNS))}")
    print(f"Output files: {OUTPUT_DIR / 'sensor_readings.csv'}, {OUTPUT_DIR / 'evaluation_labels.csv'}")


if __name__ == "__main__":
    main()
