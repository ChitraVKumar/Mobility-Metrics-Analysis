-- Busiest station pairs in the latest year, and how concentrated demand is.
WITH pairs AS (
    SELECT start_station_id, end_station_id, COUNT(*) AS rides, MEDIAN(minutes) AS median_minutes
    FROM rides
    WHERE study_year = 3 AND start_station_id <> end_station_id
    GROUP BY start_station_id, end_station_id
),
ranked AS (
    SELECT
        *,
        ROW_NUMBER() OVER (ORDER BY rides DESC, start_station_id, end_station_id) AS route_rank,
        SUM(rides) OVER (ORDER BY rides DESC, start_station_id, end_station_id)
            / SUM(rides) OVER () AS cumulative_share
    FROM pairs
)
SELECT
    route_rank,
    s.station_name AS from_station,
    e.station_name AS to_station,
    rides,
    median_minutes,
    cumulative_share
FROM ranked
JOIN stations s ON s.station_id = start_station_id
JOIN stations e ON e.station_id = end_station_id
WHERE route_rank <= 20
ORDER BY route_rank;
