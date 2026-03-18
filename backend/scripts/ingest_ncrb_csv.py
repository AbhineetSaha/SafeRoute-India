#!/usr/bin/env python3
"""
Ingest NCRB (National Crime Records Bureau) road accident CSV data.

Download CSVs from:
  https://ncrb.gov.in/crime-in-india-table-addtional-table-and-chapter-contents

Expected CSV format (city-wise):
  State, City, Year, Total_Accidents, Persons_Killed, Persons_Injured

Usage:
    python scripts/ingest_ncrb_csv.py --file data/ncrb_accidents_2022.csv
"""
import asyncio
import argparse
import csv
import os
import sys
import random

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncpg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL_SYNC",
    "postgresql://saferoute:saferoute@localhost:5432/saferoute",
)

# City centroids for NCRB city-wise data
CITY_CENTROIDS = {
    "Mumbai": (19.0760, 72.8777),
    "Delhi": (28.6139, 77.2090),
    "Bangalore": (12.9716, 77.5946),
    "Bengaluru": (12.9716, 77.5946),
    "Chennai": (13.0827, 80.2707),
    "Hyderabad": (17.3850, 78.4867),
    "Kolkata": (22.5726, 88.3639),
    "Pune": (18.5204, 73.8567),
    "Ahmedabad": (23.0225, 72.5714),
    "Surat": (21.1702, 72.8311),
    "Jaipur": (26.9124, 75.7873),
    "Lucknow": (26.8467, 80.9462),
    "Kanpur": (26.4499, 80.3319),
    "Nagpur": (21.1458, 79.0882),
    "Indore": (22.7196, 75.8577),
    "Thane": (19.2183, 72.9781),
    "Bhopal": (23.2599, 77.4126),
    "Visakhapatnam": (17.6868, 83.2185),
    "Pimpri-Chinchwad": (18.6279, 73.7985),
    "Patna": (25.5941, 85.1376),
    "Vadodara": (22.3072, 73.1812),
    "Ghaziabad": (28.6692, 77.4538),
    "Ludhiana": (30.9010, 75.8573),
    "Agra": (27.1767, 78.0081),
    "Nashik": (19.9975, 73.7898),
    "Faridabad": (28.4089, 77.3178),
    "Meerut": (28.9845, 77.7064),
    "Rajkot": (22.3039, 70.8022),
    "Kalyan-Dombivli": (19.2350, 73.1285),
    "Vasai-Virar": (19.4714, 72.8351),
    "Varanasi": (25.3176, 82.9739),
    "Srinagar": (34.0837, 74.7973),
    "Aurangabad": (19.8762, 75.3433),
    "Dhanbad": (23.7957, 86.4304),
    "Amritsar": (31.6340, 74.8723),
    "Allahabad": (25.4358, 81.8463),
    "Prayagraj": (25.4358, 81.8463),
    "Ranchi": (23.3441, 85.3096),
    "Haora": (22.5958, 88.2636),
    "Coimbatore": (11.0168, 76.9558),
    "Jabalpur": (23.1815, 79.9864),
    "Gwalior": (26.2183, 78.1828),
    "Vijayawada": (16.5062, 80.6480),
    "Jodhpur": (26.2389, 73.0243),
    "Madurai": (9.9252, 78.1198),
    "Raipur": (21.2514, 81.6296),
    "Kota": (25.2138, 75.8648),
    "Guwahati": (26.1445, 91.7362),
    "Chandigarh": (30.7333, 76.7794),
    "Solapur": (17.6805, 75.9064),
    "Hubli–Dharwad": (15.3647, 75.1240),
    "Bareilly": (28.3670, 79.4304),
    "Moradabad": (28.8386, 78.7733),
    "Mysore": (12.2958, 76.6394),
    "Mysuru": (12.2958, 76.6394),
    "Gurgaon": (28.4595, 77.0266),
    "Gurugram": (28.4595, 77.0266),
    "Aligarh": (27.8974, 78.0880),
    "Jalandhar": (31.3260, 75.5762),
    "Tiruchirappalli": (10.7905, 78.7047),
    "Bhubaneswar": (20.2961, 85.8246),
    "Salem": (11.6643, 78.1460),
    "Mira-Bhayandar": (19.2952, 72.8544),
    "Warangal": (17.9689, 79.5941),
    "Guntur": (16.3067, 80.4365),
    "Bhiwandi": (19.2969, 73.0625),
    "Saharanpur": (29.9640, 77.5461),
    "Gorakhpur": (26.7606, 83.3732),
    "Bikaner": (28.0229, 73.3119),
    "Amravati": (20.9374, 77.7796),
    "Noida": (28.5355, 77.3910),
    "Jamshedpur": (22.8046, 86.2029),
    "Bhilai Nagar": (21.2090, 81.3780),
    "Cuttack": (20.4625, 85.8830),
    "Firozabad": (27.1592, 78.3957),
    "Kochi": (9.9312, 76.2673),
    "Navi Mumbai": (19.0330, 73.0297),
    "Dehradun": (30.3165, 78.0322),
    "Durgapur": (23.5204, 87.3119),
    "Asansol": (23.6739, 86.9524),
    "Nanded": (19.1383, 77.3210),
    "Kolhapur": (16.7050, 74.2433),
    "Ajmer": (26.4499, 74.6399),
    "Akola": (20.7002, 77.0082),
    "Gulbarga": (17.3297, 76.8343),
    "Jamnagar": (22.4707, 70.0577),
    "Ujjain": (23.1765, 75.7885),
    "Loni": (28.7530, 77.2890),
    "Siliguri": (26.7271, 88.3953),
    "Jhansi": (25.4484, 78.5685),
    "Ulhasnagar": (19.2183, 73.1635),
    "Nellore": (14.4426, 79.9865),
    "Jammu": (32.7266, 74.8570),
    "Sangli-Miraj & Kupwad": (16.8524, 74.5815),
    "Mangalore": (12.9141, 74.8560),
    "Erode": (11.3410, 77.7172),
    "Belgaum": (15.8497, 74.4977),
    "Ambattur": (13.0982, 80.1654),
    "Tirunelveli": (8.7139, 77.7567),
    "Malegaon": (20.5579, 74.5287),
    "Gaya": (24.7955, 85.0002),
    "Jalgaon": (21.0077, 75.5626),
    "Udaipur": (24.5854, 73.7125),
    "Maheshtala": (22.5100, 88.2400),
    "Davanagere": (14.4644, 75.9218),
    "Kozhikode": (11.2588, 75.7804),
    "Kurnool": (15.8281, 78.0373),
    "Rajpur Sonarpur": (22.4505, 88.3892),
    "Rajahmundry": (16.9891, 81.7730),
    "Bokaro": (23.6693, 86.1511),
    "South Dumdum": (22.6200, 88.4100),
    "Bellary": (15.1394, 76.9214),
    "Patiala": (30.3398, 76.3869),
    "Gopalpur": (22.4838, 88.4090),
    "Agartala": (23.8315, 91.2868),
    "Bhagalpur": (25.2425, 87.0009),
    "Muzaffarnagar": (29.4727, 77.7085),
    "Bhatpara": (22.8700, 88.4100),
    "Panihati": (22.6900, 88.3700),
    "Latur": (18.4088, 76.5604),
    "Dhule": (20.9042, 74.7749),
    "Tiruppur": (11.1085, 77.3411),
    "Rohtak": (28.8955, 76.6066),
    "Korba": (22.3595, 82.7501),
    "Bhilwara": (25.3481, 74.6347),
    "Brahmapur": (19.3150, 84.7941),
    "Muzaffarpur": (26.1197, 85.3910),
    "Ahmadnagar": (19.0952, 74.7480),
    "Mathura": (27.4924, 77.6737),
    "Kolhapur": (16.7050, 74.2433),
    "Avadi": (13.1067, 80.1059),
    "Kadapa": (14.4673, 78.8242),
    "Kamarhati": (22.6700, 88.3700),
    "Bilaspur": (22.0797, 82.1409),
    "Shahjahanpur": (27.8833, 79.9064),
    "Satara": (17.6805, 73.9861),
    "Bijapur": (16.8302, 75.7100),
}


def normalize_state(state: str) -> str:
    state = state.strip().title()
    replacements = {
        "Andaman & Nicobar Islands": "Andaman and Nicobar Islands",
        "Dadra & Nagar Haveli": "Dadra and Nagar Haveli",
        "Daman & Diu": "Daman and Diu",
        "J&K": "Jammu and Kashmir",
        "J & K": "Jammu and Kashmir",
        "A & N Islands": "Andaman and Nicobar Islands",
    }
    return replacements.get(state, state)


async def ingest_csv(filepath: str, year: int, conn: asyncpg.Connection):
    inserted = 0
    skipped = 0

    with open(filepath, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        # Normalize header names
        reader.fieldnames = [h.strip().lower().replace(" ", "_") for h in reader.fieldnames]

        for row in reader:
            # Try to find matching columns
            state = normalize_state(
                row.get("state_ut") or row.get("state") or row.get("state/ut") or ""
            )
            city = (row.get("city") or row.get("city_town") or "").strip().title()
            total = int(row.get("total_accidents") or row.get("accidents") or 0)
            killed = int(row.get("persons_killed") or row.get("killed") or row.get("deaths") or 0)
            injured = int(row.get("persons_injured") or row.get("injured") or 0)

            if total == 0:
                continue

            # Determine severity
            if killed > 0:
                severity = "fatal"
            elif injured > 0:
                severity = "grievous"
            else:
                severity = "minor"

            # Get centroid
            centroid = CITY_CENTROIDS.get(city)
            if not centroid and state:
                from scripts.ingest_data_gov_in import STATE_CAPITALS
                centroid = STATE_CAPITALS.get(state)

            if not centroid:
                skipped += 1
                continue

            lat = centroid[0] + random.uniform(-0.4, 0.4)
            lon = centroid[1] + random.uniform(-0.4, 0.4)

            ext_id = f"ncrb_{year}_{state}_{city}".replace(" ", "_").lower()

            try:
                await conn.execute(
                    """
                    INSERT INTO accidents
                        (latitude, longitude, geom, state, city, accident_date,
                         severity, fatalities, injuries, source, external_id, raw_data)
                    VALUES
                        ($1, $2, ST_SetSRID(ST_MakePoint($3, $4), 4326),
                         $5, $6, $7::date, $8::severity_enum, $9, $10,
                         'ncrb'::data_source_enum, $11, $12::jsonb)
                    ON CONFLICT (external_id) DO NOTHING
                    """,
                    lat, lon, lon, lat,
                    state or None,
                    city or None,
                    f"{year}-06-15",
                    severity,
                    killed,
                    injured,
                    ext_id,
                    str(dict(row)),
                )
                inserted += 1
            except Exception as e:
                print(f"  Error {ext_id}: {e}")
                skipped += 1

    return inserted, skipped


async def main(filepath: str, year: int):
    conn = await asyncpg.connect(DATABASE_URL)
    print(f"Ingesting {filepath} (year={year})...")
    ins, skip = await ingest_csv(filepath, year, conn)
    await conn.close()
    print(f"Done. Inserted: {ins}, Skipped: {skip}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest NCRB road accident CSV")
    parser.add_argument("--file", required=True, help="Path to CSV file")
    parser.add_argument("--year", type=int, default=2022)
    args = parser.parse_args()
    asyncio.run(main(args.file, args.year))
