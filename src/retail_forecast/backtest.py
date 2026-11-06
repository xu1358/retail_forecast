"""Run forecasting methods over the weekly origins of one split.

Usage: python -m retail_forecast.backtest --split validation --methods seasonal_naive weekday_mean_4w
       python -m retail_forecast.backtest --split validation --methods ets --pilot
Writes artifacts/forecasts/<split>/<method>.parquet (forecasts only, no actuals) and a
<method>.json run record next to it. With --pilot, only the pilot products and the first
two origins are used and the output goes to artifacts/forecasts/pilot/.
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
import yaml

from retail_forecast.baselines import baseline_forecast, to_wide
from retail_forecast.config import load_config
from retail_forecast.data import KEY, load_cohort_panel, load_origins
from retail_forecast.features import CALENDAR_FEATURES, FEATURES
from retail_forecast.models import ets_forecast, lightgbm_forecast

METHODS = ["seasonal_naive", "weekday_mean_4w", "ets", "lightgbm", "lightgbm_no_calendar"]
SELECTED_FILE = Path("configs/lightgbm_selected.yaml")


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


def load_context(cfg, split, pilot, need_features):
    """Panel, wide matrix, origins and (if needed) the feature table, optionally pilot-only."""
    panel = load_cohort_panel(cfg)
    origins = load_origins(cfg, split)
    if pilot:
        cohort = pd.read_csv(cfg["cohort"]["file"])
        panel = panel[panel["item_id"].isin(cohort.loc[cohort["pilot"], "item_id"])]
        origins = origins[:2]
    ctx = {"cfg": cfg, "panel": panel, "wide": to_wide(panel), "origins": origins}
    if need_features:
        feats = pd.read_parquet(Path(cfg["paths"]["processed_dir"]) / "features.parquet")
        ctx["features"] = feats[feats["item_id"].isin(panel["item_id"].unique())]
    return ctx


def selected_setting(cfg):
    """The LightGBM setting chosen on validation (taken from the frozen config when present)."""
    if "selected" in cfg["models"]["lightgbm"]:
        return cfg["models"]["lightgbm"]["selected"]
    if not SELECTED_FILE.exists():
        raise SystemExit(f"{SELECTED_FILE} not found: run python -m retail_forecast.tune first.")
    return yaml.safe_load(SELECTED_FILE.read_text(encoding="utf-8"))["setting"]


def check_frozen(cfg):
    """The test run must use the frozen config, and nothing it depends on may have changed."""
    if "frozen" not in cfg:
        raise SystemExit("The test run must use the frozen config: --config configs/frozen.yaml")
    changed = [f for f, h in cfg["frozen"]["checksums"].items() if file_sha256(f) != h]
    if changed:
        raise SystemExit(f"Changed since the freeze: {changed}. Stop and check before testing.")
    if cfg["frozen"]["features"] != FEATURES:
        raise SystemExit("The feature list in the code differs from the frozen feature list.")


def forecast_origin(method, ctx, origin):
    cfg = ctx["cfg"]
    horizons = cfg["forecast"]["horizons"]
    if method in ("seasonal_naive", "weekday_mean_4w"):
        return baseline_forecast(ctx["wide"], origin, horizons, method)
    if method == "ets":
        return ets_forecast(ctx["wide"], origin, horizons, cfg["models"]["ets"],
                            cfg["models"]["ets"].get("n_jobs", -1))
    if method in ("lightgbm", "lightgbm_no_calendar"):
        setting = selected_setting(cfg)
        feature_list = FEATURES if method == "lightgbm" else [
            f for f in FEATURES if f not in CALENDAR_FEATURES]
        n = setting["n_estimators"]
        out, _ = lightgbm_forecast(ctx["features"], origin, cfg["models"]["lightgbm"], setting,
                                   feature_list, [n])
        return out[n]
    raise ValueError(f"unknown method: {method}")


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


def save_run(fc, method, split, out_dir, runtimes, ctx, config_path, git, extra=None):
    """Save forecasts and a run record; return the coverage checks. `git` is the
    (commit, uncommitted changes) pair recorded before any output was written."""
    cfg = ctx["cfg"]
    if cfg["forecast"]["clip_negative"]:
        fc["forecast"] = fc["forecast"].clip(lower=0)
    if "method" not in fc:
        fc.insert(0, "method", method)
    checks = coverage_checks(fc, len(ctx["wide"]), len(ctx["origins"]), cfg["forecast"]["horizons"])
    out_dir.mkdir(parents=True, exist_ok=True)
    fc.to_parquet(out_dir / f"{method}.parquet", index=False)
    commit, dirty = git
    record = {
        "method": method, "split": split,
        "finished_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "runtime_seconds_total": round(sum(runtimes), 3),
        "runtime_seconds_per_origin": [round(r, 3) for r in runtimes],
        "origins": [str(o.date()) for o in ctx["origins"]],
        "n_series": len(ctx["wide"]), "n_forecasts": len(fc),
        "git_commit": commit, "git_uncommitted_changes": dirty,
        "config": config_path, "config_sha256": file_sha256(config_path),
        "cohort_sha256": file_sha256(cfg["cohort"]["file"]),
        "python": platform.python_version(), "machine": platform.platform(),
        "packages": {p: metadata.version(p) for p in
                     ["pandas", "numpy", "statsmodels", "lightgbm", "joblib"]},
        "checks": checks, **(extra or {}),
    }
    (out_dir / f"{method}.json").write_text(json.dumps(record, indent=2, default=str), encoding="utf-8")
    return checks


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/core.yaml")
    parser.add_argument("--split", choices=["validation", "test"], required=True)
    parser.add_argument("--methods", nargs="+", choices=METHODS, required=True)
    parser.add_argument("--pilot", action="store_true", help="pilot products and two origins only")
    args = parser.parse_args()

    cfg = load_config(args.config)
    git = git_state()
    out_dir = Path("artifacts/forecasts") / ("pilot" if args.pilot else args.split)
    if args.split == "test":
        check_frozen(cfg)
        done = [m for m in args.methods if (out_dir / f"{m}.parquet").exists()]
        if done:
            raise SystemExit(f"Test forecasts already exist for {done}. The test block is run once; "
                             "rerun only to fix a bug, and log it in docs/experiment_log.md first.")
    need_features = any(m.startswith("lightgbm") for m in args.methods)
    ctx = load_context(cfg, args.split, args.pilot, need_features)
    all_ok = True

    for method in args.methods:
        parts, runtimes = [], []
        for origin in ctx["origins"]:
            t0 = time.perf_counter()
            parts.append(forecast_origin(method, ctx, origin))
            runtimes.append(time.perf_counter() - t0)
        fc = pd.concat(parts, ignore_index=True)
        extra = {}
        if method == "ets":
            per_fit = fc.drop_duplicates(KEY + ["origin"])
            extra = {"ets_fits": len(per_fit), "ets_fallbacks": int(per_fit["fallback"].sum()),
                     "ets_warnings": int(per_fit["n_warnings"].sum())}
        if method.startswith("lightgbm"):
            extra = {"lightgbm_setting": selected_setting(cfg)}
        checks = save_run(fc, method, args.split, out_dir, runtimes, ctx, args.config, git, extra)

        print(f"{method}: {len(fc):,} forecasts for {len(ctx['wide'])} series x "
              f"{len(ctx['origins'])} origins in {sum(runtimes):.1f}s")
        if method == "ets":
            print(f"  ETS fallbacks: {extra['ets_fallbacks']} of {extra['ets_fits']} fits; "
                  f"warnings: {extra['ets_warnings']}")
        if args.pilot:
            n_full_series = len(pd.read_csv(cfg["cohort"]["file"])) * len(cfg["data"]["stores"])
            n_full_origins = len(load_origins(cfg, args.split))
            scale = (n_full_series / len(ctx["wide"])) * (n_full_origins / len(ctx["origins"]))
            print(f"  Estimated time for all {n_full_series} series and {n_full_origins} origins: "
                  f"about {sum(runtimes) * scale / 60:.0f} min")
        for name, ok in checks.items():
            print(f"  {'PASS' if ok else 'FAIL'}  {name}")
        all_ok = all_ok and all(checks.values())

    print(f"Wrote forecasts to {out_dir}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())