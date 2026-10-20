# Data quality: daily sales panel

Department FOODS_3, stores CA_1, CA_2, CA_3: 823 products, 2,469 series, 1,941 days (2011-01-29 to 2016-05-22).
Output: `data/processed/daily_sales.parquet`.

## Row counts

| Stage | Rows |
|---|---:|
| Raw sales table (series) | 30,490 |
| After department and store filter (series) | 2,469 |
| After melt (series x days) | 4,792,329 |
| After calendar join | 4,792,329 |
| Days without a calendar match | 0 |

## Checks

- PASS: sales_train_evaluation.csv matches manifest checksum
- PASS: calendar.csv matches manifest checksum
- PASS: every product is in all stores
- PASS: series x days rows after melt
- PASS: calendar join kept the row count
- PASS: every day matched a calendar row
- PASS: item_id + store_id + date is unique
- PASS: every series has all 1941 days
- PASS: no missing units
- PASS: units are whole numbers >= 0

## Training period (through 2015-12-06)

- Series selling on the first day: 812
- Series whose first sale is later: 1,653 (latest first sale: 2015-09-11)
- Series with no sales in training: 4
- Zero-sales days: 55.7% overall, 42.0% after each series' first sale
- Median daily total: 6,030 units
- Christmas Day totals: 2011: 8, 2012: 5, 2013: 5, 2014: 6

## Notes

- I keep zeros as recorded. A zero can mean no purchases, a closure, the product being unavailable, or the product not yet being sold, and the data cannot tell these apart.
- Zeros before a series' first sale most likely mean the product was not yet offered, so modeling starts each series at its first positive sale.
- Christmas totals far below a normal day point to store closures. Christmas 2015 is in the validation period, so I fix how it is handled before looking at validation results.
- Prices are left out of the panel because the weekly price table does not show when each price became known.
