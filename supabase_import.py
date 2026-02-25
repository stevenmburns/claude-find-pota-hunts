#!/usr/bin/env python3
"""
Upsert import.json into Supabase (hunt_sessions + qsos tables).

Handles the case where sessions for some dates already exist in Supabase
by fetching existing sessions first and reusing their IDs.

Usage:
    python supabase_import.py \
        --url https://xxxx.supabase.co \
        --key eyJ... \
        --input import.json
"""

import argparse
import json
import sys
from typing import Any

import requests

BATCH_SIZE = 500


def headers(key: str) -> dict:
    return {
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        "Prefer": "resolution=merge-duplicates,return=minimal",
    }


def fetch_existing_sessions(url: str, key: str) -> dict[str, str]:
    """Return {session_date: id} for all existing sessions in Supabase."""
    resp = requests.get(
        f"{url}/rest/v1/hunt_sessions",
        headers={**headers(key), "Prefer": "return=representation"},
        params={"select": "id,session_date"},
        timeout=30,
    )
    resp.raise_for_status()
    return {row["session_date"]: row["id"] for row in resp.json()}


def upsert(url: str, key: str, table: str, rows: list[dict[str, Any]]) -> None:
    """Upsert rows in batches."""
    for i in range(0, len(rows), BATCH_SIZE):
        batch = rows[i : i + BATCH_SIZE]
        resp = requests.post(
            f"{url}/rest/v1/{table}",
            headers=headers(key),
            json=batch,
            timeout=60,
        )
        if not resp.ok:
            print(
                f"  Error upserting {table} batch {i // BATCH_SIZE + 1}: {resp.status_code} {resp.text}",
                file=sys.stderr,
            )
            resp.raise_for_status()
        end = min(i + BATCH_SIZE, len(rows))
        print(f"  {table}: upserted rows {i + 1}–{end}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description="Import POTA hunts into Supabase")
    parser.add_argument("--url", required=True, help="Supabase project URL")
    parser.add_argument("--key", required=True, help="Supabase anon key")
    parser.add_argument("--input", default="import.json")
    args = parser.parse_args()

    base_url = args.url.rstrip("/")

    with open(args.input) as f:
        data = json.load(f)

    sessions: list[dict] = data["hunt_sessions"]
    qsos: list[dict] = data["qsos"]

    # Fetch existing sessions so we can reuse their IDs where dates already exist
    print("Fetching existing sessions from Supabase...", file=sys.stderr)
    existing = fetch_existing_sessions(base_url, args.key)
    print(f"  Found {len(existing)} existing session(s).", file=sys.stderr)

    # Build a mapping from our generated session IDs to the canonical IDs
    # (either already in Supabase, or ours if new)
    our_id_to_canonical: dict[str, str] = {}
    final_sessions: list[dict] = []

    for s in sessions:
        if s["session_date"] in existing:
            canonical_id = existing[s["session_date"]]
        else:
            canonical_id = s["id"]
            final_sessions.append({**s, "id": canonical_id})
        our_id_to_canonical[s["id"]] = canonical_id

    # Remap QSO hunt_session_ids to canonical IDs and drop local-only columns
    final_qsos = [
        {
            k: v
            for k, v in {
                **q,
                "hunt_session_id": our_id_to_canonical[q["hunt_session_id"]],
            }.items()
            if k != "synced"
        }
        for q in qsos
    ]

    # Upsert sessions first (FK constraint), then QSOs
    if final_sessions:
        print(f"\nUpserting {len(final_sessions)} new session(s)...", file=sys.stderr)
        upsert(base_url, args.key, "hunt_sessions", final_sessions)
    else:
        print("\nNo new sessions to insert (all dates already exist).", file=sys.stderr)

    print(f"\nUpserting {len(final_qsos)} QSO(s)...", file=sys.stderr)
    upsert(base_url, args.key, "qsos", final_qsos)

    print("\nDone.", file=sys.stderr)


if __name__ == "__main__":
    main()
