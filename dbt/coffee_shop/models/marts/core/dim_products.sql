SELECT 
    product_id,
    product_name,
    category,
    unit_price AS current_unit_price,
    is_active
FROM {{ ref('stg_raw__products') }}