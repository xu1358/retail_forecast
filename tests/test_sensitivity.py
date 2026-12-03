import numpy as np
import pandas as pd

from retail_forecast.sensitivity import block_indices, gain, week_sums


def test_blocks_are_adjacent_weeks():
    idx = block_indices(12, 3, 200, seed=0)
    assert idx.shape == (200, 12)
    blocks = idx.reshape(200, 4, 3)
    assert (np.diff(blocks, axis=2) == 1).all()
    assert idx.min() >= 0 and idx.max() <= 11


def test_one_week_blocks_are_plain_week_resampling():
    idx = block_indices(12, 1, 50, seed=42)
    expected = np.random.default_rng(42).integers(0, 12, size=(50, 12))
    assert (idx == expected).all()


def test_zero_and_positive_parts_by_hand():
    # Each week: one zero-sales day and one day with 2 units sold.
    rows = []
    for week in pd.to_datetime(["2016-02-28", "2016-03-06"]):
        for actual, naive, model in [(0, 1, 0), (2, 2, 1)]:
            rows.append({"origin": week, "actual": actual, "method": "seasonal_naive", "forecast": naive})
            rows.append({"origin": week, "actual": actual, "method": "ets", "forecast": model})
    weeks, sums = week_sums(pd.DataFrame(rows))
    # Seasonal naive misses by 1 on each zero day; the model misses by 1 on each positive day.
    assert gain(sums, "ets") == 0
    assert gain(sums, "ets", part="zero") == 100
    assert gain(sums, "ets", part="positive") == -100