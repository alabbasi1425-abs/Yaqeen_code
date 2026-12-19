"""Outage predictor: will a feeder have a sustained interruption in the next 24 h, and
if so how long. Time-ordered split (train years < split, test years >= split).
Honest ceilings are reported: the generator's own hazard (p_true) as an upper bound for
occurrence, and the regional CAIDI as the baseline for duration.
"""
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.metrics import roc_auc_score, average_precision_score, roc_curve, r2_score, mean_absolute_error
from .dataset import FEATURES
from .regions import REGION_NAMES, REGIONS

BUDGETS = (3, 12, 52)


def recall_at_budget(y, s, budgets=BUDGETS):
    fpr, tpr, _ = roc_curve(y, s)
    out = {}
    for fa in budgets:
        t = fa / (365 * (1 - y.mean()))
        i = max(np.searchsorted(fpr, t, side="right") - 1, 0)
        out[fa] = float(tpr[i])
    return out


def run(df, split_year=6, seed=1):
    tr, te = df[df.year < split_year], df[df.year >= split_year]
    clf = HistGradientBoostingClassifier(max_depth=4, learning_rate=0.05, max_iter=250, l2_regularization=1.0,
                                         categorical_features=[0], random_state=seed)
    clf.fit(tr[FEATURES], tr["outage"])
    p = clf.predict_proba(te[FEATURES])[:, 1]
    y = te["outage"].values
    res = dict(n_test=len(te), n_pos=int(y.sum()), base_rate=float(y.mean()),
               auc=float(roc_auc_score(y, p)), pr_auc=float(average_precision_score(y, p)),
               recall=recall_at_budget(y, p),
               ceiling_auc=float(roc_auc_score(y, te["p_true"])), ceiling_recall=recall_at_budget(y, te["p_true"].values))
    # calibration per region: predicted vs observed interruptions per feeder-year
    yrs = te.year.nunique()
    cal = []
    for i, r in enumerate(REGION_NAMES):
        m = (te.region == i).values
        nf = te[m].feeder.nunique()
        cal.append((r, float(p[m].sum() / (nf * yrs)), float(y[m].sum() / (nf * yrs)), REGIONS[r]["saifi"]))
    res["calibration"] = cal
    # duration model on event days only
    ev_tr, ev_te = tr[tr.outage == 1], te[te.outage == 1]
    reg = HistGradientBoostingRegressor(max_depth=3, learning_rate=0.05, max_iter=200, categorical_features=[0], random_state=seed)
    reg.fit(ev_tr[FEATURES], np.log(ev_tr["duration_min"]))
    # Duan smearing: exp(E[log d]) is the median-type estimate; multiply by the mean exp-residual to get the mean
    smear = float(np.mean(np.exp(np.log(ev_tr["duration_min"].values) - reg.predict(ev_tr[FEATURES]))))
    d_hat = smear * np.exp(reg.predict(ev_te[FEATURES]))
    base = ev_tr.groupby("region")["duration_min"].mean()
    d_base = ev_te["region"].map(base).values
    d = ev_te["duration_min"].values
    res["duration"] = dict(n_events=len(d), mae_model=float(mean_absolute_error(d, d_hat)), mae_regional_mean=float(mean_absolute_error(d, d_base)),
                           r2_log_model=float(r2_score(np.log(d), np.log(d_hat))), r2_log_regional_mean=float(r2_score(np.log(d), np.log(d_base))))
    # expected interrupted minutes per feeder-year (risk) vs actual, per region
    dur_all = smear * np.exp(reg.predict(te[FEATURES]))
    risk = []
    for i, r in enumerate(REGION_NAMES):
        m = (te.region == i).values; nf = te[m].feeder.nunique()
        risk.append((r, float((p[m] * dur_all[m]).sum() / (nf * yrs)), float(te[m].duration_min.sum() / (nf * yrs)), REGIONS[r]["saidi"]))
    res["risk"] = risk
    res["models"] = (clf, reg)
    return res
