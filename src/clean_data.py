from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)
(ROOT / "docs").mkdir(exist_ok=True)

orders = pd.read_csv(RAW / "orders.csv")
raw_rows = len(orders)
log = []

def add_log(issue, affected, fix, before, after):
    log.append([issue, int(affected), fix, before, after])

# 1. City spellings
city_map = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}
messy = (~orders["city"].isin(city_map.values())).sum()
orders["city"] = orders["city"].str.strip().str.lower().map(city_map)
assert orders["city"].notna().all(), "Unmapped city"
add_log("Messy city spellings", messy, "Mapped to 4 cities", raw_rows, raw_rows)

# 2. UTC to IST
is_utc = orders["created_at"].str.endswith("Z")
text = orders["created_at"].str.replace("T", " ").str.rstrip("Z")
ts = pd.to_datetime(text, format="%Y-%m-%d %H:%M:%S")
orders["created_at_ist"] = ts + pd.to_timedelta(np.where(is_utc, 330, 0), unit="m")
add_log("UTC timestamps", is_utc.sum(), "Added 5h30m", raw_rows, raw_rows)

# 3. Duplicates (ignore the raw time text and source system)
key = [c for c in orders.columns if c not in ("created_at", "source_system")]
before = len(orders)
orders = orders.sort_values("source_system", kind="stable").drop_duplicates(subset=key)
add_log("Duplicate rows", before - len(orders), "Kept one copy", before, len(orders))

# 4. Test orders
before = len(orders)
orders = orders[~orders["is_test"]]
add_log("Test orders", before - len(orders), "Removed", before, len(orders))

# 5. Split by status
delivered = orders[orders["status"] == "DELIVERED"].copy()
refunds = orders[orders["status"] == "REFUNDED"].copy()
cancelled = (orders["status"] == "CANCELLED").sum()
add_log("Cancelled orders", cancelled, "Excluded", len(orders), len(orders) - cancelled)
add_log("Refunds as negative rows", len(refunds), "Separate table, -R removed",
        len(orders) - cancelled, len(delivered))
refunds["order_id"] = refunds["order_id"].str.removesuffix("-R")

# Checks
assert delivered["order_id"].is_unique, "Repeated order_id"
assert (refunds["gmv"] < 0).all(), "A refund is not negative"
assert refunds["order_id"].isin(delivered["order_id"]).all(), "Unlinked refund"

# Save
delivered.drop(columns="created_at").to_csv(OUT / "orders_clean.csv", index=False)
refunds[["order_id", "gmv", "created_at_ist"]].to_csv(OUT / "refunds_clean.csv", index=False)

log_df = pd.DataFrame(log, columns=["issue", "rows_affected", "fix", "rows_before", "rows_after"])
log_df.to_csv(ROOT / "docs" / "data_quality_log.csv", index=False)
print(log_df.to_string(index=False))
print("\nDelivered orders:", len(delivered), "| Refund rows:", len(refunds))