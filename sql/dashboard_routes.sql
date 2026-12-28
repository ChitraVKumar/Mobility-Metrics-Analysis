-- Ten busiest routes for every combination of dashboard filters. NULL means "all".
WITH counted AS (
    SELECT
        study_year,
        start_city AS city,
        rider_type,
        start_station_id,
        end_station_id,
        COUNT(*) AS rides
    FROM rides
    WHERE start_station_id <> end_station_id
    GROUP BY CUBE (study_year, start_city, rider_type), start_station_id, end_station_id
)
SELECT study_year, counted.city, rider_type, s.station_name AS from_station, e.station_name AS to_station, rides
FROM counted
JOIN stations s ON s.station_id = start_station_id
JOIN stations e ON e.station_id = end_station_id
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY study_year, counted.city, rider_type
    ORDER BY rides DESC, start_station_id, end_station_id
) <= 10
ORDER BY study_year, counted.city, rider_type, rides DESC, from_station, to_station;
