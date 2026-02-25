#!/usr/bin/env python3
"""
Transform hunts.json (raw POTA API logbook) into import.json
with the shape expected by the claude-frontend-first-pota-logger SQLite schema.

Output format:
  {
    "hunt_sessions": [ { id, session_date, created_at }, ... ],
    "qsos":          [ { id, hunt_session_id, park_reference, callsign,
                         frequency, band, mode, rst_sent, rst_received,
                         timestamp, created_at, synced }, ... ]
  }

Usage:
    python transform.py --input hunts.json --output import.json
"""

import argparse
import json
import uuid
from datetime import datetime, timezone


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def make_id() -> str:
    return str(uuid.uuid4())


def date_from_dt(dt_str: str) -> str:
    """Extract YYYY-MM-DD from an ISO datetime string."""
    return dt_str[:10]


def main():
    parser = argparse.ArgumentParser(
        description="Transform POTA logbook to import format"
    )
    parser.add_argument("--input", default="hunts.json")
    parser.add_argument("--output", default="import.json")
    args = parser.parse_args()

    with open(args.input) as f:
        entries = json.load(f)

    created_at = now_iso()

    # Build one hunt_session per unique calendar date
    date_to_session_id: dict[str, str] = {}
    for entry in entries:
        date = date_from_dt(entry["qsoDateTime"])
        if date not in date_to_session_id:
            date_to_session_id[date] = make_id()

    hunt_sessions = [
        {"id": sid, "session_date": date, "created_at": created_at}
        for date, sid in sorted(date_to_session_id.items())
    ]

    # Build QSOs, deduplicating on (hunt_session_id, callsign, park_reference, band)
    seen: set[tuple] = set()
    qsos = []
    for entry in entries:
        date = date_from_dt(entry["qsoDateTime"])
        hunt_session_id = date_to_session_id[date]
        callsign = entry.get("station_callsign") or entry.get("operator_callsign")
        park_reference = entry.get("reference") or entry.get("my_sig_info")
        band = entry.get("band", "")
        mode = entry.get("loggedMode") or entry.get("mode", "")

        dedup_key = (hunt_session_id, callsign, park_reference, band)
        if dedup_key in seen:
            continue
        seen.add(dedup_key)

        qsos.append(
            {
                "id": make_id(),
                "hunt_session_id": hunt_session_id,
                "park_reference": park_reference,
                "callsign": callsign,
                "frequency": None,
                "band": band,
                "mode": mode,
                "rst_sent": None,
                "rst_received": None,
                "timestamp": entry["qsoDateTime"],
                "created_at": created_at,
                "synced": 0,
            }
        )

    output = {"hunt_sessions": hunt_sessions, "qsos": qsos}

    with open(args.output, "w") as f:
        json.dump(output, f, indent=2)

    print(f"hunt_sessions: {len(hunt_sessions)}")
    print(
        f"qsos:          {len(qsos)} (from {len(entries)} raw entries, {len(entries) - len(qsos)} dupes dropped)"
    )
    print(f"Written to {args.output}")


if __name__ == "__main__":
    main()
