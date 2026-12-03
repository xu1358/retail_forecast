# Sensitivity checks (test)

Added after the early-draft feedback, using the saved forecasts only. No model was refit and no choice was changed.

## MAE from zero-sales and positive-sales days

Gain = reduction in MAE vs seasonal naive (%). The two parts are in percentage points of the seasonal naive MAE and add up to the gain. 90% intervals from resampling weeks.

| Group | Method | Zero days | MAE | from zero days | from positive days | Exact on zero days | Gain | from zero days | from positive days |
|---|---|---|---|---|---|---|---|---|---|
| all | Seasonal naive | 36.0% | 1.8142 | 0.3010 | 1.5132 | 60.4% |  |  |  |
| all | Four-week weekday mean | 36.0% | 1.5192 | 0.3024 | 1.2168 | 32.3% | +16.3% | -0.1 (-0.7 to +0.6) | +16.3 (+14.8 to +17.8) |
| all | ETS | 36.0% | 1.4528 | 0.3084 | 1.1444 | 9.3% | +19.9% | -0.4 (-1.0 to +0.2) | +20.3 (+19.2 to +21.4) |
| all | LightGBM | 36.0% | 1.3703 | 0.2205 | 1.1497 | 1.7% | +24.5% | +4.4 (+3.8 to +5.1) | +20.0 (+19.0 to +21.1) |
| all | Forecast zero (reference) | 36.0% | 2.5163 | 0.0000 | 2.5163 | 100.0% | -38.7% | +16.6 (+15.4 to +17.8) | -55.3 (-57.7 to -53.0) |
| low | Seasonal naive | 13.6% | 2.8520 | 0.2614 | 2.5906 | 31.6% |  |  |  |
| low | Four-week weekday mean | 13.6% | 2.3668 | 0.2700 | 2.0968 | 3.8% | +17.0% | -0.3 (-0.9 to +0.3) | +17.3 (+15.0 to +19.9) |
| low | ETS | 13.6% | 2.2675 | 0.2609 | 2.0066 | 2.9% | +20.5% | +0.0 (-0.5 to +0.5) | +20.5 (+18.5 to +22.2) |
| low | LightGBM | 13.6% | 2.1434 | 0.2199 | 1.9235 | 0.5% | +24.8% | +1.5 (+1.0 to +1.9) | +23.4 (+21.4 to +25.4) |
| low | Forecast zero (reference) | 13.6% | 4.7927 | 0.0000 | 4.7927 | 100.0% | -68.0% | +9.2 (+8.2 to +10.1) | -77.2 (-81.2 to -73.3) |
| mid | Seasonal naive | 34.9% | 1.6468 | 0.3599 | 1.2869 | 49.8% |  |  |  |
| mid | Four-week weekday mean | 34.9% | 1.3713 | 0.3567 | 1.0146 | 21.8% | +16.7% | +0.2 (-0.7 to +1.2) | +16.5 (+14.9 to +18.1) |
| mid | ETS | 34.9% | 1.2877 | 0.3613 | 0.9263 | 12.3% | +21.8% | -0.1 (-0.9 to +0.8) | +21.9 (+20.3 to +23.5) |
| mid | LightGBM | 34.9% | 1.2433 | 0.2844 | 0.9589 | 0.5% | +24.5% | +4.6 (+3.7 to +5.5) | +19.9 (+18.3 to +21.5) |
| mid | Forecast zero (reference) | 34.9% | 1.8485 | 0.0000 | 1.8485 | 100.0% | -12.2% | +21.9 (+20.2 to +23.5) | -34.1 (-37.5 to -30.7) |
| high | Seasonal naive | 61.1% | 0.8894 | 0.2805 | 0.6089 | 73.7% |  |  |  |
| high | Four-week weekday mean | 61.1% | 0.7758 | 0.2790 | 0.4968 | 45.5% | +12.8% | +0.2 (-2.4 to +2.6) | +12.6 (+10.9 to +14.3) |
| high | ETS | 61.1% | 0.7626 | 0.3027 | 0.4599 | 9.0% | +14.3% | -2.5 (-4.6 to -0.4) | +16.7 (+14.6 to +18.9) |
| high | LightGBM | 61.1% | 0.6837 | 0.1534 | 0.5303 | 2.7% | +23.1% | +14.3 (+12.1 to +16.3) | +8.8 (+5.9 to +11.9) |
| high | Forecast zero (reference) | 61.1% | 0.8070 | 0.0000 | 0.8070 | 100.0% | +9.3% | +31.5 (+29.0 to +34.0) | -22.3 (-25.7 to -18.7) |

## Intervals from resampling blocks of adjacent weeks

Gain vs seasonal naive (%) with 90% intervals. 'high minus low' is the difference in gain between the high and low zero-share groups.

| Slice | Method | Gain | 1 week (as in results) | 2-week blocks | 3-week blocks |
|---|---|---|---|---|---|
| all | Four-week weekday mean | +16.3 | +14.6 to +17.8 | +14.1 to +18.0 | +14.3 to +18.4 |
| low | Four-week weekday mean | +17.0 | +14.5 to +19.7 | +14.1 to +20.1 | +14.2 to +20.6 |
| mid | Four-week weekday mean | +16.7 | +14.9 to +18.5 | +14.7 to +18.5 | +14.4 to +18.6 |
| high | Four-week weekday mean | +12.8 | +9.3 to +16.0 | +9.7 to +14.5 | +10.9 to +14.6 |
| high minus low | Four-week weekday mean | -4.2 | -8.8 to -0.3 | -9.2 to -0.8 | -8.6 to -0.8 |
| all | ETS | +19.9 | +18.8 to +21.0 | +18.8 to +21.0 | +19.0 to +20.9 |
| low | ETS | +20.5 | +18.3 to +22.5 | +18.7 to +22.7 | +19.1 to +22.1 |
| mid | ETS | +21.8 | +20.3 to +23.3 | +20.2 to +23.3 | +19.9 to +23.4 |
| high | ETS | +14.3 | +11.0 to +17.2 | +11.8 to +15.9 | +12.0 to +16.2 |
| high minus low | ETS | -6.2 | -10.9 to -1.6 | -10.5 to -3.2 | -9.8 to -3.1 |
| all | LightGBM | +24.5 | +23.2 to +25.6 | +23.2 to +25.4 | +23.4 to +25.6 |
| low | LightGBM | +24.8 | +22.9 to +26.8 | +22.8 to +26.8 | +22.8 to +27.0 |
| mid | LightGBM | +24.5 | +22.9 to +26.0 | +23.0 to +26.1 | +23.0 to +26.1 |
| high | LightGBM | +23.1 | +18.8 to +27.4 | +20.1 to +25.7 | +20.4 to +25.8 |
| high minus low | LightGBM | -1.7 | -6.6 to +3.1 | -5.9 to +1.9 | -5.8 to +2.1 |
| all | Forecast zero (reference) | -38.7 | -41.4 to -36.0 | -41.1 to -37.0 | -41.0 to -36.4 |
| low | Forecast zero (reference) | -68.0 | -72.2 to -64.0 | -72.4 to -63.3 | -72.0 to -62.6 |
| mid | Forecast zero (reference) | -12.2 | -15.9 to -8.4 | -16.9 to -9.2 | -16.8 to -8.9 |
| high | Forecast zero (reference) | +9.3 | +4.4 to +14.2 | +5.3 to +12.0 | +5.2 to +12.8 |
| high minus low | Forecast zero (reference) | +77.3 | +70.8 to +83.9 | +69.3 to +83.3 | +67.8 to +83.5 |

Check: 1-week resampling here matches the results report to within 0.00 percentage points.

## Weeks with lower MAE than seasonal naive

| Group | Method | Weeks better | Weekly gain: min | median | max |
|---|---|---|---|---|---|
| all | Four-week weekday mean | 12 of 12 | +7.9% | +16.4% | +21.3% |
| all | ETS | 12 of 12 | +16.6% | +19.6% | +24.5% |
| all | LightGBM | 12 of 12 | +19.5% | +24.9% | +27.1% |
| all | Forecast zero (reference) | 0 of 12 | -48.2% | -38.8% | -30.2% |
| low | Four-week weekday mean | 12 of 12 | +6.3% | +16.5% | +29.8% |
| low | ETS | 12 of 12 | +11.4% | +20.6% | +27.2% |
| low | LightGBM | 12 of 12 | +19.5% | +24.0% | +33.0% |
| low | Forecast zero (reference) | 0 of 12 | -82.0% | -68.3% | -53.6% |
| mid | Four-week weekday mean | 12 of 12 | +8.8% | +17.1% | +22.6% |
| mid | ETS | 12 of 12 | +16.3% | +21.8% | +27.0% |
| mid | LightGBM | 12 of 12 | +16.5% | +24.6% | +30.6% |
| mid | Forecast zero (reference) | 1 of 12 | -24.6% | -12.2% | +1.1% |
| high | Four-week weekday mean | 11 of 12 | -4.0% | +14.9% | +22.1% |
| high | ETS | 12 of 12 | +0.6% | +16.6% | +21.0% |
| high | LightGBM | 12 of 12 | +9.3% | +23.5% | +34.3% |
| high | Forecast zero (reference) | 9 of 12 | -7.8% | +8.2% | +27.2% |
