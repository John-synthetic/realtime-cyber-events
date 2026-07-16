from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from .contracts import CyberEvent


@dataclass
class ProcessingResult:
    accepted: list[dict]
    dead_letter: list[dict]
    duplicates: int


def process_lines(lines: list[str], late_after_minutes: int = 10) -> ProcessingResult:
    accepted: list[dict] = []
    dead_letter: list[dict] = []
    seen: set[str] = set()
    duplicates = 0

    for line_number, raw in enumerate(lines, start=1):
        try:
            event = CyberEvent.parse(raw)
        except ValueError as exc:
            dead_letter.append(
                {
                    "line_number": line_number,
                    "reason": str(exc),
                    "raw": raw.rstrip("\n"),
                }
            )
            continue

        if event.event_id in seen:
            duplicates += 1
            continue
        seen.add(event.event_id)

        lateness = event.ingestion_time - event.event_time
        accepted.append(
            {
                "event_id": event.event_id,
                "user_id": event.user_id,
                "event_type": event.event_type,
                "event_time": event.event_time.isoformat().replace("+00:00", "Z"),
                "ingestion_time": event.ingestion_time.isoformat().replace("+00:00", "Z"),
                "source": event.source,
                "payload": event.payload,
                "is_late": lateness > timedelta(minutes=late_after_minutes),
                "lateness_seconds": max(int(lateness.total_seconds()), 0),
            }
        )

    return ProcessingResult(
        accepted=accepted,
        dead_letter=dead_letter,
        duplicates=duplicates,
    )
