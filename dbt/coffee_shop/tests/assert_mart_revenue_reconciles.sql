-- The daily mart must contain exactly the revenue of completed order lines.
with 
fact as (
    select coalesce(sum(line_amount), 0) as revenue
    from {{ ref('fct_order_items') }}
    where order_status = 'completed'
),

mart as (
    select coalesce(sum(revenue), 0) as revenue
    from {{ ref('mart_daily_sales') }}
)

select fact.revenue as fact_revenue,
       mart.revenue as mart_revenue
from fact
cross join mart
where abs(fact.revenue - mart.revenue) > 0.01