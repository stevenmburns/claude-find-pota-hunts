#!/usr/bin/env python3
"""
Fetch past POTA hunter QSOs and write them to JSON.

Usage:
    # Pass token directly (copy from browser DevTools console):
    python fetch_hunts.py --token-file token.txt --output hunts.json

    # Or pipe the token:
    echo "$TOKEN" | python fetch_hunts.py --output hunts.json

To get your token from the browser console (pota.app):
    copy(document.querySelector('#app').__vue__.$store.state.user.token)
Then paste into token.txt.
"""

import argparse
import json
import sys

import requests

API_BASE = "https://api.pota.app"
PAGE_SIZE = 100


def fetch_logbook(token: str) -> list[dict]:
    """Page through /user/logbook?hunterOnly=1 and return all entries."""
    headers = {"Authorization": token}
    all_entries = []
    page = 1

    while True:
        url = f"{API_BASE}/user/logbook"
        params = {"hunterOnly": "1", "page": page, "count": PAGE_SIZE}
        resp = requests.get(url, params=params, headers=headers, timeout=30)
        resp.raise_for_status()
        data = resp.json()

        entries = data.get("entries", [])
        total = data.get("total", data.get("count", None))

        all_entries.extend(entries)
        print(
            f"  Page {page}: got {len(entries)} entries "
            f"(total so far: {len(all_entries)}"
            + (f" / {total}" if total else "")
            + ")",
            file=sys.stderr,
        )

        if not entries or (total and len(all_entries) >= total):
            break
        page += 1

    return all_entries


def main():
    parser = argparse.ArgumentParser(description="Fetch POTA hunter QSO history")
    parser.add_argument("--token", help="Bearer token (from browser)")
    parser.add_argument("--token-file", help="File containing the bearer token")
    parser.add_argument("--output", default="hunts.json", help="Output JSON file")
    args = parser.parse_args()

    if args.token:
        token = args.token.strip()
    elif args.token_file:
        with open(args.token_file) as f:
            token = f.read().strip()
    elif not sys.stdin.isatty():
        token = sys.stdin.read().strip()
    else:
        print("Provide a token via --token, --token-file, or stdin.", file=sys.stderr)
        sys.exit(1)

    print("Fetching logbook...", file=sys.stderr)
    try:
        entries = fetch_logbook(token)
    except requests.HTTPError as e:
        print(f"API error: {e}\n{e.response.text}", file=sys.stderr)
        sys.exit(1)

    print(f"\nTotal entries fetched: {len(entries)}", file=sys.stderr)

    with open(args.output, "w") as f:
        json.dump(entries, f, indent=2)
    print(f"Written to {args.output}", file=sys.stderr)


if __name__ == "__main__":
    main()
