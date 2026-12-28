-- Single numbers quoted in the report.
SELECT
    COUNT(*) FILTER (NOT is_weekend) / COUNT(DISTINCT day) FILTER (NOT is_weekend) AS rides_per_weekday,
    COUNT(*) FILTER (is_weekend) / COUNT(DISTINCT day) FILTER (is_weekend) AS rides_per_weekend_day,
    COUNT(*) FILTER (NOT is_weekend AND hour IN (7, 8, 17, 18))
        / COUNT(*) FILTER (NOT is_weekend) AS weekday_share_in_four_peak_hours,
    AVG(CAST(start_city <> end_city AS INTEGER)) AS share_between_cities,
    MEDIAN(minutes) FILTER (rider_type = 'member') AS member_median_minutes,
    MEDIAN(minutes) FILTER (rider_type = 'casual') AS casual_median_minutes
FROM rides;
