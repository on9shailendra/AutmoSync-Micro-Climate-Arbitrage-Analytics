
{{ config(
    materialized='table'
) }}

SELECT
    container_id,
    route_id,
    commodity,
    origin,
    destination,

    COUNT(*) AS total_readings,

    ROUND(
        AVG(internal_temperature_c), 2
    ) AS avg_internal_temperature_c,

    ROUND(
        MAX(internal_temperature_c), 2
    ) AS max_internal_temperature_c,

    ROUND(
        MIN(internal_temperature_c), 2
    ) AS min_internal_temperature_c,

    ROUND(
        AVG(temperature_deviation_c), 2
    ) AS avg_temperature_deviation_c,

    ROUND(
        MAX(temperature_deviation_c), 2
    ) AS max_temperature_deviation_c,

    COUNT_IF(
        cooling_fault_active = TRUE
    ) AS cooling_fault_events,

    ROUND(
        AVG(internal_humidity_pct), 2
    ) AS avg_internal_humidity_pct,

    ROUND(
        AVG(vibration_g), 3
    ) AS avg_vibration_g,

    MIN(event_ts) AS first_event_time,
    MAX(event_ts) AS last_event_time

FROM {{ ref('stg_container_telemetry') }}

GROUP BY
    container_id,
    route_id,
    commodity,
    origin,
    destination
