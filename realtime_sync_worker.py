from __future__ import annotations

import argparse
import time

from run_data_management_demo import sync_outbox_once


def main() -> None:
    parser = argparse.ArgumentParser(description="Poll MySQL sync_outbox and sync changes into Neo4j.")
    parser.add_argument("--interval-ms", type=int, default=100)
    parser.add_argument("--limit", type=int, default=200)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()

    while True:
        synced = sync_outbox_once(limit=args.limit)
        if synced:
            print(f"synced {len(synced)} event(s)")
        if args.once:
            break
        time.sleep(max(args.interval_ms, 10) / 1000)


if __name__ == "__main__":
    main()
