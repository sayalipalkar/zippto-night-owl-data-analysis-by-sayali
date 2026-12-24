import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).parent.parent
OUT = ROOT / "results"
T, C = "free_delivery", "control"

con = sqlite3.connect(ROOT / "data/zippto.db")
f = pd.read_sql("SELECT * FROM fact", con)
a = pd.read_sql("SELECT customer_id, experiment_group AS g FROM assignment", con)
con.close()
cust = pd.read_csv(ROOT / "data/customers.csv")
a = a.merge(cust, on="customer_id")
f["var_margin"] = f.net_revenue - f.rider_cost - f.packaging_cost

def per_user(df, name):
    g = df.groupby("customer_id").agg(orders=("order_id", "size"), gmv=("gmv", "sum"),
                                      var_margin=("var_margin", "sum"), refund=("refund", "sum"))
    return g.add_prefix(name)

pre, post = f[f.since_launch == 0], f[f.since_launch == 1]
u = a.set_index("customer_id")
for df, name in [(pre, "pre_"), (post, "all_"), (post[post.is_night == 1], "night_"), (post[post.is_night == 0], "day_")]:
    u = u.join(per_user(df, name))
u = u.fillna({c: 0 for c in u.columns if c.startswith(("pre_", "all_", "night_", "day_"))})
u["night_any"] = (u.night_orders > 0).astype(float)
t, c = u[u.g == T], u[u.g == C]

rows = [{"check": "Sample ratio (50/50), chi-square", "control": len(c), "free_delivery": len(t),
         "p_value": stats.chisquare([len(c), len(t)]).pvalue}]
for col, label in [("pre_orders", "Pre-launch orders/user"), ("pre_gmv", "Pre-launch GMV/user"),
                   ("pre_var_margin", "Pre-launch margin/user"), ("pre_refund", "Pre-launch refunds/user")]:
    rows.append({"check": label, "control": c[col].mean(), "free_delivery": t[col].mean(),
                 "p_value": stats.ttest_ind(t[col], c[col], equal_var=False).pvalue})
ct = pd.crosstab(u.city, u.g)
rows.append({"check": "City mix, chi-square", "control": np.nan, "free_delivery": np.nan,
             "p_value": stats.chi2_contingency(ct)[1]})
signup = (pd.to_datetime(u.signup_date) - pd.Timestamp("2026-01-01")).dt.days
rows.append({"check": "Signup date (days since 1 Jan)", "control": signup[u.g == C].mean(),
             "free_delivery": signup[u.g == T].mean(),
             "p_value": stats.ttest_ind(signup[u.g == T], signup[u.g == C], equal_var=False).pvalue})
for g, fee in post[post.is_night == 1].groupby("experiment_group").delivery_fee.mean().items():
    rows.append({"check": f"Compliance: mean night delivery fee, {g}", "control": fee if g == C else np.nan,
                 "free_delivery": fee if g == T else np.nan, "p_value": np.nan})
rand = pd.DataFrame(rows); rand.to_csv(OUT / "randomisation.csv", index=False)

def diff_means(metric, col):
    x, y = t[col], c[col]
    d = x.mean() - y.mean()
    se = np.sqrt(x.var() / len(x) + y.var() / len(y))
    return dict(metric=metric, control=y.mean(), free_delivery=x.mean(), diff=d,
                ci_low=d - 1.96 * se, ci_high=d + 1.96 * se, p_value=2 * stats.norm.sf(abs(d / se)))

def ratio(metric, num, den):
    out = {}
    for k, g in [("t", t), ("c", c)]:
        x, n = g[num], g[den]
        r = x.sum() / n.sum()
        out[k] = (r, ((x - r * n).var()) / (len(g) * n.mean() ** 2))
    d = out["t"][0] - out["c"][0]
    se = np.sqrt(out["t"][1] + out["c"][1])
    return dict(metric=metric, control=out["c"][0], free_delivery=out["t"][0], diff=d,
                ci_low=d - 1.96 * se, ci_high=d + 1.96 * se, p_value=2 * stats.norm.sf(abs(d / se)))

def cuped(metric, col, cov):
    theta = np.cov(u[col], u[cov])[0, 1] / u[cov].var()
    adj = u[col] - theta * (u[cov] - u[cov].mean())
    t["_adj"], c["_adj"] = adj[u.g == T], adj[u.g == C]
    return diff_means(metric, "_adj")

t, c = t.copy(), c.copy()
eff = pd.DataFrame([
    diff_means("Night conversion (any night order)", "night_any"),
    diff_means("Night orders per user", "night_orders"),
    cuped("Night orders per user (CUPED, pre-orders)", "night_orders", "pre_orders"),
    diff_means("Day orders per user", "day_orders"),
    cuped("Day orders per user (CUPED, pre-orders)", "day_orders", "pre_orders"),
    diff_means("All orders per user", "all_orders"),
    cuped("All orders per user (CUPED, pre-orders)", "all_orders", "pre_orders"),
    ratio("Night AOV (INR)", "night_gmv", "night_orders"),
    ratio("Night margin per order, before store cost", "night_var_margin", "night_orders"),
    diff_means("Night margin per user, before store cost", "night_var_margin"),
    diff_means("All-hours margin per user, before store cost", "all_var_margin"),
    cuped("All-hours margin per user (CUPED)", "all_var_margin", "pre_var_margin"),
])
eff["lift_pct"] = 100 * eff["diff"] / eff["control"]
eff.to_csv(OUT / "experiment_effects.csv", index=False)

night = post[post.is_night == 1]
wk = []
for w, g in night.groupby("week"):
    n = g.groupby("customer_id").size().reindex(u.index, fill_value=0)
    x, y = n[u.g == T], n[u.g == C]
    d, se = x.mean() - y.mean(), np.sqrt(x.var() / len(x) + y.var() / len(y))
    wk.append(dict(week=w, control=y.mean(), free_delivery=x.mean(), lift_pct=100 * d / y.mean(),
                   ci_low_pct=100 * (d - 1.96 * se) / y.mean(), ci_high_pct=100 * (d + 1.96 * se) / y.mean()))
wk = pd.DataFrame(wk); wk.to_csv(OUT / "novelty_weekly.csv", index=False)

n = lambda lo, hi: night[night.week.between(lo, hi)].groupby("customer_id").size().reindex(u.index, fill_value=0)
periods = []
for label, lo, hi in [("Weeks 9-12", 9, 12), ("Weeks 13-16", 13, 16)]:
    u["_p"] = n(lo, hi); t, c = u[u.g == T], u[u.g == C]
    periods.append(diff_means(label, "_p"))
u["_p"] = n(13, 16) - n(9, 12); t, c = u[u.g == T], u[u.g == C]
periods.append(diff_means("Change in effect (late minus early)", "_p"))
periods = pd.DataFrame(periods)
periods["lift_pct"] = 100 * periods["diff"] / periods["control"]
periods.loc[2, "lift_pct"] = np.nan
periods.to_csv(OUT / "novelty_periods.csv", index=False)

for name, d in [("randomisation", rand), ("effects", eff), ("weekly", wk), ("periods", periods)]:
    print("\n##", name); print(d.to_string(index=False, float_format=lambda v: f"{v:.4f}"))
