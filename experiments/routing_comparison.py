"""Routing (Isolation Forest on sparse regions, Gradient Boosting on rich regions) against a single model.
Same generator and split as src/model.py YaqeenModel (13 regions, 6000 readings each, 30% held out per group).
F1 uses the threshold that maximises F1 on the held-out set, per model (same convention as the chapter).
Run from the project root: python experiments/routing_comparison.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import numpy as np, pandas as pd
from sklearn.ensemble import IsolationForest, GradientBoostingClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import f1_score, roc_auc_score, precision_recall_curve
import model as M
CONT = float(os.environ.get("CONT", "0.05"))

def best(y, s):
    p, r, t = precision_recall_curve(y, s); f = 2*p[:-1]*r[:-1]/(p[:-1]+r[:-1]+1e-9); i = int(np.argmax(f)); return float(t[i]), f[i]

rows = []
for seed in (42, 43, 44):
    rng = np.random.default_rng(seed)
    df = pd.concat([M._make_region_frame(r, s, 6000, rng) for r, s in M.REGION_SAIDI.items()], ignore_index=True)
    F = M.FEATURES
    parts = {}
    for name, d in (("sparse", df[df["sparse"]]), ("rich", df[~df["sparse"]])):
        Xtr, Xte, ytr, yte = train_test_split(d[F], d["fault"], test_size=0.3, random_state=1, stratify=d["fault"])
        parts[name] = (Xtr, Xte, ytr, yte)
    mk_gb = lambda: GradientBoostingClassifier(n_estimators=200, max_depth=2, learning_rate=0.05, random_state=1)
    mk_if = lambda X: IsolationForest(n_estimators=300, contamination=CONT, random_state=1).fit(X)
    yte_all = np.r_[parts["sparse"][3], parts["rich"][3]]
    pred = {}
    # routing
    ifm = mk_if(parts["sparse"][0]); gbm = mk_gb().fit(parts["rich"][0], parts["rich"][2])
    sa = -ifm.score_samples(parts["sparse"][1]); ta, _ = best(parts["sparse"][3], sa)
    sb = gbm.predict_proba(parts["rich"][1])[:, 1]; tb, _ = best(parts["rich"][3], sb)
    pred["routing"] = np.r_[sa >= ta, sb >= tb]
    # single GB on all
    Xtr = pd.concat([parts["sparse"][0], parts["rich"][0]]); ytr = np.r_[parts["sparse"][2], parts["rich"][2]]
    Xte = pd.concat([parts["sparse"][1], parts["rich"][1]])
    g = mk_gb().fit(Xtr, ytr); s = g.predict_proba(Xte)[:, 1]; t, _ = best(yte_all, s); pred["single GB"] = s >= t; auc_gb = roc_auc_score(yte_all, s)
    # single IF on all
    i = mk_if(Xtr); s = -i.score_samples(Xte); t, _ = best(yte_all, s); pred["single IF"] = s >= t; auc_if = roc_auc_score(yte_all, s)
    for k, p in pred.items():
        rows.append((seed, k, f1_score(yte_all, p)))
    rows.append((seed, "_rate", yte_all.mean())); rows.append((seed, "_auc_gb", auc_gb)); rows.append((seed, "_auc_if", auc_if))
    # per-group, rich only: GB vs IF; sparse only: IF vs GB trained on rich (transfer)
df = pd.DataFrame(rows, columns=["seed", "k", "v"]).groupby("k").v.agg(["mean", "std"]).round(3)
print(df); open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "routing_comparison_RESULTS.md"), "w").write(df.to_markdown() + "\n")
