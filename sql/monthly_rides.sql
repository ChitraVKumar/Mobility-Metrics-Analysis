-- Rides per calendar month, by starting city and rider type.
SELECT STRFTIME(day, '%Y-%m') AS month, start_city AS city, rider_type, COUNT(*) AS rides
FROM rides
GROUP BY ALL
ORDER BY ALL;
