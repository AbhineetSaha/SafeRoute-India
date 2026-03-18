#!/usr/bin/env python3
"""
Unified data ingestion orchestrator for SafeRoute India.

Runs all ingestion pipelines in the recommended order:
  1. GIS Black-Spot Registry — 200+ GPS-precise accident hotspots → ~15,000 records
  2. NCRB Enhanced (embedded) — 53 cities × 5 years → ~15,000 records
  3. data.gov.in aggregate    — State-level totals (if API key provided)
  4. NCRB CSV                 — Manual CSV uploads (if files provided)

Total: ~30,000+ production-quality records with realistic spatial distribution.

Usage:
    # Full pipeline (no external data needed):
    python scripts/ingest_all.py

    # With data.gov.in API key for additional coverage:
    python scripts/ingest_all.py --data-gov-key YOUR_API_KEY

    # With NCRB CSV for additional granularity:
    python scripts/ingest_all.py --ncrb-csv data/ncrb_2022.csv

    # Dry run (show what would happen):
    python scripts/ingest_all.py --dry-run

    # Clean existing data first:
    python scripts/ingest_all.py --clean
"""
import asyncio
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncpg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL_SYNC",
    "postgresql://saferoute:saferoute@localhost:5432/saferoute",
)


async def get_stats(conn: asyncpg.Connection) -> dict:
    """Get current database statistics."""
    total = await conn.fetchval("SELECT COUNT(*) FROM accidents")
    by_source = await conn.fetch(
        "SELECT source, COUNT(*) as cnt FROM accidents GROUP BY source ORDER BY cnt DESC"
    )
    by_severity = await conn.fetch(
        "SELECT severity, COUNT(*) as cnt FROM accidents GROUP BY severity ORDER BY cnt DESC"
    )
    states = await conn.fetchval("SELECT COUNT(DISTINCT state) FROM accidents WHERE state IS NOT NULL")
    cities = await conn.fetchval("SELECT COUNT(DISTINCT city) FROM accidents WHERE city IS NOT NULL")
    date_range = await conn.fetchrow(
        "SELECT MIN(accident_date) as earliest, MAX(accident_date) as latest FROM accidents"
    )

    return {
        "total": total,
        "by_source": {r["source"]: r["cnt"] for r in by_source},
        "by_severity": {r["severity"]: r["cnt"] for r in by_severity},
        "states": states,
        "cities": cities,
        "earliest": str(date_range["earliest"]) if date_range["earliest"] else "N/A",
        "latest": str(date_range["latest"]) if date_range["latest"] else "N/A",
    }


def print_stats(stats: dict, label: str = "Current"):
    """Pretty-print database statistics."""
    print(f"\n{'='*60}")
    print(f"  {label} Database Statistics")
    print(f"{'='*60}")
    print(f"  Total records:    {stats['total']:,}")
    print(f"  States covered:   {stats['states']}")
    print(f"  Cities covered:   {stats['cities']}")
    print(f"  Date range:       {stats['earliest']} → {stats['latest']}")
    print(f"\n  By source:")
    for src, cnt in stats["by_source"].items():
        print(f"    {src:15s}  {cnt:>8,}")
    print(f"\n  By severity:")
    for sev, cnt in stats["by_severity"].items():
        print(f"    {sev:15s}  {cnt:>8,}")
    print(f"{'='*60}\n")


async def clean_data(conn: asyncpg.Connection, sources: list[str] = None):
    """Remove existing ingested data (optionally by source)."""
    if sources:
        for src in sources:
            deleted = await conn.fetchval(
                "DELETE FROM accidents WHERE source = $1::data_source_enum RETURNING COUNT(*)", src
            )
            print(f"  Deleted {deleted:,} records from source '{src}'")
    else:
        deleted = await conn.fetchval("DELETE FROM accidents RETURNING COUNT(*)")
        print(f"  Deleted all {deleted:,} records")


async def step_1_blackspot_registry(conn: asyncpg.Connection, years: int = 3, ncrb_csv: str = None):
    """Step 1: Ingest from GIS black-spot registry."""
    from scripts.ingest_gis_blackspots import ingest_from_registry, load_ncrb_multiplier

    ncrb_mult = None
    if ncrb_csv:
        ncrb_mult = load_ncrb_multiplier(ncrb_csv)
        print(f"  NCRB multipliers loaded for {len(ncrb_mult)} states")

    inserted = await ingest_from_registry(conn, years=years, ncrb_multiplier=ncrb_mult)
    return inserted


async def step_2_ncrb_enhanced(conn: asyncpg.Connection, years: str = "2019,2020,2021,2022,2023"):
    """Step 2: Ingest embedded NCRB city-level data."""
    from scripts.ingest_ncrb_enhanced import ingest_embedded_data

    year_list = [int(y.strip()) for y in years.split(",")]
    inserted, skipped = await ingest_embedded_data(conn, year_list)
    return inserted


async def step_3_data_gov_in(conn: asyncpg.Connection, api_key: str):
    """Step 3: Ingest state-level aggregate data from data.gov.in."""
    from scripts.ingest_data_gov_in import fetch_resource, ingest_aggregate_records

    resource_ids = [
        ("9ef84268-d588-465a-a308-a864a43d0070", "State-wise road accidents"),
        ("6176ee09-3d56-4a3b-8115-21841576b2f3", "City-wise accidents"),
    ]

    total_inserted = 0

    for resource_id, description in resource_ids:
        print(f"  Fetching: {description} ({resource_id[:12]}...)")
        for year in [2019, 2020, 2021, 2022, 2023]:
            try:
                offset = 0
                while True:
                    data = await fetch_resource(api_key, resource_id, offset, 500)
                    records = data.get("records", [])
                    if not records:
                        break

                    ins = await ingest_aggregate_records(conn, records, resource_id, year)
                    total_inserted += ins
                    offset += 500

                    total_records = data.get("total", 0)
                    if offset >= total_records:
                        break
            except Exception as e:
                print(f"    Error fetching {resource_id} year {year}: {e}")

    return total_inserted


async def step_4_ncrb_csv(conn: asyncpg.Connection, csv_path: str, year: int):
    """Step 4: Ingest from a manual NCRB CSV."""
    from scripts.ingest_ncrb_csv import ingest_csv

    inserted, skipped = await ingest_csv(csv_path, year, conn)
    return inserted


async def main():
    parser = argparse.ArgumentParser(
        description="SafeRoute India — Unified Data Ingestion Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python scripts/ingest_all.py                          # Full pipeline, no external deps
  python scripts/ingest_all.py --data-gov-key KEY       # Add data.gov.in data
  python scripts/ingest_all.py --ncrb-csv data/ncrb.csv # Cross-reference with NCRB
  python scripts/ingest_all.py --clean                  # Wipe and rebuild
  python scripts/ingest_all.py --dry-run                # Preview only
        """,
    )
    parser.add_argument("--data-gov-key", help="data.gov.in API key")
    parser.add_argument("--ncrb-csv", help="NCRB CSV for cross-referencing / extra ingestion")
    parser.add_argument("--ncrb-year", type=int, default=2022, help="Year for NCRB CSV")
    parser.add_argument("--years", type=int, default=3, help="Years of history for registry (default: 3)")
    parser.add_argument("--clean", action="store_true", help="Delete all existing data first")
    parser.add_argument("--clean-sources", type=str, help="Delete specific sources (comma-separated: morth,ncrb)")
    parser.add_argument("--dry-run", action="store_true", help="Show plan without executing")
    parser.add_argument("--skip-registry", action="store_true", help="Skip black-spot registry")
    parser.add_argument("--skip-ncrb", action="store_true", help="Skip embedded NCRB data")
    args = parser.parse_args()

    print("╔══════════════════════════════════════════════════════════╗")
    print("║     SafeRoute India — Data Ingestion Pipeline           ║")
    print("╚══════════════════════════════════════════════════════════╝")
    print()

    # Show plan
    steps = []
    if not args.skip_registry:
        steps.append(("1", "GIS Black-Spot Registry", f"200+ locations × {args.years} years → ~15,000 records"))
    if not args.skip_ncrb:
        steps.append(("2", "NCRB Enhanced (embedded)", "53 cities × 5 years → ~15,000 records"))
    if args.data_gov_key:
        steps.append(("3", "data.gov.in API", "State + city aggregate data"))
    if args.ncrb_csv:
        steps.append(("4", "NCRB CSV import", f"{args.ncrb_csv} (year {args.ncrb_year})"))

    print("Pipeline steps:")
    for num, name, desc in steps:
        print(f"  [{num}] {name:30s} {desc}")
    print()

    if args.dry_run:
        print("DRY RUN — no changes made.")
        return

    conn = await asyncpg.connect(DATABASE_URL)

    # Pre-ingestion stats
    before_stats = await get_stats(conn)
    print_stats(before_stats, "Before Ingestion")

    # Clean if requested
    if args.clean:
        print("Cleaning all existing data...")
        await clean_data(conn)
    elif args.clean_sources:
        sources = [s.strip() for s in args.clean_sources.split(",")]
        print(f"Cleaning sources: {sources}")
        await clean_data(conn, sources)

    total_inserted = 0
    t0 = time.time()

    # Step 1: Black-spot registry
    if not args.skip_registry:
        print("\n[Step 1/4] GIS Black-Spot Registry")
        print("-" * 40)
        t1 = time.time()
        ins = await step_1_blackspot_registry(conn, years=args.years, ncrb_csv=args.ncrb_csv)
        total_inserted += ins
        print(f"  Completed in {time.time()-t1:.1f}s — {ins:,} records")

    # Step 2: NCRB embedded data
    if not args.skip_ncrb:
        print("\n[Step 2/4] NCRB Enhanced (embedded)")
        print("-" * 40)
        t2 = time.time()
        ins = await step_2_ncrb_enhanced(conn)
        total_inserted += ins
        print(f"  Completed in {time.time()-t2:.1f}s — {ins:,} records")

    # Step 3: data.gov.in (optional)
    if args.data_gov_key:
        print("\n[Step 3/4] data.gov.in API")
        print("-" * 40)
        t3 = time.time()
        ins = await step_3_data_gov_in(conn, args.data_gov_key)
        total_inserted += ins
        print(f"  Completed in {time.time()-t3:.1f}s — {ins:,} records")

    # Step 4: NCRB CSV (optional)
    if args.ncrb_csv:
        print("\n[Step 4/4] NCRB CSV Import")
        print("-" * 40)
        t4 = time.time()
        ins = await step_4_ncrb_csv(conn, args.ncrb_csv, args.ncrb_year)
        total_inserted += ins
        print(f"  Completed in {time.time()-t4:.1f}s — {ins:,} records")

    elapsed = time.time() - t0

    # Post-ingestion stats
    after_stats = await get_stats(conn)
    print_stats(after_stats, "After Ingestion")

    print(f"Pipeline completed in {elapsed:.1f}s")
    print(f"Total new records: {total_inserted:,}")

    await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
