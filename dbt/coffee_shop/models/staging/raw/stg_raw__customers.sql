WITH source AS (
    SELECT * FROM {{ source('raw', 'raw_customers') }}
)
SELECT 
    customer_id,
    {{clean_text('first_name')}} AS first_name,
    {{clean_text('last_name') }} AS last_name,
    nullif(lower(trim(email)), '') AS email,
    {{clean_text('city')}} AS city,
    signup_date AS signup_date,
    lower(trim(loyalty_tier))AS loyalty_tier,
    updated_at
FROM source