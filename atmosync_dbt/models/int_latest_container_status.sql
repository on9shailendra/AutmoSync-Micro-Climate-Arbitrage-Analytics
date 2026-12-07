
{{ config(
    materialized='table'
) }}

SELECT
    *
FROM {{ ref('stg_container_telemetry') }}

QUALIFY ROW_NUMBER() OVER (
    PARTITION BY container_id
    ORDER BY event_ts DESC, ingested_at DESC
) = 1
