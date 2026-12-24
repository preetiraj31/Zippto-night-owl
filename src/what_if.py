from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "processed"
LAUNCH = pd.Timestamp("2026-09-28")

o = pd.read_csv(OUT / "orders_clean.csv", parse_dates=["created_at_ist"])
exp = pd.read_csv(RAW / "experiment_assignment.csv")
rider = pd.read_csv(RAW / "cost_rider_by_hour.csv").set_index("hour")["rider_cost_per_order"]
nights = (o["created_at_ist"].max().normalize() - LAUNCH).days + 1
hour = o["created_at_ist"].dt.hour
n = o[(o["created_at_ist"] >= LAUNCH) & (hour < 4)].copy()
n["margin"] = (0.22 * (n["gmv"] - n["discount"]) + n["delivery_fee"]
               - n["created_at_ist"].dt.hour.map(rider) - 7)

control = set(exp.loc[exp["experiment_group"] == "control", "customer_id"])
scale = len(exp) / len(control)          # as if every user were in control
c = n[n["customer_id"].isin(control)].groupby(["city", "store_id"])["margin"].sum()
actual = n.groupby(["city", "store_id"])["margin"].sum()
store_cost = 2300 * nights

res = pd.DataFrame({"actual": actual - store_cost,
                    "no_free_delivery": c * scale - store_cost}).round(0)
print(res.sort_values("no_free_delivery").to_string())
print("\nBy city:\n", res.groupby("city").sum().to_string())
print("\nTotal:\n", res.sum().to_string())
res.to_csv(ROOT / "reports" / "what_if_no_free_delivery.csv")