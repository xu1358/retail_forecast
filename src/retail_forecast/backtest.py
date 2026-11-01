"""Run forecasting methods over the weekly origins of one split.

Usage: python -m retail_forecast.backtest --split validation --methods seasonal_naive weekday_mean_4w
Writes artifacts/forecasts/<split>/<method>.parquet (forecasts only, no actuals)
and a <method>.json run record next to it.
"""
import argparse
import hashlib
import json
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

import pandas as pd

from retail_forecast.baselines import baseline_forecast, to_wide
from retail_forecast.config import load_config
from retail_forecast.data import KEY, load_cohort_panel, load_origins

METHODS = ["seasonal_naive", "weekday_mean_4w"]


def forecast_origin(method, wide, origin, horizons):
    if method in ("seasonal_naive", "weekday_mean_4w"):
        return baseline_forecast(wide, origin, horizons, method)
    raise ValueError(f"unknown method: {method}")


def file_sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git_state():
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True,
                                text=True, check=True).stdout.strip()
        dirty = bool(subprocess.run(["git", "status", "--porcelain"], capture_output=True,
                                    text=True, check=True).stdout.strip())
        return commit, dirty
    except (OSError, subprocess.CalledProcessError):
        return "unknown", None


def coverage_checks(fc, n_series, n_origins, horizons):
    expected = n_series * n_origins * len(horizons)
    return {
        f"{expected:,} forecasts (series x origins x horizons)": len(fc) == expected,
        "no duplicate forecast keys": not fc.duplicated(KEY + ["origin", "horizon"]).any(),
        "target date = origin + horizon": bool(
            (fc["target_date"] == fc["origin"] + pd.to_timedelta(fc["horizon"], unit="D")).all()),
        "no missing forecasts": not fc["forecast"].isna().any(),
        "no negative forecasts": bool((fc["forecast"] >= 0).all()),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/core.yaml")
    parser.add_argument("--split", choices=["validation", "test"], required=True)
    parser.add_argument("--methods", nargs="+", choices=METHODS, default=METHODS)
    args = parser.parse_args()

    cfg = load_config(args.config)
    horizons = cfg["forecast"]["horizons"]
    origins = load_origins(cfg, args.split)
    panel = load_cohort_panel(cfg)
    wide = to_wide(panel)
    out_dir = Path("artifacts/forecasts") / args.split
    out_dir.mkdir(parents=True, exist_ok=True)
    commit, dirty = git_state()
    all_ok = True

    for method in args.methods:
        started = datetime.now(timezone.utc)
        parts, runtimes = [], []
        for origin in origins:
            t0 = time.perf_counter()
            parts.append(forecast_origin(method, wide, origin, horizons))
            runtimes.append(time.perf_counter() - t0)
        fc = pd.concat(parts, ignore_index=True)
        if cfg["forecast"]["clip_negative"]:
            fc["forecast"] = fc["forecast"].clip(lower=0)
        fc.insert(0, "method", method)

        checks = coverage_checks(fc, len(wide), len(origins), horizons)
        fc.to_parquet(out_dir / f"{method}.parquet", index=False)
        record = {
            "method": method, "split": args.split,
            "started_utc": started.isoformat(timespec="seconds"),
            "finished_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "runtime_seconds_total": round(sum(runtimes), 3),
            "runtime_seconds_per_origin": [round(r, 3) for r in runtimes],
            "origins": [str(o.date()) for o in origins],
            "n_series": len(wide), "n_forecasts": len(fc),
            "git_commit": commit, "git_uncommitted_changes": dirty,
            "config": args.config, "config_sha256": file_sha256(args.config),
            "cohort_sha256": file_sha256(cfg["cohort"]["file"]),
            "python": platform.python_version(), "machine": platform.platform(),
            "packages": {p: metadata.version(p) for p in ["pandas", "numpy"]},
            "checks": checks,
        }
        (out_dir / f"{method}.json").write_text(json.dumps(record, indent=2), encoding="utf-8")

        print(f"{method}: {len(fc):,} forecasts for {len(wide)} series x {len(origins)} origins "
              f"in {sum(runtimes):.1f}s")
        for name, ok in checks.items():
            print(f"  {'PASS' if ok else 'FAIL'}  {name}")
        all_ok = all_ok and all(checks.values())

    print(f"Wrote forecasts to {out_dir}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())