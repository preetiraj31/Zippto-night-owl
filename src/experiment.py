from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "processed"
(ROOT / "reports").mkdir(exist_ok=True)
(ROOT / "images").mkdir(exist_ok=True)
LAUNCH = pd.Timestamp("2026-09-28")

o = pd.read_csv(OUT / "orders_clean.csv", parse_dates=["created_at_ist"])
exp = pd.read_csv(RAW / "experiment_assignment.csv", parse_dates=["assigned_at"])
cust = pd.read_csv(RAW / "customers.csv", parse_dates=["signup_date"])
rider = pd.read_csv(RAW / "cost_rider_by_hour.csv").set_index("hour")["rider_cost_per_order"]
users = exp.merge(cust, on="customer_id", how="left").set_index("customer_id")

o["hour"] = o["created_at_ist"].dt.hour
o["margin"] = 0.22 * (o["gmv"] - o["discount"]) + o["delivery_fee"] - o["hour"].map(rider) - 7
pre = o[o["created_at_ist"] < LAUNCH]
post = o[o["created_at_ist"] >= LAUNCH]
night = post[post["hour"] < 4]

def per_user(df, col=None):
    g = df.groupby("customer_id")
    s = g.size() if col is None else g[col].sum()
    return s.reindex(users.index, fill_value=0)   # users with no orders get 0

users["pre_orders"] = per_user(pre)
users["pre_gmv"] = per_user(pre, "gmv")
users["converted"] = (per_user(night) > 0).astype(int)
users["night_orders"] = per_user(night)
users["night_margin"] = per_user(night, "margin")
users["all_orders"] = per_user(post)
users["all_margin"] = per_user(post, "margin")
users["night_aov"] = night.groupby("customer_id")["gmv"].mean()   # only night buyers
T = users[users["experiment_group"] == "free_delivery"]
C = users[users["experiment_group"] == "control"]

# 1. Randomisation checks
print("Assigned dates:", users["assigned_at"].min().date(), "to", users["assigned_at"].max().date())
print("Group sizes:", len(T), len(C), "| SRM p =", round(stats.chisquare([len(T), len(C)]).pvalue, 4))
city = pd.crosstab(users["city"], users["experiment_group"])
print("City balance p =", round(stats.chi2_contingency(city)[1], 4))
for col in ["pre_orders", "pre_gmv"]:
    p = stats.ttest_ind(T[col], C[col], equal_var=False).pvalue
    print(f"{col}: free {T[col].mean():.3f} | control {C[col].mean():.3f} | p = {p:.4f}")

# 2. Effects with 95% confidence intervals
def effect(t, c):
    t, c = t.dropna(), c.dropna()
    diff = t.mean() - c.mean()
    se = np.sqrt(t.var() / len(t) + c.var() / len(c))
    p = stats.ttest_ind(t, c, equal_var=False).pvalue
    return t.mean(), c.mean(), diff, diff - 1.96 * se, diff + 1.96 * se, p

metrics = {"conversion": "converted", "night orders/user": "night_orders",
           "night AOV": "night_aov", "night margin/user": "night_margin",
           "all orders/user": "all_orders", "all margin/user": "all_margin"}
res = pd.DataFrame([[n, *effect(T[c], C[c])] for n, c in metrics.items()],
                   columns=["metric", "free", "control", "diff", "ci_low", "ci_high", "p_value"])
res["lift_pct"] = res["diff"] / res["control"] * 100
print("\n", res.round(4).to_string(index=False))
res.to_csv(ROOT / "reports" / "experiment_results.csv", index=False)

# 3. Novelty check: effect week by week
week = (night["created_at_ist"] - LAUNCH).dt.days // 7 + 1
counts = night.groupby(["customer_id", week]).size().unstack(fill_value=0)
counts = counts.reindex(users.index, fill_value=0)
rows = []
for w in counts.columns:
    t, c, d, lo, hi, p = effect(counts.loc[T.index, w], counts.loc[C.index, w])
    rows.append([w, t, c, d / c * 100, d, lo, hi, p])
wk = pd.DataFrame(rows, columns=["week", "free", "control", "lift_pct",
                                 "diff", "ci_low", "ci_high", "p_value"])
print("\n", wk.round(4).to_string(index=False))
wk.to_csv(ROOT / "reports" / "experiment_weekly.csv", index=False)

plt.errorbar(wk["week"], wk["diff"], yerr=(wk["ci_high"] - wk["ci_low"]) / 2,
             marker="o", capsize=4)
plt.axhline(0, color="grey", linestyle="--")
plt.xlabel("Week since launch")
plt.ylabel("Extra night orders per user")
plt.title("Free delivery effect by week (95% CI)")
plt.savefig(ROOT / "images" / "novelty.png", dpi=150, bbox_inches="tight")