import json, sqlite3
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parent
DATA, OUT = ROOT / "data", ROOT / "results"
OUT.mkdir(exist_ok=True)

con = sqlite3.connect(DATA / "zippto.db")
orders = pd.read_csv(DATA / "orders.csv")
orders["is_test"] = orders["is_test"].astype(int)
orders.to_sql("raw_orders", con, index=False, if_exists="replace")
pd.read_csv(DATA / "stores.csv").astype(str).to_sql("stores", con, index=False, if_exists="replace")
pd.read_csv(DATA / "cost_rider_by_hour.csv").to_sql("rider_cost", con, index=False, if_exists="replace")
pd.read_csv(DATA / "experiment_assignment.csv").to_sql("assignment", con, index=False, if_exists="replace")
c = json.loads((DATA / "cost_sheet.json").read_text())
pd.DataFrame([{"gross_margin": c["gross_margin_on_goods"], "packaging": c["packaging_cost_per_order"],
               "night_store_cost": c["night_store_cost_per_store_per_night_inr"]}]
             ).to_sql("costs", con, index=False, if_exists="replace")
con.executescript((ROOT / "sql/01_clean.sql").read_text())

TITLES = [
    'Delivered orders after cleaning (all 16 weeks)',
    'Net GMV (GMV - refunds) by city since launch, ranked',
    'Night share of orders since launch (%)',
    'AOV (GMV), night vs day, since launch',
    'On-time %, night vs day, since launch',
    'Contribution margin per order, night vs day, since launch (empty store-nights included)',
    'City with the most negative margin per night order',
    'Night repeat rate (% of night customers with 2+ night orders)',
    'Refund rate (refunded GMV / GMV), night vs day, since launch',
    'Duplicate order rows removed (all statuses)',
    'Raw rows stamped in UTC',
    'Night orders per assigned user since launch, by experiment group',
]
def statements(path):
    return [s.strip() for s in (ROOT / path).read_text().split(";") if s.strip()]

md = ["# Answer table\n"]
for i, (title, sql) in enumerate(zip(TITLES, statements("sql/02_questions.sql")), 1):
    qid = f"Q{i}"
    res = pd.read_sql(sql, con)
    md.append(f"## {qid}. {title}\n\n**Answer**\n\n```\n{res.to_string(index=False)}\n```\n\n**Query**\n\n```sql\n{sql.strip()}\n```\n")
    print(qid, res.to_dict("records"))
(OUT / "answers.md").write_text("\n".join(md))

NAMES = ['by_band_city', 'night_by_group', 'night_weekly', 'sensitivity', 'empty_store_nights']
for name, sql in zip(NAMES, statements("sql/03_unit_economics.sql")):
    res = pd.read_sql(sql, con)
    res.to_csv(OUT / f"{name}.csv", index=False)
    if name != "by_band_city":
        print(name); print(res.to_string(index=False))

def one(q): return con.execute(q).fetchone()[0]
dq = [
    ("Raw rows", one("SELECT COUNT(*) FROM raw_orders")),
    ("Rows stamped UTC (converted to IST)", one("SELECT COUNT(*) FROM raw_orders WHERE created_at LIKE '%Z'")),
    ("Rows with a non-standard city spelling", one("SELECT COUNT(*) FROM raw_orders WHERE city NOT IN ('Bengaluru','Mumbai','Gurugram','Hyderabad')")),
    ("Distinct city spellings before", one("SELECT COUNT(DISTINCT city) FROM raw_orders")),
    ("Distinct city spellings after", one("SELECT COUNT(DISTINCT city) FROM std_orders")),
    ("Duplicate rows removed", one("SELECT (SELECT COUNT(*) FROM std_orders)-(SELECT COUNT(*) FROM dedup_orders)")),
    ("Rows after de-duplication", one("SELECT COUNT(*) FROM dedup_orders")),
    ("Test rows excluded (after de-dup)", one("SELECT COUNT(*) FROM dedup_orders WHERE is_test=1")),
    ("Refund rows, netted onto original order", one("SELECT COUNT(*) FROM dedup_orders WHERE status='REFUNDED' AND is_test=0")),
    ("Cancelled rows excluded", one("SELECT COUNT(*) FROM dedup_orders WHERE status='CANCELLED' AND is_test=0")),
    ("Clean delivered orders", one("SELECT COUNT(*) FROM fact")),
    ("Night orders (IST) on clean data", one("SELECT SUM(is_night) FROM fact")),
    ("Night orders if UTC were NOT converted", one("SELECT COUNT(*) FROM fact f JOIN (SELECT order_id, CASE WHEN source_system='legacy_pos' THEN datetime(ts_ist,'-330 minutes') ELSE ts_ist END AS t FROM dedup_orders WHERE status='DELIVERED') d USING(order_id) WHERE CAST(strftime('%H',d.t) AS INTEGER)<4")),
]
pd.DataFrame(dq, columns=["check", "rows"]).to_csv(OUT / "data_quality.csv", index=False)
for r in dq: print(r)

cols = """order_id, store_id, customer_id, order_date, week, hour, is_night, since_launch, city, experiment_group, gmv, refund,
          net_revenue, rider_cost, packaging_cost, store_cost, margin, on_time"""
pd.read_sql(f"SELECT {cols} FROM fact", con).round(3).to_csv(DATA / "dashboard_orders.csv.gz", index=False)
con.close()
