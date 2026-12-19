"""
Real Saudi Arabian Grid Code (SAGC) electrical standards.

Source: "The Saudi Arabian Grid Code", Updated Version September 2021,
National Grid SA (Saudi Energy subsidiary), Sections 2.4.2
(Frequency Variations) and 2.4.3 (Voltage Variations). Verified by
fetching the official document at publication time; these are the
Kingdom's actual regulatory standards, not assumptions.

These replace the earlier arbitrary synthetic baselines in model.py
with real published limits, so "normal range" and "deviation" in the
dashboard now mean something a grid engineer would recognize.
"""

# Section 2.4.3 — Voltage Variations (percentage of nominal)
#
# HONESTY NOTE (per external review): SAGC Section 2.4.3 explicitly
# covers TRANSMISSION voltage levels (110/115/132/230/380 kV) — this
# project's feeder/consumer model is DISTRIBUTION level, a different
# part of the network SAGC's public text does not itself set percentage
# tolerances for. No public, Saudi-specific distribution-voltage-
# tolerance standard was located for this research. These percentage
# bands (+/-5% normal, +/-10% exceptional) are therefore APPLIED to the
# distribution model as a reasonable cross-level approximation — the
# same order of magnitude commonly used in general LV distribution
# practice (e.g. IEC 60038's LV tolerance conventions) — not because
# SAGC itself regulates distribution voltage at this figure. Stated
# explicitly here rather than implying a distribution-specific citation
# that does not exist.
VOLTAGE_NORMAL_DEVIATION_PCT = 5.0     # ± % of nominal, normal operation
VOLTAGE_EXCEPTIONAL_DEVIATION_PCT = 10.0  # ± % of nominal, max 30 minutes

# Section 2.4.2 — Frequency Variations
#
# HONESTY NOTE (per external review): frequency is a SYSTEM-WIDE
# quantity, not a property of one feeder. Treated here as a
# system-level signal riding alongside (not localized to) any single
# feeder's reading — see diagnosis.py's UFLS check, which fires
# independent of local load for exactly this reason, and grid_standards
# itself is the single source of truth both the feeder-level voltage
# checks and the system-level frequency checks read from, rather than
# conflating the two into one "this feeder is at fault" narrative.
FREQUENCY_NOMINAL_HZ = 60.0
FREQUENCY_NORMAL_RANGE_HZ = (59.9, 60.1)          # maintained during normal grid operation
FREQUENCY_EXCEPTIONAL_RANGE_HZ = (57.0, 62.5)      # may occur in exceptional circumstances

# Section 2.5.2.6 — Fault Clearance Times (already used elsewhere in the
# proposal; restated here alongside the other real standards for one
# single source of truth)
FAULT_CLEARANCE_MS = {
    "110kV": 120, "115kV": 120, "132kV": 100, "230kV": 100, "380kV": 80,
}


def frequency_deviation_hz(measured_hz: float) -> float:
    """How far a reading is from nominal, in Hz. Positive or negative."""
    return measured_hz - FREQUENCY_NOMINAL_HZ


def voltage_deviation_pct(measured_voltage: float, nominal_voltage: float) -> float:
    """Real percentage deviation from nominal voltage — this is what
    Section 2.4.3 actually regulates (±5% normal / ±10% exceptional),
    not an arbitrary unitless number."""
    return 100.0 * (measured_voltage - nominal_voltage) / nominal_voltage


def is_frequency_normal(hz: float) -> bool:
    return FREQUENCY_NORMAL_RANGE_HZ[0] <= hz <= FREQUENCY_NORMAL_RANGE_HZ[1]


def is_voltage_normal(pct_deviation: float) -> bool:
    return abs(pct_deviation) <= VOLTAGE_NORMAL_DEVIATION_PCT


# --- Under-Frequency Load Shedding (UFLS) staging ---
# SAGC Section 2.4.2 defines the exceptional band (57.0-62.5 Hz) but the
# publicly available SAGC text does not itself specify staged
# load-shedding percentages within that band. The stage thresholds below
# follow the widely-used NERC/ERCOT Standard UFLS Stages pattern (ERCOT
# Nodal Operating Guide, ROS Report NOGRR250/247, ratified stages:
# 59.3 Hz/5%, 58.9 Hz/15%, 58.5 Hz/25%) as a real, cited illustration of
# how a utility implements automatic emergency load shedding inside an
# exceptional frequency band — presented as typical industry practice
# this proof-of-concept adopts for realism, not as SAGC's own published
# staging table (which is not publicly specified at this granularity).
UFLS_STAGES_HZ = [
    (59.3, 0.05),
    (58.9, 0.15),
    (58.5, 0.25),
]


def ufls_action(frequency_hz: float):
    """Returns the most severe UFLS stage this frequency has reached, or
    None if frequency is above the highest stage threshold (59.3 Hz).
    Iterates stages from most severe (lowest threshold) to least severe
    and returns the first (most severe) one the frequency has reached —
    stages are cumulative, consistent with how real UFLS relays are
    staged (load already shed at a deeper stage is not restored)."""
    for threshold, shed_fraction in sorted(UFLS_STAGES_HZ, key=lambda s: s[0]):
        if frequency_hz <= threshold:
            return {
                "stage_threshold_hz": threshold,
                "load_shed_fraction": shed_fraction,
                "action": f"IMMEDIATE AUTOMATIC LOAD SHEDDING — shed at least {int(shed_fraction*100)}% of load on this section",
                "basis": "Typical NERC/ERCOT Standard UFLS Stages pattern, illustrating real-world staged emergency load shedding within the SAGC exceptional frequency band (57.0-62.5 Hz) — not SAGC's own published staging table.",
            }
    return None
