"""Score saved forecasts against actual sales for one split.

Usage: python -m retail_forecast.evaluate --split validation
Reads artifacts/forecasts/<split>/*.parquet and writes reports/<split>_metrics.csv,
reports/<split>_results.md and reports/figures/<split>_weekly_mae.png/.pdf.
"""
import argparse
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from retail_forecast.config import load_config
from retail_forecast.data import KEY, load_cohort_panel
from retail_forecast.metrics import mase_scales, summarize, week_bootstrap, weekly_comparison

BASELINE = "seasonal_naive"
SIMPLE = ["seasonal_naive", "weekday_mean_4w"]
MAIN = ["seasonal_naive", "weekday_mean_4w", "ets", "lightgbm"]
NAMES = {"seasonal_naive": "Seasonal naive", "weekday_mean_4w": "Four-week weekday mean",
         "ets": "ETS", "lightgbm": "LightGBM", "lightgbm_no_calendar": "LightGBM without calendar",
         "zero_reference": "Forecast zero (reference)"}
STYLE = {"seasonal_naive": ("#8a8984", "o"), "weekday_mean_4w": ("#6250d6", "s"),
         "ets": ("#008300", "^"), "lightgbm": ("#e87ba4", "D")}
GROUPS = ["low", "mid", "high"]


def load_scored(cfg, split):
    """All saved forecasts for the split, joined to actual sales after forecasting."""
    files = sorted((Path("artifacts/forecasts") / split).glob("*.parquet"))
    ledger = pd.concat([pd.read_parquet(f)[["method"] + KEY + ["origin", "horizon", "target_date", "forecast"]]
                        for f in files], ignore_index=True)
    panel = load_cohort_panel(cfg)
    actuals = panel.rename(columns={"date": "target_date", "units": "actual"})
    df = ledger.merge(actuals, on=KEY + ["target_date"], how="left")
    scales = mase_scales(panel, pd.Timestamp(cfg["splits"]["train_end"]), cfg["metrics"]["mase_period"])
    df = df.merge(scales, on=KEY, how="left")
    # Reference only, not a method: always forecasting zero shows how much MAE can be
    # gained just by predicting no sales, which matters for intermittent products.
    zero = df[df["method"] == BASELINE].assign(method="zero_reference", forecast=0.0)
    df = pd.concat([df, zero], ignore_index=True)
    excluded = pd.to_datetime(cfg["forecast"]["excluded_target_dates"])
    df["scored"] = ~df["target_date"].isin(excluded)
    return df


def run_records(split, methods):
    records = {}
    for m in methods:
        path = Path("artifacts/forecasts") / split / f"{m}.json"
        if path.exists():
            records[m] = json.loads(path.read_text(encoding="utf-8"))
    return records


def ledger_checks(df):
    keys = KEY + ["origin", "horizon"]
    key_sets = [set(map(tuple, g[keys].to_numpy())) for _, g in df.groupby("method")]
    return {
        "every method has the same forecast targets": all(k == key_sets[0] for k in key_sets),
        "every forecast has an actual value": not df["actual"].isna().any(),
        "every series has a MASE scale": not df["scale"].isna().any(),
    }


def better_simple_baseline(split, overall):
    """The simple baseline with lower validation MAE (read from validation when scoring test)."""
    path = Path("reports/validation_metrics.csv")
    if split == "test" and path.exists():
        v = pd.read_csv(path)
        v = v[(v["slice"] == "overall") & (v["christmas"] == "excluded") & v["method"].isin(SIMPLE)]
        return v.loc[v["mae"].idxmin(), "method"]
    simple = overall[overall["method"].isin(SIMPLE)]
    return simple.loc[simple["mae"].idxmin(), "method"]


def fmt_table(frame, cols, headers):
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    for _, r in frame.iterrows():
        lines.append("| " + " | ".join(c(r) if callable(c) else str(r[c]) for c in cols) + " |")
    return lines


def plot_weekly(weekly, cfg, path):
    fig, ax = plt.subplots(figsize=(6.0, 2.3))
    for method in weekly.columns:
        color, marker = STYLE.get(method, ("#0b0b0b", "o"))
        ax.plot(weekly.index, weekly[method], color=color, marker=marker, markersize=4,
                linewidth=1.5, label=NAMES.get(method, method))
    for d in pd.to_datetime(cfg["forecast"]["excluded_target_dates"]):
        if d < weekly.index.min() or d > weekly.index.max() + pd.Timedelta(days=7):
            continue
        week = weekly.index[weekly.index <= d].max()
        ax.axvline(week, color="#c3c2b7", linewidth=1.2, zorder=0)
        ax.text(week, ax.get_ylim()[1], "Christmas week \n(Dec 25 not scored) ", va="top",
                ha="right", fontsize=6.5, color="#52514e")
    ax.set_ylabel("MAE (units)", fontsize=8)
    ax.set_xlabel("Forecast origin (Sunday)", fontsize=8)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)
    ax.grid(axis="y", color="#e4e3df", linewidth=0.6)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=len(weekly.columns),
              frameon=False, fontsize=7)
    ax.tick_params(labelsize=7)
    fig.savefig(path, dpi=200, bbox_inches="tight")
    fig.savefig(path.with_suffix(".pdf"), bbox_inches="tight")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/core.yaml")
    parser.add_argument("--split", choices=["validation", "test"], required=True)
    args = parser.parse_args()

    cfg = load_config(args.config)
    m = cfg["metrics"]
    df = load_scored(cfg, args.split)
    checks = ledger_checks(df)
    scored = df[df["scored"]]
    methods = [x for x in NAMES if x in set(df["method"])]
    records = run_records(args.split, methods)

    overall = summarize(scored, ["method"])
    overall["runtime_s"] = overall["method"].map(lambda x: records.get(x, {}).get("runtime_seconds_total"))
    overall_all_days = summarize(df, ["method"])
    by_group = summarize(scored, ["method", "group"])
    by_horizon = summarize(scored, ["method", "horizon"])
    by_store = summarize(scored, ["method", "store_id"])
    best_simple = better_simple_baseline(args.split, overall)

    def boot(subset, baseline):
        return week_bootstrap(subset, baseline, m["bootstrap_resamples"], m["bootstrap_seed"], m["interval"])

    rel = [boot(scored, BASELINE).assign(slice="overall", value="all")]
    rel += [boot(scored[scored["group"] == g], BASELINE).assign(slice="group", value=g) for g in GROUPS]
    rel += [boot(scored[scored["horizon"] == h], BASELINE).assign(slice="horizon", value=str(h))
            for h in sorted(scored["horizon"].unique())]
    rel = pd.concat(rel, ignore_index=True)
    rel_simple = pd.DataFrame()
    if best_simple != BASELINE:
        rel_simple = pd.concat(
            [boot(scored, best_simple).assign(slice="overall", value="all")]
            + [boot(scored[scored["group"] == g], best_simple).assign(slice="group", value=g)
               for g in GROUPS], ignore_index=True)
        rel_simple = rel_simple[~rel_simple["method"].isin(SIMPLE)]
    weeks, weekly = weekly_comparison(scored, BASELINE)

    main_present = [x for x in MAIN if x in methods]
    candidate = overall[overall["method"].isin(main_present)].sort_values("mae").iloc[0]["method"]

    out = pd.concat([
        overall.assign(slice="overall", value="all", christmas="excluded"),
        overall_all_days.assign(slice="overall", value="all", christmas="included"),
        by_group.rename(columns={"group": "value"}).assign(slice="group", christmas="excluded"),
        by_horizon.rename(columns={"horizon": "value"}).assign(slice="horizon", christmas="excluded"),
        by_store.rename(columns={"store_id": "value"}).assign(slice="store", christmas="excluded"),
    ], ignore_index=True)
    Path("reports").mkdir(exist_ok=True)
    out.round(4).to_csv(f"reports/{args.split}_metrics.csv", index=False)

    fig_path = Path("reports/figures") / f"{args.split}_weekly_mae.png"
    fig_path.parent.mkdir(parents=True, exist_ok=True)
    plot_weekly(weekly[main_present], cfg, fig_path)

    name = lambda r: NAMES.get(r["method"], r["method"])
    n_excl = int((~df["scored"]).sum() / df["method"].nunique())
    pct = f"{m['interval']:.0%}"
    ets = records.get("ets", {})
    lines = [
        f"# {args.split.capitalize()} results",
        "",
        f"{df['origin'].nunique()} weekly origins, {df[KEY].drop_duplicates().shape[0]} series, "
        f"horizons 1-7. Scored forecasts per method: {len(scored) // len(methods):,} "
        f"({n_excl} excluded target rows on {', '.join(cfg['forecast']['excluded_target_dates'])}).",
        "",
        "## Overall",
        "",
        *fmt_table(overall, [name, lambda r: f"{r['mae']:.4f}", lambda r: f"{r['rmse']:.4f}",
                             lambda r: f"{r['bias']:+.4f}", lambda r: f"{r['mase']:.4f}",
                             lambda r: "" if pd.isna(r["runtime_s"]) else f"{r['runtime_s']:.1f}"],
                   ["Method", "MAE", "RMSE", "Mean signed error", "MASE", "Runtime (s)"]),
        "",
        f"MASE undefined (zero scale) for {int(overall['mase_undefined'].max())} series.",
        f"Better simple baseline (validation): {NAMES[best_simple]}.",
    ]
    if ets:
        lines.append(f"ETS fallbacks: {ets['ets_fallbacks']} of {ets['ets_fits']} series-origin fits "
                     f"({ets['ets_fallbacks'] / ets['ets_fits']:.1%}); convergence and other "
                     f"warnings: {ets['ets_warnings']}.")
    if args.split == "validation":
        lines.append(f"Deployment candidate (lowest validation MAE among the main methods): "
                     f"{NAMES[candidate]}.")
    lines += [
        "",
        "Sensitivity, Christmas Day included:",
        "",
        *fmt_table(overall_all_days, [name, lambda r: f"{r['mae']:.4f}", lambda r: f"{r['bias']:+.4f}"],
                   ["Method", "MAE", "Mean signed error"]),
        "",
        f"## Improvement over seasonal naive ({pct} interval from resampling weeks)",
        "",
        "Positive means lower MAE than seasonal naive.",
        "",
        *fmt_table(rel, [lambda r: r["slice"], lambda r: r["value"], name,
                         lambda r: f"{r['improvement']:+.1f}%",
                         lambda r: f"{r['low']:+.1f}% to {r['high']:+.1f}%"],
                   ["Slice", "Value", "Method", "Improvement", f"{pct} interval"]),
        "",
    ]
    if len(rel_simple):
        lines += [
            f"## Improvement over the {NAMES[best_simple].lower()} ({pct} interval)",
            "",
            *fmt_table(rel_simple, [lambda r: r["slice"], lambda r: r["value"], name,
                                    lambda r: f"{r['improvement']:+.1f}%",
                                    lambda r: f"{r['low']:+.1f}% to {r['high']:+.1f}%"],
                       ["Slice", "Value", "Method", "Improvement", f"{pct} interval"]),
            "",
        ]
    lines += [
        "## MAE by zero-share group",
        "",
        *fmt_table(by_group, [name, "group", lambda r: f"{r['mae']:.4f}", lambda r: f"{r['bias']:+.4f}",
                              lambda r: f"{r['mase']:.4f}", "n"],
                   ["Method", "Group", "MAE", "Mean signed error", "MASE", "Forecasts"]),
        "",
        "## MAE by horizon",
        "",
        *fmt_table(by_horizon, [name, "horizon", lambda r: f"{r['mae']:.4f}", "n"],
                   ["Method", "Horizon", "MAE", "Forecasts"]),
        "",
        "## MAE by store",
        "",
        *fmt_table(by_store, [name, "store_id", lambda r: f"{r['mae']:.4f}", "n"],
                   ["Method", "Store", "MAE", "Forecasts"]),
        "",
        "## Weekly comparison with seasonal naive",
        "",
        *fmt_table(weeks, [name, lambda r: f"{r['weeks_better']} of {r['weeks']}",
                           lambda r: f"{r['diff_min']:+.4f}", lambda r: f"{r['diff_median']:+.4f}",
                           lambda r: f"{r['diff_max']:+.4f}"],
                   ["Method", "Weeks with lower MAE", "Smallest difference", "Median difference",
                    "Largest difference"]),
        "",
        f"Weekly MAE figure: `{fig_path.as_posix()}`.",
        "",
        "## Checks",
        "",
        *[f"- {'PASS' if ok else 'FAIL'}: {k}" for k, ok in checks.items()],
        "",
    ]
    report = Path("reports") / f"{args.split}_results.md"
    report.write_text("\n".join(lines), encoding="utf-8")

    for k, ok in checks.items():
        print(f"{'PASS' if ok else 'FAIL'}  {k}")
    for _, r in overall.iterrows():
        print(f"{name(r)}: MAE {r['mae']:.4f}, bias {r['bias']:+.4f}, MASE {r['mase']:.4f}")
    for _, r in rel[rel["slice"].isin(["overall", "group"])].iterrows():
        print(f"{name(r)} vs seasonal naive ({r['value']}): "
              f"{r['improvement']:+.1f}% [{r['low']:+.1f}%, {r['high']:+.1f}%]")
    for _, r in weeks.iterrows():
        print(f"{name(r)} beats seasonal naive in {r['weeks_better']} of {r['weeks']} weeks")
    if ets:
        print(f"ETS fallbacks: {ets['ets_fallbacks']} of {ets['ets_fits']}")
    if args.split == "validation":
        print(f"Deployment candidate: {NAMES[candidate]}")
    print(f"Wrote {report}, reports/{args.split}_metrics.csv and {fig_path}")
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())