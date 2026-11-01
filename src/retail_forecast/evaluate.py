"""Score saved forecasts against actual sales for one split.

Usage: python -m retail_forecast.evaluate --split validation
Reads artifacts/forecasts/<split>/*.parquet and writes reports/<split>_metrics.csv,
reports/<split>_results.md and reports/figures/<split>_weekly_mae.png/.pdf.
"""
import argparse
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
NAMES = {"seasonal_naive": "Seasonal naive", "weekday_mean_4w": "Four-week weekday mean",
         "ets": "ETS", "lightgbm": "LightGBM"}
STYLE = {"seasonal_naive": ("#8a8984", "o"), "weekday_mean_4w": ("#6250d6", "s"),
         "ets": ("#008300", "^"), "lightgbm": ("#e87ba4", "D")}
GROUPS = ["low", "mid", "high"]


def load_scored(cfg, split):
    """All saved forecasts for the split, joined to actual sales after forecasting."""
    files = sorted((Path("artifacts/forecasts") / split).glob("*.parquet"))
    ledger = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    panel = load_cohort_panel(cfg)
    actuals = panel.rename(columns={"date": "target_date", "units": "actual"})
    df = ledger.merge(actuals, on=KEY + ["target_date"], how="left")
    scales = mase_scales(panel, pd.Timestamp(cfg["splits"]["train_end"]), cfg["metrics"]["mase_period"])
    df = df.merge(scales, on=KEY, how="left")
    excluded = pd.to_datetime(cfg["forecast"]["excluded_target_dates"])
    df["scored"] = ~df["target_date"].isin(excluded)
    return df


def ledger_checks(df):
    keys = KEY + ["origin", "horizon"]
    key_sets = [set(map(tuple, g[keys].to_numpy())) for _, g in df.groupby("method")]
    return {
        "every method has the same forecast targets": all(k == key_sets[0] for k in key_sets),
        "every forecast has an actual value": not df["actual"].isna().any(),
        "every series has a MASE scale": not df["scale"].isna().any(),
    }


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

    overall = summarize(scored, ["method"])
    overall_all_days = summarize(df, ["method"])
    by_group = summarize(scored, ["method", "group"])
    by_horizon = summarize(scored, ["method", "horizon"])
    by_store = summarize(scored, ["method", "store_id"])

    def boot(subset):
        return week_bootstrap(subset, BASELINE, m["bootstrap_resamples"], m["bootstrap_seed"], m["interval"])

    rel = [boot(scored).assign(slice="overall", value="all")]
    rel += [boot(scored[scored["group"] == g]).assign(slice="group", value=g) for g in GROUPS]
    rel += [boot(scored[scored["horizon"] == h]).assign(slice="horizon", value=str(h))
            for h in sorted(scored["horizon"].unique())]
    rel = pd.concat(rel, ignore_index=True)
    weeks, weekly = weekly_comparison(scored, BASELINE)

    simple = overall[overall["method"].isin(["seasonal_naive", "weekday_mean_4w"])]
    best_simple = simple.loc[simple["mae"].idxmin(), "method"]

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
    plot_weekly(weekly[methods], cfg, fig_path)

    name = lambda r: NAMES.get(r["method"], r["method"])
    n_excl = int((~df["scored"]).sum() / df["method"].nunique())
    pct = f"{m['interval']:.0%}"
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
                             lambda r: f"{r['bias']:+.4f}", lambda r: f"{r['mase']:.4f}"],
                   ["Method", "MAE", "RMSE", "Mean signed error", "MASE"]),
        "",
        f"MASE undefined (zero scale) for {int(overall['mase_undefined'].max())} series.",
        f"Better simple baseline on this split: {NAMES[best_simple]}.",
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
        print(f"{NAMES.get(r['method'], r['method'])}: MAE {r['mae']:.4f}, bias {r['bias']:+.4f}, "
              f"MASE {r['mase']:.4f}")
    for _, r in rel[rel["slice"].isin(["overall", "group"])].iterrows():
        print(f"{NAMES.get(r['method'], r['method'])} vs seasonal naive ({r['value']}): "
              f"{r['improvement']:+.1f}% [{r['low']:+.1f}%, {r['high']:+.1f}%]")
    for _, r in weeks.iterrows():
        print(f"{NAMES.get(r['method'], r['method'])} beats seasonal naive in "
              f"{r['weeks_better']} of {r['weeks']} weeks")
    print(f"Wrote {report}, reports/{args.split}_metrics.csv and {fig_path}")
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())