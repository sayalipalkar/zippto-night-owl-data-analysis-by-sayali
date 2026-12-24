from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")

BANDS = [(0, 4, "00-04 night"), (4, 10, "06-10"), (10, 14, "10-14"), (14, 18, "14-18"),
         (18, 22, "18-22"), (22, 24, "22-24")]

@st.cache_data
def load():
    df = pd.read_csv(Path(__file__).parent / "data/dashboard_orders.csv.gz")
    for lo, hi, name in BANDS:
        df.loc[(df.hour >= lo) & (df.hour < hi), "hour_band"] = name
    return df

def kpis(d):
    if d.empty:
        return dict(orders=0, gmv=0.0, aov=0.0, margin_per_order=0.0, repeat_pct=0.0, on_time_pct=0.0)
    per_customer = d.customer_id.value_counts()
    return dict(orders=len(d), gmv=d.gmv.sum(), aov=d.gmv.mean(), margin_per_order=d.margin.mean(),
                repeat_pct=100 * (per_customer >= 2).mean(), on_time_pct=100 * d.on_time.mean())

def table(d, by):
    return pd.DataFrame([{by: key, **kpis(g)} for key, g in d.groupby(by)]).set_index(by).round(2)

df = load()
st.title("Zippto Night Owl: do late-night orders make money?")

f = st.sidebar
f.header("Filters")
since = f.checkbox("Since night launch only (28 Sep)", value=True)
cities = f.multiselect("City", sorted(df.city.unique()))
bands = f.multiselect("Hour band (IST)", [b[2] for b in BANDS])
weeks = f.slider("Week", 1, 16, (9, 16) if since else (1, 16))
groups = f.multiselect("Experiment group", sorted(df.experiment_group.unique()))
f.caption("Empty filter = all.")

d = df[df.week.between(*weeks)]
if since:
    d = d[d.since_launch == 1]
if cities:
    d = d[d.city.isin(cities)]
if bands:
    d = d[d.hour_band.isin(bands)]
if groups:
    d = d[d.experiment_group.isin(groups)]
if d.empty:
    st.warning("No orders match these filters.")
    st.stop()

k = kpis(d)
cols = st.columns(6)
for col, (label, value) in zip(cols, [
        ("Delivered orders", f"{k['orders']:,}"), ("GMV (INR)", f"{k['gmv'] / 1e6:,.2f} M"),
        ("AOV (INR)", f"{k['aov']:,.0f}"), ("Margin / order (INR)", f"{k['margin_per_order']:,.2f}"),
        ("Repeat rate", f"{k['repeat_pct']:.1f}%"), ("On time", f"{k['on_time_pct']:.1f}%")]):
    col.metric(label, value)
st.caption("Margin = 22% x (GMV - discount) + delivery fee - rider - packaging - night store cost "
           "(all night-enabled stores, shared over that city-week's night orders). Refunds not deducted. "
           "Repeat rate = % of customers in the filtered set with 2+ orders.")

st.subheader("Trend by week")
w = table(d, "week")
a, b = st.columns(2)
a.write("Margin per order (INR)"); a.line_chart(w["margin_per_order"])
b.write("Orders"); b.bar_chart(w["orders"])
a.write("AOV (INR)"); a.line_chart(w["aov"])
b.write("On-time %"); b.line_chart(w["on_time_pct"])

st.subheader("Compare")
by = st.radio("Break down by", ["hour_band", "city", "experiment_group"], horizontal=True)
t = table(d, by)
st.bar_chart(t["margin_per_order"])
st.dataframe(t, width="stretch")

st.subheader("Drill down: city, store, orders")
city = st.selectbox("City", sorted(d.city.unique()))
in_city = d[d.city == city]
st.dataframe(table(in_city, "store_id"), width="stretch")
store = st.selectbox("Store", sorted(in_city.store_id.unique()))
rows = in_city[in_city.store_id == store]
st.write(f"Latest 500 of {len(rows):,} orders in {store}")
st.dataframe(rows.sort_values(["order_date", "hour"], ascending=False).head(500)[
    ["order_id", "order_date", "hour", "customer_id", "gmv", "refund", "net_revenue",
     "rider_cost", "packaging_cost", "store_cost", "margin", "on_time"]], width="stretch", hide_index=True)
