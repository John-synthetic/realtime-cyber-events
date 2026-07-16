-- Freshness by event type
SELECT
  event_type,
  TIMESTAMP_DIFF(CURRENT_TIMESTAMP(), MAX(ingestion_time), MINUTE) AS minutes_stale
FROM `my-project.analytics.cyber_events`
GROUP BY event_type
HAVING minutes_stale > 15;

-- Late event rate
SELECT
  event_date,
  COUNTIF(is_late) / COUNT(*) AS late_event_rate
FROM `my-project.analytics.cyber_events`
WHERE event_date >= DATE_SUB(CURRENT_DATE(), INTERVAL 7 DAY)
GROUP BY event_date;
