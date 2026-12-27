{% import 'common/macros.sql' as common -%}
{{ common.s3_settings(params.s3_endpoint, access_key, secret_key) }}
CREATE SECRET dwh_postgres (
    TYPE postgres,
    HOST '{{ params.dwh_host }}',
    PORT {{ params.dwh_port }},
    DATABASE {{ params.dwh_database }},
    USER '{{ params.dwh_user }}',
    PASSWORD '{{ password }}'
);

ATTACH '' AS dwh_postgres_db (TYPE postgres, SECRET dwh_postgres);

INSERT INTO dwh_postgres_db.{{ params.target_schema }}.{{ params.target_table }}
(
    time,
    latitude,
    longitude,
    depth,
    mag,
    mag_type,
    nst,
    gap,
    dmin,
    rms,
    net,
    id,
    updated,
    place,
    type,
    horizontal_error,
    depth_error,
    mag_error,
    mag_nst,
    status,
    location_source,
    mag_source
)
SELECT
    time,
    latitude,
    longitude,
    depth,
    mag,
    magType AS mag_type,
    nst,
    gap,
    dmin,
    rms,
    net,
    id,
    updated,
    place,
    type,
    horizontalError AS horizontal_error,
    depthError AS depth_error,
    magError AS mag_error,
    magNst AS mag_nst,
    status,
    locationSource AS location_source,
    magSource AS mag_source
FROM 's3://{{ params.s3_bucket }}/{{ params.layer }}/{{ params.source }}/{{ start_date }}/{{ start_date }}_00-00-00.gz.parquet';
