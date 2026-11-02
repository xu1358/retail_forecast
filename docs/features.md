# LightGBM features

All features are known at the forecast origin t: sales up to and including t, or the calendar of the target day t + h, which I treat as a known schedule.

| Feature | Definition |
|---|---|
| `item_id` | Product (categorical) |
| `store_id` | Store (categorical) |
| `horizon` | Days ahead, 1 to 7 |
| `lag_0` | Sales on the origin day t |
| `lag_1` | Sales on t - 1 |
| `lag_6` | Sales on t - 6 |
| `lag_13` | Sales on t - 13 |
| `lag_27` | Sales on t - 27 |
| `mean_7` | Mean sales over the 7 days ending at t |
| `mean_28` | Mean sales over the 28 days ending at t |
| `mean_56` | Mean sales over the 56 days ending at t |
| `std_7` | Standard deviation of sales over the 7 days ending at t |
| `std_28` | Standard deviation of sales over the 28 days ending at t |
| `std_56` | Standard deviation of sales over the 56 days ending at t |
| `zero_share_28` | Share of zero-sales days in the 28 days ending at t |
| `zero_share_56` | Share of zero-sales days in the 56 days ending at t |
| `target_lag_7` | Sales 7 days before the target day (on or before t) |
| `target_lag_14` | Sales 14 days before the target day |
| `target_lag_28` | Sales 28 days before the target day |
| `weekday` | Weekday of the target day (categorical) |
| `month` | Month of the target day |
| `weekend` | 1 if the target day is Saturday or Sunday |
| `event_type` | Calendar event type on the target day, or none (categorical) |
| `snap_CA` | 1 if the target day is a SNAP day in California |
| `doy_sin` | Day of year of the target day, sine |
| `doy_cos` | Day of year of the target day, cosine |

The calendar ablation drops `event_type`, `snap_CA`.
