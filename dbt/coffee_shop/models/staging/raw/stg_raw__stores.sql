WITH source AS (
    SELECT * FROM {{ source('raw','raw_stores') }}
)
SELECT 
    {{ dbt_utils.generate_surrogate_key(['TRIM(store_name)']) }} AS store_key,
    TRIM(store_name) AS store_name,
    {{clean_text('city')}} AS city,
    opened_date
FROM source