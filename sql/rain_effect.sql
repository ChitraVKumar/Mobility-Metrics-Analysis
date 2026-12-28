-- Rainy days against dry days in the same month and day type, so that a wet winter
-- is not mistaken for an effect of rain.
WITH daily AS (
    SELECT day, ANY_VALUE(is_weekend) AS is_weekend, COUNT(*) AS rides
    FROM rides
    GROUP BY day
),
labelled AS (
    SELECT
        DATE_TRUNC('month', d.day) AS month,
        d.is_weekend,
        d.rides,
        CASE WHEN w.rain_mm >= 10 THEN 'wet' WHEN w.rain_mm = 0 AND w.snow_mm = 0 THEN 'dry' END AS kind
    FROM daily d
    JOIN weather w USING (day)
),
strata AS (
    SELECT
        month,
        is_weekend,
        AVG(rides) FILTER (kind = 'wet') AS wet_rides,
        AVG(rides) FILTER (kind = 'dry') AS dry_rides,
        COUNT(*) FILTER (kind = 'wet') AS wet_days
    FROM labelled
    GROUP BY month, is_weekend
)
SELECT
    SUM(wet_days) AS wet_days,
    SUM(wet_rides * wet_days) / SUM(dry_rides * wet_days) - 1 AS change_in_rides
FROM strata
WHERE wet_days > 0 AND dry_rides IS NOT NULL;
