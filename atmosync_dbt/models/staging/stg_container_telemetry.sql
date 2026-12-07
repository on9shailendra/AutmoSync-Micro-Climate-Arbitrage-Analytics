
{{ config(
    materialized='view'
) }}

SELECT
    RECORD:container_id::STRING AS container_id,
    RECORD:route_id::STRING AS route_id,
    RECORD:commodity::STRING AS commodity,

    RECORD:origin::STRING AS origin,
    RECORD:destination::STRING AS destination,
    RECORD:current_location::STRING AS current_location,

    RECORD:latitude::FLOAT AS latitude,
    RECORD:longitude::FLOAT AS longitude,
    RECORD:route_progress_pct::FLOAT AS route_progress_pct,

    RECORD:ambient_temperature_c::FLOAT AS ambient_temperature_c,
    RECORD:ambient_humidity_pct::FLOAT AS ambient_humidity_pct,

    RECORD:internal_temperature_c::FLOAT AS internal_temperature_c,
    RECORD:internal_humidity_pct::FLOAT AS internal_humidity_pct,

    RECORD:vibration_g::FLOAT AS vibration_g,
    RECORD:ideal_temperature_c::FLOAT AS ideal_temperature_c,

    RECORD:shelf_life_days_at_ideal::FLOAT AS shelf_life_days_at_ideal,
    RECORD:temperature_deviation_c::FLOAT AS temperature_deviation_c,

    RECORD:cooling_fault::BOOLEAN AS cooling_fault,
    RECORD:cooling_fault_active::BOOLEAN AS cooling_fault_active,

    RECORD:cooling_strength::FLOAT AS cooling_strength,

    RECORD:event_ts::TIMESTAMP_TZ AS event_ts,

    INGESTED_AT AS ingested_at

FROM ATMOSYNC_DB.RAW_DATA.RAW_TELEMETRY
