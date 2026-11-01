"""Error metrics, MASE scales and week-resampling intervals."""
import numpy as np
import pandas as pd

KEY = ["item_id", "store_id"]


def mase_scales(panel, train_end, period=7):
    """Mean absolute seasonal difference of each series over training, after its first sale."""
    train = panel[panel["date"] <= train_end]
    rows = []
    for (item, store), g in train.groupby(KEY, sort=True):
        y = g.sort_values("date")["units"].to_numpy()
        y = y[(y > 0).argmax():]  # start at the first positive sale
        rows.append({"item_id": item, "store_id": store,
                     "scale": float(np.abs(y[period:] - y[:-period]).mean())})
    return pd.DataFrame(rows)


def _summary(g):
    err = g["forecast"] - g["actual"]
    per_series = (g.assign(abs_err=err.abs())
                  .groupby(KEY).agg(mae=("abs_err", "mean"), scale=("scale", "first")))
    defined = per_series["scale"] > 0
    return {
        "n": len(g),
        "mae": err.abs().mean(),
        "rmse": float(np.sqrt((err ** 2).mean())),
        "bias": err.mean(),  # mean signed error: positive means over-forecasting
        "mase": (per_series.loc[defined, "mae"] / per_series.loc[defined, "scale"]).mean(),
        "mase_undefined": int((~defined).sum()),
    }


def summarize(df, by):
    """MAE, RMSE, mean signed error and macro MASE for each combination of `by` columns."""
    rows = [{**dict(zip(by, keys)), **_summary(g)}
            for keys, g in df.groupby(by, sort=True)]
    return pd.DataFrame(rows)


def relative_improvement(baseline_mae, model_mae):
    return 100 * (baseline_mae - model_mae) / baseline_mae


def week_bootstrap(df, baseline, n_resamples, seed, interval):
    """Relative MAE improvement over `baseline` with a percentile interval from
    resampling whole origin weeks (all series in a week stay together)."""
    abs_err = df.assign(abs_err=(df["forecast"] - df["actual"]).abs())
    weekly = abs_err.pivot_table(index="origin", columns="method", values="abs_err", aggfunc="sum")
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(weekly), size=(n_resamples, len(weekly)))
    base = weekly[baseline].to_numpy()
    tail = 100 * (1 - interval) / 2
    rows = []
    for method in weekly.columns.drop(baseline):
        model = weekly[method].to_numpy()
        # Every method has the same targets each week, so sums compare like means.
        resampled = relative_improvement(base[idx].sum(axis=1), model[idx].sum(axis=1))
        lo, hi = np.percentile(resampled, [tail, 100 - tail])
        rows.append({"method": method,
                     "improvement": relative_improvement(base.sum(), model.sum()),
                     "low": lo, "high": hi})
    return pd.DataFrame(rows)


def weekly_comparison(df, baseline):
    """Per-week MAE difference from the baseline: weeks won and spread."""
    weekly = (df.assign(abs_err=(df["forecast"] - df["actual"]).abs())
              .pivot_table(index="origin", columns="method", values="abs_err", aggfunc="mean"))
    rows = []
    for method in weekly.columns.drop(baseline):
        diff = weekly[method] - weekly[baseline]
        rows.append({"method": method, "weeks": len(diff), "weeks_better": int((diff < 0).sum()),
                     "diff_min": diff.min(), "diff_median": diff.median(), "diff_max": diff.max()})
    return pd.DataFrame(rows), weekly