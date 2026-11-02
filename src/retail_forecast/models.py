"""ETS and pooled LightGBM forecasts for one origin."""
import time
import warnings

import lightgbm as lgb
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from statsmodels.tsa.exponential_smoothing.ets import ETSModel

from retail_forecast.baselines import baseline_forecast
from retail_forecast.features import prediction_rows, training_rows

ID_COLS = ["item_id", "store_id", "origin", "horizon", "target_date"]


def _ets_one(y, steps, settings):
    """Fit ETS to one series. Returns (forecasts or None, number of warnings)."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            fit = ETSModel(y, error=settings["error"], trend=settings["trend"],
                           seasonal=settings["seasonal"],
                           seasonal_periods=settings["seasonal_periods"]).fit(disp=False)
            fc = np.asarray(fit.forecast(steps), dtype=float)
            if not np.all(np.isfinite(fc)):
                fc = None
        except Exception:
            fc = None
    return fc, len(caught)


def ets_forecast(wide, origin, horizons, settings, n_jobs=-1):
    """ETS per series on its history from the first sale to the origin; failures use
    the four-week weekday mean and are flagged."""
    history = wide.loc[:, :origin].to_numpy(dtype=float)
    series = [row[(row > 0).argmax():] for row in history]  # start at the first positive sale
    results = Parallel(n_jobs=n_jobs)(delayed(_ets_one)(y, max(horizons), settings) for y in series)

    fallback = baseline_forecast(wide, origin, horizons, "weekday_mean_4w")
    fallback = fallback.set_index(["item_id", "store_id", "horizon"])["forecast"]
    parts = []
    for h in horizons:
        part = wide.index.to_frame(index=False)
        part["origin"] = origin
        part["horizon"] = h
        part["target_date"] = origin + pd.Timedelta(days=h)
        part["fallback"] = [fc is None for fc, _ in results]
        part["n_warnings"] = [n for _, n in results]
        ets_values = [np.nan if fc is None else fc[h - 1] for fc, _ in results]
        backup = fallback.loc[list(zip(part["item_id"], part["store_id"], [h] * len(part)))].to_numpy()
        part["forecast"] = np.where(part["fallback"], backup, ets_values)
        parts.append(part)
    return pd.concat(parts, ignore_index=True)


def lgb_params(base, setting):
    return {
        "objective": base["objective"], "learning_rate": base["learning_rate"],
        "lambda_l2": base["reg_lambda"], "num_leaves": setting["num_leaves"],
        "min_data_in_leaf": setting["min_child_samples"], "seed": base["seed"],
        "num_threads": base["num_threads"], "deterministic": True, "force_col_wise": True,
        "verbose": -1,
    }


def lightgbm_forecast(features, origin, base, setting, feature_list, tree_counts):
    """Fit one pooled model on rows whose label is known at the origin and forecast the
    origin's rows. With a fixed seed, the first n trees of a longer model are the same as
    a model with n trees, so one fit gives forecasts for every count in `tree_counts`.
    Returns {trees: forecasts} and {trees: seconds to fit that many trees}."""
    train = training_rows(features, origin)
    pred = prediction_rows(features, origin)
    start, seconds = time.perf_counter(), {}

    def record_time(env):
        if env.iteration + 1 in tree_counts:
            seconds[env.iteration + 1] = time.perf_counter() - start

    booster = lgb.train(lgb_params(base, setting), lgb.Dataset(train[feature_list], label=train["label"]),
                        num_boost_round=max(tree_counts), callbacks=[record_time])
    out = {}
    for n in tree_counts:
        fc = pred[ID_COLS].copy()
        fc["item_id"] = fc["item_id"].astype(str)
        fc["store_id"] = fc["store_id"].astype(str)
        fc["forecast"] = booster.predict(pred[feature_list], num_iteration=n)
        out[n] = fc.reset_index(drop=True)
    return out, seconds