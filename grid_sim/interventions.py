"""Low-cost automation scenarios on top of the SERA-calibrated outage model.

Question: how many interruption minutes (SAIDI) and interruptions (SAIFI) could each region
save if its non-automated feeders received low-cost protection/automation, and does it close
the gap to the national targets in SERA's 2025 annual report (SAIDI 69 min, SAIFI 1.48)?
(The national targets are applied to every region here: that is our framing, not an official
regional target.)

Interventions act on feeder faults (cause 'primary_fault') on the share x = 1 - auto of
feeders that are NOT yet automated (auto is itself an ASSUMED per-region share):

  FPI      fault passage indicators: the crew finds the fault faster. Restoration mean falls by
           x * s_loc * e_fpi  (s_loc = share of restoration time spent locating the fault,
           e_fpi = how much of it indicators remove).
  recloser auto-reclose: transient faults (share p_transient of feeder faults) no longer
           become sustained. Sustained feeder-fault rate scales by
           [(1-p) + p(1-auto-x)] / [(1-p) + p(1-auto)]  (with x = 1-auto: (1-p)/[(1-p)+p(1-auto)]).
  FDIR     isolation + remote switching: a share rho of the customers on an equipped feeder is
           restored by switching within 5 minutes, so their interruption is momentary and leaves
           the sustained count (IEEE 1366 / SERA count only interruptions longer than 5 min).
           FDIR in the full package also includes reclosing and the fault-passage benefit.

ALL effect sizes are ASSUMPTIONS (ranges in SENSITIVITY); none was measured on Saudi feeders.
Relative cost tiers (low/medium/high = 1/2/3) are placeholders, not prices.
"""
import itertools
import numpy as np
from . import outages
from .regions import REGIONS, REGION_NAMES

DEFAULT = dict(p_transient=0.70, s_loc=0.40, e_fpi=0.60, rho=0.60,
               # S5 layer (ASSUMED): share of feeder faults pre-empted after an early-warning alert
               # (recall 0.23 at 12 false alerts/feeder-year from the synthetic alert-budget experiment
               # x 0.5 successful pre-emptive action), overload trips avoided, upstream trips avoided,
               # and shorter restoration of LV/overload events through faster dispatch
               recall=0.23, prevent=0.50, ovl=0.50, ups=0.30, crew=0.20)
SENSITIVITY = dict(p_transient=(0.40, 0.55, 0.70, 0.80), s_loc=(0.25, 0.40, 0.55),
                   e_fpi=(0.40, 0.60, 0.80), rho=(0.40, 0.60, 0.90))
TARGET = dict(saidi=69.0, saifi=1.48)           # SERA 2025 annual report (national)
COST = dict(fpi=1, recloser=2, fdir=3, extra=2)          # relative tiers, placeholders
SCENARIOS = {
    "S0 baseline":                  dict(fpi=False, recloser=False, fdir=False),
    "S1 fault indicators":          dict(fpi=True,  recloser=False, fdir=False),
    "S2 reclosers":                 dict(fpi=False, recloser=True,  fdir=False),
    "S3 reclosers + indicators":    dict(fpi=True,  recloser=True,  fdir=False),
    "S4 full (+ isolation/restoration)": dict(fpi=True, recloser=True, fdir=True),
    "S5 S4 + early warning, load and dispatch": dict(fpi=True, recloser=True, fdir=True, extra=True),
}


def cost_units(sc):
    c = 0
    if sc["fpi"]: c += COST["fpi"]
    if sc["recloser"]: c += COST["recloser"]
    if sc["fdir"]: c += COST["fdir"]
    if sc.get("extra"): c += COST["extra"]
    return c


def scenario_cal(region, sc, par=None):
    """Calibration dict (rate_per_year, mean_min per cause) after applying a scenario."""
    par = {**DEFAULT, **(par or {})}
    R = REGIONS[region]; cal = outages.calibration(region)
    rate = dict(cal["rate_per_year"]); mean = dict(cal["mean_min"])
    x = 1.0 - R["auto"]                              # newly equipped share of feeders
    p = par["p_transient"]
    if sc["recloser"] or sc["fdir"]:
        base = (1 - p) + p * (1 - R["auto"])
        new = (1 - p) + p * (1 - R["auto"] - x)
        rate["primary_fault"] *= new / base
    if sc["fpi"] or sc["fdir"]:
        mean["primary_fault"] *= 1 - x * par["s_loc"] * par["e_fpi"]
    if sc["fdir"]:
        rate["primary_fault"] *= 1 - x * par["rho"]
    if sc.get("extra"):
        rate["primary_fault"] *= 1 - par["recall"] * par["prevent"]
        rate["overload_trip"] *= 1 - par["ovl"]
        rate["upstream_trip"] *= 1 - par["ups"]
        mean["secondary_fault"] *= 1 - par["crew"]
        mean["overload_trip"] *= 1 - par["crew"]
    if mean["primary_fault"] <= outages.MOMENTARY_LIMIT_MIN:
        raise ValueError("restoration mean must stay above 5 minutes")
    return dict(k=cal["k"], rate_per_year=rate, mean_min=mean)


def indices(region, sc, par=None):
    cal = scenario_cal(region, sc, par)
    saifi = sum(cal["rate_per_year"].values())
    saidi = sum(cal["rate_per_year"][c] * cal["mean_min"][c] for c in cal["rate_per_year"])
    return dict(SAIFI=saifi, SAIDI=saidi, CAIDI=saidi / saifi)


def table(par=None):
    rows = []
    for r in REGION_NAMES:
        b = indices(r, SCENARIOS["S0 baseline"], par)
        for name, sc in SCENARIOS.items():
            ix = indices(r, sc, par)
            rows.append(dict(region=r, scenario=name, cost_units=cost_units(sc), SAIFI=ix["SAIFI"], CAIDI=ix["CAIDI"], SAIDI=ix["SAIDI"],
                             saved_min=b["SAIDI"] - ix["SAIDI"], saved_pct=100 * (b["SAIDI"] - ix["SAIDI"]) / b["SAIDI"],
                             meets_saidi=ix["SAIDI"] <= TARGET["saidi"], meets_saifi=ix["SAIFI"] <= TARGET["saifi"]))
    return rows


def sensitivity(region, scenario):
    """Minutes saved over the full grid of assumption values: (min, median, max)."""
    sc = SCENARIOS[scenario]; vals = []
    keys = list(SENSITIVITY)
    for combo in itertools.product(*[SENSITIVITY[k] for k in keys]):
        par = dict(zip(keys, combo))
        vals.append(indices(region, SCENARIOS["S0 baseline"], par)["SAIDI"] - indices(region, sc, par)["SAIDI"])
    v = np.array(vals)
    return float(v.min()), float(np.median(v)), float(v.max())


def best_per_cost(region):
    """For each combination of assumptions, which scenario saves the most minutes per cost unit?
    Returns {scenario: share of combinations where it wins}."""
    keys = list(SENSITIVITY); wins = {n: 0 for n in SCENARIOS if n != "S0 baseline"}; total = 0
    for combo in itertools.product(*[SENSITIVITY[k] for k in keys]):
        par = dict(zip(keys, combo)); b = indices(region, SCENARIOS["S0 baseline"], par)["SAIDI"]
        score = {n: (b - indices(region, sc, par)["SAIDI"]) / cost_units(sc) for n, sc in SCENARIOS.items() if n != "S0 baseline"}
        wins[max(score, key=score.get)] += 1; total += 1
    return {n: w / total for n, w in wins.items()}


def monte_carlo(region, scenario, n_feeders=1000, n_years=300, seed=0, par=None):
    """Utility-level SAIDI per year when the region has n_feeders feeders (customer-weighted equally)."""
    rng = np.random.default_rng(seed)
    sim = outages.simulate_years(region, n_feeders * n_years, rng, cal=scenario_cal(region, SCENARIOS[scenario], par))
    saidi_year = sim["minutes"].reshape(n_years, n_feeders).mean(axis=1)
    saifi_year = sim["counts"].reshape(n_years, n_feeders).mean(axis=1)
    return saidi_year, saifi_year
