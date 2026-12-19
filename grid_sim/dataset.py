"""Feeder-day dataset for the outage predictor.

For every region, F feeders x Y years of days. What is PHYSICS here: feeder loading
(head current / IEEE 738 ampacity at that day's temperature and wind) and minimum
voltage, both from the power-flow chain in network.py. What is ASSUMED: how the daily
interruption hazard depends on those drivers and on weather stress (coefficients below),
and the duration model. The hazard level is calibrated so the mean rate equals the
official SERA SAIFI / 365 for each region. Weather is shared by all feeders of a
region on the same day.
"""
import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.interpolate import RegularGridInterpolator
from .regions import REGIONS, REGION_NAMES
from . import network, outages

COEF = dict(load=0.5, storm=0.8, heat=0.3, volt=0.3)   # ASSUMED hazard sensitivities
DUR_STORM = 0.3                                         # ASSUMED: storms lengthen restoration
FEATURES = ["region", "temp_c", "wind_ms", "storm", "loading", "vmin_pu", "doy_sin", "doy_cos"]


def _grids(region):
    ch = network.Chain(region)
    scales = np.linspace(0.2, 1.9, 35)
    sol = [ch.solve(s) for s in scales]
    i_head = np.array([s["i_head_a"] for s in sol]); vmin = np.array([s["vmin"] for s in sol])
    temps = np.arange(0, 56, 5.0); winds = np.array([0.3, 1.0, 2.0, 4.0, 8.0])
    amp = np.array([[network.ampacity_a(region, t, w) for w in winds] for t in temps])
    return scales, i_head, vmin, RegularGridInterpolator((temps, winds), amp, bounds_error=False, fill_value=None)


def hazard_terms(loading, storm, temp, vmin):
    return (COEF["load"] * (loading - 0.5) / 0.2 + COEF["storm"] * storm
            + COEF["heat"] * np.maximum(temp - 38, 0) / 5 + COEF["volt"] * (0.97 - vmin) / 0.03)


def make_region(region, n_feeders, n_years, rng):
    R = REGIONS[region]
    days = 365 * n_years
    d = np.arange(days); doy = d % 365
    temp = R["t_mean"] + R["t_amp"] * np.sin(2 * np.pi * (doy - 110) / 365) + rng.normal(0, 2.5, days)
    wind = np.clip(rng.gamma(2.0, 1.8, days), 0.3, 8.0)
    season = 0.5 + 0.5 * np.cos(2 * np.pi * (doy - R["storm_peak"]) / 365)
    storm = np.clip(R["storm"] * season * rng.exponential(1.0, days), 0, 4.0)
    lf = np.clip(0.55 + 0.45 / (1 + np.exp(-(temp - 28) / 4)) + rng.normal(0, 0.04, days), 0.3, 1.2)
    m_f = rng.uniform(0.6, 1.1, n_feeders)
    scale = np.clip(lf[None, :] * m_f[:, None] * (1 + rng.normal(0, 0.05, (n_feeders, days))), 0.2, 1.9)
    scales, i_head_g, vmin_g, amp_f = _grids(region)
    i_head = np.interp(scale, scales, i_head_g); vmin = np.interp(scale, scales, vmin_g)
    amp = amp_f(np.c_[np.clip(temp, 0, 55), wind]).ravel()
    loading = i_head / amp[None, :]
    T = np.broadcast_to(temp, scale.shape); S = np.broadcast_to(storm, scale.shape)
    z = hazard_terms(loading, S, T, vmin)
    target = R["saifi"] / 365.0
    f = lambda c: np.mean(1 - np.exp(-np.exp(c + z))) - target
    c = brentq(f, -30, 5)
    p = 1 - np.exp(-np.exp(c + z))
    y = rng.random(p.shape) < p
    # durations for event days: cause mix, lognormal around the calibrated cause mean, storm effect
    cal = outages.calibration(region)
    names = list(outages.CAUSES); shares = np.array([outages.CAUSES[n]["share"] for n in names])
    n_ev = int(y.sum())
    cause_idx = rng.choice(len(names), n_ev, p=shares / shares.sum())
    mean_c = np.array([cal["mean_min"][n] for n in names])[cause_idx]
    lim = outages.MOMENTARY_LIMIT_MIN
    excess = outages._lognormal(rng, mean_c - lim, n_ev) * np.exp(DUR_STORM * S[y])
    excess *= (R["caidi"] - lim) / excess.mean()      # keep the regional mean equal to SERA CAIDI
    dur = lim + excess                                # > 5 min by construction
    duration = np.zeros(scale.shape, np.float32); duration[y] = dur
    df = pd.DataFrame(dict(
        region=REGION_NAMES.index(region), feeder=np.repeat(np.arange(n_feeders), days), day=np.tile(d, n_feeders),
        year=np.tile(d // 365, n_feeders), temp_c=T.ravel().astype(np.float32), wind_ms=np.broadcast_to(wind, scale.shape).ravel().astype(np.float32),
        storm=S.ravel().astype(np.float32), loading=loading.ravel().astype(np.float32), vmin_pu=vmin.ravel().astype(np.float32),
        doy_sin=np.sin(2 * np.pi * np.tile(doy, n_feeders) / 365).astype(np.float32),
        doy_cos=np.cos(2 * np.pi * np.tile(doy, n_feeders) / 365).astype(np.float32),
        p_true=p.ravel().astype(np.float32), outage=y.ravel().astype(np.int8), duration_min=duration.ravel()))
    return df


def make_dataset(n_feeders=100, n_years=8, seed=0):
    rng = np.random.default_rng(seed)
    return pd.concat([make_region(r, n_feeders, n_years, rng) for r in REGION_NAMES], ignore_index=True)
