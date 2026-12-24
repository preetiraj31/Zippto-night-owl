from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"

files = {
    OUT: ["orders_clean.csv", "refunds_clean.csv"],
    RAW: ["customers.csv", "stores.csv", "riders.csv",
          "experiment_assignment.csv", "cost_rider_by_hour.csv"],
}

for folder, names in files.items():
    for name in names:
        df = pd.read_csv(folder / name, dtype=str, keep_default_na=False)
        df.to_csv(OUT / name, index=False, lineterminator="\n")
        print(f"{name}: {len(df):,} rows")