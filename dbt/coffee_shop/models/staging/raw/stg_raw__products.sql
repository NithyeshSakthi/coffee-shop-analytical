WITH 
source AS(
    SELECT * FROM  {{ source('raw', 'raw_products') }}
)
SELECT 
    product_id,
    trim(product_name) AS product_name,
    lower(trim(category)) AS category,
    unit_price,
    is_active,
    updated_at
FROM source
