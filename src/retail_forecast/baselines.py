"""Seasonal naive and four-week weekday mean forecasts."""
import pandas as pd

LAGS = {"seasonal_naive": [7], "weekday_mean_4w": [7, 14, 21, 28]}


def to_wide(panel):
    """Series x date matrix of daily units."""
    return panel.pivot(index=["item_id", "store_id"], columns="date", values="units").sort_index(axis=1)


def baseline_forecast(wide, origin, horizons, method):
    """Forecasts for every series at one origin, using only sales up to the origin."""
    history = wide.loc[:, :origin]  # nothing after the origin is visible from here on
    parts = []
    for h in horizons:
        target = origin + pd.Timedelta(days=h)
        lag_dates = [target - pd.Timedelta(days=k) for k in LAGS[method]]
        if max(lag_dates) > origin:
            raise ValueError(f"{method} at horizon {h} would need sales after the origin")
        part = history.index.to_frame(index=False)
        part["origin"] = origin
        part["horizon"] = h
        part["target_date"] = target
        part["forecast"] = history[lag_dates].mean(axis=1).to_numpy()
        parts.append(part)
    return pd.concat(parts, ignore_index=True)