WITH souruce AS(
    SELECT * FROM {{ src('raw', 'raw_products') }}
)