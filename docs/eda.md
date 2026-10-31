# Exploratory analysis of the training period

Cohort: 50 products x 3 stores = 150 series. Data through 2015-12-06 only. Per-series statistics use the final year of training (2014-12-07 to 2015-12-06); first-sale dates use all training data.

## Sales by zero-share group

| Group | Series | Mean units/day | Median units/day | Median variance | Median zero share | Median longest zero run (days) | Mean units/day, last 28 days | Median first sale |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| low | 51 | 4.63 | 3.0 | 6.16 | 22.2% | 7 | 4.45 | 2011-08-21 |
| mid | 51 | 1.36 | 1.0 | 2.01 | 44.1% | 11 | 1.39 | 2011-07-30 |
| high | 48 | 0.59 | 0.0 | 0.79 | 67.9% | 42 | 0.37 | 2011-12-12 |

## Weekday and store pattern (final training year)

Mean units per series-day:

| Weekday | CA_1 | CA_2 | CA_3 |
|---|---:|---:|---:|
| Monday | 2.19 | 1.21 | 3.26 |
| Tuesday | 1.84 | 1.08 | 2.87 |
| Wednesday | 1.86 | 1.16 | 2.72 |
| Thursday | 1.74 | 1.07 | 2.71 |
| Friday | 2.08 | 1.30 | 2.91 |
| Saturday | 2.74 | 1.74 | 3.60 |
| Sunday | 2.95 | 1.79 | 3.83 |

- Busiest day: Sunday; quietest day: Thursday; ratio 1.55.
- Store means: CA_1 2.20, CA_2 1.34, CA_3 3.13.

## Autocorrelation (median over series in each group, final training year)

| Group | Lag 1 | Lag 7 | Lag 14 | Lag 28 |
|---|---:|---:|---:|---:|
| low | 0.18 | 0.17 | 0.14 | 0.10 |
| mid | 0.09 | 0.14 | 0.09 | 0.08 |
| high | 0.07 | 0.08 | 0.07 | 0.04 |

## Unusually low days in training

Cohort total divided by the mean of the previous 28 days; the ten lowest ratios.

| Date | Weekday | Units | Ratio to previous 28 days | Calendar event |
|---|---|---:|---:|---|
| 2011-12-25 | Sunday | 0 | 0.00 | Christmas |
| 2012-12-25 | Tuesday | 0 | 0.00 | Christmas |
| 2013-12-25 | Wednesday | 0 | 0.00 | Christmas |
| 2014-12-25 | Thursday | 0 | 0.00 | Christmas |
| 2011-03-24 | Thursday | 106 | 0.50 | none |
| 2011-04-21 | Thursday | 88 | 0.50 | none |
| 2011-04-25 | Monday | 87 | 0.51 | none |
| 2013-11-29 | Friday | 205 | 0.52 | none |
| 2011-04-14 | Thursday | 102 | 0.55 | none |
| 2013-11-21 | Thursday | 228 | 0.55 | none |

## Figures

- `reports/figures/eda_aggregate.png`: daily cohort total with a trailing 28-day mean; Christmas Days marked.
- `reports/figures/eda_weekday_store.png`: mean units per series-day by weekday and store.
- `reports/figures/eda_examples.png`: the preselected example product from each group, last 16 training weeks.
- `reports/figures/eda_acf.png`: median autocorrelation by group, lags 1-28.

## Notes

- I describe the training period only, so nothing here uses validation or test data.
- Part of the rise in the aggregate level comes from cohort products that started selling after 2011, not only from growth in existing products.
- Low-sales days that match a calendar event are only a coincidence in timing; I do not infer stockouts or promotions from these patterns.
