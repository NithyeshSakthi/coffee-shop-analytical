{{ config(severity  = 'warn', store_failures = true, tags = ['finance']) }}

SELECT 
    order_id, 
    ordered_at, 
    items_total, 
    paid_total, 
    payment_gap
FROM {{ref('fct_orders')}}
WHERE order_status = 'completed'
AND is_payment_mismatch