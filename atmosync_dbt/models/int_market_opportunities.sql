
{{ config(
    materialized='table'
) }}

WITH latest_prices AS (

    SELECT
        commodity,
        market,
        price_date,
        price_inr_per_kg

    FROM {{ ref('commodity_prices') }}

    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY commodity, market
        ORDER BY price_date DESC
    ) = 1

),

container_markets AS (

    SELECT
        c.container_id,
        c.route_id,
        c.commodity,
        c.current_location,
        c.latitude AS container_latitude,
        c.longitude AS container_longitude,
        c.destination,
        c.temperature_deviation_c,
        c.cooling_fault_active,

        m.market,
        m.state,
        m.latitude AS market_latitude,
        m.longitude AS market_longitude,

        p.price_date,
        p.price_inr_per_kg

    FROM {{ ref('int_latest_container_status') }} c

    CROSS JOIN {{ ref('markets') }} m

    LEFT JOIN latest_prices p
        ON LOWER(c.commodity) = LOWER(p.commodity)
        AND LOWER(m.market) = LOWER(p.market)

)

SELECT
    *,

    ROUND(
        6371 * 2 * ASIN(
            SQRT(
                POWER(
                    SIN(
                        RADIANS(
                            market_latitude - container_latitude
                        ) / 2
                    ), 2
                )
                +
                COS(RADIANS(container_latitude))
                * COS(RADIANS(market_latitude))
                * POWER(
                    SIN(
                        RADIANS(
                            market_longitude - container_longitude
                        ) / 2
                    ), 2
                )
            )
        ), 2
    ) AS distance_from_container_km

FROM container_markets
