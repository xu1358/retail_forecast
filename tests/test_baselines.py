"""Baseline forecasts checked by hand, plus a future-perturbation test."""
import pandas as pd
import pytest

from retail_forecast.baselines import baseline_forecast, to_wide

# Day k has k units: 2016-01-01 sells 1, 2016-01-02 sells 2, ..., 2016-02-04 sells 35.
UNITS = list(range(1, 36))
ORIGIN = pd.Timestamp("2016-01-31")  # day 31, a Sunday


def toy_wide(units):
    dates = pd.date_range("2016-01-01", periods=len(units))
    panel = pd.DataFrame({"item_id": "A", "store_id": "S", "date": dates, "units": units})
    return to_wide(panel)


def test_seasonal_naive_by_hand():
    fc = baseline_forecast(toy_wide(UNITS), ORIGIN, [1, 2, 7], "seasonal_naive")
    # Day 32 copies day 25, day 33 copies day 26, day 38 copies day 31.
    assert fc["forecast"].tolist() == [25, 26, 31]


def test_weekday_mean_by_hand():
    fc = baseline_forecast(toy_wide(UNITS), ORIGIN, [1], "weekday_mean_4w")
    # Day 32: mean of days 25, 18, 11 and 4 = 58 / 4.
    assert fc["forecast"].tolist() == [14.5]


def test_future_sales_do_not_change_forecasts():
    changed = UNITS.copy()
    changed[31:] = [999] * len(changed[31:])  # every day after the origin
    for method in ["seasonal_naive", "weekday_mean_4w"]:
        before = baseline_forecast(toy_wide(UNITS), ORIGIN, range(1, 8), method)
        after = baseline_forecast(toy_wide(changed), ORIGIN, range(1, 8), method)
        pd.testing.assert_frame_equal(before, after)


def test_horizon_beyond_one_week_is_refused():
    with pytest.raises(ValueError):
        baseline_forecast(toy_wide(UNITS), ORIGIN, [8], "seasonal_naive")