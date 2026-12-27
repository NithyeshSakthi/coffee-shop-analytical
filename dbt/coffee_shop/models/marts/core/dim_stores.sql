SELECT 
    stores.store_key,
    stores.store_name,
    stores.city,
    stores.opened_date,
    regions.region,
    regions.state_code
FROM {{ ref('stg_raw__stores') }} AS stores
LEFT JOIN {{ ref('store_regions') }} AS regions
    ON stores.store_name = regions.store_name