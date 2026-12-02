import argparse
import json
from pathlib import Path

import pandas as pd

FEATURES = [
    "DO_mgL",
    "pH",
    "Temperature_C",
    "NH3_mgL",
    "Turbidity_NTU",
    "Salinity_ppt",
]
KEY = ["pond_id", "timestamp"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Calibrate Tukey IQR fences on the normal training period."
    )
    parser.add_argument("--sensor-data", type=Path, default=Path("data/processed/sensor_readings.csv"))
    parser.add_argument("--labels", type=Path, default=Path("data/processed/evaluation_labels.csv"))
    parser.add_argument("--output", type=Path, default=Path("models/baseline_thresholds.json"))
    parser.add_argument("--train-through-day", type=int, default=20)
    parser.add_argument("--iqr-factor", type=float, default=1.5)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.train_through_day <= 0 or args.iqr_factor <= 0:
        raise SystemExit("Training day and IQR factor must be positive")
    sensor = pd.read_csv(args.sensor_data)
    labels = pd.read_csv(args.labels)
    joined = sensor.merge(
        labels[KEY + ["ground_truth_tier"]],
        on=KEY,
        how="inner",
        validate="one_to_one",
    )
    train = joined[
        (joined["day"] <= args.train_through_day)
        & (joined["ground_truth_tier"] == "NORMAL")
    ]
    if train.empty:
        raise ValueError("No NORMAL training rows found in the requested time window")
    if train[FEATURES].isna().any().any():
        raise ValueError("Missing sensor measurements found in training rows")

    feature_bounds = {}
    for feature in FEATURES:
        q1 = float(train[feature].quantile(0.25, interpolation="linear"))
        q3 = float(train[feature].quantile(0.75, interpolation="linear"))
        iqr = q3 - q1
        feature_bounds[feature] = {
            "q1": q1,
            "q3": q3,
            "iqr": iqr,
            "lower": q1 - args.iqr_factor * iqr,
            "upper": q3 + args.iqr_factor * iqr,
        }

    output = {
        "method": "tukey_iqr",
        "method_name": f"tukey_iqr_{args.iqr_factor:g}_normal_training_rows",
        "description": (
            "Univariate Tukey IQR fences calibrated on labeled NORMAL training rows. "
            "These are statistical outlier bounds for synthetic data, not water-safety limits."
        ),
        "iqr_factor": args.iqr_factor,
        "training_window": {"day_from": 1, "day_through": args.train_through_day},
        "training_filter": "ground_truth_tier == NORMAL (used for calibration only)",
        "training_rows": int(len(train)),
        "features": feature_bounds,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(f"Calibration rows: {len(train)}; days 1-{args.train_through_day}")
    for feature, bounds in feature_bounds.items():
        print(f"{feature}: [{bounds['lower']:.6g}, {bounds['upper']:.6g}]")
    print(f"Thresholds saved to {args.output}")


if __name__ == "__main__":
    main()
