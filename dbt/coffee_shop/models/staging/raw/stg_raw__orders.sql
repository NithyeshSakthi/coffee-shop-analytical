WITH 
source AS ( 
    SELECT * FROM {{source('raw','raw_orders')}}
    ),
renamed AS(
    SELECT 
        order_id, 
        coalesce (customer_id, 0) AS customer_id,
        order_ts AS ordered_at,
        order_ts::date AS order_date, 
        LOWER(TRIM(status)) AS order_status,
        TRIM(store) AS store_name_raw,
        _loaded_at
    FROM source
),
standardised AS(
    SELECT 
        order_id,
        nullif(customer_id, 0) AS customer_id,
        ordered_at,
        order_date,
        order_status,
        initcap(store_name_raw) AS store_name,
        _loaded_at
    FROM renamed
)
SELECT * FROM standardised 
QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY _loaded_at DESC, ordered_at DESC) = 1