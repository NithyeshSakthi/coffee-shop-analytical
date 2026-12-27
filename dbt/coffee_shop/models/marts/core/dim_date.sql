WITH 
spine AS (
    {{ dbt_utils.date_spine(
        datepart = "day",
        start_date = "cast('" ~ var('orders_start_date') ~ "' as date)",
        end_date = "dateadd(year, 1, current_date)"
    ) }}

)
SELECT 
    date_day::date AS date_day,
    dayname(date_day) AS  day_name,
    dayofweekiso(date_day) AS iso_day_of_week,
    dayofweekiso(date_day) in (6,7) AS is_weekend,
    weekiso(date_day)  AS iso_week,
    month(date_day) AS month_num,
    monthname(date_day) AS month_name,
    quarter(date_day) AS quarter_num,
    year(date_day) AS year_num
FROM spine