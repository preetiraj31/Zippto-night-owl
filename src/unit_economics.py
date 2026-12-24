from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "processed"
LAUNCH = pd.Timestamp("2026-09-28")

o = pd.read_csv(OUT / "orders_clean.csv", parse_dates=["created_at_ist"])
r = pd.read_csv(OUT / "refunds_clean.csv")
rider = pd.read_csv(RAW / "cost_rider_by_hour.csv").set_index("hour")["rider_cost_per_order"]

nights = (o["created_at_ist"].max().normalize() - LAUNCH).days + 1
d = o[o["created_at_ist"] >= LAUNCH].copy()
hour = d["created_at_ist"].dt.hour
d["band"] = pd.cut(hour, [-1, 1, 3, 11, 17, 23],
                   labels=["00-02 night", "02-04 night", "04-12", "12-18", "18-24"])
d["net_revenue"] = 0.22 * (d["gmv"] - d["discount"]) + d["delivery_fee"]
d["rider"] = hour.map(rider)
d["packaging"] = 7.0

# Night store cost: each store's cost spread over its night orders
is_night = hour < 4
night_count = d[is_night].groupby("store_id").size()
d["store"] = 0.0
d.loc[is_night, "store"] = d.loc[is_night, "store_id"].map(2300 * nights / night_count)
d["margin"] = d["net_revenue"] - d["rider"] - d["packaging"] - d["store"]

cols = ["gmv", "discount", "net_revenue", "rider", "packaging", "store", "margin"]
by_band = d.groupby("band", observed=True)[cols].mean().round(2)
by_city = d.pivot_table(index="city", columns="band", values="margin",
                        aggfunc="mean", observed=True).round(2)

s = d[is_night].groupby(["city", "store_id"]).agg(orders=("order_id", "size"),
                                                  total_margin=("margin", "sum"))
s["orders_per_night"] = s["orders"] / nights
s["margin_per_order"] = s["total_margin"] / s["orders"]
s = s.sort_values("margin_per_order").round(2)

# Sensitivity: also subtract the full refunded amount
d["refunded"] = -d["order_id"].map(r.groupby("order_id")["gmv"].sum()).fillna(0)
period = is_night.map({True: "night", False: "day"})
sens = (d["margin"] - d["refunded"]).groupby(period).mean().round(2)

print("By hour band:\n", by_band.to_string())
print("\nCity x hour band:\n", by_city.to_string())
print("\nNight stores:\n", s.to_string())
print("\nMargin after refunds:\n", sens.to_string())

(ROOT / "reports").mkdir(exist_ok=True)
by_band.to_csv(ROOT / "reports" / "margin_by_band.csv")
by_city.to_csv(ROOT / "reports" / "margin_by_city_band.csv")
s.to_csv(ROOT / "reports" / "night_store_margin.csv")