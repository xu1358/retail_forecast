"""Sensitivity checks on the saved forecasts (added after early-draft feedback).
 
Usage: python -m retail_forecast.sensitivity --config configs/frozen.yaml --split test
1. Splits each method's MAE, and its gain over seasonal naive, into the part from
   zero-sales days and the part from positive-sales days (paired on the same targets).
2. Recomputes the 90% intervals by resampling blocks of 2 and 3 adjacent weeks
   (all series in a week stay together) and compares them with single-week resampling.
3. Counts in how many weeks each method beats seasonal naive in each zero-share group.
Writes reports/<split>_sensitivity.md, three CSV tables and
reports/figures/<split>_zero_positive.png/.pdf. Uses saved forecasts only; no model is refit.
"""
import argparse
import sys
from pathlib import Path
 
import matplotlib
 
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
 
from retail_forecast.config import load_config
from retail_forecast.evaluate import NAMES, STYLE, load_scored
from retail_forecast.metrics import week_bootstrap
 
BASELINE = "seasonal_naive"
METHODS = ["weekday_mean_4w", "ets", "lightgbm", "zero_reference"]
PLOTTED = ["weekday_mean_4w", "ets", "lightgbm"]
GROUPS = ["low", "mid", "high"]
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"
 
 
def week_sums(scored):
    """Summed absolute error per week and method, on zero-sales days, positive-sales days and all days."""
    d = scored.assign(abs_err=(scored["forecast"] - scored["actual"]).abs(),
                      day=np.where(scored["actual"] > 0, "positive", "zero"))
    by_day = d.pivot_table(index="origin", columns=["method", "day"], values="abs_err",
                           aggfunc="sum", fill_value=0.0)
    weeks = by_day.index
    out = {}
    for m in [BASELINE] + METHODS:
        zero = by_day[(m, "zero")].to_numpy() if (m, "zero") in by_day else np.zeros(len(weeks))
        pos = by_day[(m, "positive")].to_numpy() if (m, "positive") in by_day else np.zeros(len(weeks))
        out[m] = {"zero": zero, "positive": pos, "all": zero + pos}
    return weeks, out
 
 
def block_indices(n_weeks, block, n_resamples, seed):
    """Week indices for a moving-block bootstrap: blocks of `block` adjacent weeks,
    joined and cut to `n_weeks`. With block = 1 this is plain week resampling."""
    rng = np.random.default_rng(seed)
    n_blocks = -(-n_weeks // block)
    starts = rng.integers(0, n_weeks - block + 1, size=(n_resamples, n_blocks))
    return (starts[:, :, None] + np.arange(block)).reshape(n_resamples, -1)[:, :n_weeks]
 
 
def gain(sums, m, idx=None, part="all"):
    """Reduction in MAE vs seasonal naive (%), or the share of it from one kind of day
    (percentage points of the seasonal naive MAE). Pairs are the same weeks and targets."""
    base, model = sums[BASELINE], sums[m]
    if idx is None:
        return 100 * (base[part].sum() - model[part].sum()) / base["all"].sum()
    return 100 * (base[part][idx].sum(axis=1) - model[part][idx].sum(axis=1)) / base["all"][idx].sum(axis=1)
 
 
def decomposition(scored, cfg):
    m = cfg["metrics"]
    tail = 100 * (1 - m["interval"]) / 2
    rows = []
    for group in ["all"] + GROUPS:
        g = scored if group == "all" else scored[scored["group"] == group]
        weeks, sums = week_sums(g)
        idx = block_indices(len(weeks), 1, m["bootstrap_resamples"], m["bootstrap_seed"])
        for method in [BASELINE] + METHODS:
            d = g[g["method"] == method]
            zero_day = d["actual"] == 0
            err = (d["forecast"] - d["actual"]).abs()
            row = {"group": group, "method": method, "forecasts": len(d),
                   "zero_day_share": 100 * zero_day.mean(),
                   "mae": err.mean(),
                   "mae_from_zero_days": err[zero_day].sum() / len(d),
                   "mae_from_positive_days": err[~zero_day].sum() / len(d),
                   "exact_on_zero_days": 100 * (d.loc[zero_day, "forecast"] == 0).mean(),
                   "mean_forecast_zero_days": d.loc[zero_day, "forecast"].mean()}
            if method != BASELINE:
                row["gain"] = gain(sums, method)
                for part in ["zero", "positive"]:
                    lo, hi = np.percentile(gain(sums, method, idx, part), [tail, 100 - tail])
                    row[f"gain_from_{part}_days"] = gain(sums, method, part=part)
                    row[f"gain_from_{part}_low"], row[f"gain_from_{part}_high"] = lo, hi
            rows.append(row)
    return pd.DataFrame(rows)
 
 
def block_intervals(scored, cfg, blocks):
    """Gain vs seasonal naive with intervals for each block length, overall, by group,
    and for the high-minus-low difference in gain (same resampled weeks for both groups)."""
    m = cfg["metrics"]
    tail = 100 * (1 - m["interval"]) / 2
    slices = {"all": scored, **{g: scored[scored["group"] == g] for g in GROUPS}}
    sums = {}
    for name, d in slices.items():
        weeks, sums[name] = week_sums(d)
    rows = []
    for block in [1] + blocks:
        idx = block_indices(len(weeks), block, m["bootstrap_resamples"], m["bootstrap_seed"])
        for method in METHODS:
            draws = {name: gain(s, method, idx) for name, s in sums.items()}
            draws["high minus low"] = draws["high"] - draws["low"]
            for name, values in draws.items():
                estimate = (gain(sums["high"], method) - gain(sums["low"], method)
                            if name == "high minus low" else gain(sums[name], method))
                lo, hi = np.percentile(values, [tail, 100 - tail])
                rows.append({"slice": name, "method": method, "block_weeks": block,
                             "gain": estimate, "low": lo, "high": hi})
    return pd.DataFrame(rows)
 
 
def weekly_by_group(scored):
    rows = []
    for group in ["all"] + GROUPS:
        g = scored if group == "all" else scored[scored["group"] == group]
        weeks, sums = week_sums(g)
        for method in METHODS:
            weekly = 100 * (1 - sums[method]["all"] / sums[BASELINE]["all"])
            rows.append({"group": group, "method": method, "weeks": len(weeks),
                         "weeks_better": int((weekly > 0).sum()), "weekly_gain_min": weekly.min(),
                         "weekly_gain_median": np.median(weekly), "weekly_gain_max": weekly.max()})
    return pd.DataFrame(rows)
 
 
def check_against_week_bootstrap(scored, cfg, blocks_table):
    """Block length 1 must reproduce the intervals in the results report."""
    m = cfg["metrics"]
    worst = 0.0
    for group in ["all"] + GROUPS:
        g = scored if group == "all" else scored[scored["group"] == group]
        ref = week_bootstrap(g, BASELINE, m["bootstrap_resamples"], m["bootstrap_seed"],
                             m["interval"]).set_index("method")
        mine = blocks_table[(blocks_table["slice"] == group) & (blocks_table["block_weeks"] == 1)]
        for _, r in mine.iterrows():
            if r["method"] in ref.index:
                worst = max(worst, abs(r["low"] - ref.loc[r["method"], "low"]),
                            abs(r["high"] - ref.loc[r["method"], "high"]))
    return worst
 
 
def plot_decomposition(dec, path):
    fig, axes = plt.subplots(1, 2, figsize=(6.4, 2.5), sharey=True)
    width = 0.26
    for ax, part, title in zip(axes, ["zero", "positive"],
                               ["(a) From zero-sales days", "(b) From positive-sales days"]):
        for i, method in enumerate(PLOTTED):
            r = dec[dec["method"] == method].set_index("group").reindex(GROUPS)
            v = r[f"gain_from_{part}_days"]
            x = np.arange(len(GROUPS)) + (i - 1) * width
            ax.bar(x, v, width - 0.03, color=STYLE[method][0], label=NAMES[method],
                   yerr=[v - r[f"gain_from_{part}_low"], r[f"gain_from_{part}_high"] - v],
                   error_kw={"ecolor": INK, "elinewidth": 0.8, "capsize": 2})
            for xi, val, lo, hi in zip(x, v, r[f"gain_from_{part}_low"], r[f"gain_from_{part}_high"]):
                y, va = (hi + 0.6, "bottom") if val >= 0 else (lo - 0.6, "top")
                label = "0.0" if abs(val) < 0.05 else f"{val:.1f}"
                ax.text(xi, y, label, ha="center", va=va, fontsize=6, color=INK)
        ax.axhline(0, color=MUTED, linewidth=0.8)
        ax.set_xticks(range(len(GROUPS)), ["Low", "Mid", "High"])
        ax.set_xlabel("Zero-share group")
        ax.set_title(title, loc="left")
        ax.grid(axis="y", color=GRID, linewidth=0.6)
        ax.set_axisbelow(True)
        for side in ["top", "right"]:
            ax.spines[side].set_visible(False)
    axes[0].set_ylabel("MAE reduction vs seasonal naive\n(percentage points)")
    lo, hi = axes[0].get_ylim()
    axes[0].set_ylim(lo - 1.5, hi + 1.5)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", bbox_to_anchor=(0.5, 0.98),
               ncol=3, frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=200, bbox_inches="tight")
    fig.savefig(path.with_suffix(".pdf"), bbox_inches="tight")
    plt.close(fig)
 
 
def write_report(path, split, dec, blocks, weekly, blocks_used, worst):
    name = lambda m: NAMES.get(m, m)
    lines = [f"# Sensitivity checks ({split})", "",
             "Added after the early-draft feedback, using the saved forecasts only. No model was "
             "refit and no choice was changed.", "",
             "## MAE from zero-sales and positive-sales days", "",
             "Gain = reduction in MAE vs seasonal naive (%). The two parts are in percentage points of "
             "the seasonal naive MAE and add up to the gain. 90% intervals from resampling weeks.", "",
             "| Group | Method | Zero days | MAE | from zero days | from positive days | Exact on zero days "
             "| Gain | from zero days | from positive days |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for _, r in dec.iterrows():
        g = "" if r["method"] == BASELINE else f"{r['gain']:+.1f}%"
        z = "" if r["method"] == BASELINE else \
            f"{r['gain_from_zero_days']:+.1f} ({r['gain_from_zero_low']:+.1f} to {r['gain_from_zero_high']:+.1f})"
        p = "" if r["method"] == BASELINE else \
            f"{r['gain_from_positive_days']:+.1f} ({r['gain_from_positive_low']:+.1f} to {r['gain_from_positive_high']:+.1f})"
        lines.append(f"| {r['group']} | {name(r['method'])} | {r['zero_day_share']:.1f}% | {r['mae']:.4f} "
                     f"| {r['mae_from_zero_days']:.4f} | {r['mae_from_positive_days']:.4f} "
                     f"| {r['exact_on_zero_days']:.1f}% | {g} | {z} | {p} |")
    header = " | ".join(["1 week (as in results)"] + [f"{b}-week blocks" for b in blocks_used])
    lines += ["", "## Intervals from resampling blocks of adjacent weeks", "",
              "Gain vs seasonal naive (%) with 90% intervals. 'high minus low' is the difference in gain "
              "between the high and low zero-share groups.", "",
              f"| Slice | Method | Gain | {header} |",
              "|---|---|---|" + "---|" * (len(blocks_used) + 1)]
    for (sl, method), d in blocks.groupby(["slice", "method"], sort=False):
        cells = [f"{r['low']:+.1f} to {r['high']:+.1f}" for _, r in d.sort_values("block_weeks").iterrows()]
        lines.append(f"| {sl} | {name(method)} | {d['gain'].iloc[0]:+.1f} | " + " | ".join(cells) + " |")
    lines += ["", f"Check: 1-week resampling here matches the results report to within {worst:.2f} "
              "percentage points.", "",
              "## Weeks with lower MAE than seasonal naive", "",
              "| Group | Method | Weeks better | Weekly gain: min | median | max |",
              "|---|---|---|---|---|---|"]
    for _, r in weekly.iterrows():
        lines.append(f"| {r['group']} | {name(r['method'])} | {r['weeks_better']} of {r['weeks']} "
                     f"| {r['weekly_gain_min']:+.1f}% | {r['weekly_gain_median']:+.1f}% "
                     f"| {r['weekly_gain_max']:+.1f}% |")
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")
 
 
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/frozen.yaml")
    parser.add_argument("--split", choices=["validation", "test"], default="test")
    parser.add_argument("--blocks", type=int, nargs="+", default=[2, 3])
    args = parser.parse_args()
 
    cfg = load_config(args.config)
    df = load_scored(cfg, args.split)
    scored = df[df["scored"] & df["method"].isin([BASELINE] + METHODS)]
 
    dec = decomposition(scored, cfg)
    blocks = block_intervals(scored, cfg, args.blocks)
    weekly = weekly_by_group(scored)
    worst = check_against_week_bootstrap(scored, cfg, blocks)
 
    Path("reports/figures").mkdir(parents=True, exist_ok=True)
    dec.round(4).to_csv(f"reports/{args.split}_zero_positive.csv", index=False)
    blocks.round(4).to_csv(f"reports/{args.split}_block_bootstrap.csv", index=False)
    weekly.round(4).to_csv(f"reports/{args.split}_weekly_by_group.csv", index=False)
    plot_decomposition(dec[dec["group"] != "all"], Path(f"reports/figures/{args.split}_zero_positive.png"))
    write_report(f"reports/{args.split}_sensitivity.md", args.split, dec, blocks, weekly, args.blocks, worst)
 
    parts_add_up = bool(np.allclose(
        dec["mae"], dec["mae_from_zero_days"] + dec["mae_from_positive_days"])
        and np.allclose(dec["gain"].dropna(), (dec["gain_from_zero_days"] + dec["gain_from_positive_days"]).dropna()))
    print(f"{'PASS' if parts_add_up else 'FAIL'}  zero-day and positive-day parts add up to MAE and gain")
    print(f"{'PASS' if worst < 0.05 else 'FAIL'}  1-week resampling matches the results report "
          f"(largest difference {worst:.3f} points)")
    for group in GROUPS:
        r = dec[(dec["group"] == group)].set_index("method")
        print(f"{group}: " + "; ".join(
            f"{NAMES[m]} {r.loc[m, 'gain']:+.1f}% = {r.loc[m, 'gain_from_zero_days']:+.1f} (zero days) "
            f"{r.loc[m, 'gain_from_positive_days']:+.1f} (positive days)" for m in PLOTTED))
    hl = blocks[blocks["slice"] == "high minus low"]
    for method in ["ets", "lightgbm"]:
        d = hl[hl["method"] == method].set_index("block_weeks")
        print(f"{NAMES[method]} high minus low: {d['gain'].iloc[0]:+.1f} points; 90% intervals "
              + ", ".join(f"{b}-week {d.loc[b, 'low']:+.1f} to {d.loc[b, 'high']:+.1f}" for b in d.index))
    print(f"Wrote reports/{args.split}_sensitivity.md, three CSV tables and "
          f"reports/figures/{args.split}_zero_positive.png/.pdf")
    return 0 if parts_add_up and worst < 0.05 else 1
 
 
if __name__ == "__main__":
    sys.exit(main())