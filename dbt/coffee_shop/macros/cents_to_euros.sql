{% macro cents_to_euros(column_name, precesion=2) %}
    round({{column_name}}/ 100.0, {precesion})
{% endmacro %}