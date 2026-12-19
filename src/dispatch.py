"""
YAQEEN dispatch decision logic.

Extends the "Decision Layer" (proposal Section 4.2) with things the
team asked to add on top of the base alert/isolation logic:

1. Fire-risk escalation: based on a REAL estimated conductor
   temperature (src/ieee738.py, IEEE Std 738 heat-balance equation —
   the same method used by Moutis & Sriram, 2022, for real-time
   overhead-line fire-risk monitoring), not an arbitrary ambient-air
   threshold. Ambient temperature, wind, and estimated load current
   all feed into a real physics calculation of how hot the conductor
   itself is actually running, checked against real ACSR operating
   limits (75°C normal / 90°C emergency), instead of guessing from air
   temperature alone.

   Honesty fix (per external review): a high estimated conductor
   temperature does NOT automatically mean a fire exists — it is a
   thermal risk indicator, not a fire confirmation. This function
   therefore returns a "critical_thermal_alert" recommendation, NOT an
   automatic "fire_team" dispatch. An actual fire-team dispatch only
   happens after explicit operator confirmation (src/workflow.py's
   confirm_or_downgrade_alert) — human-in-the-loop is a real gate on
   this specific safety-critical decision, not a passive feature.

2. Response-time accounting: measures the system's own real computation
   latency (wall-clock, in milliseconds) for each simulated reading, and
   compares it against an illustrative manual-detection baseline. The
   manual baseline is a labeled PLANNING ASSUMPTION (same honesty
   convention as the proposal's economic example in Section 7), not
   measured utility data — there is no public dataset of real average
   manual-detection time for this proposal to draw on. The comparison
   is reported as "computational latency vs. an illustrative manual
   baseline", never as a proven field result.
"""
from ieee738 import assess_thermal_risk

# Illustrative assumption, not measured utility data — see module docstring.
# Represents time from a consumer noticing/reporting an outage to a crew
# being dispatched, under the *current* manual process.
MANUAL_BASELINE_MINUTES = 45


def assess_dispatch(reading: dict, prediction: dict, region: str = None) -> dict:
    """Decides what YAQEEN recommends, given one reading and the model's
    prediction for it. Returns a dict with a `type` in {"none",
    "maintenance_crew", "critical_thermal_alert"} and a human-readable
    reason. "critical_thermal_alert" is a RECOMMENDATION requiring
    operator confirmation before it becomes an actual fire-team
    dispatch — see workflow.py. `region` selects the conductor spec
    (see ieee738.CONDUCTOR_TYPES) for the thermal estimate."""
    if not prediction["alert"]:
        return {"type": "none", "reason": "Reading is below this branch's alert threshold — no dispatch."}

    thermal = assess_thermal_risk(reading["load_ratio"], reading["wind"], reading["temp"], region)

    if prediction["risk_tier"] == "high" and thermal["thermal_tier"] in ("elevated", "critical"):
        return {
            "type": "critical_thermal_alert",
            "requires_operator_verification": True,
            "reason": (
                f"High fault risk score ({prediction['risk_score']}) combined with an "
                f"estimated conductor temperature of {thermal['conductor_temp_c']}°C (IEEE 738 "
                f"heat-balance estimate from load, wind, and ambient temperature) — "
                f"{'above' if thermal['thermal_tier']=='critical' else 'at/above'} this conductor "
                f"class's {thermal['emergency_max_c' if thermal['thermal_tier']=='critical' else 'normal_max_c']}°C "
                f"rating. This is a THERMAL RISK INDICATOR consistent with possible conductor "
                f"overheating or arcing — it does not by itself confirm a fire. Recommend: escalate "
                f"to critical thermal alert and require operator verification before dispatching "
                f"a fire-team response (vs. routine maintenance)."
            ),
            "thermal": thermal,
        }

    return {
        "type": "maintenance_crew",
        "reason": f"Fault risk score ({prediction['risk_score']}) above alert threshold — dispatch for inspection and isolation.",
        "thermal": thermal,
    }


def response_time_summary(system_latency_ms: float) -> dict:
    """Compares YAQEEN's own measured computation latency against the
    illustrative manual-detection baseline above."""
    manual_ms = MANUAL_BASELINE_MINUTES * 60 * 1000
    speedup = round(manual_ms / system_latency_ms, 1) if system_latency_ms > 0 else None
    return {
        "system_latency_ms": round(system_latency_ms, 2),
        "manual_baseline_minutes": MANUAL_BASELINE_MINUTES,
        "speedup_factor": speedup,
        "note": (
            "system_latency_ms is a real measured value (this computation's own wall-clock "
            "time). manual_baseline_minutes is an illustrative planning assumption "
            "(consumer-report-to-dispatch time under the current manual process), not "
            "measured utility data — see proposal Section 7 for the same convention."
        ),
    }
