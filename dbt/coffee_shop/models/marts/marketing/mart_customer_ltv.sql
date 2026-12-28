WITH 
completed AS(
    SELECT * FROM {{ ref('fct_orders') }}
    WHERE order_status = 'completed' 
    AND NOT is_guest_order
),
as_of AS (
    SELECT MAX(order_date) AS as_of_date FROM {{ref('fct_orders')}}
),
current_customers AS (
    SELECT 
        customer_id, 
        full_name, 
        loyalty_tier
    FROM {{ ref('dim_customers') }}
    WHERE is_current
)
SELECT 
    c.customer_id,
    cc.full_name,
    cc.loyalty_tier as current_loyalty_tier,
    MIN(c.order_date) AS first_order_date,
    MAX(c.order_date) AS last_order_date,
    COUNT(*) AS completed_orders,
    SUM(c.items_total) AS lifetime_revenue,
    ROUND(AVG(c.items_total),2) AS avg_order_value,
    datediff(day, MAX(c.order_date), MAX(a.as_of_date)) AS days_since_last_order
FROM completed AS c
CROSS JOIN as_of AS a
LEFT JOIN current_customers AS cc
ON c.customer_id = cc.customer_id
GROUP BY 1,2,3