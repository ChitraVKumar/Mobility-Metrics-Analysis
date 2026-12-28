-- For each station and working day: how many bikes had to be there at 05:00 so that
-- nobody leaving before 11:00 found an empty station? That is the deepest point of
-- "departures so far minus arrivals so far".
WITH events AS (
    SELECT start_station_id AS station_id, started_at AS moment, 1 AS bikes_out FROM rides
    UNION ALL
    SELECT end_station_id, ended_at, -1 FROM rides
),
running AS (
    SELECT
        station_id,
        CAST(moment AS DATE) AS day,
        SUM(bikes_out) OVER (
            PARTITION BY station_id, CAST(moment AS DATE)
            ORDER BY moment, bikes_out          -- an arrival at the same instant counts first
            ROWS UNBOUNDED PRECEDING
        ) AS net_out
    FROM events
    WHERE HOUR(moment) BETWEEN 5 AND 10 AND ISODOW(moment) <= 5
)
SELECT station_id, day, CAST(GREATEST(MAX(net_out), 0) AS INTEGER) AS bikes_needed
FROM running
GROUP BY station_id, day
ORDER BY day, station_id;
