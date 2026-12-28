-- Departures per station by study year and rider type.
SELECT start_station_id AS station_id, study_year, rider_type, COUNT(*) AS rides
FROM rides
GROUP BY ALL
ORDER BY ALL;
