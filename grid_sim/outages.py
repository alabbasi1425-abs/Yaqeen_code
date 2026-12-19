"""Outage model per region, calibrated to the official SERA indices (IEEE Std 1366).

IEEE 1366: SAIFI = sustained interruptions per customer-year; CAIDI = SAIDI/SAIFI;
SAIDI = SAIFI x CAIDI. A sustained interruption lasts more than 5 minutes (momentary:
5 minutes or less), the convention SERA's published figures follow.

What is OFFICIAL: each region's SAIFI and SAIDI (hence CAIDI).
What is ASSUMED (no public cause-level or restoration-level data was available to us):
the split of interruptions by cause, the relative restoration time of each cause, the
effect of automation on restoration, the share of transient faults, and the lognormal
spread. Calibration makes the model reproduce SERA's SAIFI and CAIDI BY CONSTRUCTION;
it validates the code, it does not validate the physics behind the assumptions.
"""
import numpy as np
from .regions import REGIONS
from . import network

# cause -> (share of sustained interruptions, relative mean restoration time, automation effect)
CAUSES = {
    "primary_fault":        dict(share=0.72, m=1.00, auto_eff=0.45),   # weather / animal / equipment on the 13.8 kV feeder
    "secondary_fault":      dict(share=0.10, m=1.35, auto_eff=0.00),   # distribution transformer / LV
    "upstream_trip":        dict(share=0.10, m=0.70, auto_eff=0.00),   # bulk, subtransmission, substation equipment
    "overload_trip":        dict(share=0.05, m=0.60, auto_eff=0.30),   # thermal / loading trip (IEEE 738 limit)
    "generation_shortfall": dict(share=0.03, m=0.45, auto_eff=0.00),   # UFLS operation after loss of generation
}
P_TRANSIENT = 0.70      # share of feeder faults cleared by auto-reclose (momentary), ASSUMED
SIGMA_LN = 0.9          # lognormal spread of restoration time, ASSUMED
MOMENTARY_LIMIT_MIN = 5.0


def calibration(region):
    """Per-cause mean restoration time (minutes) such that the mix reproduces SERA's CAIDI."""
    r = REGIONS[region]
    denom = sum(c["share"] * c["m"] * (1 - c["auto_eff"] * r["auto"]) for c in CAUSES.values())
    k = r["caidi"] / denom
    means = {n: k * c["m"] * (1 - c["auto_eff"] * r["auto"]) for n, c in CAUSES.items()}
    rates = {n: c["share"] * r["saifi"] for n, c in CAUSES.items()}      # sustained interruptions / feeder-year
    return dict(k=k, mean_min=means, rate_per_year=rates)


def _lognormal(rng, mean, size):
    mu = np.log(mean) - SIGMA_LN ** 2 / 2
    return rng.lognormal(mu, SIGMA_LN, size)


def sustained_duration(rng, mean_min, size):
    """Duration of a SUSTAINED interruption: 5 min + a lognormal tail, so every draw is
    > 5 min (IEEE 1366) and the mean is exactly mean_min. Needs mean_min > 5."""
    mean_min = np.asarray(mean_min, float)
    if np.any(mean_min <= MOMENTARY_LIMIT_MIN):
        raise ValueError("mean restoration time must exceed 5 minutes for a sustained interruption")
    return MOMENTARY_LIMIT_MIN + _lognormal(rng, mean_min - MOMENTARY_LIMIT_MIN, size)


def simulate_years(region, n_years, rng, cal=None):
    """Monte Carlo over n_years independent feeder-years.
    Returns per-year interruption count, total minutes, momentary count, and event table.
    cal: optional override of calibration(region) (used by the intervention scenarios)."""
    cal = cal if cal is not None else calibration(region)
    counts = np.zeros(n_years, int); minutes = np.zeros(n_years); mom = np.zeros(n_years, int)
    ev_year, ev_cause, ev_dur = [], [], []
    for name, lam in cal["rate_per_year"].items():
        n_ev = rng.poisson(lam, n_years)
        tot = n_ev.sum()
        if tot == 0:
            continue
        d = sustained_duration(rng, cal["mean_min"][name], tot)   # > 5 min by construction
        yrs = np.repeat(np.arange(n_years), n_ev)
        counts += n_ev
        np.add.at(minutes, yrs, d)
        ev_year.append(yrs); ev_cause.append(np.full(tot, name)); ev_dur.append(d)
        if name == "primary_fault":
            mom += rng.poisson(lam * P_TRANSIENT / (1 - P_TRANSIENT), n_years)
    return dict(counts=counts, minutes=minutes, momentary=mom,
                events=dict(year=np.concatenate(ev_year), cause=np.concatenate(ev_cause), minutes=np.concatenate(ev_dur)))


def indices(sim):
    """IEEE 1366 indices for one representative feeder-year population."""
    saifi = float(sim["counts"].mean()); saidi = float(sim["minutes"].mean())
    return dict(SAIFI=saifi, SAIDI=saidi, CAIDI=saidi / saifi, MAIFI=float(sim["momentary"].mean()))


def describe_event(region, cause="primary_fault", fault_node="PRIMARY_8", load_scale=1.0, rng=None):
    """One worked event: electrical state before the fault, fault current, relay clearing,
    voltage sag, and (for a generation shortfall) the frequency response. Duration is the
    calibrated mean for the cause unless an rng is given (then one lognormal draw)."""
    cal = calibration(region)
    ch = network.Chain(region)
    pre = ch.solve(load_scale)
    out = dict(region=region, cause=cause, load_scale=load_scale,
               head_current_a=pre["i_head_a"], vmin_pu=pre["vmin"],
               rated_a=network.rated_a(region))
    if cause in ("primary_fault", "secondary_fault"):
        node = fault_node if cause == "primary_fault" else "SECONDARY_0.38kV"
        p = network.feeder_protection(region, node if cause == "primary_fault" else "PRIMARY_8")
        out.update(fault_node=node, **p)
    mean = cal["mean_min"][cause]
    out["restoration_min"] = float(sustained_duration(rng, mean, 1)[0]) if rng is not None else mean
    out["sustained"] = out["restoration_min"] > MOMENTARY_LIMIT_MIN
    return out
