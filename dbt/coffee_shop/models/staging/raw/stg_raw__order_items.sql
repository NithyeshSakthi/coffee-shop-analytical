WITH source AS (
    SELECT * FROM {{ source('raw', 'raw_order_items') }} 
)
SELECT 
    order_item_id, 
    order_id, 
    product_id, 
    quantity 
FROM source