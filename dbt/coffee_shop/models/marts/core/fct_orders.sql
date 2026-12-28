with 
orders as ( 
    select * from {{ ref('stg_raw__orders') }}
    ),
stores as ( 
    select store_key, store_name from {{ ref('dim_stores') }}
    ),
totals as ( 
    select * from {{ ref('int_orders__totals') }}
    )
SELECT
    o.order_id,
    COALESCE(o.customer_id, -1) AS customer_id,
    o.customer_id IS NULL AS is_guest_order,
    s.store_key,
    o.ordered_at,
    o.order_date,
    o.order_status,
    COALESCE(t.item_count, 0) AS item_count,
    COALESCE(t.items_total, 0)::number(12,2) AS items_total,
    COALESCE(t.paid_total, 0)::number(12,2) AS paid_total,
    (COALESCE(t.paid_total, 0) - COALESCE(t.items_total, 0))::number(12,2) AS payment_gap,
    o.order_status <> 'cancelled'
        AND ABS(COALESCE(t.paid_total, 0) - COALESCE(t.items_total, 0))
            > {{ var('payment_mismatch_tolerance') }} AS is_payment_mismatch
FROM orders AS o
LEFT JOIN stores AS s
    ON o.store_name = s.store_name
LEFT JOIN totals AS t
    ON t.order_id = o.order_id