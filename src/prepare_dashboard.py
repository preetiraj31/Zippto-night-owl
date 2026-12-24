from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "processed"
LAUNCH = pd.Timestamp("2026-09-28")

o = pd.read_csv(OUT / "orders_clean.csv", parse_dates=["created_at_ist"])
exp = pd.read_csv(RAW / "experiment_assignment.csv").set_index("customer_id")["experiment_group"]
rider = pd.read_csv(RAW / "cost_rider_by_hour.csv").set_index("hour")["rider_cost_per_order"]

o["date"] = o["created_at_ist"].dt.date
o["week"] = (o["created_at_ist"].dt.normalize() - pd.Timestamp("2026-08-03")).dt.days // 7 + 1
o["hour"] = o["created_at_ist"].dt.hour
o["hour_band"] = pd.cut(o["hour"], [-1, 1, 3, 11, 17, 23],
                        labels=["00-02 night", "02-04 night", "04-12", "12-18", "18-24"])
o["group"] = o["customer_id"].map(exp).fillna("not assigned")
o["on_time"] = (o["delivered_minutes"] <= o["promised_minutes"]).astype(int)

# Store cost: Rs 2300 shared by that store-night's orders
night = (o["hour"] < 4) & (o["created_at_ist"] >= LAUNCH)
size = o[night].groupby(["store_id", "date"])["order_id"].transform("size")
o["store_cost"] = 0.0
o.loc[night, "store_cost"] = 2300 / size
o["margin"] = (0.22 * (o["gmv"] - o["discount"]) + o["delivery_fee"]
               - o["hour"].map(rider) - 7 - o["store_cost"]).round(4)

# Hide real IDs before making the file public
o["customer_id"] = pd.factorize(o["customer_id"])[0]
o["order_id"] = range(len(o))

keep = ["order_id", "customer_id", "city", "store_id", "week", "date", "hour",
        "hour_band", "group", "gmv", "on_time", "margin"]
(ROOT / "dashboard").mkdir(exist_ok=True)
o[keep].to_csv(ROOT / "dashboard" / "data.csv.gz", index=False)
print("Saved rows:", len(o))