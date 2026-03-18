#!/usr/bin/env python3
"""
Snap existing accident coordinates to the nearest actual road using OSRM's
nearest-road API. This dramatically improves scoring accuracy by ensuring
accident points sit ON road segments, not 100-500m away.

How it works:
  1. Reads all accidents from the database
  2. Sends each coordinate to OSRM /nearest/v1/driving/{lon},{lat}
  3. OSRM returns the closest point on the actual road network
  4. Updates the record's lat/lon/geom to the snapped coordinate

Rate limiting: OSRM public demo allows ~1 req/sec. For production,
self-host OSRM with Indian road data from OpenStreetMap.

Usage:
    # Snap all records (uses OSRM public demo):
    python scripts/snap_to_roads.py

    # Snap only un-snapped records:
    python scripts/snap_to_roads.py --only-unsnapped

    # Use self-hosted OSRM:
    python scripts/snap_to_roads.py --osrm-url http://localhost:5000

    # Dry run — show what would change:
    python scripts/snap_to_roads.py --dry-run --limit 20

    # Snap records within a specific state:
    python scripts/snap_to_roads.py --state Maharashtra
"""
import asyncio
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncpg
import httpx
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL_SYNC",
    "postgresql://saferoute:saferoute@localhost:5432/saferoute",
)
# When running locally (not inside Docker), force localhost
if not os.path.exists("/.dockerenv"):
    DATABASE_URL = DATABASE_URL.replace("@db:", "@localhost:")

OSRM_URL = os.getenv("OSRM_BASE_URL", "https://router.project-osrm.org")


async def snap_coordinate(
    client: httpx.AsyncClient,
    lat: float,
    lon: float,
    osrm_url: str,
) -> tuple[float, float, float, str] | None:
    """
    Snap a coordinate to the nearest road via OSRM.
    Returns (snapped_lat, snapped_lon, distance_meters, road_name) or None.
    """
    try:
        url = f"{osrm_url}/nearest/v1/driving/{lon},{lat}"
        resp = await client.get(url, params={"number": 1}, timeout=10.0)
        resp.raise_for_status()
        data = resp.json()

        if data.get("code") != "Ok" or not data.get("waypoints"):
            return None

        wp = data["waypoints"][0]
        snapped_lon, snapped_lat = wp["location"]
        distance = wp["distance"]  # meters from original to snapped point
        name = wp.get("name", "")

        # Sanity check: don't snap if >2km away (probably geocoding error)
        if distance > 2000:
            return None

        return (snapped_lat, snapped_lon, distance, name)

    except Exception:
        return None


async def snap_all_records(
    conn: asyncpg.Connection,
    osrm_url: str,
    only_unsnapped: bool = False,
    state_filter: str = None,
    limit: int = None,
    dry_run: bool = False,
    batch_delay: float = 0.1,
) -> dict:
    """Snap all accident records to nearest roads."""

    # Build query
    conditions = []
    params = []
    param_idx = 1

    if only_unsnapped:
        conditions.append(
            f"(raw_data IS NULL OR raw_data->>'snapped_to_road' IS NULL)"
        )

    if state_filter:
        conditions.append(f"state = ${param_idx}")
        params.append(state_filter)
        param_idx += 1

    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    limit_clause = f"LIMIT ${param_idx}" if limit else ""
    if limit:
        params.append(limit)

    query = f"""
        SELECT id, latitude, longitude, road_name, state, raw_data
        FROM accidents
        {where}
        ORDER BY id
        {limit_clause}
    """

    records = await conn.fetch(query, *params)
    total = len(records)
    print(f"  Found {total:,} records to process")

    stats = {
        "total": total,
        "snapped": 0,
        "skipped_too_far": 0,
        "skipped_error": 0,
        "avg_distance_m": 0.0,
        "distances": [],
    }

    async with httpx.AsyncClient() as client:
        for idx, record in enumerate(records):
            result = await snap_coordinate(
                client, record["latitude"], record["longitude"], osrm_url
            )

            if result is None:
                stats["skipped_error"] += 1
                await asyncio.sleep(batch_delay)
                continue

            snapped_lat, snapped_lon, distance, road_name_osrm = result

            if distance > 2000:
                stats["skipped_too_far"] += 1
                await asyncio.sleep(batch_delay)
                continue

            stats["snapped"] += 1
            stats["distances"].append(distance)

            if not dry_run:
                # Update the record with snapped coordinates
                existing_raw = json.loads(record["raw_data"]) if record["raw_data"] else {}
                existing_raw["snapped_to_road"] = True
                existing_raw["snap_distance_m"] = round(distance, 1)
                existing_raw["original_lat"] = record["latitude"]
                existing_raw["original_lon"] = record["longitude"]
                if road_name_osrm:
                    existing_raw["osrm_road_name"] = road_name_osrm

                await conn.execute(
                    """
                    UPDATE accidents
                    SET latitude = $1,
                        longitude = $2,
                        geom = ST_SetSRID(ST_MakePoint($3, $4), 4326),
                        raw_data = $5::jsonb,
                        updated_at = NOW()
                    WHERE id = $6
                    """,
                    snapped_lat, snapped_lon,
                    snapped_lon, snapped_lat,
                    json.dumps(existing_raw),
                    record["id"],
                )
            else:
                if distance > 10:
                    print(
                        f"    [{record['id']:>6}] {record['latitude']:.5f},{record['longitude']:.5f} "
                        f"→ {snapped_lat:.5f},{snapped_lon:.5f} "
                        f"(moved {distance:.0f}m) road: {road_name_osrm or record['road_name'] or '?'}"
                    )

            if (idx + 1) % 100 == 0:
                pct = (idx + 1) / total * 100
                avg_d = sum(stats["distances"]) / len(stats["distances"]) if stats["distances"] else 0
                print(
                    f"    Progress: {idx+1:,}/{total:,} ({pct:.0f}%) | "
                    f"Snapped: {stats['snapped']:,} | Avg move: {avg_d:.0f}m"
                )

            await asyncio.sleep(batch_delay)

    if stats["distances"]:
        stats["avg_distance_m"] = sum(stats["distances"]) / len(stats["distances"])

    return stats


async def main():
    parser = argparse.ArgumentParser(
        description="Snap accident coordinates to nearest road via OSRM"
    )
    parser.add_argument("--osrm-url", default=OSRM_URL, help="OSRM server URL")
    parser.add_argument("--only-unsnapped", action="store_true", help="Skip already-snapped records")
    parser.add_argument("--state", type=str, help="Filter by state")
    parser.add_argument("--limit", type=int, help="Max records to process")
    parser.add_argument("--dry-run", action="store_true", help="Preview without updating")
    parser.add_argument("--delay", type=float, default=0.1,
                        help="Delay between OSRM requests in seconds (default: 0.1 for self-hosted, use 1.1 for public)")
    args = parser.parse_args()

    print("╔══════════════════════════════════════════════════════════╗")
    print("║  SafeRoute India — Road Snapping (OSRM)                 ║")
    print("╚══════════════════════════════════════════════════════════╝")
    print(f"  OSRM URL: {args.osrm_url}")
    print(f"  Mode: {'DRY RUN' if args.dry_run else 'LIVE UPDATE'}")
    if args.state:
        print(f"  State filter: {args.state}")
    if args.only_unsnapped:
        print(f"  Only un-snapped records")
    print()

    conn = await asyncpg.connect(DATABASE_URL)

    t0 = time.time()
    stats = await snap_all_records(
        conn,
        osrm_url=args.osrm_url,
        only_unsnapped=args.only_unsnapped,
        state_filter=args.state,
        limit=args.limit,
        dry_run=args.dry_run,
        batch_delay=args.delay,
    )
    elapsed = time.time() - t0

    print(f"\n{'='*60}")
    print(f"  Road Snapping Results ({elapsed:.1f}s)")
    print(f"{'='*60}")
    print(f"  Total processed:       {stats['total']:,}")
    print(f"  Successfully snapped:  {stats['snapped']:,}")
    print(f"  Skipped (too far):     {stats['skipped_too_far']:,}")
    print(f"  Skipped (error):       {stats['skipped_error']:,}")
    print(f"  Avg distance moved:    {stats['avg_distance_m']:.1f}m")

    if stats["distances"]:
        sorted_d = sorted(stats["distances"])
        p50 = sorted_d[len(sorted_d) // 2]
        p90 = sorted_d[int(len(sorted_d) * 0.9)]
        p99 = sorted_d[int(len(sorted_d) * 0.99)]
        print(f"  Distance P50:          {p50:.0f}m")
        print(f"  Distance P90:          {p90:.0f}m")
        print(f"  Distance P99:          {p99:.0f}m")

    print(f"{'='*60}")

    await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
