"""Weekly forecast origins and target dates for validation and test (CP4).
 
Usage: python -m retail_forecast.splits --config configs/core.yaml
Writes configs/origins.csv and reports/figures/split_timeline.png/.pdf.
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
 
SPLITS = ["validation", "test"]
COLORS = {"training": "#c3c2b7", "validation": "#2a78d6", "test": "#eb6834"}
INK, MUTED = "#0b0b0b", "#52514e"
 
 
def make_origins(cfg):
    """One row per forecast origin: split, origin date and its target week."""
    f = cfg["forecast"]
    rows = []
    for split in SPLITS:
        first, last = (pd.Timestamp(d) for d in f[f"{split}_origins"])
        for origin in pd.date_range(first, last, freq="7D"):
            rows.append({"split": split, "origin": origin,
                         "first_target": origin + pd.Timedelta(days=min(f["horizons"])),
                         "last_target": origin + pd.Timedelta(days=max(f["horizons"]))})
    return pd.DataFrame(rows)
 
 
def target_dates(origins, horizons):
    """Expand origins to one row per origin and horizon."""
    rows = [{"split": o.split, "origin": o.origin, "horizon": h,
             "target_date": o.origin + pd.Timedelta(days=h)}
            for o in origins.itertuples() for h in horizons]
    return pd.DataFrame(rows)
 
 
def check_origins(origins, targets, cfg, calendar):
    s = cfg["splits"]
    train_end, val_end, test_end = (pd.Timestamp(s[k]) for k in
                                    ["train_end", "validation_end", "test_end"])
    weekday = calendar.set_index("date")["weekday"]
    day_id = calendar.set_index("date")["d"]
    val = targets[targets["split"] == "validation"]["target_date"]
    test = targets[targets["split"] == "test"]["target_date"]
    expected_val = pd.date_range(train_end + pd.Timedelta(days=1), val_end)
    expected_test = pd.date_range(val_end + pd.Timedelta(days=1), test_end)
    excluded = pd.to_datetime(cfg["forecast"]["excluded_target_dates"])
    return {
        "12 validation and 12 test origins":
            (origins["split"] == "validation").sum() == 12 and (origins["split"] == "test").sum() == 12,
        "every origin is a Sunday in the calendar":
            bool((weekday.reindex(origins["origin"]) == cfg["forecast"]["origin_weekday"]).all()),
        "first validation origin is the end of training": origins["origin"].iloc[0] == train_end,
        "first test origin is the end of validation":
            origins.loc[origins["split"] == "test", "origin"].iloc[0] == val_end,
        "no target date is used twice": targets["target_date"].is_unique,
        "validation targets cover every day after training to the end of validation":
            val.sort_values().reset_index(drop=True).equals(pd.Series(expected_val)),
        "test targets cover every day after validation to the end of test":
            test.sort_values().reset_index(drop=True).equals(pd.Series(expected_test)),
        f"validation targets are {day_id[expected_val[0]]} to {day_id[expected_val[-1]]}":
            (day_id[expected_val[0]], day_id[expected_val[-1]]) == ("d_1774", "d_1857"),
        f"test targets are {day_id[expected_test[0]]} to {day_id[expected_test[-1]]}":
            (day_id[expected_test[0]], day_id[expected_test[-1]]) == ("d_1858", "d_1941"),
        "excluded dates fall in validation only": bool(excluded.isin(val).all()),
    }
 
 
def plot_timeline(origins, cfg, path):
    train_end = pd.Timestamp(cfg["splits"]["train_end"])
    start = train_end - pd.Timedelta(days=62)
    half_day = pd.Timedelta(hours=12)
    fig, ax = plt.subplots(figsize=(6.0, 1.7))
    ax.barh(0, (train_end - start).days + 1, left=start - half_day, height=0.5,
            color=COLORS["training"])
    ax.text(start + pd.Timedelta(days=3), 0, f"training\n(from {cfg['data']['first_date']})",
            va="center", fontsize=7, color=INK)
    for o in origins.itertuples():
        ax.barh(0, 7, left=o.first_target - half_day, height=0.5,
                color=COLORS[o.split], edgecolor="white", linewidth=1.0)
        ax.plot(o.origin, 0.4, marker="v", markersize=4, color=INK)
    for d in pd.to_datetime(cfg["forecast"]["excluded_target_dates"]):
        ax.plot([d, d], [-0.3, 0.3], color=INK, linewidth=0.9, linestyle=":")
        ax.text(d, -0.36, "Christmas\n(not scored)", ha="center", va="top", fontsize=6.5, color=MUTED)
    for split in SPLITS:
        sub = origins[origins["split"] == split]
        mid = sub["first_target"].iloc[0] + (sub["last_target"].iloc[-1] - sub["first_target"].iloc[0]) / 2
        ax.text(mid, 0.58, f"{split} (12 weeks)", ha="center", va="bottom", fontsize=7, color=INK)
    handles = [plt.Line2D([], [], marker="v", linestyle="", color=INK, markersize=4,
                          label="forecast origin (end of Sunday)"),
               plt.Rectangle((0, 0), 1, 1, color=COLORS["validation"], label="7-day target week")]
    ax.legend(handles=handles, loc="upper right", bbox_to_anchor=(1.0, -0.22), ncol=2,
              fontsize=6.5, frameon=False)
    ax.set_ylim(-0.8, 0.9)
    ax.set_yticks([])
    for side in ["left", "top", "right"]:
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(MUTED)
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.tick_params(axis="x", labelsize=7, colors=MUTED)
    fig.savefig(path, dpi=200, bbox_inches="tight")
    fig.savefig(path.with_suffix(".pdf"), bbox_inches="tight")
    plt.close(fig)
 
 
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/core.yaml")
    args = parser.parse_args()
 
    cfg = load_config(args.config)
    calendar = pd.read_csv(Path(cfg["paths"]["raw_dir"]) / "calendar.csv",
                           usecols=["date", "d", "weekday"], parse_dates=["date"])
    origins = make_origins(cfg)
    targets = target_dates(origins, cfg["forecast"]["horizons"])
    checks = check_origins(origins, targets, cfg, calendar)
 
    out = Path(cfg["forecast"]["origins_file"])
    origins.assign(**{c: origins[c].dt.date for c in ["origin", "first_target", "last_target"]}
                   ).to_csv(out, index=False)
    fig_dir = Path("reports/figures")
    fig_dir.mkdir(parents=True, exist_ok=True)
    plot_timeline(origins, cfg, fig_dir / "split_timeline.png")
 
    for split in SPLITS:
        sub = origins[origins["split"] == split]
        print(f"{split}: origins {sub['origin'].iloc[0].date()} to {sub['origin'].iloc[-1].date()}, "
              f"targets {sub['first_target'].iloc[0].date()} to {sub['last_target'].iloc[-1].date()}")
    for name, ok in checks.items():
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    n_pass = sum(checks.values())
    print(f"{n_pass}/{len(checks)} checks passed. Wrote {out} and {fig_dir / 'split_timeline.png'}")
    return 0 if n_pass == len(checks) else 1
 
 
if __name__ == "__main__":
    sys.exit(main())