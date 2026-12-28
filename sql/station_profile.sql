-- One row per station describing how it is used, for one study year.
-- $study_year is bound by the caller.
WITH departures AS (
    SELECT
        start_station_id AS station_id,
        COUNT(*) AS departures,
        COUNT(DISTINCT day) AS active_days,
        AVG(CAST(is_weekend AS INTEGER)) AS weekend_share,
        AVG(CAST(rider_type = 'casual' AS INTEGER)) AS casual_share,
        COUNT(*) FILTER (NOT is_weekend AND hour BETWEEN 6 AND 9) AS am_out,
        COUNT(*) FILTER (NOT is_weekend AND hour BETWEEN 16 AND 19) AS pm_out
    FROM rides
    WHERE study_year = $study_year
    GROUP BY start_station_id
),
arrivals AS (
    SELECT
        end_station_id AS station_id,
        COUNT(*) AS arrivals,
        COUNT(*) FILTER (NOT is_weekend AND HOUR(ended_at) BETWEEN 6 AND 9) AS am_in,
        COUNT(*) FILTER (NOT is_weekend AND HOUR(ended_at) BETWEEN 16 AND 19) AS pm_in
    FROM rides
    WHERE study_year = $study_year
    GROUP BY end_station_id
)
SELECT
    s.station_id, s.station_name, s.city, s.lat, s.lng,
    d.departures,
    a.arrivals,
    d.active_days,
    d.weekend_share,
    d.casual_share,
    d.am_out / d.departures AS am_departure_share,
    d.pm_out / d.departures AS pm_departure_share,
    -- -1: only arrivals in the morning peak. +1: only departures.
    (d.am_out - a.am_in) / (d.am_out + a.am_in) AS am_balance,
    (d.pm_out - a.pm_in) / (d.pm_out + a.pm_in) AS pm_balance
FROM departures d
JOIN arrivals a USING (station_id)
JOIN stations s USING (station_id)
WHERE d.active_days >= 180
ORDER BY d.departures DESC;
