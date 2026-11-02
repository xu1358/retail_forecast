"""Feature table for the pooled LightGBM model (CP6).

Usage: python -m retail_forecast.features --config configs/core.yaml
Writes data/processed/features.parquet and docs/features.md.

One row per series, daily origin t and horizon h. Every feature uses sales up to
and including t, or calendar fields of the target date t + h. The label (sales on
t + h) is stored separately and is never a feature.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from retail_forecast.config import load_config
from retail_forecast.data import KEY, load_cohort_panel, load_origins

CALENDAR = ["weekday", "month", "event_type_1", "snap_CA"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

FEATURE_INFO = {
    "item_id": "Product (categorical)",
    "store_id": "Store (categorical)",
    "horizon": "Days ahead, 1 to 7",
    "lag_0": "Sales on the origin day t",
    "lag_1": "Sales on t - 1",
    "lag_6": "Sales on t - 6",
    "lag_13": "Sales on t - 13",
    "lag_27": "Sales on t - 27",
    "mean_7": "Mean sales over the 7 days ending at t",
    "mean_28": "Mean sales over the 28 days ending at t",
    "mean_56": "Mean sales over the 56 days ending at t",
    "std_7": "Standard deviation of sales over the 7 days ending at t",
    "std_28": "Standard deviation of sales over the 28 days ending at t",
    "std_56": "Standard deviation of sales over the 56 days ending at t",
    "zero_share_28": "Share of zero-sales days in the 28 days ending at t",
    "zero_share_56": "Share of zero-sales days in the 56 days ending at t",
    "target_lag_7": "Sales 7 days before the target day (on or before t)",
    "target_lag_14": "Sales 14 days before the target day",
    "target_lag_28": "Sales 28 days before the target day",
    "weekday": "Weekday of the target day (categorical)",
    "month": "Month of the target day",
    "weekend": "1 if the target day is Saturday or Sunday",
    "event_type": "Calendar event type on the target day, or none (categorical)",
    "snap_CA": "1 if the target day is a SNAP day in California",
    "doy_sin": "Day of year of the target day, sine",
    "doy_cos": "Day of year of the target day, cosine",
}
FEATURES = list(FEATURE_INFO)
CALENDAR_FEATURES = ["event_type", "snap_CA"]  # dropped in the calendar ablation


def build_features(panel, horizons, warmup_days):
    """Feature rows for every series, daily origin and horizon, after the warm-up."""
    p = panel.sort_values(KEY + ["date"]).reset_index(drop=True)
    g = p.groupby(KEY, sort=False)["units"]
    zeros = (p["units"] == 0).astype("float32").groupby([p["item_id"], p["store_id"]], sort=False)

    base = p[KEY + ["date"]].rename(columns={"date": "origin"})
    for k in (0, 1, 6, 13, 27):
        base[f"lag_{k}"] = g.shift(k)
    for w in (7, 28, 56):
        base[f"mean_{w}"] = g.transform(lambda s: s.rolling(w).mean())
        base[f"std_{w}"] = g.transform(lambda s: s.rolling(w).std())
    for w in (28, 56):
        base[f"zero_share_{w}"] = zeros.transform(lambda s: s.rolling(w).mean())

    # Each series starts at its first sale; rolling windows must lie after it.
    first_sale = p["date"].where(p["units"] > 0).groupby([p["item_id"], p["store_id"]],
                                                         sort=False).transform("min")
    last_date = p["date"].max()
    keep = ((base["origin"] - first_sale).dt.days >= warmup_days - 1) & (
        base["origin"] <= last_date - pd.Timedelta(days=max(horizons)))  # every horizon has a label

    calendar = p[["date"] + CALENDAR].drop_duplicates("date").rename(columns={"date": "target_date"})
    parts = []
    for h in horizons:
        f = base.copy()
        f["horizon"] = h
        f["target_date"] = f["origin"] + pd.Timedelta(days=h)
        for k in (7, 14, 28):
            f[f"target_lag_{k}"] = g.shift(k - h)  # target - k days = t - (k - h), never after t
        f["label"] = g.shift(-h)  # sales on the target day: the label, not a feature
        parts.append(f[keep & (f["target_date"] <= last_date)])
    out = pd.concat(parts, ignore_index=True).merge(calendar, on="target_date", how="left")

    out["weekday"] = pd.Categorical(out["weekday"], categories=WEEKDAYS)
    out["weekend"] = out["weekday"].isin(["Saturday", "Sunday"]).astype("int8")
    out["event_type"] = out["event_type_1"].astype("object").fillna("none").astype("category")
    doy = out["target_date"].dt.day_of_year
    out["doy_sin"] = np.sin(2 * np.pi * doy / 365.25)
    out["doy_cos"] = np.cos(2 * np.pi * doy / 365.25)
    out["item_id"] = out["item_id"].astype("category")
    out["store_id"] = out["store_id"].astype("category")
    for col in FEATURES + ["label"]:
        if out[col].dtype == "float64":
            out[col] = out[col].astype("float32")
    out["horizon"] = out["horizon"].astype("int8")
    cols = ["origin", "target_date"] + FEATURES + ["label"]
    return out[cols].sort_values(["origin", "horizon", "item_id", "store_id"]).reset_index(drop=True)


def training_rows(features, cutoff):
    """Rows whose label is already observed at the cutoff (target date on or before it)."""
    return features[features["target_date"] <= cutoff]


def prediction_rows(features, origin):
    """The seven forecast rows per series issued at a weekly origin."""
    return features[features["origin"] == origin]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/core.yaml")
    args = parser.parse_args()

    cfg = load_config(args.config)
    horizons = cfg["forecast"]["horizons"]
    panel = load_cohort_panel(cfg, columns=CALENDAR)
    feats = build_features(panel, horizons, cfg["forecast"]["warmup_days"])

    origins = load_origins(cfg, "validation") + load_origins(cfg, "test")
    n_series = panel[KEY].drop_duplicates().shape[0]
    pred = feats[feats["origin"].isin(origins)]
    first_val = origins[0]
    train = training_rows(feats, first_val)
    held_back = feats[(feats["origin"] < first_val) & (feats["target_date"] > first_val)]
    checks = {
        "same number of rows for every horizon": feats["horizon"].value_counts().nunique() == 1,
        "no missing feature values": not feats[FEATURES].isna().any().any(),
        "target date = origin + horizon": bool(
            (feats["target_date"] == feats["origin"] + pd.to_timedelta(feats["horizon"], unit="D")).all()),
        f"all {n_series * len(origins) * len(horizons):,} validation and test forecast rows present":
            len(pred) == n_series * len(origins) * len(horizons),
        "no training label after the first validation cutoff": train["target_date"].max() <= first_val,
    }

    out = Path(cfg["paths"]["processed_dir"]) / "features.parquet"
    feats.to_parquet(out, index=False)
    lines = ["# LightGBM features", "",
             "All features are known at the forecast origin t: sales up to and including t, or "
             "the calendar of the target day t + h, which I treat as a known schedule.", "",
             "| Feature | Definition |", "|---|---|",
             *[f"| `{k}` | {v} |" for k, v in FEATURE_INFO.items()], "",
             f"The calendar ablation drops {', '.join(f'`{c}`' for c in CALENDAR_FEATURES)}.", ""]
    doc = Path(cfg["paths"]["docs_dir"]) / "features.md"
    doc.write_text("\n".join(lines), encoding="utf-8")

    print(f"{len(feats):,} rows ({len(feats) // len(horizons):,} series-origins x {len(horizons)} horizons), "
          f"{len(FEATURES)} features, origins {feats['origin'].min().date()} to {feats['origin'].max().date()}")
    print(f"At the first validation cutoff ({first_val.date()}): {len(train):,} training rows; "
          f"{len(held_back):,} rows with an earlier origin are held back because their label falls after it")
    for name, ok in checks.items():
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    n_pass = sum(checks.values())
    print(f"{n_pass}/{len(checks)} checks passed. Wrote {out} and {doc}")
    return 0 if n_pass == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())