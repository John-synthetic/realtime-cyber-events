# Project 02 — Real-Time Cyber Event Platform

## The situation

A cybersecurity learning product emits a constant stream of lab launches, machine-state changes, challenge submissions, and subscription events. Product analytics needs a complete history, operations needs near-real-time visibility, and ML services need a small subset of features with predictable lookup latency.

The difficult part is not moving JSON from one service to another. The difficult part is deciding what happens when events are duplicated, delayed, malformed, or delivered out of order.

I built this project around those failure modes.

## Streaming path

```mermaid
flowchart LR
    PRODUCERS[Product and lab services] --> TOPIC[Pub/Sub or Kafka]
    TOPIC --> BEAM[Apache Beam on Dataflow]
    BEAM --> VALIDATE[Contract validation]
    VALIDATE -->|Valid| DEDUPE[Windowed deduplication]
    VALIDATE -->|Invalid| DLQ[Dead-letter topic + Cloud Storage]
    DEDUPE --> BQ[BigQuery event history]
    DEDUPE --> BT[Bigtable online state]
    DEDUPE --> CH[ClickHouse recent analytics]
    BQ --> DBT[dbt session and product models]
    MON[Cloud Monitoring] -. lag, errors, freshness .-> BEAM
```

## What the pipeline does

1. Parses each event against an explicit contract.
2. Uses event time rather than ingestion time for analytical windows.
3. Assigns deterministic event IDs for idempotency.
4. Deduplicates within a bounded window.
5. Marks late-but-valid records instead of dropping them.
6. Routes malformed records to a replayable dead-letter path.
7. Builds separate output shapes for BigQuery, Bigtable, and ClickHouse.

## Why three serving systems can still be clean architecture

Using three databases is only justified when each has a distinct job:

- **BigQuery:** authoritative analytical history and large scans
- **Bigtable:** low-latency lookup by a known entity key
- **ClickHouse:** high-concurrency exploration over recent events

The pipeline does not let business logic drift independently across the stores. It creates one canonical event first, then maps that event into purpose-specific representations.

## Local replay

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

python -m htb_streaming.replay \
  --input sample_data/events.ndjson \
  --accepted output/accepted.ndjson \
  --dead-letter output/dead_letter.ndjson

pytest -q
```

## Operational signals

The production version would publish:

- Pub/Sub oldest-unacked-message age
- Dataflow system lag and watermark age
- Accepted, rejected, duplicate, and late-event rates
- BigQuery freshness by event type
- Bigtable write latency and hotspot indicators
- ClickHouse insertion lag
- Dead-letter backlog and replay age

## Trade-offs

| Decision | Benefit | Cost |
|---|---|---|
| Bounded deduplication | Controls state size and streaming cost | Very late duplicates can pass |
| Keep late valid events | Preserves analytical truth | Downstream models must support corrections |
| Raw dead-letter archive | Enables replay after parser fixes | Requires lifecycle and access controls |
| Bigtable entity-centric row keys | Predictable online lookup | Not suitable for ad hoc scans |
| Dataflow for the main path | Managed scaling and Beam portability | More abstraction than a simple consumer service |
