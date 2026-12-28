-- Are e-bikes faster? Compare the two bike types on the same station pair, so that
-- the answer is not distorted by people choosing e-bikes for longer or hillier trips.
-- December 2023 is left out because its e-bike flag looks wrong (see the report).
WITH by_route AS (
    SELECT
        start_station_id,
        end_station_id,
        MEDIAN(minutes) FILTER (rideable_type = 'electric_bike') AS ebike_minutes,
        MEDIAN(minutes) FILTER (rideable_type = 'classic_bike') AS classic_minutes,
        COUNT(*) FILTER (rideable_type = 'electric_bike') AS ebike_rides,
        COUNT(*) FILTER (rideable_type = 'classic_bike') AS classic_rides
    FROM rides
    WHERE started_at >= DATE '2024-01-01'
      AND rider_type = 'member'
      AND start_station_id <> end_station_id
    GROUP BY start_station_id, end_station_id
)
SELECT
    COUNT(*) AS routes,
    SUM(ebike_rides + classic_rides) AS rides,
    SUM(ebike_minutes * (ebike_rides + classic_rides)) / SUM(ebike_rides + classic_rides) AS ebike_minutes,
    SUM(classic_minutes * (ebike_rides + classic_rides)) / SUM(ebike_rides + classic_rides) AS classic_minutes,
    AVG(CAST(ebike_minutes < classic_minutes AS INTEGER)) AS share_of_routes_ebike_faster
FROM by_route
WHERE ebike_rides >= 50 AND classic_rides >= 50;
