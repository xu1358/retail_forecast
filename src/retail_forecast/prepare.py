"""Build the daily sales panel for the study population (CP2).

Usage: python -m retail_forecast.prepare --config configs/core.yaml
Writes data/processed/daily_sales.parquet and docs/data_quality.md.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd

from retail_forecast.config import load_config
from retail_forecast.manifest import day_num, sha256_of

KEY = ["item_id", "store_id"]
ID_COLS = ["item_id", "dept_id", "cat_id", "store_id", "state_id"]
CAL_COLS = ["d", "date", "wm_yr_wk", "weekday", "wday", "month", "year",
            "event_name_1", "event_type_1", "event_name_2", "event_type_2", "snap_CA"]
CAT_COLS = ID_COLS + ["d", "weekday", "event_name_1", "event_type_1",
                      "event_name_2", "event_type_2"]
INT_COLS = ["wm_yr_wk", "wday", "month", "year", "snap_CA"]


def raw_files_unchanged(raw_dir, manifest_path):
    """Compare the raw files with the checksums in the data manifest."""
    recorded = json.loads(manifest_path.read_text(encoding="utf-8"))["files"]
    return {f"{name} matches manifest checksum":
            sha256_of(raw_dir / name) == recorded[name]["sha256"]
            for name in ["sales_train_evaluation.csv", "calendar.csv"]}


def build_panel(raw_dir, dept, stores):
    """Return the long panel (one row per series and day) and row counts."""
    path = raw_dir / "sales_train_evaluation.csv"
    header = pd.read_csv(path, nrows=0).columns
    day_cols = sorted([c for c in header if re.fullmatch(r"d_\d+", c)], key=day_num)
    wide = pd.read_csv(path, usecols=ID_COLS + day_cols, dtype={c: "int32" for c in day_cols})
    counts = {"raw_series": len(wide), "n_days": len(day_cols)}

    # Filter before melting: about 4.8M long rows instead of 59M for every store.
    wide = wide[(wide["dept_id"] == dept) & wide["store_id"].isin(stores)]
    counts["series"] = len(wide)
    counts["products"] = wide["item_id"].nunique()
    counts["products_in_all_stores"] = int(
        (wide.groupby("item_id")["store_id"].nunique() == len(stores)).sum())

    panel = wide.melt(id_vars=ID_COLS, value_vars=day_cols, var_name="d", value_name="units")
    counts["long_rows"] = len(panel)

    cal = pd.read_csv(raw_dir / "calendar.csv", usecols=CAL_COLS, parse_dates=["date"])
    # many_to_one makes pandas raise if a day appeared twice in the calendar,
    # which would silently duplicate sales rows.
    panel = panel.merge(cal, on="d", how="left", validate="many_to_one", indicator=True)
    counts["unmatched_days"] = int((panel["_merge"] != "both").sum())
    panel = panel.drop(columns="_merge")
    counts["joined_rows"] = len(panel)

    for col in CAT_COLS:
        panel[col] = panel[col].astype("category")
    for col in INT_COLS:
        panel[col] = pd.to_numeric(panel[col], downcast="integer")
    panel = panel.sort_values(KEY + ["date"]).reset_index(drop=True)
    return panel, counts


def panel_checks(panel, counts, first_date, last_date):
    per_series = panel.groupby(KEY, observed=True)["date"].agg(["count", "nunique", "min", "max"])
    n = counts["n_days"]
    complete = ((per_series["count"] == n) & (per_series["nunique"] == n)
                & (per_series["min"] == first_date) & (per_series["max"] == last_date))
    return {
        "every product is in all stores": counts["products_in_all_stores"] == counts["products"],
        "series x days rows after melt": counts["long_rows"] == counts["series"] * n,
        "calendar join kept the row count": counts["joined_rows"] == counts["long_rows"],
        "every day matched a calendar row": counts["unmatched_days"] == 0,
        "item_id + store_id + date is unique": not panel.duplicated(KEY + ["date"]).any(),
        f"every series has all {n} days": bool(complete.all()),
        "no missing units": not panel["units"].isna().any(),
        "units are whole numbers >= 0": (pd.api.types.is_integer_dtype(panel["units"])
                                         and bool((panel["units"] >= 0).all())),
    }


def training_profile(panel, first_date, train_end):
    """Summaries of the training period only, so later choices do not use future data."""
    train = panel[panel["date"] <= train_end]
    first_sale = train[train["units"] > 0].groupby(KEY, observed=True)["date"].min()
    started = train.merge(first_sale.rename("first_sale").reset_index(), on=KEY)
    started = started[started["date"] >= started["first_sale"]]
    daily_total = train.groupby("date")["units"].sum()
    christmas = daily_total[(daily_total.index.month == 12) & (daily_total.index.day == 25)]
    return {
        "series_selling_on_day_1": int((first_sale == first_date).sum()),
        "series_starting_later": int((first_sale > first_date).sum()),
        "series_never_selling": panel.groupby(KEY, observed=True).ngroups - len(first_sale),
        "last_first_sale": first_sale.max().date() if len(first_sale) else None,
        "zero_share": float((train["units"] == 0).mean()),
        "zero_share_after_first_sale": float((started["units"] == 0).mean()),
        "median_daily_total": float(daily_total.median()),
        "christmas_totals": {d.year: int(v) for d, v in christmas.items()},
    }


def write_report(path, cfg, counts, checks, profile, out_path):
    d = cfg["data"]
    p = profile
    xmas = ", ".join(f"{y}: {v:,}" for y, v in p["christmas_totals"].items())
    lines = [
        "# Data quality: daily sales panel",
        "",
        f"Department {d['dept_id']}, stores {', '.join(d['stores'])}: "
        f"{counts['products']:,} products, {counts['series']:,} series, "
        f"{counts['n_days']:,} days ({d['first_date']} to {d['last_date']}).",
        f"Output: `{out_path.as_posix()}`.",
        "",
        "## Row counts",
        "",
        "| Stage | Rows |",
        "|---|---:|",
        f"| Raw sales table (series) | {counts['raw_series']:,} |",
        f"| After department and store filter (series) | {counts['series']:,} |",
        f"| After melt (series x days) | {counts['long_rows']:,} |",
        f"| After calendar join | {counts['joined_rows']:,} |",
        f"| Days without a calendar match | {counts['unmatched_days']:,} |",
        "",
        "## Checks",
        "",
        *[f"- {'PASS' if ok else 'FAIL'}: {name}" for name, ok in checks.items()],
        "",
        f"## Training period (through {cfg['splits']['train_end']})",
        "",
        f"- Series selling on the first day: {p['series_selling_on_day_1']:,}",
        f"- Series whose first sale is later: {p['series_starting_later']:,} "
        f"(latest first sale: {p['last_first_sale']})",
        f"- Series with no sales in training: {p['series_never_selling']:,}",
        f"- Zero-sales days: {p['zero_share']:.1%} overall, "
        f"{p['zero_share_after_first_sale']:.1%} after each series' first sale",
        f"- Median daily total: {p['median_daily_total']:,.0f} units",
        f"- Christmas Day totals: {xmas}",
        "",
        "## Notes",
        "",
        "- I keep zeros as recorded. A zero can mean no purchases, a closure, the product "
        "being unavailable, or the product not yet being sold, and the data cannot tell "
        "these apart.",
        "- Zeros before a series' first sale most likely mean the product was not yet "
        "offered, so modeling starts each series at its first positive sale.",
        "- Christmas totals far below a normal day point to store closures. Christmas 2015 "
        "is in the validation period, so I fix how it is handled before looking at "
        "validation results.",
        "- Prices are left out of the panel because the weekly price table does not show "
        "when each price became known.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/core.yaml")
    args = parser.parse_args()

    cfg = load_config(args.config)
    raw_dir = Path(cfg["paths"]["raw_dir"])
    out_dir = Path(cfg["paths"]["processed_dir"])
    docs_dir = Path(cfg["paths"]["docs_dir"])
    first_date = pd.Timestamp(cfg["data"]["first_date"])
    last_date = pd.Timestamp(cfg["data"]["last_date"])
    train_end = pd.Timestamp(cfg["splits"]["train_end"])

    manifest_path = docs_dir / "data_manifest.json"
    if not manifest_path.exists():
        print(f"{manifest_path} not found; run python -m retail_forecast.manifest first.")
        return 1
    checks = raw_files_unchanged(raw_dir, manifest_path)
    if not all(checks.values()):
        print("Raw files differ from docs/data_manifest.json; stopping.")
        return 1

    panel, counts = build_panel(raw_dir, cfg["data"]["dept_id"], cfg["data"]["stores"])
    checks.update(panel_checks(panel, counts, first_date, last_date))
    profile = training_profile(panel, first_date, train_end)

    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "daily_sales.parquet"
    panel.to_parquet(out_path, index=False)
    write_report(docs_dir / "data_quality.md", cfg, counts, checks, profile, out_path)

    for name, ok in checks.items():
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    p = profile
    print(f"\n{len(panel):,} rows, {counts['series']:,} series")
    print(f"Training: {p['series_selling_on_day_1']:,} series sell on day 1, "
          f"{p['series_starting_later']:,} start later, {p['series_never_selling']:,} never sell")
    print(f"Training zero share: {p['zero_share']:.1%} "
          f"({p['zero_share_after_first_sale']:.1%} after first sale)")
    print(f"Median daily total {p['median_daily_total']:,.0f}; Christmas: "
          + ", ".join(f"{y}: {v:,}" for y, v in p["christmas_totals"].items()))

    n_pass = sum(checks.values())
    print(f"{n_pass}/{len(checks)} checks passed. Wrote {out_path} and {docs_dir / 'data_quality.md'}")
    return 0 if n_pass == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
