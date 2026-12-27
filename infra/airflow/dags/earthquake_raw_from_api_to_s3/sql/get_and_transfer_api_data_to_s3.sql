{% import 'common/macros.sql' as common -%}
{{ common.s3_settings(params.s3_endpoint, access_key, secret_key) }}
COPY
(
    SELECT
        *
    FROM
        read_csv_auto('{{ params.api_url }}?format=csv&starttime={{ start_date }}&endtime={{ end_date }}') AS res
) TO 's3://{{ params.s3_bucket }}/{{ params.layer }}/{{ params.source }}/{{ start_date }}/{{ start_date }}_00-00-00.gz.parquet';
