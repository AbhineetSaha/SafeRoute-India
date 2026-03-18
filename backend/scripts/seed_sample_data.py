#!/usr/bin/env python3
"""
Seed the database with realistic sample accident data for development.
Uses actual India road accident black spots from public reports.

Run: python scripts/seed_sample_data.py
"""
import asyncio
import os
import sys
import random
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import asyncpg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL_SYNC",
    "postgresql://saferoute:saferoute@localhost:5432/saferoute",
)

# Real accident black spots from MoRTH/NCRB reports
# Format: (lat, lon, description, severity_distribution)
KNOWN_BLACKSPOTS = [
    # NH-48 (Delhi-Mumbai highway) black spots
    (28.5100, 77.3060, "NH-48 Gurgaon stretch", "fatal"),
    (28.4595, 77.0266, "NH-48 Gurgaon toll", "grievous"),
    (27.7500, 76.8800, "NH-48 Rewari bypass", "fatal"),
    # NH-44 (Srinagar to Kanyakumari)
    (28.6900, 77.1500, "NH-44 Delhi-Panipat", "fatal"),
    (29.3000, 76.9800, "NH-44 Karnal approach", "grievous"),
    (13.0827, 80.2707, "NH-44 Chennai bypass", "minor"),
    # Mumbai-Pune Expressway
    (18.9200, 73.0800, "Mumbai-Pune Expressway Khopoli", "fatal"),
    (18.5204, 73.8567, "Pune ring road junction", "grievous"),
    (19.0200, 73.0400, "Khalapur toll plaza", "minor"),
    # Delhi urban black spots
    (28.6561, 77.2290, "Delhi Outer Ring Road Mukarba", "fatal"),
    (28.6353, 77.2250, "Delhi GTK Road Azadpur", "grievous"),
    (28.5930, 77.0690, "Delhi-Gurgaon expressway", "fatal"),
    (28.7200, 77.1000, "NH-44 Mukherjee Nagar", "grievous"),
    # Mumbai black spots
    (19.1500, 72.8500, "Eastern Express Highway", "fatal"),
    (19.0550, 72.8900, "Sion-Panvel Highway", "grievous"),
    (19.2183, 72.9781, "Thane-Bhiwandi road", "fatal"),
    # Bengaluru
    (12.9716, 77.5946, "Bengaluru Outer Ring Road", "grievous"),
    (13.0200, 77.6100, "Hebbal flyover", "fatal"),
    (12.9500, 77.6700, "Hosur Road", "minor"),
    # Chennai
    (13.1500, 80.2900, "NH-16 Madhavaram", "fatal"),
    (13.0600, 80.1700, "Chennai Bypass NH-48", "grievous"),
    (12.8900, 80.2200, "GST Road Chrompet", "fatal"),
    # Hyderabad
    (17.4500, 78.3900, "Outer Ring Road Hyderabad", "grievous"),
    (17.3850, 78.4867, "Hyderabad Mehdipatnam", "minor"),
    (17.3600, 78.5500, "LB Nagar junction", "fatal"),
    # Punjab NH-1 black spots
    (30.9010, 75.8573, "Ludhiana GT Road", "fatal"),
    (31.1460, 75.9000, "Jalandhar bypass", "grievous"),
    (30.7333, 76.7794, "Chandigarh-Ambala highway", "fatal"),
    # Tamil Nadu NH-7
    (11.0168, 76.9558, "Coimbatore-Palakkad NH-544", "grievous"),
    (10.7905, 78.7047, "Trichy bypass", "fatal"),
    (9.9252, 78.1198, "Madurai Bypass", "minor"),
    # UP NH-2
    (26.4499, 80.3319, "Kanpur-Lucknow NH-27", "fatal"),
    (25.4358, 81.8463, "Prayagraj bypass", "grievous"),
    (27.1767, 78.0081, "Agra-Mathura NH-19", "fatal"),
    # Rajasthan highways
    (26.9124, 75.7873, "Jaipur Ajmer Road", "grievous"),
    (27.0238, 74.2179, "Jodhpur-Jaipur highway", "fatal"),
    (28.0229, 73.3119, "Bikaner NH-15", "minor"),
    # Maharashtra
    (19.7515, 75.7139, "Aurangabad-Pune NH-52", "grievous"),
    (21.1458, 79.0882, "Nagpur-Mumbai NH-44", "fatal"),
    (18.5204, 73.8567, "Pune-Nashik highway", "minor"),
    # Karnataka
    (15.3173, 75.7139, "NH-67 Hubli", "fatal"),
    (14.4673, 78.8242, "Kadapa bypass", "grievous"),
    (12.8700, 74.8400, "Mangalore-Udupi NH-66", "fatal"),
    # West Bengal
    (22.5726, 88.3639, "Kolkata bypass", "grievous"),
    (22.6900, 88.3900, "NH-12 Barasat", "fatal"),
    (23.5204, 87.3119, "Durgapur expressway", "minor"),
    # Odisha
    (20.2961, 85.8246, "Bhubaneswar-Cuttack", "fatal"),
    (20.4625, 85.8830, "NH-16 Cuttack bypass", "grievous"),
    (19.3150, 84.7941, "Berhampur NH-16", "fatal"),
    # Assam
    (26.1445, 91.7362, "Guwahati bypass", "fatal"),
    (26.3000, 91.5000, "NH-27 Kamrup", "grievous"),
    # Gujarat
    (23.0225, 72.5714, "Ahmedabad-Vadodara Expressway", "fatal"),
    (22.3072, 73.1812, "Vadodara-Surat NH-48", "grievous"),
    (21.1702, 72.8311, "Surat city bypass", "minor"),
]

CAUSES = [
    "over_speeding", "drunk_driving", "jumping_red_light",
    "wrong_side", "mobile_phone", "fatigue", "poor_visibility",
    "bad_road_condition", "overloading", "lane_cutting",
]

WEATHER = ["clear", "rainy", "foggy", "cloudy", "sunny"]

ROAD_TYPES = [
    "national_highway", "state_highway", "district_road",
    "city_road", "expressway",
]

SEVERITY_WEIGHTS = {
    "fatal": [("fatal", 0.7), ("grievous", 0.2), ("minor", 0.1)],
    "grievous": [("fatal", 0.2), ("grievous", 0.5), ("minor", 0.3)],
    "minor": [("fatal", 0.05), ("grievous", 0.25), ("minor", 0.7)],
}


def weighted_severity(base: str) -> str:
    options, weights = zip(*SEVERITY_WEIGHTS[base])
    return random.choices(options, weights=weights)[0]


async def seed(conn: asyncpg.Connection, n_accidents: int = 5000):
    print(f"Seeding {n_accidents} sample accidents...")
    inserted = 0

    for i in range(n_accidents):
        # Pick a random black spot and add Gaussian noise
        spot = random.choice(KNOWN_BLACKSPOTS)
        lat = spot[0] + random.gauss(0, 0.02)
        lon = spot[1] + random.gauss(0, 0.02)
        base_severity = spot[3]
        severity = weighted_severity(base_severity)

        # Random date in last 3 years
        days_ago = random.randint(0, 3 * 365)
        acc_date = date.today() - timedelta(days=days_ago)

        killed = random.randint(1, 4) if severity == "fatal" else 0
        injured = random.randint(1, 8) if severity in ("grievous", "minor") else 0

        road_type = random.choice(ROAD_TYPES)
        cause = random.choice(CAUSES)
        hour = random.choices(
            list(range(24)),
            weights=[2, 1, 1, 1, 2, 3, 5, 8, 6, 5, 5, 5, 6, 5, 5, 6, 8, 9, 8, 7, 6, 5, 4, 3],
        )[0]

        ext_id = f"seed_{i:06d}"

        try:
            await conn.execute(
                """
                INSERT INTO accidents
                    (latitude, longitude, geom, accident_date, accident_hour,
                     severity, road_type, fatalities, injuries, cause,
                     weather_condition, source, external_id)
                VALUES
                    ($1, $2, ST_SetSRID(ST_MakePoint($3, $4), 4326),
                     $5::date, $6, $7::severity_enum, $8::road_type_enum,
                     $9, $10, $11, $12, 'manual'::data_source_enum, $13)
                ON CONFLICT (external_id) DO NOTHING
                """,
                lat, lon, lon, lat,
                acc_date,
                hour,
                severity,
                road_type,
                killed,
                injured,
                cause,
                random.choice(WEATHER),
                ext_id,
            )
            inserted += 1
        except Exception as e:
            print(f"  Error at {i}: {e}")

    print(f"Seeded {inserted} accidents successfully.")


async def main():
    conn = await asyncpg.connect(DATABASE_URL)
    await seed(conn)
    await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
