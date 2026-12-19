"""
YAQEEN fault-type diagnosis — PRELIMINARY / PROBABLE category only.

Classifies WHAT KIND of problem a reading likely represents — not just
"risky/not risky" — using explicit, auditable engineering rules based
on which features deviate and in which direction. This is deliberately
rule-based, not a second ML model: a diagnosis that escalates a fire
dispatch or guides a crew's first action needs to be traceable to a
stated reason, not a black-box score.

Honesty note (per external review): these are ENGINEERING HEURISTICS
for a proof-of-concept, explicitly a PRELIMINARY / PROBABLE fault
CATEGORY, not a definitive fault diagnosis. A real, reliable diagnosis
of something like a short circuit or line-to-ground fault requires
information this system does not have: phase currents, phase voltages,
sequence components (positive/negative/zero), protection relay
targets, and breaker status. Every result below carries that
disclosure explicitly (see `definitive_diagnosis_requires`), rather
than only implying it through the word "Possible" in the label.

Frequency-specific honesty note: grid frequency is a SYSTEM-WIDE
quantity — it reflects the balance between total generation and total
demand across the interconnected grid, not a locally-measurable
property of one specific feeder. An abnormal frequency reading at one
point does not, by itself, localize a problem to that feeder; the
wording below reflects that explicitly rather than attributing the
imbalance to "this feeder" or "this section of the network."
"""
from grid_standards import VOLTAGE_NORMAL_DEVIATION_PCT, FREQUENCY_NORMAL_RANGE_HZ, FREQUENCY_NOMINAL_HZ, ufls_action
from ieee738 import assess_thermal_risk

FIRE_RISK_TEMP_C = 45.0  # retained as a quick pre-filter; the real gate is the IEEE 738 thermal_tier below

DEFINITIVE_DIAGNOSIS_REQUIRES = [
    "Phase currents (this system has aggregate load ratio only, not per-phase current)",
    "Phase voltages (this system has an aggregate deviation figure, not per-phase measurements)",
    "Sequence components (positive/negative/zero-sequence analysis)",
    "Protection relay target/operation information",
    "Breaker status",
]


def _wrap(type_, description, likely_cause, ufls=None):
    """Every diagnosis result is explicitly labeled preliminary and
    carries what real, definitive fault diagnosis would additionally
    require — this is the honesty mechanism, not just the word
    'Possible' in the type name."""
    result = {
        "type": type_,
        "category_confidence": "preliminary",
        "description": description,
        "likely_cause": likely_cause,
        "definitive_diagnosis_requires": DEFINITIVE_DIAGNOSIS_REQUIRES,
    }
    if ufls:
        result["ufls_action"] = ufls
    return result


def classify_fault_type(reading: dict, region: str = None) -> dict:
    v = reading["voltage_dev_pct"]
    f = reading["frequency_hz"]
    load = reading["load_ratio"]
    temp = reading["temp"]
    wind = reading["wind"]

    thermal = assess_thermal_risk(load, wind, temp, region)
    high_temp = thermal["thermal_tier"] in ("elevated", "critical")

    v_abnormal = abs(v) > VOLTAGE_NORMAL_DEVIATION_PCT
    f_abnormal = not (FREQUENCY_NORMAL_RANGE_HZ[0] <= f <= FREQUENCY_NORMAL_RANGE_HZ[1])
    f_low = f < FREQUENCY_NORMAL_RANGE_HZ[0]
    high_load = load > 0.9
    high_wind = wind > 12

    # UFLS check FIRST, independent of load: a real under-frequency
    # event threatening system collapse can occur with normal local
    # load (the imbalance is system-wide, e.g. a generation trip
    # elsewhere) — gating this on high_load would miss exactly the
    # scenario UFLS exists to catch.
    ufls = ufls_action(f) if f_low else None
    if ufls:
        return _wrap(
            "Preliminary Category: Critical Underfrequency — Automatic Load Shedding Required",
            f"Frequency ({f} Hz) has crossed the {ufls['stage_threshold_hz']} Hz UFLS stage threshold "
            f"within the SAGC exceptional band (57.0-62.5 Hz) — a system-wide generation-load "
            f"imbalance severe enough to risk cascading failure/blackout if not arrested. "
            f"{ufls['action']}. Grid frequency is a system-wide quantity, so this does not "
            f"localize the cause to this specific feeder, but the shedding action itself is "
            f"local (on this section) by design.",
            "System-wide generation-load imbalance (e.g. a generation trip or severe supply shortfall) requiring immediate emergency load shedding to arrest further frequency decline.",
            ufls=ufls,
        )

    # Ordered rules: most specific / most safety-critical first.
    if v_abnormal and high_temp and abs(v) > VOLTAGE_NORMAL_DEVIATION_PCT * 2:
        return _wrap(
            "Preliminary Category: Possible Conductor Overheating / Arcing",
            f"Large voltage deviation ({v}%) combined with an estimated conductor "
            f"temperature of {thermal['conductor_temp_c']}°C (IEEE 738 heat-balance "
            f"estimate from load {load}, wind {wind}, ambient {temp}°C — "
            f"{thermal['thermal_tier']} vs. this conductor's {thermal['normal_max_c']}°C "
            f"normal rating) is a pattern CONSISTENT WITH conductor overheating or an "
            f"arcing fault, which can precede fire — this is the pattern that also "
            f"drives the fire-risk alert in src/dispatch.py, which itself now requires "
            f"operator confirmation before an actual fire-team dispatch.",
            "Overheated connector/joint or degraded insulation under thermal stress.",
        )

    if v_abnormal and high_load and not f_abnormal:
        return _wrap(
            "Preliminary Category: Possible Overload-Induced Voltage Sag",
            f"Voltage deviation ({v}%) beyond the normal ±{VOLTAGE_NORMAL_DEVIATION_PCT}% band, "
            f"occurring alongside a high load ratio ({load}) while frequency stays within its "
            f"normal band, is a pattern more consistent with feeder overload than a "
            f"generation-side event — not a confirmed cause.",
            "Feeder or transformer operating near/above rated capacity.",
        )

    if f_abnormal and f_low and high_load:
        ufls = ufls_action(f)
        return _wrap(
            "Preliminary Category: Possible Underfrequency Event",
            f"Frequency ({f} Hz) below the normal {FREQUENCY_NORMAL_RANGE_HZ[0]}–{FREQUENCY_NORMAL_RANGE_HZ[1]} Hz "
            f"band, together with a high load ratio ({load}) at this measurement point, is "
            f"consistent with demand outpacing available generation/capacity. Because grid "
            f"frequency is a system-wide quantity rather than a locally-measurable property "
            f"of one feeder, this abnormal frequency reading may indicate a wider system "
            f"generation-load imbalance or upstream supply disturbance — it does not by "
            f"itself localize the cause to this specific feeder."
            + (f" {ufls['action']} (staged UFLS threshold: {ufls['stage_threshold_hz']} Hz)." if ufls else ""),
            "Local demand spike coinciding with a wider generation-load imbalance or upstream supply constraint — not necessarily local to this feeder.",
            ufls=ufls,
        )

    if f_abnormal and not f_low:
        return _wrap(
            "Preliminary Category: Possible Overfrequency / Load Rejection Event",
            f"Frequency ({f} Hz) above the normal band, without a correspondingly high load ratio "
            f"at this measurement point, is a pattern more consistent with a sudden system-wide "
            f"loss of load than a fault on this feeder. As with underfrequency, frequency reflects "
            f"the wider interconnected system's generation-load balance, not a locally-confirmed "
            f"feeder condition.",
            "Sudden system-wide load loss shifting the generation/load balance — not necessarily local to this feeder.",
        )

    if v_abnormal and high_wind:
        return _wrap(
            "Preliminary Category: Possible Weather-Related Line Disturbance",
            f"Voltage deviation ({v}%) combined with high wind speed ({wind}) is a pattern "
            f"consistent with physical line disturbance — conductor galloping, vegetation "
            f"contact, or debris strike — rather than an internal equipment fault, though this "
            f"cannot be confirmed from voltage/wind alone.",
            "Wind-induced mechanical disturbance to overhead conductors.",
        )

    if v_abnormal and not high_load and not high_wind:
        return _wrap(
            "Preliminary Category: Possible Short Circuit / Line-to-Ground Fault",
            f"A voltage deviation ({v}%) beyond the normal band without an accompanying load or "
            f"weather explanation is the pattern MOST CONSISTENT WITH a direct fault on the line "
            f"itself (e.g., insulation breakdown, equipment failure) among the categories this "
            f"rule set can distinguish — but voltage deviation alone cannot reliably confirm a "
            f"short circuit or line-to-ground fault; see definitive_diagnosis_requires below.",
            "Equipment or insulation failure on the affected segment (unconfirmed without phase/sequence data).",
        )

    return _wrap(
        "Unclassified Anomaly",
        "Reading is outside the alert threshold but does not match a specific rule pattern above — flagged for manual review.",
        "Not determined by the current rule set.",
    )
