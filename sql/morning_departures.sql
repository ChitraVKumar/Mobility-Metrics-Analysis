-- Working-day departures between 05:00 and 11:00, per station.
SELECT day, start_station_id AS station_id, COUNT(*) AS departures
FROM rides
WHERE hour BETWEEN 5 AND 10 AND NOT is_weekend
GROUP BY ALL
ORDER BY ALL;
