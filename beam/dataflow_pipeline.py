"""Apache Beam pipeline sketch for the production streaming path.

Install with:
    pip install apache-beam[gcp]
"""

from __future__ import annotations
import json

try:
    import apache_beam as beam
    from apache_beam.options.pipeline_options import PipelineOptions
except ImportError:
    beam = None

from htb_streaming.contracts import CyberEvent


if beam:
    class ParseEvent(beam.DoFn):
        DEAD_LETTER = "dead_letter"

        def process(self, raw: bytes):
            text = raw.decode("utf-8")
            try:
                event = CyberEvent.parse(text)
            except ValueError as exc:
                yield beam.pvalue.TaggedOutput(
                    self.DEAD_LETTER,
                    {"raw": text, "reason": str(exc)},
                )
                return

            yield {
                "event_id": event.event_id,
                "user_id": event.user_id,
                "event_type": event.event_type,
                "event_time": event.event_time.isoformat(),
                "ingestion_time": event.ingestion_time.isoformat(),
                "source": event.source,
                "payload_json": json.dumps(event.payload, sort_keys=True),
            }


    def run(argv=None):
        options = PipelineOptions(argv, streaming=True, save_main_session=True)

        with beam.Pipeline(options=options) as pipeline:
            parsed = (
                pipeline
                | "ReadPubSub" >> beam.io.ReadFromPubSub(
                    subscription="projects/PROJECT/subscriptions/cyber-events-dataflow"
                )
                | "ParseContract" >> beam.ParDo(ParseEvent()).with_outputs(
                    ParseEvent.DEAD_LETTER,
                    main="accepted",
                )
            )

            (
                parsed.accepted
                | "KeyByEventId" >> beam.Map(lambda row: (row["event_id"], row))
                | "LatestPerEventId" >> beam.CombinePerKey(
                    lambda rows: list(rows)[-1]
                )
                | "DropKey" >> beam.Values()
                | "WriteBigQuery" >> beam.io.WriteToBigQuery(
                    table="PROJECT:analytics.cyber_events",
                    write_disposition=beam.io.BigQueryDisposition.WRITE_APPEND,
                )
            )

            (
                parsed.dead_letter
                | "EncodeDLQ" >> beam.Map(lambda row: json.dumps(row).encode("utf-8"))
                | "WriteDLQ" >> beam.io.WriteToPubSub(
                    topic="projects/PROJECT/topics/cyber-events-dlq"
                )
            )
