import json
from htb_streaming.contracts import CyberEvent
from htb_streaming.processor import process_lines


def event(**overrides):
    body = {
        "event_id": "evt-1",
        "user_id": "u-1",
        "event_type": "lab_started",
        "event_time": "2026-07-15T12:00:00Z",
        "ingestion_time": "2026-07-15T12:00:03Z",
        "source": "lab-api",
        "payload": {"lab_id": "lab-7"},
    }
    body.update(overrides)
    return json.dumps(body)


def test_valid_event_is_accepted():
    result = process_lines([event()])
    assert len(result.accepted) == 1
    assert result.dead_letter == []
    assert result.accepted[0]["is_late"] is False


def test_duplicate_event_is_removed():
    result = process_lines([event(), event()])
    assert len(result.accepted) == 1
    assert result.duplicates == 1


def test_late_event_is_kept_and_marked():
    result = process_lines(
        [
            event(
                event_id="evt-late",
                ingestion_time="2026-07-15T12:30:00Z",
            )
        ]
    )
    assert result.accepted[0]["is_late"] is True
    assert result.accepted[0]["lateness_seconds"] == 1800


def test_bad_json_is_routed_to_dead_letter():
    result = process_lines(["{not-json"])
    assert len(result.dead_letter) == 1
    assert result.dead_letter[0]["reason"] == "invalid_json"


def test_missing_event_id_is_deterministic():
    raw = event()
    body = json.loads(raw)
    body.pop("event_id")
    first = CyberEvent.parse(json.dumps(body))
    second = CyberEvent.parse(json.dumps(body))
    assert first.event_id == second.event_id
