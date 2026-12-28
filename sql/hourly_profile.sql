-- Average rides per hour of day, for weekdays and weekends, by rider type.
WITH days AS (
    SELECT is_weekend, COUNT(DISTINCT day) AS n_days FROM rides GROUP BY is_weekend
)
SELECT
    r.is_weekend,
    r.rider_type,
    r.hour,
    COUNT(*) / ANY_VALUE(d.n_days) AS rides_per_day
FROM rides r
JOIN days d USING (is_weekend)
GROUP BY r.is_weekend, r.rider_type, r.hour
ORDER BY r.is_weekend, r.rider_type, r.hour;
