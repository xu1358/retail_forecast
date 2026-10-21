# Cohort selection

I select products using training data only (through 2015-12-06), from FOODS_3 products sold in CA_1, CA_2, CA_3.

## Rules

1. In every store, the first positive sale is at least 365 days before the end of training.
2. In every store, there is at least one sale in the final 90 training days.
3. I rank eligible products by their zero-sales share over the final 365 training days (pooled over the stores; ties broken by item_id) and cut the ranking into three near-equal groups.
4. I sample 17, 17, 16 products from the low, mid and high zero-share groups with seed 42. Each product is kept in all stores.

## Counts

| Stage | Products |
|---|---:|
| pool | 823 |
| no sale in some store | 2 |
| first sale too recent | 47 |
| no recent sale | 67 |
| eligible | 707 |

| Group | Eligible | Zero share range | Selected | Series |
|---|---:|---|---:|---:|
| low | 236 | 0.2% to 34.0% | 17 | 51 |
| mid | 236 | 34.0% to 53.6% | 17 | 51 |
| high | 235 | 53.7% to 91.9% | 16 | 48 |
| total | 707 | | 50 | 150 |

Pilot products (10): FOODS_3_202, FOODS_3_367, FOODS_3_474, FOODS_3_599, FOODS_3_058, FOODS_3_537, FOODS_3_650, FOODS_3_210, FOODS_3_619, FOODS_3_722

Example products for figures (closest to the group median volume in CA_1): FOODS_3_598 (low), FOODS_3_537 (mid), FOODS_3_544 (high)

## Checks

- PASS: 50 products selected (or all eligible)
- PASS: no duplicate products
- PASS: every selected product is eligible
- PASS: group sizes add up
- PASS: pilot has 10 products
- PASS: one example per group
