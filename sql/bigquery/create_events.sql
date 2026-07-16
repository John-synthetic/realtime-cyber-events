CREATE TABLE IF NOT EXISTS `my-project.analytics.cyber_events` (
  event_id STRING NOT NULL,
  user_id STRING NOT NULL,
  event_type STRING NOT NULL,
  event_time TIMESTAMP NOT NULL,
  ingestion_time TIMESTAMP NOT NULL,
  event_date DATE NOT NULL,
  source STRING NOT NULL,
  payload JSON,
  is_late BOOL,
  lateness_seconds INT64
)
PARTITION BY event_date
CLUSTER BY event_type, user_id;
