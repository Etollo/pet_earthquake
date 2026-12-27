{% macro s3_settings(endpoint, access_key, secret_key) -%}
SET TIMEZONE='UTC';
INSTALL httpfs;
LOAD httpfs;
SET s3_url_style = 'path';
SET s3_endpoint = '{{ endpoint }}';
SET s3_access_key_id = '{{ access_key }}';
SET s3_secret_access_key = '{{ secret_key }}';
SET s3_use_ssl = FALSE;
{%- endmacro %}

{% macro drop_table(schema, table) -%}
DROP TABLE IF EXISTS {{ schema }}."{{ table }}"
{%- endmacro %}

{% macro create_stg_table(stg_schema, tmp_table, source_schema, source_table, aggregation, ds) -%}
CREATE TABLE {{ stg_schema }}."{{ tmp_table }}" AS
SELECT
    time::date AS date,
    {{ aggregation }}
FROM
    {{ source_schema }}.{{ source_table }}
WHERE
    time::date = '{{ ds }}'
GROUP BY 1
{%- endmacro %}

{% macro delete_target_rows(target_schema, target_table, stg_schema, tmp_table) -%}
DELETE FROM {{ target_schema }}.{{ target_table }}
WHERE date IN
(
    SELECT date FROM {{ stg_schema }}."{{ tmp_table }}"
)
{%- endmacro %}

{% macro insert_target_rows(target_schema, target_table, stg_schema, tmp_table) -%}
INSERT INTO {{ target_schema }}.{{ target_table }}
SELECT * FROM {{ stg_schema }}."{{ tmp_table }}"
{%- endmacro %}
