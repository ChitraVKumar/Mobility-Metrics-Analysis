-- How many rows each cleaning rule removed.
SELECT
    COALESCE(rejected_because, 'kept') AS outcome,
    COUNT(*) AS rides,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 3) AS pct_of_raw
FROM rides_labelled
GROUP BY outcome
ORDER BY rides DESC;
