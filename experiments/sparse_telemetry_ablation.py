"""
Experiment: fault-risk scoring when only SOME feeder nodes have sensors
(the real situation behind YAQEEN's motivation: national distribution
automation is only 24.5% in 2023 / 40.8% in 2025).

Question: when a node has no sensor, is it better to
  (A) fill its missing readings with the training mean,
  (B) let a gradient-boosting model handle the missing values natively
      (HistGradientBoosting NaN support) -- a STRONG, standard baseline,
  (C) estimate the missing readings from the nearest monitored nodes
      along the radial feeder ("topology propagation", a pseudo-
      measurement idea from distribution state estimation)?

Everything is SYNTHETIC. The generator makes voltage depend smoothly on
position along the feeder (standard voltage-drop physics) and faults
depend on LOCAL voltage/load stress. Propagation therefore has something
real to exploit by construction -- results show the size of the effect
under that assumption, NOT performance on a real utility network.

Fair protocol: each method is trained AND tested under the same sensor
coverage; same train/test split; 10 seeds; mean +/- std reported.
"""
import sys
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score, precision_recall_curve, auc as sk_auc

N_NODES = 9
N_FEEDERS = 2500


def pr_auc(y, s):
    p, r, _ = precision_recall_curve(y, s)
    return sk_auc(r, p)


def make_feeders(rng, n):
    """Returns per-node true state arrays of shape (n, N_NODES)."""
    head_load = rng.beta(2, 3, n) * 1.3                       # feeder-head loading
    local = rng.uniform(0.6, 1.4, (n, N_NODES))               # local load variation
    node_load = head_load[:, None] * local                    # true local load ratio
    dist = np.arange(N_NODES) / (N_NODES - 1)
    # voltage drop accumulates with distance and local loading (radial feeder)
    seg_drop = 0.35 * node_load * rng.uniform(0.8, 1.2, (n, 1))
    v_true = -np.cumsum(seg_drop, axis=1) + rng.normal(0, 0.25, (n, N_NODES))
    temp = rng.normal(32, 8, n).clip(5, 50)
    wind = rng.gamma(2, 3, n)
    logit = (-3.6 + 0.55 * np.abs(v_true)
             + 2.1 * np.maximum(node_load - 0.85, 0)
             + 0.035 * np.maximum(temp - 38, 0)[:, None] + 0.02 * wind[:, None]
             + 0.9 * dist[None, :])
    fault = rng.binomial(1, 1 / (1 + np.exp(-logit)))
    return dict(v=v_true, load=node_load, temp=temp, wind=wind, fault=fault, dist=dist)


def sensor_mask(rng, n, k):
    """Substation node (0) always monitored + (k-1) random other nodes."""
    m = np.zeros((n, N_NODES), bool)
    m[:, 0] = True
    for i in range(n):
        if k > 1:
            m[i, rng.choice(np.arange(1, N_NODES), k - 1, replace=False)] = True
    return m


def propagate(vals, mask, dist):
    """Linear interpolation between monitored nodes; beyond the last
    monitored node, extrapolate with the slope of the last two monitored
    nodes (or hold flat if only one sensor)."""
    out = np.empty_like(vals)
    for i in range(vals.shape[0]):
        idx = np.where(mask[i])[0]
        x, y = dist[idx], vals[i, idx]
        est = np.interp(dist, x, y)
        if len(idx) >= 2:
            slope = (y[-1] - y[-2]) / (x[-1] - x[-2])
            tail = dist > x[-1]
            est[tail] = y[-1] + slope * (dist[tail] - x[-1])
        out[i] = est
    return out


def frame(d, mask, method, imp_stats=None):
    n = d["v"].shape[0]
    base = {
        "temp": np.repeat(d["temp"], N_NODES), "wind": np.repeat(d["wind"], N_NODES),
        "dist": np.tile(d["dist"], n),
        "consumers": np.tile((N_NODES - np.arange(N_NODES)) * 150, n),
    }
    v_obs = np.where(mask, d["v"], np.nan)
    l_obs = np.where(mask, d["load"], np.nan)
    if method == "oracle":
        v, l = d["v"], d["load"]
    elif method == "propagate":
        v, l = propagate(v_obs, mask, d["dist"]), propagate(l_obs, mask, d["dist"])
    elif method == "mean":
        v = np.where(mask, v_obs, imp_stats[0]); l = np.where(mask, l_obs, imp_stats[1])
    else:  # native NaN
        v, l = v_obs, l_obs
    base["v"] = v.ravel(); base["load"] = l.ravel()
    return pd.DataFrame(base)


def run_one(seed, k):
    rng = np.random.default_rng(seed)
    tr, te = make_feeders(rng, N_FEEDERS), make_feeders(rng, N_FEEDERS)
    mtr, mte = sensor_mask(rng, N_FEEDERS, k), sensor_mask(rng, N_FEEDERS, k)
    ytr, yte = tr["fault"].ravel(), te["fault"].ravel()
    stats = (np.nanmean(np.where(mtr, tr["v"], np.nan)), np.nanmean(np.where(mtr, tr["load"], np.nan)))
    res = {}
    for name in ["oracle", "mean", "native_nan", "propagate"]:
        Xtr = frame(tr, mtr, name, stats); Xte = frame(te, mte, name, stats)
        if name == "native_nan":
            m = HistGradientBoostingClassifier(max_depth=2, learning_rate=0.05, max_iter=200, random_state=1)
        else:
            m = GradientBoostingClassifier(n_estimators=200, max_depth=2, learning_rate=0.05, random_state=1)
        m.fit(Xtr, ytr)
        p = m.predict_proba(Xte)[:, 1]
        res[name] = (roc_auc_score(yte, p), pr_auc(yte, p))
    return res


if __name__ == "__main__":
    seeds = range(10)
    print(f"{'sensors/9':>9} | {'method':<11} | ROC-AUC (mean+-sd)   | PR-AUC (mean+-sd)")
    print("-" * 66)
    for k in [9, 5, 3, 2, 1]:
        runs = [run_one(s, k) for s in seeds]
        for name in ["oracle", "mean", "native_nan", "propagate"]:
            roc = np.array([r[name][0] for r in runs]); pr = np.array([r[name][1] for r in runs])
            print(f"{k:>9} | {name:<11} | {roc.mean():.4f} +- {roc.std():.4f}   | {pr.mean():.4f} +- {pr.std():.4f}")
        print("-" * 66)
        sys.stdout.flush()
