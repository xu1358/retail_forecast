"""Select the fixed product cohort using training data only (CP3).

Usage: python -m retail_forecast.cohort --config configs/core.yaml
Writes configs/cohort.csv and docs/cohort.md.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from retail_forecast.config import load_config

KEY = ["item_id", "store_id"]
GROUPS = ["low", "mid", "high"]  # zero-share groups, from steady to intermittent sellers


def series_history(train, train_end, recent_days):
    """First sale and whether there was a sale in the final `recent_days` days, per series."""
    sold = train[train["units"] > 0]
    hist = sold.groupby(KEY, observed=True)["date"].agg(first_sale="min", last_sale="max")
    hist["recent_sale"] = hist["last_sale"] >= train_end - pd.Timedelta(days=recent_days - 1)
    return hist.reset_index()


def allocate(available, targets):
    """Take the target from each group; give any shortfall to groups with spare products."""
    sizes = [min(a, t) for a, t in zip(available, targets)]
    short = sum(targets) - sum(sizes)
    while short > 0 and any(s < a for s, a in zip(sizes, available)):
        for i in range(len(sizes)):
            if short > 0 and sizes[i] < available[i]:
                sizes[i] += 1
                short -= 1
    return sizes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/core.yaml")
    args = parser.parse_args()

    cfg = load_config(args.config)
    c = cfg["cohort"]
    stores = cfg["data"]["stores"]
    train_end = pd.Timestamp(cfg["splits"]["train_end"])
    panel = pd.read_parquet(Path(cfg["paths"]["processed_dir"]) / "daily_sales.parquet",
                            columns=KEY + ["date", "units"])
    train = panel[panel["date"] <= train_end]
    n_pool = train["item_id"].nunique()

    # Eligibility: the history and recent-sale rules must hold in every store.
    hist = series_history(train, train_end, c["recent_window_days"])
    hist["old_enough"] = (train_end - hist["first_sale"]).dt.days >= c["min_days_since_first_sale"]
    per_product = hist.groupby("item_id", observed=True).agg(
        stores_selling=("store_id", "size"),
        old_enough=("old_enough", "all"),
        recent_sale=("recent_sale", "all"))
    has_all = per_product["stores_selling"] == len(stores)
    eligible = per_product.index[has_all & per_product["old_enough"] & per_product["recent_sale"]]
    counts = {
        "pool": n_pool,
        "no sale in some store": n_pool - int(has_all.sum()),
        "first sale too recent": int((has_all & ~per_product["old_enough"]).sum()),
        "no recent sale": int((has_all & per_product["old_enough"] & ~per_product["recent_sale"]).sum()),
        "eligible": len(eligible),
    }

    # Zero share and volume over the final year of training, pooled over the stores.
    last_year = train[(train["date"] > train_end - pd.Timedelta(days=c["zero_share_window_days"]))
                      & train["item_id"].isin(eligible)].copy()
    last_year["zero"] = last_year["units"] == 0
    cand = last_year.groupby("item_id", observed=True).agg(
        zero_share=("zero", "mean"), mean_units=("units", "mean")).reset_index()
    ca1 = last_year[last_year["store_id"] == stores[0]].groupby("item_id", observed=True)["units"].mean()
    cand[f"{stores[0]}_mean_units"] = cand["item_id"].map(ca1)

    # Rank by zero share (ties broken by item_id) and cut into three near-equal groups.
    cand["item_id"] = cand["item_id"].astype(str)
    cand = cand.sort_values(["zero_share", "item_id"]).reset_index(drop=True)
    cand["group"] = ""
    for name, idx in zip(GROUPS, np.array_split(np.arange(len(cand)), len(GROUPS))):
        cand.loc[idx, "group"] = name

    available = [int((cand["group"] == g).sum()) for g in GROUPS]
    sizes = allocate(available, c["group_sizes"])
    picked = [cand[cand["group"] == g].sample(n=k, random_state=c["seed"])
              for g, k in zip(GROUPS, sizes)]
    cohort = pd.concat(picked)

    # Pilot subset and one example product per group (closest to the group's median volume
    # in the first store), both fixed now so test results cannot influence them.
    pilot_sizes = [min(k, n) for k, n in zip(c["pilot_sizes"], sizes)]
    pilot_ids = pd.concat([cohort[cohort["group"] == g].sample(n=k, random_state=c["seed"])
                           for g, k in zip(GROUPS, pilot_sizes)])["item_id"]
    cohort["pilot"] = cohort["item_id"].isin(pilot_ids)
    vol = f"{stores[0]}_mean_units"
    cohort["example"] = False
    for g in GROUPS:
        grp = cohort[cohort["group"] == g]
        if len(grp):
            gap = (grp[vol] - grp[vol].median()).abs()
            best = grp.assign(gap=gap).sort_values(["gap", "item_id"]).index[0]
            cohort.loc[best, "example"] = True

    cohort["group"] = pd.Categorical(cohort["group"], categories=GROUPS, ordered=True)
    cohort = cohort.sort_values(["group", "item_id"])[
        ["item_id", "group", "zero_share", "mean_units", vol, "pilot", "example"]]
    cohort[["zero_share", "mean_units", vol]] = cohort[["zero_share", "mean_units", vol]].round(4)

    checks = {
        f"{sum(c['group_sizes'])} products selected (or all eligible)":
            len(cohort) == min(sum(c["group_sizes"]), len(eligible)),
        "no duplicate products": cohort["item_id"].is_unique,
        "every selected product is eligible": cohort["item_id"].isin(eligible.astype(str)).all(),
        "group sizes add up": sum(sizes) == len(cohort),
        f"pilot has {sum(pilot_sizes)} products": int(cohort["pilot"].sum()) == sum(pilot_sizes),
        "one example per group": int(cohort["example"].sum()) == len(GROUPS),
    }

    out_csv = Path(c["file"])
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    cohort.to_csv(out_csv, index=False)

    ranges = cand.groupby("group")["zero_share"].agg(["min", "max", "size"]).reindex(GROUPS)
    lines = [
        "# Cohort selection",
        "",
        f"I select products using training data only (through {train_end.date()}), "
        f"from {cfg['data']['dept_id']} products sold in {', '.join(stores)}.",
        "",
        "## Rules",
        "",
        f"1. In every store, the first positive sale is at least "
        f"{c['min_days_since_first_sale']} days before the end of training.",
        f"2. In every store, there is at least one sale in the final {c['recent_window_days']} "
        "training days.",
        f"3. I rank eligible products by their zero-sales share over the final "
        f"{c['zero_share_window_days']} training days (pooled over the stores; ties broken by "
        "item_id) and cut the ranking into three near-equal groups.",
        f"4. I sample {', '.join(map(str, c['group_sizes']))} products from the low, mid and "
        f"high zero-share groups with seed {c['seed']}. Each product is kept in all stores.",
        "",
        "## Counts",
        "",
        "| Stage | Products |",
        "|---|---:|",
        *[f"| {k} | {v:,} |" for k, v in counts.items()],
        "",
        "| Group | Eligible | Zero share range | Selected | Series |",
        "|---|---:|---|---:|---:|",
        *[f"| {g} | {int(ranges.loc[g, 'size'])} | {ranges.loc[g, 'min']:.1%} to "
          f"{ranges.loc[g, 'max']:.1%} | {k} | {k * len(stores)} |"
          for g, k in zip(GROUPS, sizes)],
        f"| total | {len(cand)} | | {len(cohort)} | {len(cohort) * len(stores)} |",
        "",
        f"Pilot products ({int(cohort['pilot'].sum())}): "
        + ", ".join(cohort.loc[cohort["pilot"], "item_id"]),
        "",
        f"Example products for figures (closest to the group median volume in {stores[0]}): "
        + ", ".join(f"{r.item_id} ({r.group})" for r in cohort[cohort["example"]].itertuples()),
        "",
    ]
    if sizes != c["group_sizes"]:
        lines += [f"Note: there were not enough eligible products for the planned group sizes "
                  f"{c['group_sizes']}, so I selected {sizes}.", ""]
    lines += ["## Checks", "", *[f"- {'PASS' if ok else 'FAIL'}: {name}" for name, ok in checks.items()], ""]
    report = Path(cfg["paths"]["docs_dir"]) / "cohort.md"
    report.write_text("\n".join(lines), encoding="utf-8")

    for k, v in counts.items():
        print(f"{k}: {v:,}")
    for g, k in zip(GROUPS, sizes):
        print(f"{g}: zero share {ranges.loc[g, 'min']:.1%}-{ranges.loc[g, 'max']:.1%}, "
              f"selected {k}")
    for name, ok in checks.items():
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    n_pass = sum(checks.values())
    print(f"{len(cohort)} products, {len(cohort) * len(stores)} series. "
          f"{n_pass}/{len(checks)} checks passed. Wrote {out_csv} and {report}")
    return 0 if n_pass == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
