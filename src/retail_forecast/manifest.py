"""Record checksums and basic checks for the raw M5 files (CP1).

Usage: python -m retail_forecast.manifest --retrieved-on YYYY-MM-DD
Writes docs/data_manifest.json.
"""
import argparse
import hashlib
import json
import platform
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd

RAW_DIR = Path("data/raw")
OUT_PATH = Path("docs/data_manifest.json")
SOURCE_URL = "https://www.kaggle.com/competitions/m5-forecasting-accuracy/data"
FILES = ["sales_train_evaluation.csv", "calendar.csv", "sell_prices.csv"]
ID_COLS = ["id", "item_id", "dept_id", "cat_id", "store_id", "state_id"]
N_DAYS = 1941
N_SERIES = 30490

# First day, split boundaries and last day: day id -> (date, weekday)
KEY_DAYS = {
    "d_1": ("2011-01-29", "Saturday"),
    "d_1773": ("2015-12-06", "Sunday"),  # end of initial training
    "d_1857": ("2016-02-28", "Sunday"),  # end of validation
    "d_1941": ("2016-05-22", "Sunday"),  # end of test
}


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def count_rows(path):
    with open(path, "rb") as f:
        return sum(1 for _ in f) - 1


def day_num(col):
    # Sort day columns by number; as text, d_10 would come before d_2.
    return int(col.split("_")[1])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--retrieved-on", default=date.today().isoformat())
    args = parser.parse_args()

    missing = [f for f in FILES if not (RAW_DIR / f).exists()]
    if missing:
        print(f"Missing from {RAW_DIR}: {missing}")
        return 1

    checks = {}

    path = RAW_DIR / "sales_train_evaluation.csv"
    header = pd.read_csv(path, nrows=0).columns
    day_cols = [c for c in header if re.fullmatch(r"d_\d+", c)]
    sales = pd.read_csv(path, dtype={c: "int32" for c in day_cols})
    values = sales[day_cols]
    checks["sales: id columns as expected"] = [c for c in header if c not in day_cols] == ID_COLS
    checks[f"sales: day columns are d_1 to d_{N_DAYS}"] = (
        sorted(map(day_num, day_cols)) == list(range(1, N_DAYS + 1)))
    checks[f"sales: {N_SERIES:,} rows"] = len(sales) == N_SERIES
    checks["sales: item_id + store_id is unique"] = not sales.duplicated(["item_id", "store_id"]).any()
    checks["sales: no missing values"] = not values.isna().any().any()
    checks["sales: whole numbers >= 0"] = bool((values >= 0).all().all())

    cal = pd.read_csv(RAW_DIR / "calendar.csv", parse_dates=["date"])
    checks["calendar: d is unique"] = cal["d"].is_unique
    checks["calendar: one row per day, no gaps"] = bool(
        (cal["date"].sort_values().diff().dropna() == pd.Timedelta(days=1)).all())
    checks["calendar: covers every sales day"] = set(day_cols) <= set(cal["d"])
    by_d = cal.set_index("d")
    for d, (day, weekday) in KEY_DAYS.items():
        checks[f"calendar: {d} is {weekday} {day}"] = (
            d in by_d.index
            and str(by_d.at[d, "date"].date()) == day
            and by_d.at[d, "weekday"] == weekday)

    prices = pd.read_csv(RAW_DIR / "sell_prices.csv")
    checks["prices: columns as expected"] = (
        list(prices.columns) == ["store_id", "item_id", "wm_yr_wk", "sell_price"])
    checks["prices: store + item + week is unique"] = (
        not prices.duplicated(["store_id", "item_id", "wm_yr_wk"]).any())

    for name, passed in checks.items():
        print(f"{'PASS' if passed else 'FAIL'}  {name}")

    foods3_ca = sales[(sales["dept_id"] == "FOODS_3")
                      & sales["store_id"].isin(["CA_1", "CA_2", "CA_3"])]
    summary = {
        "n_series": len(sales),
        "n_products": int(sales["item_id"].nunique()),
        "stores": sorted(sales["store_id"].unique().tolist()),
        "foods3_products_in_ca_1_2_3": int(foods3_ca["item_id"].nunique()),
        "zero_share_all_days": round(float((values.to_numpy() == 0).mean()), 4),
        "calendar_rows": len(cal),
    }
    print(f"\n{summary['n_products']:,} products in {len(summary['stores'])} stores; "
          f"{summary['foods3_products_in_ca_1_2_3']} FOODS_3 products in CA_1-CA_3; "
          f"{summary['zero_share_all_days']:.1%} of product-store-days are zero")

    manifest = {
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "retrieved_on": args.retrieved_on,
        "source_url": SOURCE_URL,
        "python": platform.python_version(),
        "pandas": pd.__version__,
        "files": {
            f: {"size_bytes": (RAW_DIR / f).stat().st_size,
                "sha256": sha256_of(RAW_DIR / f),
                "rows": count_rows(RAW_DIR / f)}
            for f in FILES
        },
        "summary": summary,
        "checks": checks,
        "all_checks_passed": all(checks.values()),
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    n_pass = sum(checks.values())
    print(f"{n_pass}/{len(checks)} checks passed. Wrote {OUT_PATH}")
    return 0 if n_pass == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
