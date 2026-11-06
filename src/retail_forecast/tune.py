"""Choose the LightGBM settings on the validation weeks (CP8).

Usage: python -m retail_forecast.tune --config configs/core.yaml [--pilot]
Fits every grid setting at every validation origin, scores each setting on validation
(excluded dates not scored), applies the selection rule from the protocol and writes:
  reports/lightgbm_grid.csv               validation MAE and fit time for every setting
  configs/lightgbm_selected.yaml          the chosen setting
  artifacts/forecasts/validation_grid/    forecasts for every setting
  artifacts/forecasts/validation/lightgbm.parquet   forecasts of the chosen setting
With --pilot, it only times the grid on the pilot products and two origins.
"""
import argparse
import sys
import time
from datetime import date
from itertools import product
from pathlib import Path

import pandas as pd
import yaml

from retail_forecast.backtest import SELECTED_FILE, git_state, load_context, save_run
from retail_forecast.config import load_config
from retail_forecast.data import KEY, load_origins
from retail_forecast.features import FEATURES
from retail_forecast.models import lightgbm_forecast


def tag(nl, mcs, n):
    return f"lgb_leaves{nl}_minleaf{mcs}_trees{n}"


def validation_mae(fc, panel, excluded):
    actual = panel.rename(columns={"date": "target_date", "units": "actual"})[KEY + ["target_date", "actual"]]
    df = fc.merge(actual, on=KEY + ["target_date"], how="left")
    df = df[~df["target_date"].isin(excluded)]
    return (df["forecast"].clip(lower=0) - df["actual"]).abs().mean()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/core.yaml")
    parser.add_argument("--pilot", action="store_true", help="time the grid on the pilot only")
    args = parser.parse_args()

    cfg = load_config(args.config)
    git = git_state()
    base = cfg["models"]["lightgbm"]
    grid = base["grid"]
    trees = sorted(grid["n_estimators"])
    pairs = list(product(grid["num_leaves"], grid["min_child_samples"]))
    ctx = load_context(cfg, "validation", args.pilot, need_features=True)

    forecasts = {tag(nl, mcs, n): [] for nl, mcs in pairs for n in trees}
    seconds = {t: 0.0 for t in forecasts}
    start = time.perf_counter()
    for i, origin in enumerate(ctx["origins"], 1):
        for nl, mcs in pairs:
            setting = {"num_leaves": nl, "min_child_samples": mcs}
            out, secs = lightgbm_forecast(ctx["features"], origin, base, setting, FEATURES, trees)
            for n in trees:
                forecasts[tag(nl, mcs, n)].append(out[n])
                seconds[tag(nl, mcs, n)] += secs[n]
        print(f"origin {i}/{len(ctx['origins'])} ({origin.date()}) done, "
              f"{(time.perf_counter() - start) / 60:.1f} min so far")

    if args.pilot:
        n_full_series = len(pd.read_csv(cfg["cohort"]["file"])) * len(cfg["data"]["stores"])
        n_full_origins = len(load_origins(cfg, "validation"))
        scale = (n_full_series / len(ctx["wide"])) * (n_full_origins / len(ctx["origins"]))
        elapsed = time.perf_counter() - start
        print(f"Pilot: {len(pairs)} fits per origin, {elapsed:.0f}s for {len(ctx['origins'])} origins.")
        print(f"Estimated time for the full grid ({n_full_series} series, {n_full_origins} origins): "
              f"about {elapsed * scale / 60:.0f} min")
        return 0

    excluded = pd.to_datetime(cfg["forecast"]["excluded_target_dates"])
    grid_dir = Path("artifacts/forecasts/validation_grid")
    rows = []
    for t, parts in forecasts.items():
        fc = pd.concat(parts, ignore_index=True)
        fc.insert(0, "method", t)
        grid_dir.mkdir(parents=True, exist_ok=True)
        fc.to_parquet(grid_dir / f"{t}.parquet", index=False)
        nl, mcs, n = (int(x) for x in t.replace("lgb_leaves", "").replace("minleaf", "")
                      .replace("trees", "").split("_"))
        rows.append({"setting": t, "num_leaves": nl, "min_child_samples": mcs, "n_estimators": n,
                     "validation_mae": validation_mae(fc, ctx["panel"], excluded),
                     "fit_seconds": seconds[t]})
    table = pd.DataFrame(rows).sort_values("validation_mae").reset_index(drop=True)

    # Selection rule: lowest validation MAE; within the tolerance of the best, take the fastest.
    # "Fastest" is the smallest model (trees x leaves), not measured time, which varies between
    # runs and would make the choice irreproducible. Ties go to the lower MAE.
    best = table["validation_mae"].min()
    table["within_tolerance"] = table["validation_mae"] <= best * (1 + base["selection_tolerance"])
    table["model_size"] = table["n_estimators"] * table["num_leaves"]
    chosen = table[table["within_tolerance"]].sort_values(["model_size", "validation_mae"]).iloc[0]
    table["selected"] = table["setting"] == chosen["setting"]
    Path("reports").mkdir(exist_ok=True)
    table.round(6).to_csv("reports/lightgbm_grid.csv", index=False)

    setting = {"num_leaves": int(chosen["num_leaves"]),
               "min_child_samples": int(chosen["min_child_samples"]),
               "n_estimators": int(chosen["n_estimators"])}
    SELECTED_FILE.write_text(yaml.safe_dump({
        "setting": setting,
        "chosen_on": str(date.today()),
        "validation_mae": round(float(chosen["validation_mae"]), 6),
        "best_validation_mae": round(float(best), 6),
        "rule": f"lowest validation MAE; within {base['selection_tolerance']:.0%} of the best, "
                "the smallest model (trees x leaves), then the lower MAE",
    }, sort_keys=False), encoding="utf-8")

    chosen_fc = pd.read_parquet(grid_dir / f"{chosen['setting']}.parquet").assign(method="lightgbm")
    runtimes = [float(chosen["fit_seconds"]) / len(ctx["origins"])] * len(ctx["origins"])
    checks = save_run(chosen_fc, "lightgbm", "validation", Path("artifacts/forecasts/validation"),
                      runtimes, ctx, args.config, git, {"lightgbm_setting": setting})

    print(table[["setting", "validation_mae", "fit_seconds", "model_size", "within_tolerance", "selected"]]
          .to_string(index=False))
    print(f"Selected: {chosen['setting']} (validation MAE {chosen['validation_mae']:.4f}; "
          f"best {best:.4f})")
    for name, ok in checks.items():
        print(f"  {'PASS' if ok else 'FAIL'}  {name}")
    print(f"Wrote reports/lightgbm_grid.csv, {SELECTED_FILE} and artifacts/forecasts/validation/lightgbm.parquet")
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())