from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")

@st.cache_data
def load():
    return pd.read_csv(Path(__file__).parent / "data.csv.gz")

df = load()
st.title("Zippto Night Owl: are late-night orders making money?")

# Filters
st.sidebar.header("Filters")
def pick(label, col):
    options = sorted(df[col].unique())
    return st.sidebar.multiselect(label, options, default=options)

cities = pick("City", "city")
bands = pick("Hour band", "hour_band")
groups = pick("Experiment group", "group")
first, last = st.sidebar.slider("Week (launch = week 9)", 1, int(df["week"].max()),
                                (9, int(df["week"].max())))

f = df[df["city"].isin(cities) & df["hour_band"].isin(bands)
       & df["group"].isin(groups) & df["week"].between(first, last)]
if f.empty:
    st.warning("No orders match these filters.")
    st.stop()

# KPIs
per_customer = f.groupby("customer_id").size()
k = st.columns(6)
k[0].metric("Orders", f"{len(f):,}")
k[1].metric("GMV", f"₹{f['gmv'].sum() / 1e7:.2f} Cr")
k[2].metric("AOV", f"₹{f['gmv'].mean():.2f}")
k[3].metric("Margin / order", f"₹{f['margin'].mean():.2f}")
k[4].metric("Repeat rate", f"{(per_customer >= 2).mean():.2%}")
k[5].metric("On-time", f"{f['on_time'].mean():.2%}")
st.caption("Margin includes night store cost; refunds are not subtracted. "
           "Repeat rate = customers with 2+ orders within the current filters.")

def summary(data, by):
    return data.groupby(by).agg(orders=("order_id", "size"), gmv=("gmv", "sum"),
                                aov=("gmv", "mean"), margin_per_order=("margin", "mean"),
                                on_time=("on_time", "mean")).reset_index()

# Trends
left, right = st.columns(2)
weekly = summary(f, "week")
left.plotly_chart(px.line(weekly, x="week", y="orders", markers=True, title="Orders by week"))
right.plotly_chart(px.line(weekly, x="week", y="margin_per_order", markers=True,
                           title="Margin per order by week"))
left.plotly_chart(px.bar(summary(f, "hour"), x="hour", y="margin_per_order",
                         title="Margin per order by hour"))
right.plotly_chart(px.bar(summary(f, "city"), x="city", y="margin_per_order",
                          title="Margin per order by city"))

# Drill-down: city -> store -> day
st.subheader("Drill-down: city → store → day")
city = st.selectbox("City", ["All cities"] + sorted(f["city"].unique()))
if city == "All cities":
    st.dataframe(summary(f, "city").round(2), hide_index=True)
else:
    in_city = f[f["city"] == city]
    store = st.selectbox("Store", ["All stores"] + sorted(in_city["store_id"].unique()))
    if store == "All stores":
        st.dataframe(summary(in_city, "store_id").round(2), hide_index=True)
    else:
        st.dataframe(summary(in_city[in_city["store_id"] == store], "date").round(2),
                     hide_index=True)