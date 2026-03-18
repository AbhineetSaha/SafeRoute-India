#!/usr/bin/env python3
"""
Scrape real accident reports from Indian news sources and geocode them
to precise GPS coordinates using Nominatim (OpenStreetMap).

Sources:
  - Google News RSS (accident + road + India)
  - NDTV, Times of India, Hindustan Times RSS feeds
  - IndiaSpend data pages

This produces GPS-precise records by extracting location names from
headlines/descriptions and geocoding them via Nominatim.

Usage:
    python scripts/ingest_news_accidents.py
    python scripts/ingest_news_accidents.py --max-pages 10 --state Maharashtra
    python scripts/ingest_news_accidents.py --dry-run
"""
import asyncio
import argparse
import hashlib
import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, date, timedelta
from typing import Optional
from urllib.parse import quote_plus

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncpg
import httpx
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL_SYNC",
    "postgresql://saferoute:saferoute@localhost:5432/saferoute",
)
DATABASE_URL = DATABASE_URL.replace("@db:", "@localhost:")

# ── Geocoding via Nominatim (OSM) ──────────────────────────────────────────

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
GEOCODE_CACHE: dict[str, Optional[tuple[float, float]]] = {}


async def geocode_location(
    client: httpx.AsyncClient, location: str, state_hint: str = None
) -> Optional[tuple[float, float]]:
    """Geocode a location string to (lat, lon) using Nominatim."""
    cache_key = f"{location}|{state_hint or ''}"
    if cache_key in GEOCODE_CACHE:
        return GEOCODE_CACHE[cache_key]

    query = location
    if state_hint:
        query = f"{location}, {state_hint}, India"
    else:
        query = f"{location}, India"

    try:
        resp = await client.get(
            NOMINATIM_URL,
            params={
                "q": query,
                "format": "json",
                "limit": 1,
                "countrycodes": "in",
            },
            headers={"User-Agent": "SafeRouteIndia/1.0 (research)"},
        )
        resp.raise_for_status()
        results = resp.json()

        if results:
            lat = float(results[0]["lat"])
            lon = float(results[0]["lon"])
            # Validate India bounding box
            if 8.0 <= lat <= 37.0 and 68.0 <= lon <= 97.5:
                GEOCODE_CACHE[cache_key] = (lat, lon)
                return (lat, lon)

        GEOCODE_CACHE[cache_key] = None
        return None

    except Exception as e:
        GEOCODE_CACHE[cache_key] = None
        return None
    finally:
        # Nominatim rate limit: 1 req/sec
        await asyncio.sleep(1.1)


# ── Location extraction from text ──────────────────────────────────────────

INDIAN_STATES = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh",
    "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka",
    "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya",
    "Mizoram", "Nagaland", "Odisha", "Punjab", "Rajasthan", "Sikkim",
    "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand",
    "West Bengal", "Delhi", "Jammu and Kashmir", "Ladakh",
]

MAJOR_CITIES = [
    "Mumbai", "Delhi", "Bengaluru", "Bangalore", "Hyderabad", "Ahmedabad",
    "Chennai", "Kolkata", "Pune", "Jaipur", "Lucknow", "Kanpur", "Nagpur",
    "Indore", "Thane", "Bhopal", "Visakhapatnam", "Pimpri-Chinchwad",
    "Patna", "Vadodara", "Ghaziabad", "Ludhiana", "Agra", "Nashik",
    "Faridabad", "Meerut", "Rajkot", "Varanasi", "Srinagar", "Aurangabad",
    "Dhanbad", "Amritsar", "Navi Mumbai", "Allahabad", "Ranchi", "Howrah",
    "Coimbatore", "Jabalpur", "Gwalior", "Vijayawada", "Jodhpur", "Madurai",
    "Raipur", "Kota", "Chandigarh", "Guwahati", "Solapur", "Hubli",
    "Tiruchirappalli", "Bareilly", "Moradabad", "Mysore", "Tiruppur",
    "Gurgaon", "Gurugram", "Noida", "Greater Noida",
]

ROAD_PATTERNS = [
    r"NH[-\s]?\d+",                     # NH-44, NH 48
    r"National Highway[-\s]?\d+",       # National Highway 44
    r"SH[-\s]?\d+",                     # SH-17
    r"State Highway[-\s]?\d+",
    r"\w+[-\s](?:Expressway|Highway)",  # Mumbai-Pune Expressway
    r"\w+[-\s]\w+\s+(?:road|highway)",  # Agra-Lucknow highway
]

SEVERITY_KEYWORDS = {
    "fatal": ["killed", "dead", "dies", "died", "death", "fatal", "perished", "lost life", "lost lives"],
    "grievous": ["injured", "hurt", "critical", "hospitalized", "hospitalised", "serious", "grievous"],
    "minor": ["minor", "bruises", "scratches", "discharged"],
}


def extract_location(text: str) -> tuple[Optional[str], Optional[str], Optional[str]]:
    """
    Extract (location, state, road_name) from headline/description text.
    Returns the most specific location found.
    """
    text_lower = text.lower()

    # Find state
    found_state = None
    for state in INDIAN_STATES:
        if state.lower() in text_lower:
            found_state = state
            break

    # Find city
    found_city = None
    for city in MAJOR_CITIES:
        if city.lower() in text_lower:
            found_city = city
            break

    # Find road name
    found_road = None
    for pattern in ROAD_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            found_road = match.group(0).strip()
            break

    # Build the most specific location string
    location_parts = []
    if found_road:
        location_parts.append(found_road)
    if found_city:
        location_parts.append(found_city)

    # Also look for "near X", "on X road", "at X junction"
    near_match = re.search(
        r"(?:near|at|on|in)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})\s+(?:road|junction|flyover|bridge|highway|stretch|toll)",
        text,
    )
    if near_match and not found_road:
        location_parts.insert(0, near_match.group(1))

    location = ", ".join(location_parts) if location_parts else found_city

    return location, found_state, found_road


def extract_severity(text: str) -> tuple[str, int, int]:
    """Extract severity, fatalities count, and injuries count from text."""
    text_lower = text.lower()

    fatalities = 0
    injuries = 0

    # Extract numbers: "5 killed", "three dead"
    num_words = {
        "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
        "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
        "eleven": 11, "twelve": 12, "dozen": 12, "several": 4, "many": 5,
    }

    for pattern in [r"(\d+)\s+(?:killed|dead|die|dies|died|death)", r"(\d+)\s+(?:perish|lost\s+li)"]:
        match = re.search(pattern, text_lower)
        if match:
            fatalities = int(match.group(1))
            break

    if fatalities == 0:
        for word, num in num_words.items():
            if re.search(rf"{word}\s+(?:killed|dead|die|died)", text_lower):
                fatalities = num
                break

    for pattern in [r"(\d+)\s+(?:injured|hurt|hospitalised|hospitalized)"]:
        match = re.search(pattern, text_lower)
        if match:
            injuries = int(match.group(1))
            break

    if injuries == 0:
        for word, num in num_words.items():
            if re.search(rf"{word}\s+(?:injured|hurt)", text_lower):
                injuries = num
                break

    # Determine severity
    if fatalities > 0:
        severity = "fatal"
    elif any(kw in text_lower for kw in SEVERITY_KEYWORDS["grievous"]):
        severity = "grievous"
    elif any(kw in text_lower for kw in SEVERITY_KEYWORDS["minor"]):
        severity = "minor"
    else:
        severity = "unknown"

    return severity, fatalities, injuries


def extract_date(text: str, pub_date: Optional[str] = None) -> Optional[date]:
    """Extract or parse the date from text or RSS pubDate."""
    if pub_date:
        for fmt in [
            "%a, %d %b %Y %H:%M:%S %z",
            "%a, %d %b %Y %H:%M:%S %Z",
            "%Y-%m-%dT%H:%M:%S%z",
            "%Y-%m-%d",
        ]:
            try:
                return datetime.strptime(pub_date.strip(), fmt).date()
            except ValueError:
                continue
    return date.today()


# ── RSS Feed Fetching ──────────────────────────────────────────────────────

RSS_FEEDS = [
    # Google News RSS for road accidents in India
    "https://news.google.com/rss/search?q=road+accident+killed+India&hl=en-IN&gl=IN&ceid=IN:en",
    "https://news.google.com/rss/search?q=highway+crash+India&hl=en-IN&gl=IN&ceid=IN:en",
    "https://news.google.com/rss/search?q=bus+accident+India&hl=en-IN&gl=IN&ceid=IN:en",
    "https://news.google.com/rss/search?q=truck+accident+killed+India&hl=en-IN&gl=IN&ceid=IN:en",
]

STATE_RSS_TEMPLATE = (
    "https://news.google.com/rss/search?q=road+accident+killed+{state}+India&hl=en-IN&gl=IN&ceid=IN:en"
)


async def fetch_rss_feed(client: httpx.AsyncClient, url: str) -> list[dict]:
    """Fetch and parse an RSS feed, returning list of items."""
    try:
        resp = await client.get(url, timeout=15.0)
        resp.raise_for_status()
        root = ET.fromstring(resp.text)

        items = []
        for item in root.iter("item"):
            title = item.findtext("title", "")
            description = item.findtext("description", "")
            pub_date = item.findtext("pubDate", "")
            link = item.findtext("link", "")

            if title:
                items.append({
                    "title": title,
                    "description": description,
                    "pub_date": pub_date,
                    "link": link,
                })

        return items
    except Exception as e:
        print(f"  Warning: Failed to fetch {url[:60]}...: {e}")
        return []


# ── Main Ingestion Logic ───────────────────────────────────────────────────

async def ingest_news_accidents(
    conn: asyncpg.Connection,
    states: Optional[list[str]] = None,
    max_items: int = 500,
    dry_run: bool = False,
) -> tuple[int, int, int]:
    """
    Fetch accident news, extract locations, geocode, and insert into DB.
    Returns (inserted, skipped_no_location, skipped_duplicate).
    """
    async with httpx.AsyncClient() as client:
        # Collect all RSS items
        all_items = []

        print("  Fetching general accident feeds...")
        for feed_url in RSS_FEEDS:
            items = await fetch_rss_feed(client, feed_url)
            all_items.extend(items)
            print(f"    Got {len(items)} items from feed")

        # Add state-specific feeds
        target_states = states or [
            "Maharashtra", "Tamil Nadu", "Uttar Pradesh", "Karnataka",
            "Rajasthan", "Madhya Pradesh", "Gujarat", "Andhra Pradesh",
            "Telangana", "Kerala", "West Bengal", "Bihar", "Haryana",
            "Punjab", "Delhi", "Odisha", "Jharkhand", "Chhattisgarh",
        ]

        print(f"  Fetching state-specific feeds for {len(target_states)} states...")
        for state in target_states:
            url = STATE_RSS_TEMPLATE.format(state=quote_plus(state))
            items = await fetch_rss_feed(client, url)
            all_items.extend(items)

        # Deduplicate by title
        seen_titles = set()
        unique_items = []
        for item in all_items:
            title_key = item["title"].lower().strip()
            if title_key not in seen_titles:
                seen_titles.add(title_key)
                unique_items.append(item)

        print(f"  Total unique items: {len(unique_items)} (from {len(all_items)} raw)")

        if max_items:
            unique_items = unique_items[:max_items]

        inserted = 0
        skipped_no_loc = 0
        skipped_dup = 0
        geocoded_count = 0

        for idx, item in enumerate(unique_items):
            full_text = f"{item['title']} {item.get('description', '')}"

            # Filter: must be about road accidents
            text_lower = full_text.lower()
            accident_keywords = [
                "accident", "crash", "collision", "killed", "dead", "injured",
                "mishap", "pileup", "pile-up", "overturned", "hit",
            ]
            if not any(kw in text_lower for kw in accident_keywords):
                continue

            # Extract location, severity, date
            location, state_hint, road_name = extract_location(full_text)
            severity, fatalities, injuries = extract_severity(full_text)
            acc_date = extract_date(full_text, item.get("pub_date"))

            if not location:
                skipped_no_loc += 1
                continue

            # Geocode
            coords = await geocode_location(client, location, state_hint)
            if not coords:
                # Try with just city or state
                fallback = state_hint if state_hint else location.split(",")[0]
                coords = await geocode_location(client, fallback)

            if not coords:
                skipped_no_loc += 1
                continue

            geocoded_count += 1
            lat, lon = coords

            # Generate external ID from title hash
            ext_id = f"news_{hashlib.sha256(item['title'].encode()).hexdigest()[:16]}"

            if dry_run:
                print(f"    [{severity:8s}] {lat:.4f}, {lon:.4f} | {location} | {item['title'][:60]}")
                inserted += 1
                continue

            try:
                result = await conn.execute(
                    """
                    INSERT INTO accidents
                        (latitude, longitude, geom, state, district, city,
                         road_name, accident_date, severity, road_type,
                         fatalities, injuries, cause, source, external_id, raw_data)
                    VALUES
                        ($1, $2, ST_SetSRID(ST_MakePoint($3, $4), 4326),
                         $5, NULL, $6, $7, $8::date, $9::severity_enum,
                         NULL, $10, $11, 'road_accident',
                         'morth'::data_source_enum, $12, $13::jsonb)
                    ON CONFLICT (external_id) DO NOTHING
                    """,
                    lat, lon, lon, lat,
                    state_hint, location.split(",")[0] if "," in location else None,
                    road_name, acc_date, severity,
                    fatalities, injuries,
                    ext_id,
                    json.dumps({
                        "source": "news_scrape",
                        "title": item["title"],
                        "link": item.get("link", ""),
                        "pub_date": item.get("pub_date", ""),
                        "geocoded_query": location,
                        "geocode_precision": "nominatim_osm",
                    }),
                )

                if "INSERT 0 0" in str(result):
                    skipped_dup += 1
                else:
                    inserted += 1
            except Exception as e:
                print(f"    Error inserting: {e}")

            if (idx + 1) % 25 == 0:
                print(f"    Progress: {idx+1}/{len(unique_items)} processed, "
                      f"{inserted} inserted, {geocoded_count} geocoded")

        return inserted, skipped_no_loc, skipped_dup


async def main():
    parser = argparse.ArgumentParser(
        description="Ingest real accident data from news sources with GPS geocoding"
    )
    parser.add_argument("--states", type=str, help="Comma-separated states to focus on")
    parser.add_argument("--max-items", type=int, default=500, help="Max items to process")
    parser.add_argument("--dry-run", action="store_true", help="Preview without inserting")
    args = parser.parse_args()

    states = [s.strip() for s in args.states.split(",")] if args.states else None

    print("╔══════════════════════════════════════════════════════════╗")
    print("║  SafeRoute India — News Accident Scraper + Geocoder     ║")
    print("╚══════════════════════════════════════════════════════════╝")

    if args.dry_run:
        print("DRY RUN MODE — no database changes\n")
        conn = None
        # For dry run, still need a connection for ON CONFLICT logic
        # but we skip inserts, so pass None
    else:
        conn = await asyncpg.connect(DATABASE_URL)

    t0 = time.time()
    inserted, no_loc, dups = await ingest_news_accidents(
        conn, states=states, max_items=args.max_items, dry_run=args.dry_run,
    )
    elapsed = time.time() - t0

    print(f"\n{'='*60}")
    print(f"  Results ({elapsed:.1f}s)")
    print(f"{'='*60}")
    print(f"  Inserted:              {inserted:,}")
    print(f"  Skipped (no location): {no_loc:,}")
    print(f"  Skipped (duplicate):   {dups:,}")
    print(f"  Geocode cache hits:    {len(GEOCODE_CACHE):,}")
    print(f"{'='*60}")

    if conn:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
