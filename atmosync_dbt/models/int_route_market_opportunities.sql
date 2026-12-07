
{{ config(
    materialized='table'
) }}

WITH route_waypoints AS (

    SELECT
        r.route_id,
        r.commodity,
        TRIM(w.value::STRING) AS waypoint

    FROM {{ ref('routes') }} r,
    LATERAL FLATTEN(
        INPUT => SPLIT(r.waypoints, ' -> ')
    ) w

),

route_markets AS (

    SELECT
        c.container_id,
        c.route_id,
        c.commodity,
        c.current_location,
        c.destination,
        c.temperature_deviation_c,
        c.cooling_fault_active,

        o.waypoint AS market,

        m.state,
        m.price_date,
        m.price_inr_per_kg,
        m.distance_from_container_km

    FROM {{ ref('int_market_opportunities') }} m

    INNER JOIN {{ ref('int_latest_container_status') }} c
        ON m.container_id = c.container_id

    INNER JOIN route_waypoints o
        ON c.route_id = o.route_id
        AND LOWER(m.market) = LOWER(o.waypoint)

)

SELECT *
FROM route_markets
