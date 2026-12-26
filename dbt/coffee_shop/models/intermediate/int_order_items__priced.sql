WITH 
items AS (
    SELECT * FROM {{ref('stg_raw__order_items')}}
),
orders AS (
    SELECT order_id, customer_id, store_name, ordered_at, order_date, order_status
    FROM {{ ref('stg_raw__orders') }}
),
prices AS (
    SELECT 
        product_id,
        unit_price,
        CASE 
            WHEN row_number() OVER (PARTITION BY product_id ORDER BY dbt_valid_from) = 1
            THEN '1900-01-01' :: timestamp_ntz
            ELSE dbt_valid_from 
        END AS valid_from,
        COALESCE(dbt_valid_to, '9999-12-31' :: timestamp_ntz) AS valid_to
    FROM {{ ref('products_snapshot') }} 
)
SELECT 
    i.order_item_id,
    i.order_id,
    o.customer_id,
    o.store_name,
    o.ordered_at,
    o.order_date,
    o.order_status,
    i.product_id,
    i.quantity,
    p.unit_price,
    (i.quantity * p.unit_price) AS line_amount
FROM items AS i
INNER JOIN orders AS o 
    ON i.order_id = o.order_id
LEFT JOIN prices AS p
    ON i.product_id = p.product_id
    AND o.ordered_at >= p.valid_from
    AND o.ordered_at < p.valid_to 