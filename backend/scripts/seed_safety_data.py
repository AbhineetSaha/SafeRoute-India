#!/usr/bin/env python3
"""
Seed demo data for Women's Safety Mode feature.

Creates:
  - ~600 community reports (harassment, poor_lighting, unsafe_area, etc.)
  - ~2,000+ safety POIs (police stations, hospitals) via Overpass API or fallback

Usage:
    python scripts/seed_safety_data.py
    python scripts/seed_safety_data.py --skip-overpass   # Use hardcoded POIs only
    python scripts/seed_safety_data.py --clean            # Wipe and re-seed
"""
import asyncio
import argparse
import os
import sys
import random
import time
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncpg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL_SYNC",
    "postgresql://saferoute:saferoute@localhost:5432/saferoute",
)

# ─── City coordinates (reused from ingest_ncrb_enhanced.py) ──────────────────
CITIES = [
    ("Delhi", "Delhi", 28.6139, 77.2090),
    ("Mumbai", "Maharashtra", 19.0760, 72.8777),
    ("Bengaluru", "Karnataka", 12.9716, 77.5946),
    ("Chennai", "Tamil Nadu", 13.0827, 80.2707),
    ("Hyderabad", "Telangana", 17.3850, 78.4867),
    ("Kolkata", "West Bengal", 22.5726, 88.3639),
    ("Ahmedabad", "Gujarat", 23.0225, 72.5714),
    ("Pune", "Maharashtra", 18.5204, 73.8567),
    ("Jaipur", "Rajasthan", 26.9124, 75.7873),
    ("Lucknow", "Uttar Pradesh", 26.8467, 80.9462),
    ("Nagpur", "Maharashtra", 21.1458, 79.0882),
    ("Indore", "Madhya Pradesh", 22.7196, 75.8577),
    ("Bhopal", "Madhya Pradesh", 23.2599, 77.4126),
    ("Patna", "Bihar", 25.5941, 85.1376),
    ("Chandigarh", "Chandigarh", 30.7333, 76.7794),
    ("Coimbatore", "Tamil Nadu", 11.0168, 76.9558),
    ("Kochi", "Kerala", 9.9312, 76.2673),
    ("Visakhapatnam", "Andhra Pradesh", 17.6868, 83.2185),
    ("Thiruvananthapuram", "Kerala", 8.5241, 76.9366),
    ("Guwahati", "Assam", 26.1445, 91.7362),
    ("Vadodara", "Gujarat", 22.3072, 73.1812),
    ("Surat", "Gujarat", 21.1702, 72.8311),
    ("Kanpur", "Uttar Pradesh", 26.4499, 80.3319),
    ("Varanasi", "Uttar Pradesh", 25.3176, 82.9739),
    ("Agra", "Uttar Pradesh", 27.1767, 78.0081),
    ("Nashik", "Maharashtra", 19.9975, 73.7898),
    ("Ranchi", "Jharkhand", 23.3441, 85.3096),
    ("Raipur", "Chhattisgarh", 21.2514, 81.6296),
    ("Gurgaon", "Haryana", 28.4595, 77.0266),
    ("Noida", "Uttar Pradesh", 28.5355, 77.3910),
]

# ─── Report templates ─────────────────────────────────────────────────────────
DESCRIPTIONS = {
    "poor_lighting": [
        "No street lights on this stretch for about 500m",
        "Dark underpass near the bus stop, very unsafe at night",
        "Broken street lights, area is pitch dark after sunset",
        "Poorly lit service road, no visibility after 8pm",
        "Street lamps not working near this intersection",
        "Entire colony road has no lighting, feels very unsafe",
        "Construction area with no temporary lighting at night",
        "Park adjacent road has dense trees blocking all light",
    ],
    "harassment": [
        "Eve teasing reported near the market area",
        "Catcalling near metro station exit",
        "Group of men making inappropriate comments regularly",
        "Verbal harassment near auto stand every evening",
        "Repeated incidents of following and catcalling",
        "Harassment reported near bus stop after 8pm",
        "Inappropriate behaviour near college gate area",
        "Regular complaints of men loitering and harassing",
    ],
    "unsafe_area": [
        "Deserted road after 9pm, no shops or people around",
        "Isolated stretch near railway crossing, no CCTV",
        "Empty construction site used as shortcut, very risky",
        "No habitation for 2km on this stretch",
        "Industrial area, completely empty after work hours",
        "Abandoned buildings along this route",
        "Very few people around after dark, no security",
        "Known for chain snatching incidents at night",
    ],
    "stalking": [
        "Multiple reports of being followed in this area",
        "Suspicious individuals seen regularly near school",
        "Reports of being followed from metro to home",
        "Person on motorbike following women repeatedly",
        "Known stalking hotspot near the park area",
    ],
    "unsafe_transport": [
        "Unauthorized autos operating late night here",
        "Cab pickup point with poor lighting and no security",
        "Shared autos refuse to go to this area after 9pm",
        "No public transport available, forced to take risky rides",
        "Bus stop in isolated area with no shelter or lights",
    ],
    "positive_safe_area": [
        "Well-lit area with CCTV cameras, feels safe",
        "Active police patrolling in this neighbourhood",
        "24-hour shop and ATM with security guard",
        "Gated community with security, well maintained",
    ],
    "other": [
        "Stray dog menace makes this road risky at night",
        "Road in very bad condition, no option but to walk",
        "Open drain alongside road, risky in monsoon",
    ],
}

REPORT_TYPE_WEIGHTS = {
    "poor_lighting": 0.30,
    "unsafe_area": 0.25,
    "harassment": 0.20,
    "stalking": 0.10,
    "unsafe_transport": 0.08,
    "positive_safe_area": 0.04,
    "other": 0.03,
}


def random_report_type() -> str:
    types = list(REPORT_TYPE_WEIGHTS.keys())
    weights = list(REPORT_TYPE_WEIGHTS.values())
    return random.choices(types, weights=weights, k=1)[0]


def jitter(val: float, radius: float = 0.02) -> float:
    """Add Gaussian jitter to a coordinate."""
    return val + random.gauss(0, radius)


def generate_community_reports(count: int = 600) -> list[dict]:
    """Generate realistic community reports distributed across cities."""
    reports = []
    now = datetime.utcnow()

    # Weight cities by population (larger cities get more reports)
    city_weights = [
        10, 8, 8, 7, 7, 6,   # Mega cities
        5, 5, 4, 4, 3, 3, 3, 3, 3,  # Large cities
        2, 2, 2, 2, 2, 2, 2, 2, 2, 2,  # Medium cities
        2, 2, 2, 3, 3,  # NCR cities (Gurgaon, Noida)
    ]
    # Pad if needed
    while len(city_weights) < len(CITIES):
        city_weights.append(2)

    for _ in range(count):
        city_name, state, lat, lon = random.choices(CITIES, weights=city_weights[:len(CITIES)], k=1)[0]
        report_type = random_report_type()

        # 60% night (20-04), 25% evening (17-20), 15% daytime
        r = random.random()
        if r < 0.60:
            hour = random.choice([20, 21, 22, 23, 0, 1, 2, 3])
        elif r < 0.85:
            hour = random.choice([17, 18, 19])
        else:
            hour = random.randint(6, 16)

        # Severity: weighted toward 2-4
        severity = random.choices([1, 2, 3, 4, 5], weights=[0.05, 0.20, 0.35, 0.25, 0.15], k=1)[0]

        # Created date: within last 5 months
        days_ago = random.randint(0, 150)
        created = now - timedelta(days=days_ago)
        expires = created + timedelta(days=180)

        # Upvotes
        upvotes = random.choices(
            range(16),
            weights=[20, 15, 12, 10, 8, 7, 5, 4, 3, 3, 2, 2, 2, 2, 3, 2],
            k=1
        )[0]
        status = "verified" if upvotes >= 5 else "pending"

        # Description (80% chance of having one)
        desc = None
        if random.random() < 0.80:
            templates = DESCRIPTIONS.get(report_type, DESCRIPTIONS["other"])
            desc = random.choice(templates)

        # Reporter ID (anonymous)
        reporter_id = f"seed-{random.randint(1000, 9999)}-{random.randint(100, 999)}"

        reports.append({
            "report_type": report_type,
            "latitude": round(jitter(lat, 0.015), 6),
            "longitude": round(jitter(lon, 0.015), 6),
            "description": desc,
            "severity": severity,
            "hour_of_incident": hour,
            "reporter_id": reporter_id,
            "upvotes": upvotes,
            "status": status,
            "created_at": created,
            "expires_at": expires,
        })

    return reports


# ─── Hardcoded fallback POIs for top 15 cities ─────────────────────────────
FALLBACK_POLICE_STATIONS = [
    # Delhi
    ("Connaught Place PS", 28.6315, 77.2167, "Delhi", "Delhi"),
    ("Hauz Khas PS", 28.5494, 77.2001, "Delhi", "Delhi"),
    ("Saket PS", 28.5244, 77.2090, "Delhi", "Delhi"),
    ("Dwarka North PS", 28.5921, 77.0460, "Delhi", "Delhi"),
    ("Rohini PS", 28.7495, 77.0560, "Delhi", "Delhi"),
    ("Karol Bagh PS", 28.6519, 77.1908, "Delhi", "Delhi"),
    ("Vasant Kunj PS", 28.5195, 77.1575, "Delhi", "Delhi"),
    # Mumbai
    ("Colaba PS", 18.9067, 72.8147, "Maharashtra", "Mumbai"),
    ("Bandra PS", 19.0596, 72.8295, "Maharashtra", "Mumbai"),
    ("Andheri PS", 19.1197, 72.8464, "Maharashtra", "Mumbai"),
    ("Powai PS", 19.1174, 72.9060, "Maharashtra", "Mumbai"),
    ("Dadar PS", 19.0178, 72.8478, "Maharashtra", "Mumbai"),
    # Bengaluru
    ("Koramangala PS", 12.9352, 77.6245, "Karnataka", "Bengaluru"),
    ("Indiranagar PS", 12.9784, 77.6408, "Karnataka", "Bengaluru"),
    ("Whitefield PS", 12.9698, 77.7500, "Karnataka", "Bengaluru"),
    ("HSR Layout PS", 12.9116, 77.6474, "Karnataka", "Bengaluru"),
    ("Jayanagar PS", 12.9299, 77.5838, "Karnataka", "Bengaluru"),
    # Chennai
    ("T Nagar PS", 13.0418, 80.2341, "Tamil Nadu", "Chennai"),
    ("Adyar PS", 13.0012, 80.2565, "Tamil Nadu", "Chennai"),
    ("Anna Nagar PS", 13.0850, 80.2101, "Tamil Nadu", "Chennai"),
    ("Tambaram PS", 12.9249, 80.1000, "Tamil Nadu", "Chennai"),
    # Hyderabad
    ("Banjara Hills PS", 17.4156, 78.4347, "Telangana", "Hyderabad"),
    ("Jubilee Hills PS", 17.4325, 78.4073, "Telangana", "Hyderabad"),
    ("Madhapur PS", 17.4484, 78.3908, "Telangana", "Hyderabad"),
    ("Secunderabad PS", 17.4399, 78.4983, "Telangana", "Hyderabad"),
    # Kolkata
    ("Park Street PS", 22.5521, 88.3527, "West Bengal", "Kolkata"),
    ("Salt Lake PS", 22.5806, 88.4132, "West Bengal", "Kolkata"),
    ("Behala PS", 22.4893, 88.3076, "West Bengal", "Kolkata"),
    # Pune
    ("Deccan PS", 18.5155, 73.8407, "Maharashtra", "Pune"),
    ("Kothrud PS", 18.5074, 73.8077, "Maharashtra", "Pune"),
    ("Hinjewadi PS", 18.5913, 73.7389, "Maharashtra", "Pune"),
    # Jaipur
    ("MI Road PS", 26.9154, 75.7873, "Rajasthan", "Jaipur"),
    ("Malviya Nagar PS", 26.8562, 75.8144, "Rajasthan", "Jaipur"),
]

FALLBACK_HOSPITALS = [
    # Delhi
    ("AIIMS Delhi", 28.5672, 77.2100, "Delhi", "Delhi"),
    ("Safdarjung Hospital", 28.5686, 77.2065, "Delhi", "Delhi"),
    ("Ram Manohar Lohia Hospital", 28.6268, 77.2073, "Delhi", "Delhi"),
    ("GTB Hospital", 28.6836, 77.3105, "Delhi", "Delhi"),
    ("Max Saket Hospital", 28.5274, 77.2156, "Delhi", "Delhi"),
    ("Fortis Vasant Kunj", 28.5134, 77.1546, "Delhi", "Delhi"),
    # Mumbai
    ("KEM Hospital", 18.9986, 72.8410, "Maharashtra", "Mumbai"),
    ("Lilavati Hospital", 19.0509, 72.8296, "Maharashtra", "Mumbai"),
    ("Hinduja Hospital", 19.0361, 72.8427, "Maharashtra", "Mumbai"),
    ("Kokilaben Hospital", 19.1310, 72.8253, "Maharashtra", "Mumbai"),
    # Bengaluru
    ("Manipal Hospital", 12.9587, 77.6440, "Karnataka", "Bengaluru"),
    ("Narayana Health", 12.9058, 77.5966, "Karnataka", "Bengaluru"),
    ("St Johns Hospital", 12.9305, 77.6190, "Karnataka", "Bengaluru"),
    ("Apollo Hospital HSR", 12.9121, 77.6346, "Karnataka", "Bengaluru"),
    # Chennai
    ("Apollo Hospitals Chennai", 13.0067, 80.2206, "Tamil Nadu", "Chennai"),
    ("MIOT Hospital", 12.9545, 80.2283, "Tamil Nadu", "Chennai"),
    ("Stanley Medical College", 13.1137, 80.2842, "Tamil Nadu", "Chennai"),
    # Hyderabad
    ("NIMS Hyderabad", 17.3964, 78.3915, "Telangana", "Hyderabad"),
    ("Apollo Jubilee Hills", 17.4370, 78.4038, "Telangana", "Hyderabad"),
    ("Yashoda Hospital", 17.4400, 78.4890, "Telangana", "Hyderabad"),
    # Kolkata
    ("SSKM Hospital", 22.5399, 88.3440, "West Bengal", "Kolkata"),
    ("Fortis Hospital Kolkata", 22.5139, 88.3964, "West Bengal", "Kolkata"),
    # Pune
    ("Sassoon Hospital", 18.5285, 73.8755, "Maharashtra", "Pune"),
    ("Ruby Hall Clinic", 18.5348, 73.8938, "Maharashtra", "Pune"),
    # Jaipur
    ("SMS Hospital Jaipur", 26.9003, 75.8004, "Rajasthan", "Jaipur"),
    ("Fortis Jaipur", 26.8487, 75.7966, "Rajasthan", "Jaipur"),
]


async def fetch_overpass_pois(city_name: str, lat: float, lon: float, poi_type: str) -> list[dict]:
    """Fetch POIs from Overpass API for a single city."""
    import aiohttp

    amenity = "police" if poi_type == "police_station" else "hospital"
    bbox_size = 0.08  # ~8km radius
    bbox = f"{lat - bbox_size},{lon - bbox_size},{lat + bbox_size},{lon + bbox_size}"

    query = f"""
    [out:json][timeout:10];
    node["amenity"="{amenity}"]({bbox});
    out body;
    """

    url = "https://overpass-api.de/api/interpreter"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, data={"data": query}, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                if resp.status != 200:
                    return []
                data = await resp.json()
                results = []
                for elem in data.get("elements", []):
                    results.append({
                        "poi_type": poi_type,
                        "name": elem.get("tags", {}).get("name"),
                        "latitude": elem["lat"],
                        "longitude": elem["lon"],
                        "osm_id": elem["id"],
                        "city": city_name,
                        "metadata": {
                            k: v for k, v in elem.get("tags", {}).items()
                            if k in ("phone", "opening_hours", "operator", "addr:full")
                        },
                    })
                return results
    except Exception:
        return []


async def seed_community_reports(conn: asyncpg.Connection, count: int = 600) -> int:
    """Insert seed community reports."""
    reports = generate_community_reports(count)
    inserted = 0

    for r in reports:
        try:
            await conn.execute(
                """
                INSERT INTO community_reports
                    (report_type, latitude, longitude, geom, description, severity,
                     hour_of_incident, reporter_id, upvotes, status, created_at, expires_at)
                VALUES
                    ($1::report_type_enum, $2, $3,
                     ST_SetSRID(ST_MakePoint($4, $5), 4326),
                     $6, $7, $8, $9, $10, $11::report_status_enum, $12, $13)
                """,
                r["report_type"],
                r["latitude"],
                r["longitude"],
                r["longitude"],  # ST_MakePoint(lon, lat)
                r["latitude"],
                r["description"],
                r["severity"],
                r["hour_of_incident"],
                r["reporter_id"],
                r["upvotes"],
                r["status"],
                r["created_at"],
                r["expires_at"],
            )
            inserted += 1
        except Exception as e:
            print(f"  Warning: failed to insert report: {e}")

    return inserted


async def seed_safety_pois(conn: asyncpg.Connection, skip_overpass: bool = False) -> int:
    """Insert safety POIs from Overpass API + fallback hardcoded data."""
    inserted = 0

    # 1. Try Overpass for top 10 cities
    if not skip_overpass:
        print("  Fetching POIs from Overpass API (this may take a minute)...")
        top_cities = CITIES[:10]  # Top 10 by population
        for city_name, state, lat, lon in top_cities:
            for poi_type in ["police_station", "hospital"]:
                pois = await fetch_overpass_pois(city_name, lat, lon, poi_type)
                for p in pois:
                    try:
                        await conn.execute(
                            """
                            INSERT INTO safety_pois
                                (poi_type, name, latitude, longitude, geom, osm_id, state, city, metadata)
                            VALUES
                                ($1::safety_poi_type_enum, $2, $3, $4,
                                 ST_SetSRID(ST_MakePoint($5, $6), 4326),
                                 $7, $8, $9, $10::jsonb)
                            ON CONFLICT (osm_id) DO NOTHING
                            """,
                            p["poi_type"],
                            p["name"],
                            p["latitude"],
                            p["longitude"],
                            p["longitude"],
                            p["latitude"],
                            p["osm_id"],
                            state,
                            p["city"],
                            __import__("json").dumps(p["metadata"]),
                        )
                        inserted += 1
                    except Exception as e:
                        pass  # skip duplicates / errors silently

                # Rate limit Overpass
                await asyncio.sleep(1.5)
            print(f"    {city_name}: fetched {poi_type}s")

    # 2. Always insert fallback hardcoded POIs
    print("  Inserting hardcoded fallback POIs...")
    fallback_id = 9_000_000_000  # Fake OSM IDs to avoid conflicts

    for name, lat, lon, state, city in FALLBACK_POLICE_STATIONS:
        fallback_id += 1
        try:
            await conn.execute(
                """
                INSERT INTO safety_pois
                    (poi_type, name, latitude, longitude, geom, osm_id, state, city, metadata)
                VALUES
                    ('police_station'::safety_poi_type_enum, $1, $2, $3,
                     ST_SetSRID(ST_MakePoint($4, $5), 4326),
                     $6, $7, $8, '{}'::jsonb)
                ON CONFLICT (osm_id) DO NOTHING
                """,
                name, lat, lon, lon, lat, fallback_id, state, city,
            )
            inserted += 1
        except Exception:
            pass

    for name, lat, lon, state, city in FALLBACK_HOSPITALS:
        fallback_id += 1
        try:
            await conn.execute(
                """
                INSERT INTO safety_pois
                    (poi_type, name, latitude, longitude, geom, osm_id, state, city, metadata)
                VALUES
                    ('hospital'::safety_poi_type_enum, $1, $2, $3,
                     ST_SetSRID(ST_MakePoint($4, $5), 4326),
                     $6, $7, $8, '{}'::jsonb)
                ON CONFLICT (osm_id) DO NOTHING
                """,
                name, lat, lon, lon, lat, fallback_id, state, city,
            )
            inserted += 1
        except Exception:
            pass

    return inserted


async def main():
    parser = argparse.ArgumentParser(description="Seed Women's Safety demo data")
    parser.add_argument("--clean", action="store_true", help="Delete existing safety data first")
    parser.add_argument("--skip-overpass", action="store_true", help="Skip Overpass API, use hardcoded POIs only")
    parser.add_argument("--reports", type=int, default=600, help="Number of community reports to generate")
    args = parser.parse_args()

    print("╔══════════════════════════════════════════════════════════╗")
    print("║   SafeRoute India — Women's Safety Seed Data            ║")
    print("╚══════════════════════════════════════════════════════════╝")
    print()

    conn = await asyncpg.connect(DATABASE_URL)

    if args.clean:
        print("Cleaning existing safety data...")
        del_reports = await conn.fetchval("DELETE FROM community_reports RETURNING COUNT(*)")
        del_pois = await conn.fetchval("DELETE FROM safety_pois RETURNING COUNT(*)")
        print(f"  Deleted {del_reports} community reports, {del_pois} safety POIs")
        print()

    # Check if tables exist
    try:
        await conn.fetchval("SELECT COUNT(*) FROM community_reports")
    except Exception as e:
        print(f"ERROR: Tables not found. Run the migration first:")
        print(f"  docker-compose exec backend alembic upgrade head")
        print(f"  (or manually apply 0002_women_safety_schema.py)")
        await conn.close()
        return

    t0 = time.time()

    # Seed community reports
    print(f"[1/2] Seeding {args.reports} community reports...")
    reports_count = await seed_community_reports(conn, count=args.reports)
    print(f"  Inserted {reports_count} community reports")

    # Seed safety POIs
    print(f"\n[2/2] Seeding safety POIs...")
    pois_count = await seed_safety_pois(conn, skip_overpass=args.skip_overpass)
    print(f"  Inserted {pois_count} safety POIs")

    elapsed = time.time() - t0

    # Summary stats
    total_reports = await conn.fetchval("SELECT COUNT(*) FROM community_reports")
    total_pois = await conn.fetchval("SELECT COUNT(*) FROM safety_pois")
    verified = await conn.fetchval("SELECT COUNT(*) FROM community_reports WHERE status = 'verified'")
    police = await conn.fetchval("SELECT COUNT(*) FROM safety_pois WHERE poi_type = 'police_station'")
    hospitals = await conn.fetchval("SELECT COUNT(*) FROM safety_pois WHERE poi_type = 'hospital'")

    print(f"\n{'='*55}")
    print(f"  Seed Data Summary")
    print(f"{'='*55}")
    print(f"  Community reports: {total_reports:,} ({verified} verified)")
    print(f"  Safety POIs:       {total_pois:,}")
    print(f"    Police stations: {police:,}")
    print(f"    Hospitals:       {hospitals:,}")
    print(f"  Completed in {elapsed:.1f}s")
    print(f"{'='*55}")

    await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
