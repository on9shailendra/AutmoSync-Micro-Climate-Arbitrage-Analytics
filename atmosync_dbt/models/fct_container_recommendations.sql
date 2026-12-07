
{{ config(
    materialized='table'
) }}

WITH market_candidates AS (

    SELECT
        container_id,
        route_id,
        commodity,
        current_location,
        destination,
        market,
        distance_from_container_km,
        price_inr_per_kg,
        temperature_deviation_c,
        cooling_fault_active,

        MAX(
            CASE
                WHEN LOWER(market) = LOWER(destination)
                THEN price_inr_per_kg
            END
        ) OVER (
            PARTITION BY container_id
        ) AS destination_price,

        MAX(
            CASE
                WHEN LOWER(market) = LOWER(destination)
                THEN distance_from_container_km
            END
        ) OVER (
            PARTITION BY container_id
        ) AS destination_distance_km

    FROM {{ ref('int_market_opportunities') }}

),

alternative_markets AS (

    SELECT
        *,

        ROUND(
            price_inr_per_kg - destination_price,
            2
        ) AS price_difference_inr,

        ROUND(
            (price_inr_per_kg - destination_price)
            / NULLIF(destination_price, 0) * 100,
            2
        ) AS price_premium_pct,

        ROUND(
            distance_from_container_km
            - destination_distance_km,
            2
        ) AS additional_distance_km

    FROM market_candidates

    WHERE LOWER(market) <> LOWER(destination)
      AND price_inr_per_kg IS NOT NULL
      AND destination_price IS NOT NULL
      AND destination_distance_km IS NOT NULL

),

transport_estimates AS (

    SELECT
        *,

        20.00 AS transport_cost_per_km_inr,

        ROUND(
            additional_distance_km * 20.00,
            2
        ) AS additional_transport_cost_inr,

        ROUND(
            price_difference_inr
            - (additional_distance_km * 20.00),
            2
        ) AS net_price_advantage_per_kg

    FROM alternative_markets

),

ranked_markets AS (

    SELECT
        *,

        ROW_NUMBER() OVER (
            PARTITION BY container_id
            ORDER BY
                net_price_advantage_per_kg DESC,
                distance_from_container_km ASC
        ) AS market_rank

    FROM transport_estimates

)

SELECT
    container_id,
    route_id,
    commodity,
    current_location,
    destination,

    market AS alternative_market,
    market_rank,

    ROUND(distance_from_container_km, 2)
        AS distance_from_container_km,

    ROUND(destination_distance_km, 2)
        AS destination_distance_km,

    additional_distance_km,

    transport_cost_per_km_inr,
    additional_transport_cost_inr,

    price_inr_per_kg,
    destination_price,
    price_difference_inr,
    price_premium_pct,

    net_price_advantage_per_kg,

    temperature_deviation_c,
    cooling_fault_active,

    'STRAIGHT-LINE DISTANCE'
        AS distance_type,

    CASE
        WHEN cooling_fault_active = TRUE
          OR temperature_deviation_c >= 5
            THEN 'HIGH - INSPECT FIRST'

        WHEN temperature_deviation_c >= 2
            THEN 'MEDIUM - MONITOR'

        ELSE 'LOW - NORMAL'
    END AS temperature_risk_status,

    CASE
        WHEN cooling_fault_active = TRUE
          OR temperature_deviation_c >= 5
            THEN 'INSPECT CONTAINER FIRST'

        WHEN net_price_advantage_per_kg > 0
            THEN 'EVALUATE REROUTING'

        ELSE 'CONTINUE TO DESTINATION'
    END AS recommended_action

FROM ranked_markets

WHERE market_rank <= 3
