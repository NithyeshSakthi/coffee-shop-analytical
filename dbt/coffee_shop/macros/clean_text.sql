{#fix capitalization, trim, null if empty#}
{% macro clean_text(column_name) %}
    nullif(initcap(trim({{ column_name }})), '')
{% endmacro %}