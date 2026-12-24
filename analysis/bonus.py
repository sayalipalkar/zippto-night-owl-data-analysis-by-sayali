import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).parent.parent
OUT = ROOT / "results"
con = sqlite3.connect(ROOT / "data/zippto.db")
f = pd.read_sql("SELECT customer_id, order_date, week, is_night, since_launch, city, experiment_group FROM fact", con)
users = pd.read_sql("SELECT customer_id FROM assignment", con).customer_id
con.close()

night_users = f[f.is_night == 1].customer_id.unique()
day = f[f.is_night == 0]
x = pd.DataFrame({
    "pre": day[day.since_launch == 0].groupby("customer_id").size().reindex(users, fill_value=0),
    "post": day[day.since_launch == 1].groupby("customer_id").size().reindex(users, fill_value=0)})
x["adopter"] = x.index.isin(night_users)
x["change"] = x.post - x.pre
a, b = x[x.adopter].change, x[~x.adopter].change
d, se = a.mean() - b.mean(), np.sqrt(a.var() / len(a) + b.var() / len(b))
tab = x.groupby("adopter")[["pre", "post", "change"]].mean()
tab["users"] = x.adopter.value_counts()
tab.to_csv(OUT / "night_day_halo.csv")
print(tab); print(f"DiD = {d:.3f} day orders per user over 8 weeks, 95% CI [{d-1.96*se:.3f}, {d+1.96*se:.3f}]")
(OUT / "night_day_halo.txt").write_text(f"{d:.3f},{d-1.96*se:.3f},{d+1.96*se:.3f}")

n = f[f.is_night == 1].copy()
n["date"] = pd.to_datetime(n.order_date)
daily = n.groupby(["city", "date"]).size().unstack(0).asfreq("D", fill_value=0)

def forecast(train, horizon):
    level = train.tail(28).mean()
    dow = train.groupby(train.index.dayofweek).mean() / train.mean()
    idx = pd.date_range(train.index[-1] + pd.Timedelta(days=1), periods=horizon)
    return pd.DataFrame([level * dow.loc[i.dayofweek] for i in idx], index=idx)

train, test = daily.iloc[:-14], daily.iloc[-14:]
pred = forecast(train, 14)
wape = (pred - test).abs().sum().sum() / test.sum().sum()
naive = pd.DataFrame(np.tile(train.tail(7).values, (2, 1)), index=test.index, columns=test.columns)
wape_naive = (naive - test).abs().sum().sum() / test.sum().sum()
resid = (test - pred).sum(axis=1)
band = 1.96 * resid.std()

fc = forecast(daily, 28)
fc["total"] = fc.sum(axis=1)
fc["low"], fc["high"] = fc.total - band, fc.total + band
fc.round(0).rename_axis("date").to_csv(OUT / "night_forecast.csv")
(OUT / "forecast_backtest.txt").write_text(f"{100*wape:.1f},{100*wape_naive:.1f},{band:.0f}")
w = fc[["total", "Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]].resample("7D").sum().round(0)
w.to_csv(OUT / "night_forecast_weekly.csv"); print(w)
print(f"Backtest city-day WAPE {100*wape:.1f}% (seasonal-naive {100*wape_naive:.1f}%), daily total band +/-{band:.0f}")
