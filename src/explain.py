"""
YAQEEN AI explainability — v2, aligned to real SAGC voltage/frequency
standards (see grid_standards.py) instead of arbitrary baselines.

Two real, inspectable things, not a black-box claim:
1. GLOBAL feature importance: read directly from the trained Gradient
   Boosting model's .feature_importances_.
2. PER-READING contribution: how far each feature deviates from its
   real grid-code-defined normal range (voltage ±5%, frequency
   59.9-60.1Hz) or, for temp/wind/load, from the synthetic generative
   baseline documented in model.py — weighted by global importance.
   This is a simplified approximation, not a SHAP value; labeled as such.
"""
from grid_standards import (
    VOLTAGE_NORMAL_DEVIATION_PCT, FREQUENCY_NOMINAL_HZ, FREQUENCY_NORMAL_RANGE_HZ,
)

FEATURE_LABELS = {
    "temp": "Temperature",
    "wind": "Wind speed",
    "load_ratio": "Load ratio",
    "voltage_dev_pct": "Voltage deviation (% of nominal)",
    "frequency_hz": "Grid frequency",
}


def explain_reading(model, reading: dict):
    features = ["temp", "wind", "load_ratio", "voltage_dev_pct", "frequency_hz"]
    importances = dict(zip(features, model.gb.feature_importances_.tolist()))

    contributions = []
    for f in features:
        value = reading[f]
        if f == "voltage_dev_pct":
            # real SAGC standard: normal is within +/-5% of nominal
            z = abs(value) / VOLTAGE_NORMAL_DEVIATION_PCT
            normal_range = f"±{VOLTAGE_NORMAL_DEVIATION_PCT}% (SAGC Sec. 2.4.3)"
        elif f == "frequency_hz":
            # real SAGC standard: normal is 59.9-60.1 Hz
            half_band = (FREQUENCY_NORMAL_RANGE_HZ[1] - FREQUENCY_NORMAL_RANGE_HZ[0]) / 2
            z = abs(value - FREQUENCY_NOMINAL_HZ) / half_band
            normal_range = f"{FREQUENCY_NORMAL_RANGE_HZ[0]}–{FREQUENCY_NORMAL_RANGE_HZ[1]} Hz (SAGC Sec. 2.4.2)"
        else:
            baseline = {"temp": (32.0, 8.0), "wind": (6.0, 4.2), "load_ratio": (0.52, 0.24)}
            mean, std = baseline[f]
            z = abs(value - mean) / std if std else 0.0
            normal_range = f"{round(mean - std, 1)} to {round(mean + std, 1)} (synthetic baseline)"

        contribution_score = z * importances[f]
        contributions.append({
            "feature": f, "label": FEATURE_LABELS[f], "value": value,
            "normal_range": normal_range, "deviation_z": round(float(z), 2),
            "global_importance": round(float(importances[f]), 3),
            "contribution_score": round(float(contribution_score), 3),
        })

    contributions.sort(key=lambda c: c["contribution_score"], reverse=True)
    top = contributions[0]
    is_real_standard = top["feature"] in ("voltage_dev_pct", "frequency_hz")

    plain_language = (
        f"The largest driver of this prediction was {top['label'].lower()} "
        f"({top['value']}), {top['deviation_z']}× outside its "
        f"{'real Saudi Grid Code' if is_real_standard else 'baseline'} normal range "
        f"({top['normal_range']}), combined with its high global importance "
        f"({top['global_importance']}) in the trained model."
    )

    return {
        "contributions": contributions,
        "plain_language_summary": plain_language,
        "caveat": (
            "Per-reading contribution is a simplified deviation-weighted approximation, "
            "not an exact SHAP/tree-path decomposition. Global importances are read "
            "directly from the trained model. Voltage and frequency normal ranges are "
            "the real Saudi Arabian Grid Code standards (Sections 2.4.2/2.4.3); "
            "temperature/wind/load ranges are this proof-of-concept's synthetic baseline."
        ),
    }
