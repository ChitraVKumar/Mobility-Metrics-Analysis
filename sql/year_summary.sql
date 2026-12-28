-- Headline numbers per study year, with growth on the year before.
WITH yearly AS (
    SELECT
        study_year,
        COUNT(*) AS rides,
        AVG(CAST(rider_type = 'member' AS INTEGER)) AS member_share,
        -- December 2023 is left out: its e-bike flag looks wrong (see the report).
        AVG(CAST(rideable_type = 'electric_bike' AS INTEGER))
            FILTER (started_at >= DATE '2024-01-01') AS ebike_share,
        MEDIAN(minutes) AS median_minutes,
        COUNT(DISTINCT start_station_id) AS stations
    FROM rides
    GROUP BY study_year
)
SELECT
    *,
    rides / LAG(rides) OVER (ORDER BY study_year) - 1 AS growth
FROM yearly
ORDER BY study_year;
