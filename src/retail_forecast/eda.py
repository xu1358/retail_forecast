"""Exploratory analysis of the cohort over the training period (CP3).
 
Usage: python -m retail_forecast.eda --config configs/core.yaml
Writes figures to reports/figures/, per-series statistics to
reports/eda_series_summary.csv and a summary to docs/eda.md.
Only data up to the end of initial training is used.
"""
import argparse
import sys
from pathlib import Path
 
import matplotlib
import matplotlib.dates
 
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import acf
 
from retail_forecast.config import load_config
 
KEY = ["item_id", "store_id"]
GROUPS = ["low", "mid", "high"]
COLORS = {"low": "#2a78d6", "mid": "#eb6834", "high": "#1baf7a"}
STORE_COLORS = ["#2a78d6", "#eb6834", "#1baf7a"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"
 
plt.rcParams.update({
    "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8, "legend.fontsize": 7,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.edgecolor": MUTED,
    "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "legend.frameon": False, "savefig.dpi": 200, "savefig.bbox": "tight",
})
 
 
def load_training(cfg):
    train_end = pd.Timestamp(cfg["splits"]["train_end"])
    cohort = pd.read_csv(cfg["cohort"]["file"])
    cols = KEY + ["date", "units", "weekday", "event_name_1", "event_name_2"]
    panel = pd.read_parquet(Path(cfg["paths"]["processed_dir"]) / "daily_sales.parquet", columns=cols)
    panel["item_id"] = panel["item_id"].astype(str)
    panel["store_id"] = panel["store_id"].astype(str)
    train = panel[(panel["date"] <= train_end) & panel["item_id"].isin(cohort["item_id"])]
    train = train.merge(cohort[["item_id", "group", "example"]], on="item_id")
    return train.sort_values(KEY + ["date"]).reset_index(drop=True), cohort
 
 
def longest_zero_run(units):
    is_zero = np.concatenate([[0], (np.asarray(units) == 0).astype(int), [0]])
    edges = np.flatnonzero(np.diff(is_zero))
    return int((edges[1::2] - edges[::2]).max()) if len(edges) else 0
 
 
def series_summary(train, last_year, recent_start):
    rows = []
    for (item, store), g in last_year.groupby(KEY, sort=True):
        x = g["units"].to_numpy()
        r = acf(x, nlags=28, fft=True) if x.var() > 0 else np.full(29, np.nan)
        rows.append({
            "item_id": item, "store_id": store, "group": g["group"].iat[0],
            "mean": x.mean(), "median": np.median(x), "variance": x.var(ddof=1),
            "zero_share": (x == 0).mean(), "longest_zero_run": longest_zero_run(x),
            "recent_mean": g.loc[g["date"] >= recent_start, "units"].mean(),
            "acf_1": r[1], "acf_7": r[7], "acf_14": r[14], "acf_28": r[28],
            "acf": r,
        })
    stats = pd.DataFrame(rows)
    first_sale = (train[train["units"] > 0].groupby(KEY)["date"].min()
                  .rename("first_sale").reset_index())
    return stats.merge(first_sale, on=KEY)
 
 
def plot_aggregate(train, path):
    total = train.groupby("date")["units"].sum()
    smooth = total.rolling(28).mean()  # trailing window: each point uses only past days
    xmas = total[(total.index.month == 12) & (total.index.day == 25)]
    fig, ax = plt.subplots(figsize=(6.0, 2.3))
    ax.plot(total.index, total, color="#9ec5f4", linewidth=0.6, label="Daily total")
    ax.plot(smooth.index, smooth, color=COLORS["low"], linewidth=1.5, label="Trailing 28-day mean")
    ax.scatter(xmas.index, xmas, s=14, color=INK, zorder=3, label="Christmas Day")
    ax.set_ylabel("Units per day (150 series)")
    ax.set_ylim(bottom=0)
    ax.legend(loc="upper left", ncol=3)
    fig.savefig(path)
    fig.savefig(path.with_suffix(".pdf"))
    plt.close(fig)
 
 
def plot_weekday_store(last_year, path):
    table = (last_year.groupby(["weekday", "store_id"])["units"].mean().unstack()
             .reindex(WEEKDAYS))
    fig, ax = plt.subplots(figsize=(6.0, 2.3))
    width = 0.26
    x = np.arange(len(WEEKDAYS))
    for i, store in enumerate(table.columns):
        ax.bar(x + (i - 1) * width, table[store], width=width - 0.03,
               color=STORE_COLORS[i], label=store)
    ax.set_xticks(x, [d[:3] for d in WEEKDAYS])
    ax.set_ylabel("Mean units per series-day")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left", ncol=3)
    fig.savefig(path)
    fig.savefig(path.with_suffix(".pdf"))
    plt.close(fig)
    return table
 
 
def plot_examples(train, stats, store, path, weeks=16):
    examples = stats[(stats["store_id"] == store)
                     & stats["item_id"].isin(train.loc[train["example"], "item_id"])]
    start = train["date"].max() - pd.Timedelta(weeks=weeks) + pd.Timedelta(days=1)
    fig, axes = plt.subplots(3, 1, figsize=(6.0, 4.2), sharex=True)
    for ax, group in zip(axes, GROUPS):
        row = examples[examples["group"] == group].iloc[0]
        s = train[(train["item_id"] == row["item_id"]) & (train["store_id"] == store)
                  & (train["date"] >= start)]
        ax.bar(s["date"], s["units"], width=0.8, color=COLORS[group])
        ax.set_title(f"{group.capitalize()} zero-share group: {row['item_id']}, {store} "
                     f"({row['zero_share']:.0%} zero days in final training year)",
                     loc="left", color=INK)
        ax.set_ylabel("Units")
        ax.grid(axis="x", visible=False)
    axes[-1].xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b %d"))
    fig.tight_layout()
    fig.savefig(path)
    fig.savefig(path.with_suffix(".pdf"))
    plt.close(fig)
    return examples
 
 
def plot_acf(stats, path):
    lags = np.arange(1, 29)
    fig, ax = plt.subplots(figsize=(6.0, 2.3))
    for lag in (7, 14, 21, 28):
        ax.axvline(lag, color=GRID, linewidth=1.2, zorder=0)
    medians = {}
    for group in GROUPS:
        m = np.nanmedian(np.vstack(stats.loc[stats["group"] == group, "acf"]), axis=0)[1:]
        medians[group] = m
        ax.plot(lags, m, color=COLORS[group], linewidth=1.5, marker="o", markersize=3,
                label=f"{group} zero share")
    ax.axhline(0, color=MUTED, linewidth=0.8)
    ax.set_xticks([1, 7, 14, 21, 28])
    ax.set_xlabel("Lag (days)")
    ax.set_ylabel("Median autocorrelation")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3)
    fig.savefig(path)
    fig.savefig(path.with_suffix(".pdf"))
    plt.close(fig)
    return medians
 
 
def lowest_days(train, n=10):
    """Days with the lowest total relative to the mean of the previous 28 days."""
    daily = (train.groupby("date")
             .agg(units=("units", "sum"), weekday=("weekday", "first"),
                  event_1=("event_name_1", "first"), event_2=("event_name_2", "first")))
    # Compare with the recent level, not the raw total: early years have fewer active products.
    daily["ratio"] = daily["units"] / daily["units"].shift(1).rolling(28).mean()
    low = daily.nsmallest(n, "ratio")
    low["event"] = low[["event_1", "event_2"]].apply(
        lambda r: ", ".join(str(v) for v in r if pd.notna(v)) or "none", axis=1)
    return low[["weekday", "units", "ratio", "event"]]
 
 
def write_report(path, cfg, stats, weekday, medians, low, fig_dir, last_year_start):
    train_end = cfg["splits"]["train_end"]
    g = stats.groupby("group").agg(
        series=("item_id", "size"), mean=("mean", "mean"), median=("median", "median"),
        variance=("variance", "median"), zero_share=("zero_share", "median"),
        zero_run=("longest_zero_run", "median"), recent=("recent_mean", "mean"),
        first_sale=("first_sale", "median")).reindex(GROUPS)
    busiest, quietest = weekday.mean(axis=1).idxmax(), weekday.mean(axis=1).idxmin()
    ratio = weekday.mean(axis=1).max() / weekday.mean(axis=1).min()
    store_means = weekday.mean()
    acf_rows = [f"| {grp} | " + " | ".join(f"{medians[grp][lag - 1]:.2f}" for lag in (1, 7, 14, 28))
                + " |" for grp in GROUPS]
    lines = [
        "# Exploratory analysis of the training period",
        "",
        f"Cohort: {stats['item_id'].nunique()} products x {stats['store_id'].nunique()} stores = "
        f"{len(stats)} series. Data through {train_end} only. Per-series statistics use the final "
        f"year of training ({last_year_start.date()} to {train_end}); first-sale dates use all "
        "training data.",
        "",
        "## Sales by zero-share group",
        "",
        "| Group | Series | Mean units/day | Median units/day | Median variance | Median zero share "
        "| Median longest zero run (days) | Mean units/day, last 28 days | Median first sale |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|",
        *[f"| {grp} | {r['series']} | {r['mean']:.2f} | {r['median']:.1f} | {r['variance']:.2f} | "
          f"{r['zero_share']:.1%} | {r['zero_run']:.0f} | {r['recent']:.2f} | {r['first_sale'].date()} |"
          for grp, r in g.iterrows()],
        "",
        "## Weekday and store pattern (final training year)",
        "",
        "Mean units per series-day:",
        "",
        "| Weekday | " + " | ".join(weekday.columns) + " |",
        "|---|" + "---:|" * len(weekday.columns),
        *[f"| {day} | " + " | ".join(f"{v:.2f}" for v in weekday.loc[day]) + " |" for day in WEEKDAYS],
        "",
        f"- Busiest day: {busiest}; quietest day: {quietest}; ratio {ratio:.2f}.",
        "- Store means: " + ", ".join(f"{s} {v:.2f}" for s, v in store_means.items()) + ".",
        "",
        "## Autocorrelation (median over series in each group, final training year)",
        "",
        "| Group | Lag 1 | Lag 7 | Lag 14 | Lag 28 |",
        "|---|---:|---:|---:|---:|",
        *acf_rows,
        "",
        "## Unusually low days in training",
        "",
        "Cohort total divided by the mean of the previous 28 days; the ten lowest ratios.",
        "",
        "| Date | Weekday | Units | Ratio to previous 28 days | Calendar event |",
        "|---|---|---:|---:|---|",
        *[f"| {d.date()} | {r.weekday} | {r.units:,} | {r.ratio:.2f} | {r.event} |"
          for d, r in low.iterrows()],
        "",
        "## Figures",
        "",
        f"- `{(fig_dir / 'eda_aggregate.png').as_posix()}`: daily cohort total with a trailing "
        "28-day mean; Christmas Days marked.",
        f"- `{(fig_dir / 'eda_weekday_store.png').as_posix()}`: mean units per series-day by "
        "weekday and store.",
        f"- `{(fig_dir / 'eda_examples.png').as_posix()}`: the preselected example product from "
        "each group, last 16 training weeks.",
        f"- `{(fig_dir / 'eda_acf.png').as_posix()}`: median autocorrelation by group, lags 1-28.",
        "",
        "## Notes",
        "",
        "- I describe the training period only, so nothing here uses validation or test data.",
        "- Part of the rise in the aggregate level comes from cohort products that started "
        "selling after 2011, not only from growth in existing products.",
        "- Low-sales days that match a calendar event are only a coincidence in timing; I do "
        "not infer stockouts or promotions from these patterns.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")
    return g, busiest, quietest, ratio
 
 
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/core.yaml")
    args = parser.parse_args()
 
    cfg = load_config(args.config)
    train_end = pd.Timestamp(cfg["splits"]["train_end"])
    train, cohort = load_training(cfg)
    last_year_start = train_end - pd.Timedelta(days=364)
    last_year = train[train["date"] >= last_year_start]
 
    stats = series_summary(train, last_year, train_end - pd.Timedelta(days=27))
    fig_dir = Path("reports/figures")
    fig_dir.mkdir(parents=True, exist_ok=True)
    plot_aggregate(train, fig_dir / "eda_aggregate.png")
    weekday = plot_weekday_store(last_year, fig_dir / "eda_weekday_store.png")
    plot_examples(train, stats, cfg["data"]["stores"][0], fig_dir / "eda_examples.png")
    medians = plot_acf(stats, fig_dir / "eda_acf.png")
    low = lowest_days(train)
 
    out = stats.drop(columns="acf")
    num = out.select_dtypes("number").columns
    out[num] = out[num].round(4)
    out.to_csv("reports/eda_series_summary.csv", index=False)
    report = Path(cfg["paths"]["docs_dir"]) / "eda.md"
    g, busiest, quietest, ratio = write_report(report, cfg, stats, weekday, medians, low,
                                               fig_dir, last_year_start)
 
    print(f"{len(stats)} series, training data through {train_end.date()}")
    for grp, r in g.iterrows():
        print(f"{grp}: mean {r['mean']:.2f} units/day, median zero share {r['zero_share']:.1%}, "
              f"median longest zero run {r['zero_run']:.0f} days, "
              f"lag-7 autocorrelation {medians[grp][6]:.2f}")
    print(f"Busiest day {busiest}, quietest {quietest} (ratio {ratio:.2f})")
    print("Store means: " + ", ".join(f"{s} {v:.2f}" for s, v in weekday.mean().items()))
    print("Unusually low days: " + "; ".join(f"{d.date()} {r.ratio:.2f} ({r.event})"
                                           for d, r in low.head(5).iterrows()))
    print(f"Wrote 4 figures to {fig_dir}, reports/eda_series_summary.csv and {report}")
    return 0
 
 
if __name__ == "__main__":
    sys.exit(main())