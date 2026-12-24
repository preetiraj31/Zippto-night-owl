from pathlib import Path
import pandas as pd

OUT = Path(__file__).resolve().parents[1] / "data" / "processed"
o = pd.read_csv(OUT / "orders_clean.csv", parse_dates=["created_at_ist"])
r = pd.read_csv(OUT / "refunds_clean.csv")

print("Q1:", len(o))

since = o[o["created_at_ist"] >= "2026-09-28"].copy()
refund = r.groupby("order_id")["gmv"].sum()
since["net_gmv"] = since["gmv"] + since["order_id"].map(refund).fillna(0)
print("Q2:\n", since.groupby("city")["net_gmv"].sum().sort_values(ascending=False).round(2))

print("Q3:", round((since["created_at_ist"].dt.hour < 4).mean() * 100, 2))

RAW = OUT.parent / "raw"
stores = pd.read_csv(RAW / "stores.csv")
rider = pd.read_csv(RAW / "cost_rider_by_hour.csv").set_index("hour")["rider_cost_per_order"]

since["hour"] = since["created_at_ist"].dt.hour
since["margin"] = (0.22 * (since["gmv"] - since["discount"]) + since["delivery_fee"]
                   - since["hour"].map(rider) - 7)
nights = (o["created_at_ist"].max().normalize() - pd.Timestamp("2026-09-28")).days + 1
store_cost = 2300 * stores["night_enabled"].sum() * nights

for name, g in [("day", since[since["hour"] >= 4]), ("night", since[since["hour"] < 4])]:
    cost = store_cost if name == "night" else 0
    print(name,
          "| orders:", len(g),
          "| AOV:", round(g["gmv"].mean(), 2),
          "| on-time %:", round((g["delivered_minutes"] <= g["promised_minutes"]).mean() * 100, 2),
          "| margin:", round((g["margin"].sum() - cost) / len(g), 2))

    night = since[since["hour"] < 4]

# Q7
city_cost = stores[stores["night_enabled"]].groupby("city").size() * 2300 * nights
m = night.groupby("city")["margin"].agg(["sum", "count"])
print("Q7:\n", ((m["sum"] - city_cost) / m["count"]).sort_values().round(2))

# Q8
per_customer = night.groupby("customer_id").size()
print("Q8:", round((per_customer >= 2).mean() * 100, 2))

# Q9
since["refunded"] = -since["order_id"].map(refund).fillna(0)
since["period"] = since["hour"].lt(4).map({True: "night", False: "day"})
g = since.groupby("period")[["refunded", "gmv"]].sum()
print("Q9:\n", (g["refunded"] / g["gmv"] * 100).round(2))

exp = pd.read_csv(RAW / "experiment_assignment.csv")
exp["night_orders"] = exp["customer_id"].map(night.groupby("customer_id").size()).fillna(0)
r12 = exp.groupby("experiment_group")["night_orders"].agg(["count", "sum", "mean"])
print("Q12:\n", r12)
print("Lift %:", round((r12.loc["free_delivery", "mean"] / r12.loc["control", "mean"] - 1) * 100, 2))