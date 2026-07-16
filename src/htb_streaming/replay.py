from __future__ import annotations

import argparse
import json
from pathlib import Path
from .processor import process_lines


def write_ndjson(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Replay synthetic cyber events locally")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--accepted", type=Path, required=True)
    parser.add_argument("--dead-letter", type=Path, required=True)
    args = parser.parse_args()

    result = process_lines(args.input.read_text(encoding="utf-8").splitlines())
    write_ndjson(args.accepted, result.accepted)
    write_ndjson(args.dead_letter, result.dead_letter)

    print(
        json.dumps(
            {
                "accepted": len(result.accepted),
                "dead_letter": len(result.dead_letter),
                "duplicates": result.duplicates,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
