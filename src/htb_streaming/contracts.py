from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json

ALLOWED_EVENT_TYPES = {
    "lab_started",
    "lab_stopped",
    "flag_submitted",
    "challenge_completed",
    "subscription_changed",
}


@dataclass(frozen=True)
class CyberEvent:
    event_id: str
    user_id: str
    event_type: str
    event_time: datetime
    ingestion_time: datetime
    source: str
    payload: dict

    @classmethod
    def parse(cls, raw: str) -> "CyberEvent":
        try:
            body = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError("invalid_json") from exc

        required = {"user_id", "event_type", "event_time", "ingestion_time", "source", "payload"}
        missing = sorted(required - set(body))
        if missing:
            raise ValueError(f"missing_fields:{','.join(missing)}")

        event_type = str(body["event_type"]).lower()
        if event_type not in ALLOWED_EVENT_TYPES:
            raise ValueError(f"unsupported_event_type:{event_type}")

        event_time = _parse_timestamp(body["event_time"])
        ingestion_time = _parse_timestamp(body["ingestion_time"])
        user_id = str(body["user_id"]).strip()
        source = str(body["source"]).strip()

        if not user_id or not source:
            raise ValueError("user_id_and_source_required")
        if not isinstance(body["payload"], dict):
            raise ValueError("payload_must_be_object")

        event_id = body.get("event_id") or deterministic_event_id(
            user_id=user_id,
            event_type=event_type,
            event_time=event_time,
            source=source,
            payload=body["payload"],
        )

        return cls(
            event_id=str(event_id),
            user_id=user_id,
            event_type=event_type,
            event_time=event_time,
            ingestion_time=ingestion_time,
            source=source,
            payload=body["payload"],
        )


def _parse_timestamp(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"invalid_timestamp:{value}") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def deterministic_event_id(
    user_id: str,
    event_type: str,
    event_time: datetime,
    source: str,
    payload: dict,
) -> str:
    canonical = json.dumps(
        {
            "user_id": user_id,
            "event_type": event_type,
            "event_time": event_time.isoformat(),
            "source": source,
            "payload": payload,
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:24]
