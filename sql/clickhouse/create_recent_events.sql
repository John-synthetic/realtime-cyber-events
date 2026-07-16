CREATE TABLE IF NOT EXISTS analytics.recent_cyber_events
(
    event_date Date,
    event_time DateTime64(3, 'UTC'),
    ingestion_time DateTime64(3, 'UTC'),
    event_id String,
    user_id String,
    event_type LowCardinality(String),
    source LowCardinality(String),
    is_late UInt8,
    payload_json String
)
ENGINE = ReplacingMergeTree(ingestion_time)
PARTITION BY toYYYYMM(event_date)
ORDER BY (event_date, event_type, user_id, event_time, event_id)
TTL event_time + INTERVAL 90 DAY;
