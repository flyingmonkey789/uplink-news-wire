"""Replay the past N days through the normal pipeline, oldest first, so a new
site starts with history. Each day runs `pipeline.run --as-of DAY`: Google News
queries are limited to that day, and stories count toward that day's caps.

    python -m pipeline.backfill --days 35              # needs ANTHROPIC_API_KEY
    python -m pipeline.backfill --days 3 --mock-editor # offline check

Direct RSS feeds only hold their most recent items, so older days come mostly
from Google News. Safe to re-run: items already seen or published are skipped.
"""
from __future__ import annotations

import argparse
from datetime import timedelta

from . import run
from .util import load_yaml, local_day, log, now_utc, parse_iso


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--mock-editor", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    tz = load_yaml("config.yaml")["site"].get("timezone", "UTC")
    today = parse_iso(now_utc().isoformat())
    days = [local_day(today - timedelta(days=n), tz) for n in range(args.days, 0, -1)]
    extra = (["--mock-editor"] if args.mock_editor else []) + (["--dry-run"] if args.dry_run else [])
    for i, day in enumerate(days, 1):
        log(f"=== Backfill {i}/{len(days)}: {day} ===")
        run.main(["--as-of", day, *extra])
    log(f"Backfill done: {len(days)} days ({days[0]} to {days[-1]}).")


if __name__ == "__main__":
    main()
