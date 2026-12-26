WITH 
item_totals AS (
    SELECT 
        order_id,
        SUM(quantity) AS item_count,
        SUM(line_amount) AS items_total
    FROM {{ ref('int_order_items__priced') }}
    GROUP BY order_id
),
payments_totals AS (
    SELECT 
        order_id, 
        SUM(amount) AS paid_total,
        COUNT(*) AS payment_count
    FROM {{ ref('stg_raw__payments') }}
    GROUP BY order_id
) 

SELECT 
    i.order_id,
    i.item_count,
    i.items_total,
    COALESCE(p.paid_total, 0) AS paid_total,
    COALESCE(p.payment_count, 0) AS payment_count
FROM item_totals AS i
LEFT JOIN payments_totals AS p
ON i.order_id = p.order_id
