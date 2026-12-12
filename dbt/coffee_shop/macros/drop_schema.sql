{% macro drop_schema(schema_name) %}
    {%if not schema_name.upper().startswith('PR_')%}
        {{exceptions.raise_compiler_error('Refusing to drop ' ~ schema_name ~ ': only PR_ schemas')}}
    {% endif %}
    {% for suffix in ['','_SNAPSHOTS','_REFERENCE','_ELEMENTARY'] %}
        {% do run_query('drop schema if exists'  ~ target.database ~ '.' ~ schema_name ~ suffix ~ ' cascade') %}
    {% endfor %}

{% endmacro %}