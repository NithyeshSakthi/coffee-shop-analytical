{% macro generate_schema_name(custom_schema_name, node) %}
    {%if custom_schema_name is none%}
        {{target.schema}}
    {%elif target.name == 'prod' %}
        {{custom_schema_name | trim}}
    {%else %}
        {{target.schema}}_{{custom_schema_name | trim}}
    {%endif%}
{% endmacro %} 
{#1.if no schema specified use defalut -> target.schema
2.ifelse running in prod use specified schema name -> custom_chema_name
3.else combine them -> target.customschema
#}