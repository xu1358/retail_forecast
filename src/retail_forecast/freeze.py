"""Freeze the configuration before the test run (CP7).

Usage: python -m retail_forecast.freeze --config configs/core.yaml
Writes configs/frozen.yaml: every setting from core.yaml plus the selected LightGBM
setting, the feature list, checksums of the files the test run depends on, package
versions and the Git commit. The test run must use this file.
"""
import argparse
import sys
from datetime import date
from importlib import metadata
from pathlib import Path

import yaml

from retail_forecast.backtest import SELECTED_FILE, file_sha256, git_state
from retail_forecast.config import load_config
from retail_forecast.features import CALENDAR_FEATURES, FEATURES

METHODS = ["seasonal_naive", "weekday_mean_4w", "ets", "lightgbm", "lightgbm_no_calendar"]
FROZEN_FILE = Path("configs/frozen.yaml")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/core.yaml")
    args = parser.parse_args()

    cfg = load_config(args.config)
    val_dir = Path("artifacts/forecasts/validation")
    features_path = Path(cfg["paths"]["processed_dir"]) / "features.parquet"
    commit, dirty = git_state()
    checks = {
        "validation forecasts exist for all five methods":
            all((val_dir / f"{m}.parquet").exists() for m in METHODS),
        "LightGBM setting was selected on validation": SELECTED_FILE.exists(),
        "validation report exists": Path("reports/validation_results.md").exists(),
        "no test forecasts exist yet": not any(Path("artifacts/forecasts/test").glob("*.parquet")),
        "everything is committed to Git": dirty is False,
    }
    for name, ok in checks.items():
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    if not all(checks.values()):
        print("Not frozen: fix the FAIL lines first.")
        return 1

    selected = yaml.safe_load(SELECTED_FILE.read_text(encoding="utf-8"))
    files = [cfg["cohort"]["file"], cfg["forecast"]["origins_file"], "docs/data_manifest.json",
             features_path.as_posix(), SELECTED_FILE.as_posix()]
    frozen = dict(cfg)
    frozen["models"]["lightgbm"]["selected"] = selected["setting"]
    frozen["frozen"] = {
        "frozen_on": str(date.today()),
        "git_commit": commit,
        "features": FEATURES,
        "ablation_drops": CALENDAR_FEATURES,
        "selected_validation_mae": selected["validation_mae"],
        "checksums": {f: file_sha256(f) for f in files},
        "packages": {p: metadata.version(p) for p in
                     ["pandas", "numpy", "pyarrow", "statsmodels", "lightgbm", "joblib"]},
    }
    FROZEN_FILE.write_text(yaml.safe_dump(frozen, sort_keys=False), encoding="utf-8")
    s = selected["setting"]
    print(f"Froze LightGBM with {s['num_leaves']} leaves, {s['n_estimators']} trees, "
          f"min {s['min_child_samples']} rows per leaf; {len(FEATURES)} features; "
          f"checksums of {len(files)} files. Wrote {FROZEN_FILE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())