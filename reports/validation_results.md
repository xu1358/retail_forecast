# Validation results

12 weekly origins, 150 series, horizons 1-7. Scored forecasts per method: 12,450 (150 excluded target rows on 2015-12-25).

## Overall

| Method | MAE | RMSE | Mean signed error | MASE |
|---|---|---|---|---|
| Seasonal naive | 1.5826 | 2.9474 | -0.0341 | 0.8991 |
| Four-week weekday mean | 1.3441 | 2.4277 | -0.0604 | 0.7792 |

MASE undefined (zero scale) for 0 series.
Better simple baseline on this split: Four-week weekday mean.

Sensitivity, Christmas Day included:

| Method | MAE | Mean signed error |
|---|---|---|
| Seasonal naive | 1.5894 | -0.0081 |
| Four-week weekday mean | 1.3492 | -0.0387 |

## Improvement over seasonal naive (90% interval from resampling weeks)

Positive means lower MAE than seasonal naive.

| Slice | Value | Method | Improvement | 90% interval |
|---|---|---|---|---|
| overall | all | Four-week weekday mean | +15.1% | +13.5% to +16.5% |
| group | low | Four-week weekday mean | +16.6% | +14.1% to +19.0% |
| group | mid | Four-week weekday mean | +14.2% | +12.1% to +16.1% |
| group | high | Four-week weekday mean | +9.5% | +6.3% to +12.6% |
| horizon | 1 | Four-week weekday mean | +18.0% | +13.5% to +22.0% |
| horizon | 2 | Four-week weekday mean | +13.0% | +9.5% to +15.8% |
| horizon | 3 | Four-week weekday mean | +13.7% | +9.7% to +17.8% |
| horizon | 4 | Four-week weekday mean | +10.7% | +5.3% to +15.7% |
| horizon | 5 | Four-week weekday mean | +17.7% | +14.2% to +21.3% |
| horizon | 6 | Four-week weekday mean | +15.5% | +13.2% to +17.8% |
| horizon | 7 | Four-week weekday mean | +16.9% | +14.0% to +19.7% |

## MAE by zero-share group

| Method | Group | MAE | Mean signed error | MASE | Forecasts |
|---|---|---|---|---|---|
| Seasonal naive | high | 0.5575 | -0.0284 | 0.8160 | 3984 |
| Seasonal naive | low | 2.7170 | -0.0522 | 0.9210 | 4233 |
| Seasonal naive | mid | 1.4129 | -0.0215 | 0.9554 | 4233 |
| Four-week weekday mean | high | 0.5045 | -0.0654 | 0.7437 | 3984 |
| Four-week weekday mean | low | 2.2659 | -0.0710 | 0.7711 | 4233 |
| Four-week weekday mean | mid | 1.2126 | -0.0451 | 0.8208 | 4233 |

## MAE by horizon

| Method | Horizon | MAE | Forecasts |
|---|---|---|---|
| Seasonal naive | 1 | 1.4878 | 1800 |
| Seasonal naive | 2 | 1.4850 | 1800 |
| Seasonal naive | 3 | 1.4617 | 1800 |
| Seasonal naive | 4 | 1.5856 | 1800 |
| Seasonal naive | 5 | 1.4473 | 1650 |
| Seasonal naive | 6 | 1.8456 | 1800 |
| Seasonal naive | 7 | 1.7539 | 1800 |
| Four-week weekday mean | 1 | 1.2196 | 1800 |
| Four-week weekday mean | 2 | 1.2919 | 1800 |
| Four-week weekday mean | 3 | 1.2610 | 1800 |
| Four-week weekday mean | 4 | 1.4160 | 1800 |
| Four-week weekday mean | 5 | 1.1909 | 1650 |
| Four-week weekday mean | 6 | 1.5599 | 1800 |
| Four-week weekday mean | 7 | 1.4569 | 1800 |

## MAE by store

| Method | Store | MAE | Forecasts |
|---|---|---|---|
| Seasonal naive | CA_1 | 1.5814 | 4150 |
| Seasonal naive | CA_2 | 1.2887 | 4150 |
| Seasonal naive | CA_3 | 1.8776 | 4150 |
| Four-week weekday mean | CA_1 | 1.3364 | 4150 |
| Four-week weekday mean | CA_2 | 1.0940 | 4150 |
| Four-week weekday mean | CA_3 | 1.6020 | 4150 |

## Weekly comparison with seasonal naive

| Method | Weeks with lower MAE | Smallest difference | Median difference | Largest difference |
|---|---|---|---|---|
| Four-week weekday mean | 12 of 12 | -0.3369 | -0.2495 | -0.0886 |

Weekly MAE figure: `reports/figures/validation_weekly_mae.png`.

## Checks

- PASS: every method has the same forecast targets
- PASS: every forecast has an actual value
- PASS: every series has a MASE scale
