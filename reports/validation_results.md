# Validation results

12 weekly origins, 150 series, horizons 1-7. Scored forecasts per method: 12,450 (150 excluded target rows on 2015-12-25).

## Overall

| Method | MAE | RMSE | Mean signed error | MASE | Runtime (s) |
|---|---|---|---|---|---|
| ETS | 1.2793 | 2.3078 | -0.0630 | 0.7475 | 20.8 |
| LightGBM | 1.1987 | 2.2707 | -0.3578 | 0.6672 | 202.0 |
| LightGBM without calendar | 1.1986 | 2.2689 | -0.3547 | 0.6672 | 196.2 |
| Seasonal naive | 1.5826 | 2.9474 | -0.0341 | 0.8991 | 0.1 |
| Four-week weekday mean | 1.3441 | 2.4277 | -0.0604 | 0.7792 | 0.1 |
| Forecast zero (reference) | 2.1382 | 4.4766 | -2.1382 | 0.9492 |  |

MASE undefined (zero scale) for 0 series.
Better simple baseline (validation): Four-week weekday mean.
ETS fallbacks: 0 of 1800 series-origin fits (0.0%); convergence and other warnings: 0.
Deployment candidate (lowest validation MAE among the main methods): LightGBM.

Sensitivity, Christmas Day included:

| Method | MAE | Mean signed error |
|---|---|---|
| ETS | 1.2875 | -0.0388 |
| LightGBM | 1.2041 | -0.3338 |
| LightGBM without calendar | 1.2051 | -0.3298 |
| Seasonal naive | 1.5894 | -0.0081 |
| Four-week weekday mean | 1.3492 | -0.0387 |
| Forecast zero (reference) | 2.1128 | -2.1128 |

## Improvement over seasonal naive (90% interval from resampling weeks)

Positive means lower MAE than seasonal naive.

| Slice | Value | Method | Improvement | 90% interval |
|---|---|---|---|---|
| overall | all | ETS | +19.2% | +17.4% to +20.7% |
| overall | all | LightGBM | +24.3% | +23.2% to +25.2% |
| overall | all | LightGBM without calendar | +24.3% | +23.2% to +25.2% |
| overall | all | Four-week weekday mean | +15.1% | +13.5% to +16.5% |
| overall | all | Forecast zero (reference) | -35.1% | -39.0% to -31.7% |
| group | low | ETS | +19.8% | +17.9% to +21.7% |
| group | low | LightGBM | +23.3% | +21.9% to +24.6% |
| group | low | LightGBM without calendar | +23.3% | +21.9% to +24.6% |
| group | low | Four-week weekday mean | +16.6% | +14.1% to +19.0% |
| group | low | Forecast zero (reference) | -64.1% | -70.3% to -58.4% |
| group | mid | ETS | +21.0% | +18.3% to +23.5% |
| group | mid | LightGBM | +24.9% | +23.3% to +26.4% |
| group | mid | LightGBM without calendar | +25.0% | +23.3% to +26.5% |
| group | mid | Four-week weekday mean | +14.2% | +12.1% to +16.1% |
| group | mid | Forecast zero (reference) | -1.4% | -4.1% to +1.1% |
| group | high | ETS | +11.0% | +6.8% to +14.4% |
| group | high | LightGBM | +27.4% | +23.9% to +30.8% |
| group | high | LightGBM without calendar | +27.3% | +23.9% to +30.7% |
| group | high | Four-week weekday mean | +9.5% | +6.3% to +12.6% |
| group | high | Forecast zero (reference) | +24.0% | +19.1% to +29.5% |
| horizon | 1 | ETS | +21.4% | +16.6% to +25.1% |
| horizon | 1 | LightGBM | +26.7% | +22.7% to +30.3% |
| horizon | 1 | LightGBM without calendar | +26.7% | +22.8% to +30.3% |
| horizon | 1 | Four-week weekday mean | +18.0% | +13.5% to +22.0% |
| horizon | 1 | Forecast zero (reference) | -37.3% | -47.7% to -28.7% |
| horizon | 2 | ETS | +19.9% | +16.4% to +22.8% |
| horizon | 2 | LightGBM | +25.1% | +21.1% to +28.2% |
| horizon | 2 | LightGBM without calendar | +25.0% | +21.0% to +28.2% |
| horizon | 2 | Four-week weekday mean | +13.0% | +9.5% to +15.8% |
| horizon | 2 | Forecast zero (reference) | -27.3% | -37.1% to -18.8% |
| horizon | 3 | ETS | +18.8% | +14.4% to +22.7% |
| horizon | 3 | LightGBM | +23.0% | +19.5% to +26.0% |
| horizon | 3 | LightGBM without calendar | +22.9% | +19.3% to +26.0% |
| horizon | 3 | Four-week weekday mean | +13.7% | +9.7% to +17.8% |
| horizon | 3 | Forecast zero (reference) | -30.3% | -36.7% to -24.2% |
| horizon | 4 | ETS | +20.9% | +15.5% to +26.0% |
| horizon | 4 | LightGBM | +24.6% | +20.5% to +28.8% |
| horizon | 4 | LightGBM without calendar | +24.7% | +20.6% to +28.8% |
| horizon | 4 | Four-week weekday mean | +10.7% | +5.3% to +15.7% |
| horizon | 4 | Forecast zero (reference) | -26.7% | -34.8% to -19.2% |
| horizon | 5 | ETS | +19.7% | +16.2% to +23.1% |
| horizon | 5 | LightGBM | +26.3% | +22.8% to +29.6% |
| horizon | 5 | LightGBM without calendar | +26.1% | +22.5% to +29.6% |
| horizon | 5 | Four-week weekday mean | +17.7% | +14.2% to +21.3% |
| horizon | 5 | Forecast zero (reference) | -32.1% | -40.8% to -23.2% |
| horizon | 6 | ETS | +17.8% | +14.3% to +21.2% |
| horizon | 6 | LightGBM | +23.5% | +20.9% to +26.0% |
| horizon | 6 | LightGBM without calendar | +23.5% | +20.9% to +26.0% |
| horizon | 6 | Four-week weekday mean | +15.5% | +13.2% to +17.8% |
| horizon | 6 | Forecast zero (reference) | -43.1% | -47.8% to -38.4% |
| horizon | 7 | ETS | +16.5% | +14.4% to +18.5% |
| horizon | 7 | LightGBM | +21.5% | +19.1% to +23.5% |
| horizon | 7 | LightGBM without calendar | +21.8% | +19.4% to +23.8% |
| horizon | 7 | Four-week weekday mean | +16.9% | +14.0% to +19.7% |
| horizon | 7 | Forecast zero (reference) | -45.4% | -54.3% to -36.1% |

## Improvement over the four-week weekday mean (90% interval)

| Slice | Value | Method | Improvement | 90% interval |
|---|---|---|---|---|
| overall | all | ETS | +4.8% | +3.1% to +6.5% |
| overall | all | LightGBM | +10.8% | +9.4% to +12.1% |
| overall | all | LightGBM without calendar | +10.8% | +9.4% to +12.2% |
| overall | all | Forecast zero (reference) | -59.1% | -63.2% to -55.0% |
| group | low | ETS | +3.8% | +1.5% to +6.1% |
| group | low | LightGBM | +8.1% | +6.2% to +9.8% |
| group | low | LightGBM without calendar | +8.1% | +6.2% to +9.8% |
| group | low | Forecast zero (reference) | -96.7% | -105.1% to -88.6% |
| group | mid | ETS | +7.9% | +6.2% to +9.6% |
| group | mid | LightGBM | +12.5% | +11.1% to +14.0% |
| group | mid | LightGBM without calendar | +12.6% | +11.1% to +14.1% |
| group | mid | Forecast zero (reference) | -18.1% | -20.8% to -15.1% |
| group | high | ETS | +1.6% | -1.3% to +4.7% |
| group | high | LightGBM | +19.7% | +16.6% to +23.1% |
| group | high | LightGBM without calendar | +19.6% | +16.5% to +23.0% |
| group | high | Forecast zero (reference) | +16.0% | +9.8% to +23.4% |

## MAE by zero-share group

| Method | Group | MAE | Mean signed error | MASE | Forecasts |
|---|---|---|---|---|---|
| ETS | high | 0.4964 | -0.0105 | 0.7532 | 3984 |
| ETS | low | 2.1791 | -0.1547 | 0.7295 | 4233 |
| ETS | mid | 1.1165 | -0.0208 | 0.7601 | 4233 |
| LightGBM | high | 0.4049 | -0.2524 | 0.5761 | 3984 |
| LightGBM | low | 2.0832 | -0.4615 | 0.7079 | 4233 |
| LightGBM | mid | 1.0612 | -0.3533 | 0.7123 | 4233 |
| LightGBM without calendar | high | 0.4054 | -0.2510 | 0.5766 | 3984 |
| LightGBM without calendar | low | 2.0835 | -0.4564 | 0.7082 | 4233 |
| LightGBM without calendar | mid | 1.0602 | -0.3507 | 0.7115 | 4233 |
| Seasonal naive | high | 0.5575 | -0.0284 | 0.8160 | 3984 |
| Seasonal naive | low | 2.7170 | -0.0522 | 0.9210 | 4233 |
| Seasonal naive | mid | 1.4129 | -0.0215 | 0.9554 | 4233 |
| Four-week weekday mean | high | 0.5045 | -0.0654 | 0.7437 | 3984 |
| Four-week weekday mean | low | 2.2659 | -0.0710 | 0.7711 | 4233 |
| Four-week weekday mean | mid | 1.2126 | -0.0451 | 0.8208 | 4233 |
| Forecast zero (reference) | high | 0.4237 | -0.4237 | 0.5836 | 3984 |
| Forecast zero (reference) | low | 4.4581 | -4.4581 | 1.3241 | 4233 |
| Forecast zero (reference) | mid | 1.4321 | -1.4321 | 0.9183 | 4233 |

## MAE by horizon

| Method | Horizon | MAE | Forecasts |
|---|---|---|---|
| ETS | 1 | 1.1697 | 1800 |
| ETS | 2 | 1.1894 | 1800 |
| ETS | 3 | 1.1875 | 1800 |
| ETS | 4 | 1.2548 | 1800 |
| ETS | 5 | 1.1629 | 1650 |
| ETS | 6 | 1.5164 | 1800 |
| ETS | 7 | 1.4649 | 1800 |
| LightGBM | 1 | 1.0905 | 1800 |
| LightGBM | 2 | 1.1123 | 1800 |
| LightGBM | 3 | 1.1259 | 1800 |
| LightGBM | 4 | 1.1955 | 1800 |
| LightGBM | 5 | 1.0669 | 1650 |
| LightGBM | 6 | 1.4119 | 1800 |
| LightGBM | 7 | 1.3767 | 1800 |
| LightGBM without calendar | 1 | 1.0906 | 1800 |
| LightGBM without calendar | 2 | 1.1138 | 1800 |
| LightGBM without calendar | 3 | 1.1272 | 1800 |
| LightGBM without calendar | 4 | 1.1945 | 1800 |
| LightGBM without calendar | 5 | 1.0697 | 1650 |
| LightGBM without calendar | 6 | 1.4116 | 1800 |
| LightGBM without calendar | 7 | 1.3720 | 1800 |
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
| Forecast zero (reference) | 1 | 2.0433 | 1800 |
| Forecast zero (reference) | 2 | 1.8906 | 1800 |
| Forecast zero (reference) | 3 | 1.9039 | 1800 |
| Forecast zero (reference) | 4 | 2.0083 | 1800 |
| Forecast zero (reference) | 5 | 1.9121 | 1650 |
| Forecast zero (reference) | 6 | 2.6411 | 1800 |
| Forecast zero (reference) | 7 | 2.5494 | 1800 |

## MAE by store

| Method | Store | MAE | Forecasts |
|---|---|---|---|
| ETS | CA_1 | 1.2821 | 4150 |
| ETS | CA_2 | 1.0325 | 4150 |
| ETS | CA_3 | 1.5234 | 4150 |
| LightGBM | CA_1 | 1.1875 | 4150 |
| LightGBM | CA_2 | 0.9716 | 4150 |
| LightGBM | CA_3 | 1.4369 | 4150 |
| LightGBM without calendar | CA_1 | 1.1886 | 4150 |
| LightGBM without calendar | CA_2 | 0.9703 | 4150 |
| LightGBM without calendar | CA_3 | 1.4369 | 4150 |
| Seasonal naive | CA_1 | 1.5814 | 4150 |
| Seasonal naive | CA_2 | 1.2887 | 4150 |
| Seasonal naive | CA_3 | 1.8776 | 4150 |
| Four-week weekday mean | CA_1 | 1.3364 | 4150 |
| Four-week weekday mean | CA_2 | 1.0940 | 4150 |
| Four-week weekday mean | CA_3 | 1.6020 | 4150 |
| Forecast zero (reference) | CA_1 | 2.0935 | 4150 |
| Forecast zero (reference) | CA_2 | 1.6193 | 4150 |
| Forecast zero (reference) | CA_3 | 2.7019 | 4150 |

## Weekly comparison with seasonal naive

| Method | Weeks with lower MAE | Smallest difference | Median difference | Largest difference |
|---|---|---|---|---|
| ETS | 12 of 12 | -0.3983 | -0.3157 | -0.1187 |
| LightGBM | 12 of 12 | -0.4327 | -0.4022 | -0.2390 |
| LightGBM without calendar | 12 of 12 | -0.4363 | -0.4033 | -0.2433 |
| Four-week weekday mean | 12 of 12 | -0.3369 | -0.2495 | -0.0886 |
| Forecast zero (reference) | 0 of 12 | +0.4057 | +0.5319 | +0.7676 |

Weekly MAE figure: `reports/figures/validation_weekly_mae.png`.

## Checks

- PASS: every method has the same forecast targets
- PASS: every forecast has an actual value
- PASS: every series has a MASE scale
