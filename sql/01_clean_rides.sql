-- Raw text files -> one typed, de-duplicated, labelled row per ride.
-- Every row keeps the first rule it breaks, so the cleaning can be audited.

CREATE OR REPLACE TABLE rides_labelled AS
WITH typed AS (
    SELECT
        ride_id,
        rideable_type,
        member_casual AS rider_type,
        CAST(started_at AS TIMESTAMP) AS started_at,
        CAST(ended_at AS TIMESTAMP) AS ended_at,
        start_station_id,
        end_station_id,
        CAST(start_lat AS DOUBLE) AS start_lat,
        CAST(start_lng AS DOUBLE) AS start_lng,
        CAST(end_lat AS DOUBLE) AS end_lat,
        CAST(end_lng AS DOUBLE) AS end_lng,
        start_station_name,
        end_station_name,
        ROW_NUMBER() OVER (PARTITION BY ride_id ORDER BY started_at, filename) AS copy_number
    FROM raw_rides
),
timed AS (
    SELECT *, DATE_DIFF('millisecond', started_at, ended_at) / 60000.0 AS minutes
    FROM typed
)
SELECT
    *,
    CASE
        WHEN copy_number > 1 THEN 'duplicate ride id'
        WHEN minutes < 1 THEN 'shorter than 1 minute'
        WHEN minutes > 180 THEN 'longer than 3 hours'
        WHEN start_station_id IS NULL OR end_station_id IS NULL THEN 'missing station'
        WHEN NOT REGEXP_MATCHES(start_station_id, '^(JC|HB)[0-9]+$')
          OR NOT REGEXP_MATCHES(end_station_id, '^(JC|HB)[0-9]+$') THEN 'outside the two cities'
    END AS rejected_because
FROM timed;

CREATE OR REPLACE TABLE stations AS
SELECT
    start_station_id AS station_id,
    -- Two stations were renamed; keep the most recent name.
    ARG_MAX(start_station_name, started_at) AS station_name,
    CASE WHEN start_station_id LIKE 'HB%' THEN 'Hoboken' ELSE 'Jersey City' END AS city,
    MEDIAN(start_lat) AS lat,
    MEDIAN(start_lng) AS lng
FROM rides_labelled
WHERE rejected_because IS NULL
GROUP BY start_station_id;

CREATE OR REPLACE TABLE rides AS
SELECT
    ride_id,
    rideable_type,
    rider_type,
    started_at,
    ended_at,
    minutes,
    start_station_id,
    end_station_id,
    CASE WHEN start_station_id LIKE 'HB%' THEN 'Hoboken' ELSE 'Jersey City' END AS start_city,
    CASE WHEN end_station_id LIKE 'HB%' THEN 'Hoboken' ELSE 'Jersey City' END AS end_city,
    CAST(started_at AS DATE) AS day,
    HOUR(started_at) AS hour,
    ISODOW(started_at) AS weekday,               -- 1 = Monday
    ISODOW(started_at) >= 6 AS is_weekend,
    -- Study years run December to November: 1, 2 and 3.
    CAST(FLOOR(DATE_DIFF('month', DATE '2023-12-01', started_at) / 12) AS INTEGER) + 1 AS study_year
FROM rides_labelled
WHERE rejected_because IS NULL;
