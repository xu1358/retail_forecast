"""Shared data loading for the forecasting steps."""
from pathlib import Path

import pandas as pd

KEY = ["item_id", "store_id"]


def load_cohort_panel(cfg, columns=None):
    """Daily panel for the cohort series, with the zero-share group attached."""
    cols = KEY + ["date", "units"] + (columns or [])
    panel = pd.read_parquet(Path(cfg["paths"]["processed_dir"]) / "daily_sales.parquet", columns=cols)
    cohort = pd.read_csv(cfg["cohort"]["file"])
    panel["item_id"] = panel["item_id"].astype(str)
    panel["store_id"] = panel["store_id"].astype(str)
    panel = panel[panel["item_id"].isin(cohort["item_id"])]
    panel = panel.merge(cohort[["item_id", "group"]], on="item_id")
    return panel.sort_values(KEY + ["date"]).reset_index(drop=True)


def load_origins(cfg, split):
    origins = pd.read_csv(cfg["forecast"]["origins_file"], parse_dates=["origin"])
    return list(origins.loc[origins["split"] == split, "origin"])