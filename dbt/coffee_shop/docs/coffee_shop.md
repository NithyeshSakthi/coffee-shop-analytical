{% docs __overview__ %}
# Coffee Shop Analytics
Daily sales, customer and payment data for three coffee shops (Berlin, Leipzig).
Data is **synthetic**. Start with `fct_order_items` (one row per order line) and `mart_daily_sales`.
{% enddocs %}

{% docs order_status %}
| status    | meaning                                         |
|-----------|-------------------------------------------------|
| completed | Paid and served; counts as revenue              |
| cancelled | Cancelled before payment; never paid            |
| returned  | Refunded after payment; excluded from revenue   |
{% enddocs %}

{% docs payment_gap %}
`paid_total - items_total` in EUR. Positive = overpaid, negative = underpaid.
Gaps up to `payment_mismatch_tolerance` (0.01 EUR) are treated as rounding.
{% enddocs %}   