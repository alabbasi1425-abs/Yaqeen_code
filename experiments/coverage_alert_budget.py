"""
Experiment: how many faults can an early-warning model catch within a fixed
FALSE-ALERT BUDGET, as a function of how many feeder nodes have sensors?

Why this experiment: the usual metric (ROC-AUC) hides the operator's real
constraint. At realistic fault rates, a model with a good AUC can still
produce hundreds of false alerts per feeder per year. So we
  * calibrate the fault rate to the OFFICIAL SERA SAIFI (faults per consumer
    per year, used here as faults per feeder-year; national 2024 = 1.58,
    Jazan 2024 = 4.41),
  * make the label feeder-level and 24-hour (a feeder fault in the day),
  * report recall (share of faults warned of) at 3 / 12 / 52 false alerts
    per feeder-year,
  * repeat under different sensor coverage (1, 3, 5, 9 of 9 nodes),
    comparing: oracle (all nodes seen), native-NaN gradient boosting, and
    topology propagation of the unmonitored nodes.

Everything is SYNTHETIC. The generator is ours (voltage drop along a radial
feeder; fault probability rises with local stress). Results show the size of
the effect under that assumption, NOT performance on a real network.
"""
import sys
import numpy as np
from scipy.optimize import brentq
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_curve, roc_auc_score
from sparse_telemetry_ablation import propagate

N = 9
DIST = np.arange(N) / (N - 1)


def gen(rng, n, b):
    head = rng.beta(2, 3, n) * 1.3
    node_load = head[:, None] * rng.uniform(0.6, 1.4, (n, N))
    seg = 0.35 * node_load * rng.uniform(0.8, 1.2, (n, 1))
    v = -np.cumsum(seg, axis=1) + rng.normal(0, 0.25, (n, N))
    temp = rng.normal(32, 8, n).clip(5, 50)
    wind = rng.gamma(2, 3, n)
    logit = (b + 0.55 * np.abs(v) + 2.1 * np.maximum(node_load - 0.85, 0)
             + 0.035 * np.maximum(temp - 38, 0)[:, None] + 0.02 * wind[:, None] + 0.9 * DIST[None, :])
    p_node = 1 / (1 + np.exp(-logit))
    p_feeder = 1 - np.prod(1 - p_node, axis=1)          # any node faults in the day
    return v, node_load, temp, wind, p_feeder


def calibrate(saifi):
    target = saifi / 365.0                               # faults per feeder-day
    f = lambda b: gen(np.random.default_rng(99), 200000, b)[4].mean() - target
    return brentq(f, -40, 5)


def mask_for(rng, n, k):
    m = np.zeros((n, N), bool)
    m[:, 0] = True                                       # substation always monitored
    if k > 1:
        order = np.argsort(rng.random((n, N - 1)), axis=1)[:, :k - 1] + 1
        m[np.arange(n)[:, None], order] = True
    return m


def features(v, load, temp, wind, mask, method):
    vo, lo = np.where(mask, v, np.nan), np.where(mask, load, np.nan)
    if method == "oracle":
        vv, ll = v, load
    elif method == "propagate":
        vv, ll = propagate(vo, mask, DIST), propagate(lo, mask, DIST)
    else:                                                # native NaN
        vv, ll = vo, lo
    return np.c_[vv, ll, temp, wind]


def recall_at(y, s, fa_per_year):
    fpr, tpr, _ = roc_curve(y, s)
    out = {}
    for fa in fa_per_year:
        t = fa / (365 * (1 - y.mean()))
        i = min(np.searchsorted(fpr, t, side="right") - 1, len(tpr) - 1)
        out[fa] = tpr[max(i, 0)]
    return out


def run(saifi, k, seed, n=150000, budgets=(3, 12, 52)):
    b = calibrate(saifi)
    rng = np.random.default_rng(seed)
    tr, te = gen(rng, n, b), gen(rng, n, b)
    ytr, yte = rng.binomial(1, tr[4]), rng.binomial(1, te[4])
    mtr, mte = mask_for(rng, n, k), mask_for(rng, n, k)
    res = {}
    for method in ("oracle", "native_nan", "propagate"):
        Xtr = features(*tr[:4], mtr, method)
        Xte = features(*te[:4], mte, method)
        keep = ~np.all(np.isnan(Xtr), axis=0)        # drop sensor-less (all-NaN) columns
        Xtr, Xte = Xtr[:, keep], Xte[:, keep]
        m = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=200, random_state=1)
        m.fit(Xtr, ytr)
        s = m.predict_proba(Xte)[:, 1]
        res[method] = (roc_auc_score(yte, s), recall_at(yte, s, budgets), yte.mean(), int(yte.sum()))
    return res


if __name__ == "__main__":
    budgets = (3, 12, 52)
    seeds = range(10)
    for label, saifi in (("National 2024", 1.58), ("Jazan 2024", 4.41)):
        print(f"\n=== {label}: SAIFI {saifi} -> {saifi/365:.4f} faults per feeder-day ===")
        print(f"{'sensors':>7} | {'method':<10} | AUC  | recall @3 | @12 | @52 false alerts per feeder-year (mean+-sd)")
        for k in (9, 5, 3, 1):
            runs = [run(saifi, k, s, budgets=budgets) for s in seeds]
            for method in ("oracle", "native_nan", "propagate"):
                auc = np.mean([r[method][0] for r in runs])
                cells = []
                for fa in budgets:
                    a = np.array([r[method][1][fa] for r in runs])
                    cells.append(f"{a.mean():.2f}+-{a.std():.2f}")
                print(f"{k:>7} | {method:<10} | {auc:.3f} | " + " | ".join(cells))
            print(f"        (test positives per run ~ {int(np.mean([r['oracle'][3] for r in runs]))})")
            sys.stdout.flush()
