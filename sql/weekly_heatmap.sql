-- Rides by study year, city, rider type, weekday and hour (counts, not averages).
SELECT study_year, start_city AS city, rider_type, weekday, hour, COUNT(*) AS rides
FROM rides
GROUP BY ALL
ORDER BY ALL;
