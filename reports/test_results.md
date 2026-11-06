# Test results

12 weekly origins, 150 series, horizons 1-7. Scored forecasts per method: 12,600 (0 excluded target rows on 2015-12-25).

## Overall

| Method | MAE | RMSE | Mean signed error | MASE | Runtime (s) |
|---|---|---|---|---|---|
| ETS | 1.4528 | 2.4141 | -0.0188 | 0.8998 | 21.7 |
| LightGBM | 1.3703 | 2.3687 | -0.4076 | 0.8252 | 236.6 |
| LightGBM without calendar | 1.3717 | 2.3716 | -0.4105 | 0.8256 | 215.9 |
| Seasonal naive | 1.8142 | 3.0613 | -0.0182 | 1.1030 | 0.1 |
| Four-week weekday mean | 1.5192 | 2.5027 | -0.0539 | 0.9376 | 0.1 |
| Forecast zero (reference) | 2.5163 | 4.7721 | -2.5163 | 1.2077 |  |

MASE undefined (zero scale) for 0 series.
Better simple baseline (validation): Four-week weekday mean.
ETS fallbacks: 0 of 1800 series-origin fits (0.0%); convergence and other warnings: 0.

Sensitivity, Christmas Day included:

| Method | MAE | Mean signed error |
|---|---|---|
| ETS | 1.4528 | -0.0188 |
| LightGBM | 1.3703 | -0.4076 |
| LightGBM without calendar | 1.3717 | -0.4105 |
| Seasonal naive | 1.8142 | -0.0182 |
| Four-week weekday mean | 1.5192 | -0.0539 |
| Forecast zero (reference) | 2.5163 | -2.5163 |

## Improvement over seasonal naive (90% interval from resampling weeks)

Positive means lower MAE than seasonal naive.

| Slice | Value | Method | Improvement | 90% interval |
|---|---|---|---|---|
| overall | all | ETS | +19.9% | +18.8% to +21.0% |
| overall | all | LightGBM | +24.5% | +23.2% to +25.6% |
| overall | all | LightGBM without calendar | +24.4% | +23.1% to +25.5% |
| overall | all | Four-week weekday mean | +16.3% | +14.6% to +17.8% |
| overall | all | Forecast zero (reference) | -38.7% | -41.4% to -36.0% |
| group | low | ETS | +20.5% | +18.3% to +22.5% |
| group | low | LightGBM | +24.8% | +22.9% to +26.8% |
| group | low | LightGBM without calendar | +24.7% | +22.8% to +26.7% |
| group | low | Four-week weekday mean | +17.0% | +14.5% to +19.7% |
| group | low | Forecast zero (reference) | -68.0% | -72.2% to -64.0% |
| group | mid | ETS | +21.8% | +20.3% to +23.3% |
| group | mid | LightGBM | +24.5% | +22.9% to +26.0% |
| group | mid | LightGBM without calendar | +24.4% | +22.8% to +26.0% |
| group | mid | Four-week weekday mean | +16.7% | +14.9% to +18.5% |
| group | mid | Forecast zero (reference) | -12.2% | -15.9% to -8.4% |
| group | high | ETS | +14.3% | +11.0% to +17.2% |
| group | high | LightGBM | +23.1% | +18.8% to +27.4% |
| group | high | LightGBM without calendar | +23.2% | +18.8% to +27.4% |
| group | high | Four-week weekday mean | +12.8% | +9.3% to +16.0% |
| group | high | Forecast zero (reference) | +9.3% | +4.4% to +14.2% |
| horizon | 1 | ETS | +18.4% | +14.6% to +21.9% |
| horizon | 1 | LightGBM | +24.0% | +22.0% to +26.2% |
| horizon | 1 | LightGBM without calendar | +23.9% | +21.9% to +26.1% |
| horizon | 1 | Four-week weekday mean | +15.9% | +14.1% to +17.7% |
| horizon | 1 | Forecast zero (reference) | -42.8% | -48.1% to -37.2% |
| horizon | 2 | ETS | +17.2% | +12.1% to +21.9% |
| horizon | 2 | LightGBM | +24.2% | +20.3% to +27.8% |
| horizon | 2 | LightGBM without calendar | +23.8% | +19.8% to +27.5% |
| horizon | 2 | Four-week weekday mean | +16.2% | +12.8% to +19.4% |
| horizon | 2 | Forecast zero (reference) | -29.7% | -38.6% to -20.7% |
| horizon | 3 | ETS | +21.0% | +17.0% to +24.6% |
| horizon | 3 | LightGBM | +26.6% | +22.8% to +30.1% |
| horizon | 3 | LightGBM without calendar | +26.4% | +22.7% to +29.9% |
| horizon | 3 | Four-week weekday mean | +16.5% | +12.4% to +20.4% |
| horizon | 3 | Forecast zero (reference) | -30.4% | -37.5% to -23.7% |
| horizon | 4 | ETS | +17.6% | +14.2% to +20.7% |
| horizon | 4 | LightGBM | +26.2% | +23.2% to +28.9% |
| horizon | 4 | LightGBM without calendar | +26.3% | +23.2% to +29.1% |
| horizon | 4 | Four-week weekday mean | +16.0% | +13.4% to +18.4% |
| horizon | 4 | Forecast zero (reference) | -24.9% | -30.2% to -19.3% |
| horizon | 5 | ETS | +20.9% | +17.3% to +23.9% |
| horizon | 5 | LightGBM | +26.1% | +22.7% to +29.3% |
| horizon | 5 | LightGBM without calendar | +26.1% | +22.7% to +29.4% |
| horizon | 5 | Four-week weekday mean | +17.2% | +13.8% to +20.3% |
| horizon | 5 | Forecast zero (reference) | -36.7% | -43.6% to -30.3% |
| horizon | 6 | ETS | +21.5% | +18.3% to +24.7% |
| horizon | 6 | LightGBM | +24.2% | +20.4% to +28.1% |
| horizon | 6 | LightGBM without calendar | +24.3% | +20.4% to +28.2% |
| horizon | 6 | Four-week weekday mean | +15.8% | +12.0% to +19.9% |
| horizon | 6 | Forecast zero (reference) | -46.4% | -55.1% to -37.9% |
| horizon | 7 | ETS | +21.8% | +19.2% to +24.6% |
| horizon | 7 | LightGBM | +21.1% | +17.6% to +24.9% |
| horizon | 7 | LightGBM without calendar | +21.0% | +17.4% to +24.8% |
| horizon | 7 | Four-week weekday mean | +16.3% | +12.3% to +19.9% |
| horizon | 7 | Forecast zero (reference) | -53.1% | -62.1% to -44.5% |

## Improvement over the four-week weekday mean (90% interval)

| Slice | Value | Method | Improvement | 90% interval |
|---|---|---|---|---|
| overall | all | ETS | +4.4% | +2.7% to +6.0% |
| overall | all | LightGBM | +9.8% | +8.5% to +11.0% |
| overall | all | LightGBM without calendar | +9.7% | +8.4% to +10.9% |
| overall | all | Forecast zero (reference) | -65.6% | -68.3% to -63.0% |
| group | low | ETS | +4.2% | +0.9% to +7.2% |
| group | low | LightGBM | +9.4% | +7.4% to +11.4% |
| group | low | LightGBM without calendar | +9.3% | +7.3% to +11.2% |
| group | low | Forecast zero (reference) | -102.5% | -106.4% to -98.9% |
| group | mid | ETS | +6.1% | +4.4% to +7.6% |
| group | mid | LightGBM | +9.3% | +7.8% to +10.8% |
| group | mid | LightGBM without calendar | +9.2% | +7.8% to +10.7% |
| group | mid | Forecast zero (reference) | -34.8% | -39.4% to -30.1% |
| group | high | ETS | +1.7% | +0.0% to +3.4% |
| group | high | LightGBM | +11.9% | +8.6% to +15.3% |
| group | high | LightGBM without calendar | +11.9% | +8.6% to +15.4% |
| group | high | Forecast zero (reference) | -4.0% | -7.9% to +0.0% |

## MAE by zero-share group

| Method | Group | MAE | Mean signed error | MASE | Forecasts |
|---|---|---|---|---|---|
| ETS | high | 0.7626 | -0.0117 | 1.0060 | 4032 |
| ETS | low | 2.2675 | +0.0315 | 0.7968 | 4284 |
| ETS | mid | 1.2877 | -0.0759 | 0.9030 | 4284 |
| LightGBM | high | 0.6837 | -0.3363 | 0.8438 | 4032 |
| LightGBM | low | 2.1434 | -0.4536 | 0.7655 | 4284 |
| LightGBM | mid | 1.2433 | -0.4286 | 0.8674 | 4284 |
| LightGBM without calendar | high | 0.6833 | -0.3369 | 0.8436 | 4032 |
| LightGBM without calendar | low | 2.1468 | -0.4589 | 0.7659 | 4284 |
| LightGBM without calendar | mid | 1.2447 | -0.4315 | 0.8685 | 4284 |
| Seasonal naive | high | 0.8894 | -0.0238 | 1.1373 | 4032 |
| Seasonal naive | low | 2.8520 | -0.0154 | 1.0211 | 4284 |
| Seasonal naive | mid | 1.6468 | -0.0156 | 1.1525 | 4284 |
| Four-week weekday mean | high | 0.7758 | -0.0465 | 1.0096 | 4032 |
| Four-week weekday mean | low | 2.3668 | -0.0418 | 0.8401 | 4284 |
| Four-week weekday mean | mid | 1.3713 | -0.0728 | 0.9673 | 4284 |
| Forecast zero (reference) | high | 0.8070 | -0.8070 | 0.9392 | 4032 |
| Forecast zero (reference) | low | 4.7927 | -4.7927 | 1.4650 | 4284 |
| Forecast zero (reference) | mid | 1.8485 | -1.8485 | 1.2033 | 4284 |

## MAE by horizon

| Method | Horizon | MAE | Forecasts |
|---|---|---|---|
| ETS | 1 | 1.3564 | 1800 |
| ETS | 2 | 1.4080 | 1800 |
| ETS | 3 | 1.3095 | 1800 |
| ETS | 4 | 1.3323 | 1800 |
| ETS | 5 | 1.3947 | 1800 |
| ETS | 6 | 1.6406 | 1800 |
| ETS | 7 | 1.7282 | 1800 |
| LightGBM | 1 | 1.2633 | 1800 |
| LightGBM | 2 | 1.2886 | 1800 |
| LightGBM | 3 | 1.2167 | 1800 |
| LightGBM | 4 | 1.1930 | 1800 |
| LightGBM | 5 | 1.3030 | 1800 |
| LightGBM | 6 | 1.5843 | 1800 |
| LightGBM | 7 | 1.7431 | 1800 |
| LightGBM without calendar | 1 | 1.2649 | 1800 |
| LightGBM without calendar | 2 | 1.2961 | 1800 |
| LightGBM without calendar | 3 | 1.2187 | 1800 |
| LightGBM without calendar | 4 | 1.1916 | 1800 |
| LightGBM without calendar | 5 | 1.3028 | 1800 |
| LightGBM without calendar | 6 | 1.5820 | 1800 |
| LightGBM without calendar | 7 | 1.7460 | 1800 |
| Seasonal naive | 1 | 1.6628 | 1800 |
| Seasonal naive | 2 | 1.7006 | 1800 |
| Seasonal naive | 3 | 1.6567 | 1800 |
| Seasonal naive | 4 | 1.6161 | 1800 |
| Seasonal naive | 5 | 1.7633 | 1800 |
| Seasonal naive | 6 | 2.0900 | 1800 |
| Seasonal naive | 7 | 2.2100 | 1800 |
| Four-week weekday mean | 1 | 1.3992 | 1800 |
| Four-week weekday mean | 2 | 1.4243 | 1800 |
| Four-week weekday mean | 3 | 1.3828 | 1800 |
| Four-week weekday mean | 4 | 1.3575 | 1800 |
| Four-week weekday mean | 5 | 1.4606 | 1800 |
| Four-week weekday mean | 6 | 1.7601 | 1800 |
| Four-week weekday mean | 7 | 1.8499 | 1800 |
| Forecast zero (reference) | 1 | 2.3750 | 1800 |
| Forecast zero (reference) | 2 | 2.2056 | 1800 |
| Forecast zero (reference) | 3 | 2.1611 | 1800 |
| Forecast zero (reference) | 4 | 2.0178 | 1800 |
| Forecast zero (reference) | 5 | 2.4100 | 1800 |
| Forecast zero (reference) | 6 | 3.0600 | 1800 |
| Forecast zero (reference) | 7 | 3.3844 | 1800 |

## MAE by store

| Method | Store | MAE | Forecasts |
|---|---|---|---|
| ETS | CA_1 | 1.4133 | 4200 |
| ETS | CA_2 | 1.2726 | 4200 |
| ETS | CA_3 | 1.6725 | 4200 |
| LightGBM | CA_1 | 1.3476 | 4200 |
| LightGBM | CA_2 | 1.1915 | 4200 |
| LightGBM | CA_3 | 1.5717 | 4200 |
| LightGBM without calendar | CA_1 | 1.3517 | 4200 |
| LightGBM without calendar | CA_2 | 1.1910 | 4200 |
| LightGBM without calendar | CA_3 | 1.5725 | 4200 |
| Seasonal naive | CA_1 | 1.8040 | 4200 |
| Seasonal naive | CA_2 | 1.5850 | 4200 |
| Seasonal naive | CA_3 | 2.0536 | 4200 |
| Four-week weekday mean | CA_1 | 1.5032 | 4200 |
| Four-week weekday mean | CA_2 | 1.3030 | 4200 |
| Four-week weekday mean | CA_3 | 1.7514 | 4200 |
| Forecast zero (reference) | CA_1 | 2.5093 | 4200 |
| Forecast zero (reference) | CA_2 | 2.0124 | 4200 |
| Forecast zero (reference) | CA_3 | 3.0271 | 4200 |

## Weekly comparison with seasonal naive

| Method | Weeks with lower MAE | Smallest difference | Median difference | Largest difference |
|---|---|---|---|---|
| ETS | 12 of 12 | -0.4671 | -0.3568 | -0.2983 |
| LightGBM | 12 of 12 | -0.5362 | -0.4626 | -0.3450 |
| LightGBM without calendar | 12 of 12 | -0.5291 | -0.4617 | -0.3403 |
| Four-week weekday mean | 12 of 12 | -0.4207 | -0.3117 | -0.1395 |
| Forecast zero (reference) | 0 of 12 | +0.5390 | +0.7176 | +0.8514 |

Weekly MAE figure: `reports/figures/test_weekly_mae.png`.

## Checks

- PASS: every method has the same forecast targets
- PASS: every forecast has an actual value
- PASS: every series has a MASE scale
