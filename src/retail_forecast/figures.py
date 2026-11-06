"""Paper figures from the test results (CP10).

Usage: python -m retail_forecast.figures --config configs/frozen.yaml
Writes reports/figures/key_figure, bias_by_group and test_examples (.png and .pdf)
and reports/bias_by_group.csv.
"""
import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from retail_forecast.config import load_config
from retail_forecast.evaluate import NAMES, STYLE, load_scored
from retail_forecast.metrics import week_bootstrap

GROUPS = ["low", "mid", "high"]
COMPARED = ["weekday_mean_4w", "ets", "lightgbm"]
WITH_BASELINE = ["seasonal_naive"] + COMPARED
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]  # origins are Sundays: horizon 1 = Monday
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"

plt.rcParams.update({
    "font.size": 7, "axes.titlesize": 7.5, "axes.labelsize": 7, "legend.fontsize": 7,
    "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "axes.edgecolor": MUTED,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
    "axes.spines.right": False, "legend.frameon": False,
})


def save(fig, path):
    fig.savefig(path, dpi=200, bbox_inches="tight")
    fig.savefig(path.with_suffix(".pdf"), bbox_inches="tight")
    plt.close(fig)


def improvements(scored, cfg, column, values):
    m = cfg["metrics"]
    return {v: week_bootstrap(scored[scored[column] == v], "seasonal_naive", m["bootstrap_resamples"],
                              m["bootstrap_seed"], m["interval"]).set_index("method")
            for v in values}


def plot_key_figure(scored, cfg, path):
    by_group = improvements(scored, cfg, "group", GROUPS)
    by_horizon = improvements(scored, cfg, "horizon", range(1, 8))
    fig, (left, right) = plt.subplots(1, 2, figsize=(6.4, 2.5), gridspec_kw={"width_ratios": [1, 1.3]})
    width = 0.26
    for i, method in enumerate(COMPARED):
        color, marker = STYLE[method]
        r = pd.DataFrame([by_group[g].loc[method] for g in GROUPS])
        x = np.arange(len(GROUPS)) + (i - 1) * width
        err = [r["improvement"] - r["low"], r["high"] - r["improvement"]]
        left.bar(x, r["improvement"], width - 0.03, color=color, label=NAMES[method],
                 yerr=err, error_kw={"ecolor": INK, "elinewidth": 0.8, "capsize": 2})
        for xi, v, top in zip(x, r["improvement"], r["high"]):
            left.text(xi, top + 0.6, f"{v:.0f}", ha="center", va="bottom", fontsize=6, color=INK)

        h = pd.DataFrame([by_horizon[k].loc[method] for k in range(1, 8)])
        xh = np.arange(1, 8) + (i - 1) * 0.15
        right.errorbar(xh, h["improvement"], yerr=[h["improvement"] - h["low"], h["high"] - h["improvement"]],
                       color=color, marker=marker, markersize=3.5, linewidth=1.2, elinewidth=0.8, capsize=1.5)
    left.set_xticks(range(len(GROUPS)), ["Low", "Mid", "High"])
    left.set_xlabel("Zero-share group")
    left.set_ylabel("MAE reduction vs seasonal naive (%)")
    left.set_title("(a) By zero-share group", loc="left")
    right.set_xticks(range(1, 8), [f"{k}\n{d}" for k, d in zip(range(1, 8), WEEKDAYS)])
    right.set_xlabel("Horizon (days) and target weekday")
    right.set_title("(b) By horizon", loc="left")
    for ax in (left, right):
        ax.grid(axis="y", color=GRID, linewidth=0.6)
        ax.set_axisbelow(True)
        ax.set_ylim(min(ax.get_ylim()[0], 0), max(ax.get_ylim()[1], 35))
        ax.axhline(0, color=MUTED, linewidth=0.8)
    fig.legend(*left.get_legend_handles_labels(), loc="lower center", bbox_to_anchor=(0.5, 0.98), ncol=3)
    fig.tight_layout()
    save(fig, path)
    return by_group


def bias_table(scored, cfg):
    """Bias as a share of sales, sum(forecast - actual) / sum(actual), with week-resampling intervals."""
    m = cfg["metrics"]
    rng = np.random.default_rng(m["bootstrap_seed"])
    weeks = np.sort(scored["origin"].unique())
    idx = rng.integers(0, len(weeks), size=(m["bootstrap_resamples"], len(weeks)))
    tail = 100 * (1 - m["interval"]) / 2
    rows = []
    for group in GROUPS:
        for method in WITH_BASELINE:
            d = scored[(scored["group"] == group) & (scored["method"] == method)]
            w = d.assign(err=d["forecast"] - d["actual"]).groupby("origin")[["err", "actual"]].sum().reindex(weeks)
            err, act = w["err"].to_numpy(), w["actual"].to_numpy()
            resampled = 100 * err[idx].sum(axis=1) / act[idx].sum(axis=1)
            lo, hi = np.percentile(resampled, [tail, 100 - tail])
            rows.append({"group": group, "method": method,
                         "bias_pct": 100 * err.sum() / act.sum(), "low": lo, "high": hi})
    return pd.DataFrame(rows)


def plot_bias(table, path):
    fig, ax = plt.subplots(figsize=(6.0, 2.3))
    width = 0.2
    for i, method in enumerate(WITH_BASELINE):
        color, _ = STYLE[method]
        r = table[table["method"] == method].set_index("group").reindex(GROUPS)
        x = np.arange(len(GROUPS)) + (i - 1.5) * width
        ax.bar(x, r["bias_pct"], width - 0.03, color=color, label=NAMES[method],
               yerr=[r["bias_pct"] - r["low"], r["high"] - r["bias_pct"]],
               error_kw={"ecolor": INK, "elinewidth": 0.8, "capsize": 2})
        for xi, v, lo in zip(x, r["bias_pct"], r["low"]):
            label = f"{v:.0f}".replace("-0", "0") if abs(v) < 0.5 else f"{v:.0f}"
            ax.text(xi, min(v, lo) - 1.2, label, ha="center", va="top", fontsize=6, color=INK)
    ax.axhline(0, color=MUTED, linewidth=0.8)
    ax.set_xticks(range(len(GROUPS)), ["Low", "Mid", "High"])
    ax.set_xlabel("Zero-share group")
    ax.set_ylabel("Forecast bias (% of actual sales)")
    ax.set_ylim(min(ax.get_ylim()[0], table["low"].min() - 6), max(5, table["high"].max() + 3))
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=4)
    save(fig, path)


def plot_examples(scored, cfg, path):
    cohort = pd.read_csv(cfg["cohort"]["file"])
    store = cfg["data"]["stores"][0]  # the example products were chosen by their volume in this store
    examples = cohort[cohort["example"]].set_index("group").reindex(GROUPS)["item_id"]
    fig, axes = plt.subplots(3, 1, figsize=(6.0, 4.6), sharex=True)
    for ax, group in zip(axes, GROUPS):
        item = examples[group]
        d = scored[(scored["item_id"] == item) & (scored["store_id"] == store)]
        actual = d[d["method"] == "seasonal_naive"].sort_values("target_date")
        ax.bar(actual["target_date"], actual["actual"], width=0.8, color="#d6d5cf", label="Actual sales")
        for method in ["ets", "lightgbm"]:
            f = d[d["method"] == method].sort_values("target_date")
            color, _ = STYLE[method]
            ax.plot(f["target_date"], f["forecast"], color=color, linewidth=1.2, label=NAMES[method])
        ax.set_title(f"{group.capitalize()} zero-share group: {item}, {store}", loc="left", color=INK)
        ax.set_ylabel("Units")
        ax.grid(axis="y", color=GRID, linewidth=0.6)
        ax.set_axisbelow(True)
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    axes[0].legend(loc="lower center", bbox_to_anchor=(0.5, 1.15), ncol=3)
    fig.tight_layout()
    save(fig, path)
    return examples


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/frozen.yaml")
    args = parser.parse_args()

    cfg = load_config(args.config)
    df = load_scored(cfg, "test")
    scored = df[df["scored"]]
    fig_dir = Path("reports/figures")
    fig_dir.mkdir(parents=True, exist_ok=True)

    by_group = plot_key_figure(scored, cfg, fig_dir / "key_figure.png")
    bias = bias_table(scored, cfg)
    bias.round(2).to_csv("reports/bias_by_group.csv", index=False)
    plot_bias(bias, fig_dir / "bias_by_group.png")
    examples = plot_examples(scored, cfg, fig_dir / "test_examples.png")

    for group in GROUPS:
        print(f"{group}: " + ", ".join(f"{NAMES[m]} {by_group[group].loc[m, 'improvement']:+.1f}%"
                                       for m in COMPARED))
    for _, r in bias[bias["method"] == "lightgbm"].iterrows():
        print(f"LightGBM bias, {r['group']} group: {r['bias_pct']:+.1f}% of sales "
              f"[{r['low']:+.1f}%, {r['high']:+.1f}%]")
    print("Example products: " + ", ".join(f"{g} {i}" for g, i in examples.items()))
    print(f"Wrote key_figure, bias_by_group and test_examples (.png and .pdf) to {fig_dir}, "
          "and reports/bias_by_group.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())