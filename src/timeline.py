"""
YAQEEN detection lead-time simulation — v2, using real voltage (%
deviation from nominal, SAGC ±5%/±10%) and frequency (Hz, SAGC
59.9-60.1Hz normal) features instead of the old unitless voltage_dev.

See model.py and grid_standards.py for what's real vs synthetic here.
This module's own docstring from v1 still applies: this is a synthetic
run-up to a simulated fault, not a recorded real event.
"""
import numpy as np
from grid_standards import FREQUENCY_NOMINAL_HZ

FAILURE_MINUTE = 90


def simulate_fault_timeline(model, region: str, seed=None):
    rng = np.random.default_rng(seed)

    minutes = np.arange(0, FAILURE_MINUTE + 1)
    progress = (minutes / FAILURE_MINUTE) ** 2

    # voltage drifts from near-nominal toward well past the +/-10%
    # exceptional band; frequency sags from 60.0 toward outside the
    # normal band as the simulated fault develops (as real overloaded
    # feeders do)
    voltage_dev_pct = progress * 14.0 + rng.normal(0, 1.0, len(minutes))
    frequency_hz = FREQUENCY_NOMINAL_HZ - progress * 1.4 + rng.normal(0, 0.03, len(minutes))
    load_ratio = 0.55 + progress * 0.65 + rng.normal(0, 0.03, len(minutes))
    temp = rng.normal(34, 3, len(minutes))
    wind = rng.gamma(2, 3, len(minutes))

    points = []
    first_alert_minute = None
    for i, t in enumerate(minutes):
        reading = {
            "temp": round(float(temp[i]), 1),
            "wind": round(float(wind[i]), 1),
            "load_ratio": round(float(max(load_ratio[i], 0.05)), 3),
            "voltage_dev_pct": round(float(voltage_dev_pct[i]), 2),
            "frequency_hz": round(float(frequency_hz[i]), 3),
        }
        pred = model.predict(region, reading)
        if pred["alert"] and first_alert_minute is None:
            first_alert_minute = int(t)
        points.append({"minute": int(t), "risk_score": pred["risk_score"], "alert": bool(pred["alert"])})

    detected = first_alert_minute is not None
    lead_time_minutes = (FAILURE_MINUTE - first_alert_minute) if detected else 0

    return {
        "region": region,
        "failure_minute": FAILURE_MINUTE,
        "first_alert_minute": first_alert_minute,
        "detected_before_failure": detected,
        "lead_time_minutes": lead_time_minutes,
        "points": points,
        "caveat": (
            "Synthetic run-up to a simulated fault, not a recorded real event. "
            "Voltage/frequency drift toward the real SAGC exceptional bands "
            "(±10% / outside 59.9-60.1Hz) as the simulated fault develops."
        ),
    }
