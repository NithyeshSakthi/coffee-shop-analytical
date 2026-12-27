WITH
history AS(
    SELECT * FROM {{ ref('customers_snapshot') }}
),
versions AS(
    SELECT 
        {{ dbt_utils.generate_surrogate_key(['customer_id', 'dbt_valid_from']) }} AS customer_sk,
        customer_id,
        {{ clean_text('first_name') }} || ' ' || {{ clean_text('last_name') }} AS full_name,
        nullif(LOWER(TRIM(email)), '') AS email,
        {{ clean_text('city') }} AS city,
        LOWER(TRIM(loyalty_tier)) AS loyalty_tier,
        LAG(LOWER(TRIM(loyalty_tier))) OVER(PARTITION BY customer_id ORDER BY dbt_valid_from) AS previous_loyalty_tier,
        CASE 
            WHEN row_number() OVER(PARTITION BY customer_id ORDER BY dbt_valid_from) = 1
            THEN '1900-01-01'::timestamp_ntz 
            ELSE dbt_valid_from
        END AS valid_from,
        COALESCE(dbt_valid_to, '9999-12-31'::timestamp_ntz) AS valid_to,
        dbt_valid_to IS NULL AS is_current
    FROM history
),
guest AS (
    SELECT 
        {{ dbt_utils.generate_surrogate_key([" 'guest' "]) }} AS customer_ck,
        -1 AS cusomer_id,
        'Guest' AS full_name,
        null AS email,
        null AS city,
        'none' AS loyalty_tier,
        null AS previous_loyalty_tier,
        '1900-01-01'::timestamp_ntz AS valid_from,
        '9999-12-31'::timestamp_ntz AS valid_to,
        true AS is_current
)
SELECT * FROM versions
UNION ALL
SELECT * FROM guest