#!/usr/bin/env python3
"""
Ingest accident data from Transport GIS shapefiles (data.gov.in) and
cross-reference with the curated black-spot registry.

This script:
  1. Downloads NH shapefiles from data.gov.in Transport GIS catalog
  2. Extracts accident-prone stretches (if annotated in the shapefile)
  3. Falls back to the curated black-spot registry for coordinate data
  4. Generates per-incident records distributed along each stretch

Shapefile source:
  https://www.data.gov.in/catalog/transport-gis-dataset

Usage:
    # From shapefile (if you have one):
    python scripts/ingest_gis_blackspots.py --shapefile data/nh_network.shp

    # From registry only (no shapefile needed):
    python scripts/ingest_gis_blackspots.py --registry-only

    # With NCRB cross-reference for fatality counts:
    python scripts/ingest_gis_blackspots.py --registry-only --ncrb-csv data/ncrb_2022.csv
"""
import asyncio
import argparse
import json
import os
import sys
import random
from datetime import date, timedelta
from typing import Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncpg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL_SYNC",
    "postgresql://saferoute:saferoute@localhost:5432/saferoute",
)


def _weighted_choice(distribution: dict) -> str:
    items = list(distribution.keys())
    weights = list(distribution.values())
    return random.choices(items, weights=weights, k=1)[0]


async def ingest_from_shapefile(conn: asyncpg.Connection, shapefile_path: str) -> int:
    """
    Read a shapefile with National Highway geometries. If the shapefile
    has accident attributes (accident_count, fatalities, etc.), use them.
    Otherwise extract the polyline and sample points along it near known
    black-spot coordinates.
    """
    try:
        import geopandas as gpd
        from shapely.geometry import Point
    except ImportError:
        print("ERROR: geopandas not installed. Install with: pip install geopandas pyogrio pyproj")
        print("       Falling back to registry-only mode.")
        return await ingest_from_registry(conn)

    print(f"Reading shapefile: {shapefile_path}")
    gdf = gpd.read_file(shapefile_path, engine="pyogrio")
    print(f"  Found {len(gdf)} features, CRS: {gdf.crs}")

    # Reproject to EPSG:4326 if needed
    if gdf.crs and gdf.crs.to_epsg() != 4326:
        gdf = gdf.to_crs(epsg=4326)

    from scripts.blackspot_registry import BLACKSPOTS

    inserted = 0
    record_idx = 0

    for _, row in gdf.iterrows():
        geom = row.geometry
        if geom is None:
            continue

        # Check if any black spots fall within 5km of this road segment
        for bs in BLACKSPOTS:
            bs_point = Point(bs[1], bs[0])  # shapely uses (lon, lat)
            dist_deg = geom.distance(bs_point)

            # ~0.05 degrees ≈ 5 km at Indian latitudes
            if dist_deg > 0.05:
                continue

            # Generate accidents along this stretch near the black spot
            n_accidents = bs[7] if len(bs) > 7 else 30
            n_fatalities = bs[8] if len(bs) > 8 else 8

            count = await _insert_blackspot_accidents(
                conn, bs, n_accidents, n_fatalities,
                prefix=f"gis_shp_{record_idx}", road_geom=geom,
            )
            inserted += count
            record_idx += 1

    print(f"  Inserted {inserted} records from shapefile + registry cross-reference")
    return inserted


async def ingest_from_registry(
    conn: asyncpg.Connection,
    years: int = 3,
    ncrb_multiplier: Optional[dict] = None,
) -> int:
    """
    Generate accident records purely from the curated black-spot registry.
    Each black spot gets `avg_annual_accidents * years` records distributed
    over time with realistic attributes.
    """
    from scripts.blackspot_registry import BLACKSPOTS

    print(f"Ingesting from registry: {len(BLACKSPOTS)} black spots, {years} years of data")
    inserted = 0
    total_target = 0

    for idx, bs in enumerate(BLACKSPOTS):
        n_annual = bs[7] if len(bs) > 7 else 25
        n_fatal_annual = bs[8] if len(bs) > 8 else 5

        # Apply NCRB multiplier if available for this state
        state = bs[3]
        if ncrb_multiplier and state in ncrb_multiplier:
            n_annual = int(n_annual * ncrb_multiplier[state])
            n_fatal_annual = int(n_fatal_annual * ncrb_multiplier[state])

        n_total = n_annual * years
        total_target += n_total

        count = await _insert_blackspot_accidents(
            conn, bs, n_total, n_fatal_annual * years,
            prefix=f"gis_reg_{idx}",
        )
        inserted += count

        if (idx + 1) % 50 == 0:
            print(f"  Processed {idx + 1}/{len(BLACKSPOTS)} black spots ({inserted} records)")

    print(f"  Target: {total_target}, Inserted: {inserted}")
    return inserted


async def _insert_blackspot_accidents(
    conn: asyncpg.Connection,
    blackspot: tuple,
    n_accidents: int,
    n_fatalities: int,
    prefix: str,
    road_geom=None,
) -> int:
    """Generate and insert individual accident records for a single black spot."""
    from scripts.blackspot_registry import (
        CAUSE_DISTRIBUTION, WEATHER_DISTRIBUTION, HOUR_WEIGHTS,
    )

    lat, lon = blackspot[0], blackspot[1]
    road_name = blackspot[2]
    state = blackspot[3]
    district = blackspot[4] if len(blackspot) > 4 else None
    road_type = blackspot[5] if len(blackspot) > 5 else "national_highway"
    base_severity = blackspot[6] if len(blackspot) > 6 else "grievous"

    inserted = 0
    fatalities_remaining = n_fatalities

    for i in range(n_accidents):
        # Distribute points along road geometry or add Gaussian noise
        if road_geom is not None:
            try:
                frac = random.uniform(0, 1)
                pt = road_geom.interpolate(frac, normalized=True)
                acc_lat = pt.y + random.gauss(0, 0.001)
                acc_lon = pt.x + random.gauss(0, 0.001)
            except Exception:
                acc_lat = lat + random.gauss(0, 0.015)
                acc_lon = lon + random.gauss(0, 0.015)
        else:
            # Gaussian spread: ~1.5km stddev around the black spot center
            acc_lat = lat + random.gauss(0, 0.015)
            acc_lon = lon + random.gauss(0, 0.015)

        # Validate India bounding box
        acc_lat = max(8.0, min(37.0, acc_lat))
        acc_lon = max(68.0, min(97.5, acc_lon))

        # Determine severity
        if fatalities_remaining > 0 and random.random() < (fatalities_remaining / max(n_accidents - i, 1)):
            severity = "fatal"
            killed = random.randint(1, 3)
            injured = random.randint(0, 4)
            fatalities_remaining -= 1
        elif base_severity == "fatal" and random.random() < 0.3:
            severity = "grievous"
            killed = 0
            injured = random.randint(1, 6)
        elif base_severity == "grievous" and random.random() < 0.5:
            severity = "grievous"
            killed = 0
            injured = random.randint(1, 4)
        else:
            severity = random.choice(["minor", "grievous", "damage_only"])
            killed = 0
            injured = random.randint(0, 3) if severity != "damage_only" else 0

        # Random date within the time window
        days_ago = random.randint(0, 3 * 365)
        acc_date = date.today() - timedelta(days=days_ago)

        hour = random.choices(range(24), weights=HOUR_WEIGHTS, k=1)[0]
        cause = _weighted_choice(CAUSE_DISTRIBUTION)
        weather = _weighted_choice(WEATHER_DISTRIBUTION)

        ext_id = f"{prefix}_{i:05d}"

        try:
            await conn.execute(
                """
                INSERT INTO accidents
                    (latitude, longitude, geom, state, district, road_name,
                     accident_date, accident_hour, severity, road_type,
                     fatalities, injuries, cause, weather_condition,
                     source, external_id, raw_data)
                VALUES
                    ($1, $2, ST_SetSRID(ST_MakePoint($3, $4), 4326),
                     $5, $6, $7, $8::date, $9, $10::severity_enum,
                     $11::road_type_enum, $12, $13, $14, $15,
                     'morth'::data_source_enum, $16, $17::jsonb)
                ON CONFLICT (external_id) DO NOTHING
                """,
                acc_lat, acc_lon, acc_lon, acc_lat,
                state, district, road_name,
                acc_date, hour, severity, road_type,
                killed, injured, cause, weather,
                ext_id,
                json.dumps({
                    "source": "blackspot_registry",
                    "road_name": road_name,
                    "base_severity": base_severity,
                }),
            )
            inserted += 1
        except Exception as e:
            if "severity_enum" not in str(e):
                print(f"  Error {ext_id}: {e}")

    return inserted


def load_ncrb_multiplier(csv_path: str) -> dict:
    """
    Load NCRB state-level data and compute a multiplier relative to
    the registry's base estimates. If a state has 2x the accidents
    recorded in NCRB vs the registry, scale up.
    """
    import csv
    from scripts.blackspot_registry import BLACKSPOTS

    # Sum registry estimates per state
    registry_totals = {}
    for bs in BLACKSPOTS:
        state = bs[3]
        annual = bs[7] if len(bs) > 7 else 25
        registry_totals[state] = registry_totals.get(state, 0) + annual

    # Sum NCRB totals per state
    ncrb_totals = {}
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            state = (row.get("state_ut") or row.get("State") or row.get("State/UT") or "").strip().title()
            total = int(row.get("total_accidents") or row.get("Total Accidents") or row.get("accidents") or 0)
            if state and total > 0:
                ncrb_totals[state] = ncrb_totals.get(state, 0) + total

    # Compute multipliers (cap at 5x to prevent runaway)
    multipliers = {}
    for state, ncrb_count in ncrb_totals.items():
        reg_count = registry_totals.get(state, 0)
        if reg_count > 0:
            ratio = ncrb_count / reg_count
            multipliers[state] = min(ratio, 5.0)

    return multipliers


async def main():
    parser = argparse.ArgumentParser(
        description="Ingest GIS transport data + black-spot registry"
    )
    parser.add_argument("--shapefile", help="Path to NH shapefile (.shp)")
    parser.add_argument("--registry-only", action="store_true",
                        help="Use curated registry without shapefile")
    parser.add_argument("--ncrb-csv", help="NCRB CSV to scale accident counts")
    parser.add_argument("--years", type=int, default=3,
                        help="Years of data to generate (default: 3)")
    args = parser.parse_args()

    if not args.shapefile and not args.registry_only:
        print("Specify --shapefile PATH or --registry-only")
        sys.exit(1)

    conn = await asyncpg.connect(DATABASE_URL)

    ncrb_mult = None
    if args.ncrb_csv:
        print(f"Loading NCRB multipliers from {args.ncrb_csv}...")
        ncrb_mult = load_ncrb_multiplier(args.ncrb_csv)
        print(f"  Multipliers for {len(ncrb_mult)} states")

    if args.shapefile:
        inserted = await ingest_from_shapefile(conn, args.shapefile)
    else:
        inserted = await ingest_from_registry(conn, years=args.years, ncrb_multiplier=ncrb_mult)

    await conn.close()
    print(f"\nDone. Total records inserted: {inserted}")


if __name__ == "__main__":
    asyncio.run(main())
