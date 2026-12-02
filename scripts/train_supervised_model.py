import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = [
    "DO_mgL",
    "pH",
    "Temperature_C",
    "NH3_mgL",
    "Turbidity_NTU",
    "Salinity_ppt",
]
KEY = ["pond_id", "timestamp"]
LABELS = [
    "incident_type", "ground_truth_tier", "ground_truth_rank", "actionable_alert",
    "baseline_alert", "reasoning_proxy_alert", "reasoning_proxy_score",
]


def parse_args():
    parser = argparse.ArgumentParser(
        description="Train and temporally evaluate a supervised water-anomaly baseline."
    )
    parser.add_argument("--sensor-data", type=Path, default=Path("data/processed/sensor_readings.csv"))
    parser.add_argument("--labels", type=Path, default=Path("data/processed/evaluation_labels.csv"))
    parser.add_argument("--baseline", type=Path, default=Path("models/baseline_thresholds.json"))
    parser.add_argument("--model-output", type=Path, default=Path("models/supervised_logistic_regression.joblib"))
    parser.add_argument("--report-output", type=Path, default=Path("outputs/phase4-ml-evaluation.json"))
    parser.add_argument("--fit-through-day", type=int, default=20)
    parser.add_argument("--validation-from-day", type=int, default=16)
    parser.add_argument("--test-from-day", type=int, default=21)
    return parser.parse_args()


def metrics(y_true, y_pred):
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return {
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "specificity": float(tn / (tn + fp)) if tn + fp else 0.0,
        "predicted_alerts": int(np.sum(y_pred)),
        "actual_alerts": int(np.sum(y_true)),
    }


def best_f1_threshold(y_true, probabilities):
    candidates = np.unique(np.concatenate(([0.0], probabilities, [1.0])))
    scored = []
    for threshold in candidates:
        predictions = (probabilities >= threshold).astype(int)
        scored.append((
            float(f1_score(y_true, predictions, zero_division=0)),
            float(precision_score(y_true, predictions, zero_division=0)),
            float(threshold),
        ))
    # Prefer fewer false alarms when F1 is tied, then use the higher threshold.
    return max(scored)[2], max(scored)[0]


def build_model():
    return make_pipeline(
        StandardScaler(),
        LogisticRegression(
            class_weight="balanced",
            max_iter=2000,
            random_state=42,
            solver="lbfgs",
        ),
    )


def main():
    args = parse_args()
    if not (0 < args.validation_from_day < args.test_from_day <= args.fit_through_day + 10):
        raise SystemExit("Expected ordered train/validation/test time periods.")
    if set(FEATURES) & set(LABELS):
        raise RuntimeError("Label leakage: a label was included among model features.")

    sensor = pd.read_csv(args.sensor_data)
    labels = pd.read_csv(args.labels)
    if not set(KEY + FEATURES + ["day"]).issubset(sensor.columns):
        raise ValueError("Sensor file is missing required columns")
    if not set(KEY + ["actionable_alert"]).issubset(labels.columns):
        raise ValueError("Label file is missing actionable_alert")
    data = sensor.merge(
        labels[KEY + ["actionable_alert"]],
        on=KEY,
        how="inner",
        validate="one_to_one",
    )
    data["actionable_alert"] = data["actionable_alert"].astype(int)
    if data[FEATURES].isna().any().any():
        raise ValueError("Missing model features found")

    val_start = args.validation_from_day
    test_start = args.test_from_day
    fit_days = data[data["day"] < val_start]
    validation = data[(data["day"] >= val_start) & (data["day"] < test_start)]
    final_train = data[data["day"] < test_start]
    test = data[data["day"] >= test_start]
    if fit_days.empty or validation.empty or final_train.empty or test.empty:
        raise ValueError("One of the requested time partitions is empty")
    if fit_days["actionable_alert"].nunique() < 2:
        raise ValueError("Initial training period must contain both target classes")
    if validation["actionable_alert"].nunique() < 2:
        raise ValueError("Validation period must contain both target classes")

    tuning_model = build_model()
    tuning_model.fit(fit_days[FEATURES], fit_days["actionable_alert"])
    validation_probabilities = tuning_model.predict_proba(validation[FEATURES])[:, 1]
    threshold, validation_f1 = best_f1_threshold(
        validation["actionable_alert"].to_numpy(), validation_probabilities
    )

    model = build_model()
    model.fit(final_train[FEATURES], final_train["actionable_alert"])
    test_probabilities = model.predict_proba(test[FEATURES])[:, 1]
    ml_predictions = (test_probabilities >= threshold).astype(int)

    with args.baseline.open("r", encoding="utf-8-sig") as source:
        baseline = json.load(source)
    bounds = baseline["features"]
    baseline_predictions = np.zeros(len(test), dtype=int)
    for feature in FEATURES:
        baseline_predictions |= (
            (test[feature].to_numpy() < float(bounds[feature]["lower"]))
            | (test[feature].to_numpy() > float(bounds[feature]["upper"]))
        ).astype(int)

    y_test = test["actionable_alert"].to_numpy()
    report = {
        "project": "AquaSense",
        "target": "actionable_alert",
        "features": FEATURES,
        "excluded_fields": LABELS,
        "model": "StandardScaler + LogisticRegression(class_weight=balanced)",
        "selection": {
            "fit_days": [int(fit_days.day.min()), int(fit_days.day.max())],
            "fit_rows": int(len(fit_days)),
            "fit_positive_rows": int(fit_days.actionable_alert.sum()),
            "validation_days": [int(validation.day.min()), int(validation.day.max())],
            "validation_rows": int(len(validation)),
            "validation_positive_rows": int(validation.actionable_alert.sum()),
            "probability_threshold": float(threshold),
            "validation_f1_at_selected_threshold": float(validation_f1),
            "final_fit_days": [int(final_train.day.min()), int(final_train.day.max())],
            "final_fit_rows": int(len(final_train)),
            "final_fit_positive_rows": int(final_train.actionable_alert.sum()),
            "test_days": [int(test.day.min()), int(test.day.max())],
            "test_rows": int(len(test)),
            "test_positive_rows": int(y_test.sum()),
            "threshold_selection": "maximize validation F1; ties prefer higher precision then higher threshold",
        },
        "test_metrics": {
            "supervised_logistic_regression": metrics(y_test, ml_predictions),
            "tukey_iqr_edge_baseline": metrics(y_test, baseline_predictions),
        },
        "versions": {"scikit_learn": sklearn.__version__, "pandas": pd.__version__},
        "caveat": "Synthetic dataset; exploratory temporal holdout results, not a water-safety or real-world performance guarantee.",
    }
    args.model_output.parent.mkdir(parents=True, exist_ok=True)
    args.report_output.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, args.model_output)
    args.report_output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Model saved: {args.model_output}")
    print(f"Report saved: {args.report_output}")
    print(f"Selected probability threshold: {threshold:.6f} (validation F1={validation_f1:.4f})")
    for name, scores in report["test_metrics"].items():
        print(
            f"{name}: precision={scores['precision']:.4f}, recall={scores['recall']:.4f}, "
            f"F1={scores['f1']:.4f}, TN={scores['tn']}, FP={scores['fp']}, "
            f"FN={scores['fn']}, TP={scores['tp']}"
        )


if __name__ == "__main__":
    main()
