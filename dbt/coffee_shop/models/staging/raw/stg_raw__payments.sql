WITH source AS (
    SELECT * FROM {{ source('raw', 'raw_payments') }}
)
SELECT 
    payment_id, 
    order_id, 
    LOWER(TRIM(payment_method)) AS payment_method, 
    amount_cents, 
    {{cents_to_euros('amount_cents')}} AS amount,
    created_at AS paid_at,
    _loaded_at
FROM source