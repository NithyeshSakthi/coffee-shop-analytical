{% test is_trimmed(model, column_name) %}
SELECT {{ column_name }}
FROM {{ model }}
WHERE {{ column_name }} <> TRIM({{ column_name }})
{% endtest %}