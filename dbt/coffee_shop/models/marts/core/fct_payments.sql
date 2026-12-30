{{
    config(
        materialized = 'incremental',
        incremental_strategy = 'merge',
        unique_key = 'payment_id',
        on_schema_change = 'append_new_columns'
    )
}}

-- Grain: one row per payment. Merge on payment_id; 3-day lookback catches late payments.
select
    payment_id,
    order_id,
    payment_method,
    amount,
    paid_at,
    paid_at::date as paid_date
from {{ ref('stg_raw__payments') }}

{% if is_incremental() %}
where paid_at > (select dateadd(day, -3, max(paid_at)) from {{ this }})
{% endif %}