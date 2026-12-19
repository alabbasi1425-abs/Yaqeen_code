"""
YAQEEN Safe Restoration Engine.

Added per review: after a fault is isolated, YAQEEN should not just
report "these consumers COULD be backfed from the adjacent feeder" — it
should check whether doing so is actually SAFE before recommending it.
Real distribution operators check exactly these three things before
closing a tie switch to restore load from a neighboring source:

1. Does the alternate (adjacent) feeder have spare capacity for the
   extra load it would pick up?
2. Would the resulting current push that feeder's conductor temperature
   (via the real IEEE 738 model, src/ieee738.py) past its safe rating?
3. Would the resulting voltage drop exceed the acceptable band (the
   same SAGC-derived tolerance used elsewhere, src/grid_standards.py)?

If all three pass, the engine issues a restoration recommendation with
exactly how many consumers can be safely restored. If any check fails,
it REJECTS the full restoration and — where possible — recommends a
smaller, safe partial restoration instead of an all-or-nothing answer.

Honesty notes (read before presenting this as more than it is):
- This project has no real per-feeder loading, topology, or line-length
  data. The three checks below are REAL physics/engineering checks
  (the IEEE 738 equation is the same one used elsewhere in this
  project), applied to MODELING ASSUMPTIONS about the adjacent feeder
  (baseline loading, conductor type, segment line length) that are
  explicitly disclosed as assumptions in ASSUMPTIONS below, not
  measured utility data.
- The voltage-drop check is a simplified proportional estimate (percent
  drop scales with the loading fraction of a conductor's rated
  ampacity), not a full load-flow/power-flow calculation, which would
  need real impedance and network topology data this proof-of-concept
  does not have.
"""
from ieee738 import CONDUCTOR_TYPES, REGION_CONDUCTOR, DEFAULT_CONDUCTOR, estimate_conductor_temperature
from grid_standards import VOLTAGE_NORMAL_DEVIATION_PCT, VOLTAGE_EXCEPTIONAL_DEVIATION_PCT

# Disclosed modeling assumptions (no real per-feeder data available):
ASSUMPTIONS = {
    "adjacent_feeder_baseline_loading_fraction": 0.65,  # typical N-1 contingency planning keeps a feeder below ~70-80% of rated capacity so it can absorb a neighbor's load during a fault — 65% baseline is a representative planning figure, not a measured reading
    "voltage_drop_at_full_rated_load_pct": 6.0,          # common distribution-planning rule of thumb: a feeder designed to stay near its own normal voltage tolerance at 100% of rated load; used here as a simplified proportional proxy, not a load-flow calculation
    "safety_margin_on_thermal_limit": 0.95,               # don't recommend running a conductor right up to its rated limit with zero margin
}


def _conductor_for_region(region):
    name = REGION_CONDUCTOR.get(region, DEFAULT_CONDUCTOR)
    return name, CONDUCTOR_TYPES[name]


def assess_restoration_safety(region, isolation: dict, reading: dict):
    """Given the isolation result (from feeder.find_isolation) and the
    triggering reading, checks whether backfeeding the downstream
    (currently-isolated-but-not-faulted) zone via the adjacent feeder's
    tie switch is safe. Returns a recommendation dict. Returns None if
    there is no backfeed candidate at all (isolation reaches the end of
    the feeder — nothing downstream to restore)."""
    n_nodes = isolation["n_nodes"]
    if isolation["open_switch_downstream"] >= n_nodes - 1:
        return None  # nothing downstream of the isolated zone to restore

    consumers_to_restore = isolation["consumers_saved"]  # already computed: how many are downstream of the isolation, i.e. backfeed candidates
    conductor_name, conductor = _conductor_for_region(region)

    # Step 1: how much EXTRA current would the adjacent feeder pick up?
    # Proportional to this region's own estimated current for the fault
    # reading, scaled by the restored consumers' share of this feeder's
    # total consumer count.
    total_consumers_this_feeder = isolation["affected_without_automation"]
    restore_fraction = consumers_to_restore / total_consumers_this_feeder if total_consumers_this_feeder else 0
    this_feeder_current_a = max(reading["load_ratio"], 0.0) * conductor["rated_ampacity_a"]
    additional_current_a = restore_fraction * this_feeder_current_a

    # Step 2: adjacent feeder's assumed baseline loading + the new load
    baseline_current_a = ASSUMPTIONS["adjacent_feeder_baseline_loading_fraction"] * conductor["rated_ampacity_a"]
    total_current_after_a = baseline_current_a + additional_current_a

    # Check A — capacity headroom (simple ampacity check)
    capacity_limit_a = conductor["rated_ampacity_a"] * ASSUMPTIONS["safety_margin_on_thermal_limit"]
    capacity_ok = total_current_after_a <= capacity_limit_a
    capacity_check = {
        "adjacent_feeder_baseline_current_a": round(baseline_current_a, 1),
        "additional_current_a": round(additional_current_a, 1),
        "total_current_after_restoration_a": round(total_current_after_a, 1),
        "rated_ampacity_a": conductor["rated_ampacity_a"],
        "capacity_limit_a": round(capacity_limit_a, 1),
        "passed": capacity_ok,
    }

    # Check B — real IEEE 738 thermal check at the new total current
    conductor_temp_after_c = estimate_conductor_temperature(
        total_current_after_a, reading["wind"], reading["temp"], conductor)
    thermal_ok = conductor_temp_after_c < conductor["normal_max_c"]
    thermal_check = {
        "conductor_temp_after_restoration_c": conductor_temp_after_c,
        "normal_max_c": conductor["normal_max_c"],
        "method": "IEEE 738 steady-state heat balance, same model as ieee738.py",
        "passed": thermal_ok,
    }

    # Check C — simplified proportional voltage-drop proxy
    loading_fraction_after = total_current_after_a / conductor["rated_ampacity_a"]
    estimated_voltage_drop_pct = loading_fraction_after * ASSUMPTIONS["voltage_drop_at_full_rated_load_pct"]
    voltage_ok = estimated_voltage_drop_pct <= VOLTAGE_NORMAL_DEVIATION_PCT
    voltage_check = {
        "estimated_voltage_drop_pct": round(estimated_voltage_drop_pct, 2),
        "normal_limit_pct": VOLTAGE_NORMAL_DEVIATION_PCT,
        "exceptional_limit_pct": VOLTAGE_EXCEPTIONAL_DEVIATION_PCT,
        "method": "Simplified proportional proxy (loading fraction x assumed full-load voltage drop) — not a full load-flow calculation",
        "passed": voltage_ok,
    }

    all_safe = capacity_ok and thermal_ok and voltage_ok

    result = {
        "conductor_used_for_adjacent_feeder": conductor_name,
        "checks": {
            "feeder_capacity": capacity_check,
            "thermal_limit": thermal_check,
            "voltage_drop": voltage_check,
        },
        "assumptions": ASSUMPTIONS,
    }

    if all_safe:
        result["safe_to_restore"] = True
        result["consumers_restorable"] = consumers_to_restore
        result["recommendation"] = (
            f"SAFE TO RESTORE: closing the tie switch to the adjacent feeder would bring it to "
            f"{round(loading_fraction_after*100)}% of rated capacity ({thermal_check['conductor_temp_after_restoration_c']}°C, "
            f"below its {thermal_check['normal_max_c']}°C limit) with an estimated {voltage_check['estimated_voltage_drop_pct']}% "
            f"voltage drop (within the {voltage_check['normal_limit_pct']}% normal band). "
            f"Recommend restoring all {consumers_to_restore:,} downstream consumers via the tie switch."
        )
    else:
        result["safe_to_restore"] = False
        failed = [name for name, chk in result["checks"].items() if not chk["passed"]]
        result["rejected_reason"] = f"Restoration REJECTED — failed check(s): {', '.join(failed)}."

        # try a smaller partial restoration: scale down consumers_to_restore
        # until all three checks pass (or give up if even a token amount fails)
        partial = None
        for fraction in (0.75, 0.5, 0.25, 0.1):
            trial_consumers = int(consumers_to_restore * fraction)
            trial_additional_a = restore_fraction * fraction * this_feeder_current_a
            trial_total_a = baseline_current_a + trial_additional_a
            trial_temp = estimate_conductor_temperature(trial_total_a, reading["wind"], reading["temp"], conductor)
            trial_loading_frac = trial_total_a / conductor["rated_ampacity_a"]
            trial_v_drop = trial_loading_frac * ASSUMPTIONS["voltage_drop_at_full_rated_load_pct"]
            if (trial_total_a <= capacity_limit_a and trial_temp < conductor["normal_max_c"]
                    and trial_v_drop <= VOLTAGE_NORMAL_DEVIATION_PCT):
                partial = {"consumers_restorable": trial_consumers, "fraction_of_backfeed_zone": fraction}
                break

        if partial:
            result["alternative_action"] = (
                f"Partial restoration IS safe: restoring approximately {partial['consumers_restorable']:,} "
                f"consumers (~{int(partial['fraction_of_backfeed_zone']*100)}% of the backfeed zone) would keep all "
                f"three checks within limits. Recommend partial restoration and dispatching a crew to address the "
                f"remainder, rather than an all-or-nothing decision."
            )
            result["partial_restoration"] = partial
        else:
            result["alternative_action"] = (
                "Even a small partial restoration fails at least one safety check with the adjacent feeder's "
                "assumed current loading. Recommend holding the full backfeed zone de-energized and dispatching "
                "a crew, rather than risking an unsafe restoration."
            )

    return result
