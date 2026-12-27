SELECT 
    items.date_day AS sales_date,
    dates.day_name,
    dates.is_weekend,
    stores.store_name,
    stores.region,
    products.category,
    COUNT(distinct items.order_id) AS completed_order,
    SUM(items.quantity) AS units_sold,
    SUM(items.line_amount) AS revenue
FROM {{ ref('fct_order_items') }} AS items
INNER JOIN {{ ref('dim_stores') }} AS stores
    ON items.store_key = stores.store_key
INNER JOIN {{ ref('dim_products') }} AS products
    ON items.product_Id = products.product_id
INNER JOIN {{ ref('dim_date') }} AS dates
    ON items.date_day = dates.date_day
WHERE items.order_status = 'completed'
GROUP BY ALL