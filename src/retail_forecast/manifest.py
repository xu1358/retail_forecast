"""Checkpoint 1: fingerprint and sanity-check the raw M5 files.

Run this from the project root folder (the one that contains data/ and src/):

    python -m retail_forecast.manifest

What it does:
  1. Computes a SHA-256 "fingerprint", size and row count for each raw file.
  2. Checks the files match what the project plan assumes (days, dates, keys).
  3. Writes everything to docs/data_manifest.json.

It only READS data/raw/. It never changes the raw files.
"""
from __future__ import annotations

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

SALES_FILE = "sales_train_evaluation.csv"
CALENDAR_FILE = "calendar.csv"
PRICES_FILE = "sell_prices.csv"

ID_COLUMNS = ["id", "item_id", "dept_id", "cat_id", "store_id", "state_id"]
N_DAYS = 1941                      # d_1 ... d_1941
FIRST_DATE, LAST_DATE = "2011-01-29", "2016-05-22"
EXPECTED_SERIES = 30_490           # 3,049 products x 10 stores

# Split boundaries from Section 5 of the plan: day id -> (date, weekday)
PLAN_DATES = {
    "d_1773": ("2015-12-06", "Sunday"),  # end of initial training = first validation origin
    "d_1857": ("2016-02-28", "Sunday"),  # end of validation = first test origin
    "d_1941": ("2016-05-22", "Sunday"),  # last test target day
}

checks: list[dict] = []


def check(name: str, passed: bool, detail: str = "") -> None:
    """Record one pass/fail check and print it immediately."""
    checks.append({"check": name, "passed": bool(passed), "detail": detail})
    print(f"  [{'PASS' if passed else 'FAIL'}] {name}" + (f"  ({detail})" if detail else ""))


def sha256_of(path: Path) -> str:
    """Fingerprint of the file's exact bytes. Any change to the file changes this."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):  # read 1 MB at a time
            h.update(chunk)
    return h.hexdigest()


def count_data_rows(path: Path) -> int:
    """Number of lines in the file minus the header line."""
    with path.open("rb") as f:
        return sum(1 for _ in f) - 1


def day_number(col: str) -> int:
    """'d_10' -> 10. We sort day columns by this number, never alphabetically."""
    return int(col.split("_")[1])


def describe_file(path: Path, columns: list[str]) -> dict:
    return {
        "size_bytes": path.stat().st_size,
        "sha256": sha256_of(path),
        "data_rows": count_data_rows(path),
        "n_columns": len(columns),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Check raw M5 files and write a data manifest.")
    parser.add_argument("--retrieved-on", default=date.today().isoformat(),
                        help="Date you downloaded the files, YYYY-MM-DD (default: today)")
    args = parser.parse_args()

    missing = [f for f in (SALES_FILE, CALENDAR_FILE, PRICES_FILE) if not (RAW_DIR / f).exists()]
    if missing:
        print(f"Missing in {RAW_DIR.resolve()}: {missing}")
        print("Run this from the project root and put the three CSVs in data/raw/.")
        return 1

    files: dict[str, dict] = {}

    # ---------------------------------------------------------------- sales
    print(f"\n{SALES_FILE}")
    path = RAW_DIR / SALES_FILE
    header = pd.read_csv(path, nrows=0).columns.tolist()
    day_cols = [c for c in header if re.fullmatch(r"d_\d+", c)]
    other_cols = [c for c in header if c not in day_cols]
    # Daily counts fit easily in int32; this keeps memory use around half of the default.
    sales = pd.read_csv(path, dtype={c: "int32" for c in day_cols})

    files[SALES_FILE] = describe_file(path, header)
    files[SALES_FILE]["columns"] = other_cols + [f"d_1 ... d_{N_DAYS} ({len(day_cols)} day columns)"]

    numbers = sorted(day_number(c) for c in day_cols)
    check("ID columns are the six expected ones", other_cols == ID_COLUMNS, f"found {other_cols}")
    check(f"Day columns are exactly d_1 .. d_{N_DAYS}", numbers == list(range(1, N_DAYS + 1)),
          f"{len(day_cols)} day columns, numbers {numbers[0]}..{numbers[-1]}")
    check(f"{EXPECTED_SERIES:,} rows (one per product-store series)", len(sales) == EXPECTED_SERIES,
          f"found {len(sales):,}")
    check("'id' is unique", sales["id"].is_unique)
    check("item_id + store_id is unique (our series key)",
          not sales.duplicated(["item_id", "store_id"]).any())
    values = sales[day_cols]
    check("No missing sales values", not values.isna().any().any())
    check("All sales are non-negative whole numbers",
          bool((values >= 0).all().all()) and all(pd.api.types.is_integer_dtype(t) for t in values.dtypes))

    cohort_pool = sales[(sales["dept_id"] == "FOODS_3") & sales["store_id"].isin(["CA_1", "CA_2", "CA_3"])]
    sales_info = {
        "n_series": int(len(sales)),
        "n_products": int(sales["item_id"].nunique()),
        "stores": sorted(sales["store_id"].unique().tolist()),
        "departments": sorted(sales["dept_id"].unique().tolist()),
        "foods3_rows_in_CA_1_2_3": int(len(cohort_pool)),
        "foods3_products_in_CA_1_2_3": int(cohort_pool["item_id"].nunique()),
        "max_daily_units": int(values.to_numpy().max()),
        "share_of_zero_days": round(float((values.to_numpy() == 0).mean()), 4),
    }
    print(f"  info: {sales_info['n_products']:,} products, stores {sales_info['stores']}")
    print(f"  info: FOODS_3 in CA_1/CA_2/CA_3 -> {sales_info['foods3_products_in_CA_1_2_3']} products, "
          f"{sales_info['foods3_rows_in_CA_1_2_3']} series (the pool the cohort is drawn from)")
    print(f"  info: {sales_info['share_of_zero_days']:.1%} of all product-store-days are zero sales")

    # ------------------------------------------------------------- calendar
    print(f"\n{CALENDAR_FILE}")
    path = RAW_DIR / CALENDAR_FILE
    cal = pd.read_csv(path)
    files[CALENDAR_FILE] = describe_file(path, cal.columns.tolist())
    files[CALENDAR_FILE]["columns"] = cal.columns.tolist()

    cal["date"] = pd.to_datetime(cal["date"])
    check("'d' is unique in the calendar", cal["d"].is_unique)
    check("'date' is unique in the calendar", cal["date"].is_unique)
    gaps = cal["date"].sort_values().diff().dropna()
    check("Calendar dates go up one day at a time, no gaps", bool((gaps == pd.Timedelta(days=1)).all()))
    check("Every sales day column has a calendar row", set(day_cols) <= set(cal["d"]),
          f"{len(set(day_cols) - set(cal['d']))} day columns missing from calendar")

    lookup = cal.set_index("d")
    for d, expected in {"d_1": (FIRST_DATE, None), f"d_{N_DAYS}": (LAST_DATE, None), **PLAN_DATES}.items():
        if d not in lookup.index:
            check(f"{d} exists in calendar", False)
            continue
        actual_date = lookup.at[d, "date"].date().isoformat()
        actual_day = lookup.at[d, "weekday"]
        exp_date, exp_day = expected
        ok = actual_date == exp_date and (exp_day is None or actual_day == exp_day)
        label = f"{d} is {exp_date}" + (f" ({exp_day})" if exp_day else "")
        check(label, ok, f"calendar says {actual_date} ({actual_day})")

    extra_days = len(set(cal["d"]) - set(day_cols))
    print(f"  info: calendar has {len(cal):,} rows; {extra_days} are future days after d_{N_DAYS} "
          "(from the original competition) and will simply not be used")

    # --------------------------------------------------------------- prices
    print(f"\n{PRICES_FILE}")
    path = RAW_DIR / PRICES_FILE
    prices = pd.read_csv(path)
    files[PRICES_FILE] = describe_file(path, prices.columns.tolist())
    files[PRICES_FILE]["columns"] = prices.columns.tolist()
    check("Price columns are store_id, item_id, wm_yr_wk, sell_price",
          prices.columns.tolist() == ["store_id", "item_id", "wm_yr_wk", "sell_price"])
    check("store_id + item_id + week is unique (one price per product-store-week)",
          not prices.duplicated(["store_id", "item_id", "wm_yr_wk"]).any())

    for name in ("sales_train_validation.csv", "sample_submission.csv"):
        if (RAW_DIR / name).exists():
            print(f"\n  note: {name} is in data/raw but this project does not use it.")

    # ------------------------------------------------------------- manifest
    n_failed = sum(not c["passed"] for c in checks)
    manifest = {
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "retrieved_on": args.retrieved_on,
        "source_url": SOURCE_URL,
        "software": {"python": platform.python_version(), "pandas": pd.__version__,
                     "os": platform.platform()},
        "files": files,
        "sales_summary": {**sales_info, "first_day": "d_1", "last_day": f"d_{N_DAYS}",
                          "first_date": FIRST_DATE, "last_date": LAST_DATE},
        "checks": checks,
        "all_checks_passed": n_failed == 0,
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(manifest, indent=2))

    print(f"\n{len(checks) - n_failed} of {len(checks)} checks passed. Wrote {OUT_PATH}")
    if n_failed:
        print("Stop here and send the FAIL lines to Claude before moving on.")
    return 0 if n_failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
