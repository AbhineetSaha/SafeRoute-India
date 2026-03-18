#!/usr/bin/env python3
"""
Ingest road accident data from data.gov.in Open Government Data Platform.

Data source: Ministry of Road Transport & Highways (MoRTH) datasets
API docs:    https://data.gov.in/help/how-use-datasets-apis
Register:    https://data.gov.in/user/register  (free, get API key)

Key dataset resource IDs (update as needed):
  - 9ef84268-d588-465a-a308-a864a43d0070  Road Accidents in India state-wise
  - 6176ee09-3d56-4a3b-8115-21841576b2f3  City-wise accident data

Usage:
    python scripts/ingest_data_gov_in.py --api-key YOUR_KEY --resource-id RESOURCE_ID
"""
import asyncio
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import httpx
import asyncpg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL_SYNC",
    "postgresql://saferoute:saferoute@localhost:5432/saferoute",
)
DATA_GOV_IN_BASE = "https://api.data.gov.in/resource"

# Mapping from data.gov.in field names → our schema
# Adjust per dataset — inspect response JSON to find exact field names
FIELD_MAP = {
    "state_ut": "state",
    "district": "district",
    "year": None,   # handled specially
    "total_accidents": None,
    "persons_killed": None,
    "persons_injured": None,
}

# Known resource IDs with accident hotspot coordinates
COORDINATE_RESOURCES = {
    # iRAD-style datasets with lat/lon
    "irad_accidents": {
        "resource_id": None,  # set via --resource-id
        "lat_field": "latitude",
        "lon_field": "longitude",
        "date_field": "accident_date",
        "severity_field": "severity",
        "state_field": "state",
        "district_field": "district",
    }
}

STATE_CAPITALS = {
    "Andhra Pradesh": (15.9129, 79.7400),
    "Arunachal Pradesh": (28.2180, 94.7278),
    "Assam": (26.2006, 92.9376),
    "Bihar": (25.0961, 85.3131),
    "Chhattisgarh": (21.2787, 81.8661),
    "Goa": (15.2993, 74.1240),
    "Gujarat": (22.2587, 71.1924),
    "Haryana": (29.0588, 76.0856),
    "Himachal Pradesh": (31.1048, 77.1734),
    "Jharkhand": (23.6102, 85.2799),
    "Karnataka": (15.3173, 75.7139),
    "Kerala": (10.8505, 76.2711),
    "Madhya Pradesh": (22.9734, 78.6569),
    "Maharashtra": (19.7515, 75.7139),
    "Manipur": (24.6637, 93.9063),
    "Meghalaya": (25.4670, 91.3662),
    "Mizoram": (23.1645, 92.9376),
    "Nagaland": (26.1584, 94.5624),
    "Odisha": (20.9517, 85.0985),
    "Punjab": (31.1471, 75.3412),
    "Rajasthan": (27.0238, 74.2179),
    "Sikkim": (27.5330, 88.5122),
    "Tamil Nadu": (11.1271, 78.6569),
    "Telangana": (18.1124, 79.0193),
    "Tripura": (23.9408, 91.9882),
    "Uttar Pradesh": (26.8467, 80.9462),
    "Uttarakhand": (30.0668, 79.0193),
    "West Bengal": (22.9868, 87.8550),
    "Delhi": (28.6139, 77.2090),
    "Jammu and Kashmir": (33.7782, 76.5762),
    "Ladakh": (34.1526, 77.5770),
}


async def fetch_resource(api_key: str, resource_id: str, offset: int = 0, limit: int = 500):
    url = f"{DATA_GOV_IN_BASE}/{resource_id}"
    params = {
        "api-key": api_key,
        "format": "json",
        "offset": offset,
        "limit": limit,
    }
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        return resp.json()


async def ingest_coordinate_records(
    conn: asyncpg.Connection,
    records: list,
    resource_config: dict,
    source: str = "data_gov_in",
):
    """Insert records that have explicit lat/lon fields."""
    inserted = 0
    skipped = 0

    for rec in records:
        try:
            lat = float(rec.get(resource_config["lat_field"], 0))
            lon = float(rec.get(resource_config["lon_field"], 0))
        except (TypeError, ValueError):
            skipped += 1
            continue

        # Validate India bounding box
        if not (8.0 <= lat <= 37.0 and 68.0 <= lon <= 97.5):
            skipped += 1
            continue

        severity_raw = str(rec.get(resource_config.get("severity_field", ""), "")).lower()
        severity = "unknown"
        if "fatal" in severity_raw:
            severity = "fatal"
        elif "grievous" in severity_raw or "serious" in severity_raw:
            severity = "grievous"
        elif "minor" in severity_raw or "simple" in severity_raw:
            severity = "minor"
        elif "damage" in severity_raw:
            severity = "damage_only"

        date_raw = rec.get(resource_config.get("date_field", ""))
        state = rec.get(resource_config.get("state_field", ""), "")
        district = rec.get(resource_config.get("district_field", ""), "")
        ext_id = f"{source}_{resource_config.get('resource_id','')}_{rec.get('id','')}"

        try:
            await conn.execute(
                """
                INSERT INTO accidents
                    (latitude, longitude, geom, state, district, accident_date,
                     severity, source, external_id, raw_data)
                VALUES
                    ($1, $2, ST_SetSRID(ST_MakePoint($3, $4), 4326),
                     $5, $6, $7::date, $8::severity_enum,
                     $9::data_source_enum, $10, $11::jsonb)
                ON CONFLICT (external_id) DO NOTHING
                """,
                lat, lon, lon, lat,
                state or None,
                district or None,
                date_raw or None,
                severity,
                source,
                ext_id,
                str(rec),
            )
            inserted += 1
        except Exception as e:
            skipped += 1
            print(f"  Skip record {ext_id}: {e}")

    return inserted, skipped


async def ingest_aggregate_records(
    conn: asyncpg.Connection,
    records: list,
    resource_id: str,
    year: int,
):
    """
    For state-level aggregate data (no coordinates), create synthetic accident
    records distributed around the state capital.
    Each 'total_accidents' count → 1 synthetic record at the state centroid.
    Used only as a coarse fallback until precise GPS data is available.
    """
    import random

    inserted = 0
    for rec in records:
        state = (
            rec.get("state_ut") or rec.get("state") or rec.get("State/UT") or ""
        ).strip().title()
        centroid = STATE_CAPITALS.get(state)
        if not centroid:
            continue

        total = int(rec.get("total_accidents") or rec.get("Total Accidents") or 0)
        killed = int(rec.get("persons_killed") or rec.get("Persons Killed") or 0)
        injured = int(rec.get("persons_injured") or rec.get("Persons Injured") or 0)

        if total == 0:
            continue

        severity = "fatal" if killed > 0 else ("grievous" if injured > 0 else "minor")
        ext_id = f"data_gov_in_{resource_id}_{state}_{year}"

        # Jitter within ~50 km radius so records don't all overlap
        lat = centroid[0] + random.uniform(-0.3, 0.3)
        lon = centroid[1] + random.uniform(-0.3, 0.3)

        try:
            await conn.execute(
                """
                INSERT INTO accidents
                    (latitude, longitude, geom, state, accident_date,
                     severity, fatalities, injuries, source, external_id, raw_data)
                VALUES
                    ($1, $2, ST_SetSRID(ST_MakePoint($3, $4), 4326),
                     $5, $6::date, $7::severity_enum, $8, $9,
                     'data_gov_in'::data_source_enum, $10, $11::jsonb)
                ON CONFLICT (external_id) DO NOTHING
                """,
                lat, lon, lon, lat,
                state,
                f"{year}-06-15",
                severity,
                killed,
                injured,
                ext_id,
                str(rec),
            )
            inserted += 1
        except Exception as e:
            print(f"  Skip {ext_id}: {e}")

    return inserted


async def main(api_key: str, resource_id: str, mode: str, year: int):
    print(f"Connecting to database...")
    conn = await asyncpg.connect(DATABASE_URL)

    total_inserted = 0
    offset = 0
    limit = 500

    print(f"Fetching resource {resource_id} from data.gov.in...")

    while True:
        data = await fetch_resource(api_key, resource_id, offset, limit)
        records = data.get("records", [])
        total_records = data.get("total", 0)

        if not records:
            break

        print(f"  Processing {offset}–{offset + len(records)} / {total_records}")

        if mode == "coordinate":
            cfg = {
                "resource_id": resource_id,
                "lat_field": "latitude",
                "lon_field": "longitude",
                "date_field": "accident_date",
                "severity_field": "severity",
                "state_field": "state",
                "district_field": "district",
            }
            ins, skip = await ingest_coordinate_records(conn, records, cfg)
            print(f"    Inserted: {ins}, Skipped: {skip}")
            total_inserted += ins
        else:
            ins = await ingest_aggregate_records(conn, records, resource_id, year)
            print(f"    Inserted: {ins}")
            total_inserted += ins

        offset += limit
        if offset >= total_records:
            break

    await conn.close()
    print(f"\nDone. Total inserted: {total_inserted}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest data.gov.in road accident data")
    parser.add_argument("--api-key", required=True, help="data.gov.in API key")
    parser.add_argument(
        "--resource-id",
        default="9ef84268-d588-465a-a308-a864a43d0070",
        help="data.gov.in resource ID",
    )
    parser.add_argument(
        "--mode",
        choices=["coordinate", "aggregate"],
        default="aggregate",
        help="coordinate: records have lat/lon; aggregate: state-level totals",
    )
    parser.add_argument("--year", type=int, default=2023, help="Year for aggregate data")
    args = parser.parse_args()

    asyncio.run(main(args.api_key, args.resource_id, args.mode, args.year))
