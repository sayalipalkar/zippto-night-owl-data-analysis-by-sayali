import sqlite3
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parent.parent
con = sqlite3.connect(ROOT / "data/zippto.db")
night = pd.read_sql("SELECT * FROM fact WHERE is_night=1 AND week BETWEEN 13 AND 16", con)
cust = pd.read_csv(ROOT / "data/experiment_assignment.csv").merge(pd.read_csv(ROOT / "data/customers.csv"))
stores = pd.read_sql("SELECT * FROM stores", con)
costs = pd.read_sql("SELECT * FROM costs", con).iloc[0]
con.close()
night["var"] = night.net_revenue - night.rider_cost - night.packaging_cost
WEEKS = 4
rows = []
for city, g in night.groupby("city"):
    n_stores = ((stores.city == city) & (stores.night_enabled == "True")).sum()
    store_week = n_stores * 7 * costs.night_store_cost
    users = cust[cust.city == city]
    ctl = g[g.experiment_group == "control"]
    orders_fee = len(ctl) / (users.experiment_group == "control").sum() * len(users) / WEEKS
    var_fee = ctl["var"].mean()
    ref_fee = ctl.refund.mean()
    rows.append(dict(
        city=city,
        current_pnl_week=g.margin.sum() / WEEKS,
        fee_for_all_pnl_week=orders_fee * var_fee - store_week,
        fee_for_all_after_refunds=orders_fee * (var_fee - ref_fee) - store_week,
        orders_per_store_night=orders_fee / (n_stores * 7),
        breakeven_orders_per_store_night=costs.night_store_cost / var_fee,
    ))
s = pd.DataFrame(rows).round(1)
s.to_csv(ROOT / "results/scenarios.csv", index=False)
print(s.to_string(index=False))
keep = s[s.city.isin(["Bengaluru", "Mumbai"])]
print("current", s.current_pnl_week.sum(), "fee for all", s.fee_for_all_pnl_week.sum(),
      "BLR+MUM only", keep.fee_for_all_pnl_week.sum(), "after refunds", keep.fee_for_all_after_refunds.sum())
