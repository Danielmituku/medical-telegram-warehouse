/*
    Macro: generate_schema_name
    
    This macro customizes how dbt generates schema names.
    By default, dbt prefixes schema names with the target schema.
    This macro allows us to use exact schema names as specified.
*/

{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- set default_schema = target.schema -%}
    
    {%- if custom_schema_name is none -%}
        {{ default_schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}

