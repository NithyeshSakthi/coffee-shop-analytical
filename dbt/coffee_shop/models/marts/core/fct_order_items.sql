-- Grain: one row per order line. Microbatch: dbt processes one day per batch and
-- filters every upstream model that has `event_time` configured.
{{ config(
    materialized = 'incremental',
    incremental_strategy = 'microbatch',
    event_time = 'ordered_at',
    batch_size = 'day',
    begin = '2024-01-01',
    lookback = 3,
    on_schema_change = 'append_new_columns'
) }}

with items as (
    select * from {{ ref('int_order_items__priced') }}
),

customers as (
    select customer_sk, customer_id, valid_from, valid_to from {{ ref('dim_customers') }}
),

stores as (
    select store_key, store_name from {{ ref('dim_stores') }}
)

select
    items.order_item_id,
    items.order_id,
    customers.customer_sk,
    coalesce(items.customer_id, -1)   as customer_id,
    stores.store_key,
    items.store_name,
    items.product_id,
    items.order_date                  as date_day,
    items.ordered_at,
    items.order_status,
    items.quantity,
    items.unit_price,
    items.line_amount
from items
left join customers                                   -- point-in-time (SCD2) join
    on coalesce(items.customer_id, -1) = customers.customer_id
   and items.ordered_at >= customers.valid_from
   and items.ordered_at <  customers.valid_to
left join stores on items.store_name = stores.store_name