# SafeRoute India

Production-grade road safety routing for Indian roads. Scores alternative routes based on real accident data from **MoRTH**, **NCRB**, and **iRAD** using PostGIS spatial queries.

## Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                          Browser                                  │
│   React + Leaflet  ←→  Vite dev server (port 5173)               │
└──────────────────────┬───────────────────────────────────────────┘
                        │ HTTP /api/v1/*
┌──────────────────────▼───────────────────────────────────────────┐
│              FastAPI Backend  (port 8000)                         │
│                                                                   │
│   /routes/score  ──►  OSRM / Google Maps  (3 routes)             │
│                  ──►  PostGIS ST_DWithin  (accidents near route)  │
│                  ──►  Scoring Engine      (weighted algorithm)    │
│                                                                   │
│   /accidents/hotspots  ──►  PostGIS spatial clustering           │
└────────┬──────────────────────────────────────────────────────────┘
         │
┌────────▼──────────┐    ┌─────────────────┐
│  PostgreSQL 16    │    │   Redis 7        │
│  + PostGIS 3.4    │    │   (route cache)  │
│  (accident data)  │    │                 │
└───────────────────┘    └─────────────────┘
```

## Getting Started

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) and [Docker Compose](https://docs.docker.com/compose/install/) v2+
- 4 GB RAM minimum (8 GB recommended if running OSRM locally)

### 1. Clone and configure

```bash
git clone https://github.com/your-org/saferoute-india
cd SafeRoute-India
cp .env.example .env
```

Open `.env` and set at minimum:

```env
ROUTING_PROVIDER=osrm          # or "google" if you have a Maps API key
GOOGLE_MAPS_API_KEY=           # only required when ROUTING_PROVIDER=google
```

### 2. Start all services

```bash
docker-compose up --build
```

This starts PostgreSQL + PostGIS, Redis, runs Alembic migrations, the FastAPI backend, and the React frontend. Wait until you see `Application startup complete` in the logs.

| Service  | URL |
|----------|-----|
| Frontend | http://localhost |
| Backend API | http://localhost:8000 |
| API docs (Swagger) | http://localhost:8000/docs |

### 3. Seed sample data (first run)

```bash
docker-compose exec backend python scripts/seed_sample_data.py
```

Seeds ~5,000 realistic accident records across India's known black spots. This is required before the scoring API returns meaningful results.

### 4. Verify everything is working

```bash
# Health check
curl http://localhost:8000/api/v1/health

# Test a route score (Delhi to Gurgaon)
curl -X POST http://localhost:8000/api/v1/routes/score \
  -H "Content-Type: application/json" \
  -d '{"origin":{"lat":28.6139,"lon":77.2090},"destination":{"lat":28.4595,"lon":77.0266},"departure_hour":18}'
```

### 5. Load real data

#### From data.gov.in (free, register for API key)

```bash
# Register at https://data.gov.in/user/register to get your API key
docker-compose exec backend python scripts/ingest_data_gov_in.py \
    --api-key YOUR_KEY \
    --resource-id 9ef84268-d588-465a-a308-a864a43d0070 \
    --mode aggregate \
    --year 2022
```

#### From NCRB CSV exports

```bash
# Download CSVs from https://ncrb.gov.in
docker-compose exec backend python scripts/ingest_ncrb_csv.py \
    --file /path/to/ncrb_accidents_2022.csv \
    --year 2022
```

---

## API Reference

### `POST /api/v1/routes/score`

Score alternative routes between two points.

```json
{
  "origin":      { "lat": 28.6139, "lon": 77.2090 },
  "destination": { "lat": 28.4595, "lon": 77.0266 },
  "departure_hour": 18,
  "alternatives": 3
}
```

**Response:**

```json
{
  "routes": [
    {
      "route_index": 0,
      "safety_score": 72,
      "risk_level": "moderate",
      "distance_km": 31.2,
      "duration_minutes": 48.0,
      "accident_count_nearby": 14,
      "accident_summary": {
        "fatal_count": 2, "grievous_count": 6, "minor_count": 6,
        "most_common_cause": "over_speeding", "peak_hour": 19
      },
      "geometry": [[28.61, 77.20], ...],
      "instructions": ["Head south on ...", ...]
    }
  ],
  "recommended_index": 1
}
```

### `GET /api/v1/accidents/hotspots?lat=28.6&lon=77.2&radius_km=10`

Returns accident hotspot clusters near a point.

### `GET /api/v1/accidents/stats?state=Delhi`

Returns aggregate statistics from the accident database.

### `GET /api/v1/health`

Health check — returns DB connectivity status.

---

## Safety Scoring Algorithm

For each route, we:

1. **Query** all accidents within `ACCIDENT_BUFFER_METERS` (default 100m) of the route polyline using PostGIS `ST_DWithin`.

2. **Weight** each accident by:
   - **Severity**: fatal × 10, grievous × 4, minor × 1.5, damage_only × 0.5
   - **Recency**: exponential decay over 3 years (`e^(-days/1095)`)
   - **Time of day**: rush hour (7–9 AM, 6–9 PM) × 1.4, late night (10 PM–4 AM) × 1.6

3. **Normalise** total weighted score by route length (weighted accidents / km).

4. **Map** density → score: `score = 100 × e^(-density/3)`

5. **Classify** risk:
   | Score | Risk Level |
   |-------|------------|
   | 75–100 | Low |
   | 50–74 | Moderate |
   | 25–49 | High |
   | 0–24 | Very High |

---

## Data Sources

| Source | Type | URL |
|--------|------|-----|
| **MoRTH** | Annual reports, PDF/CSV | https://morth.nic.in |
| **NCRB** | State/city-wise CSVs | https://ncrb.gov.in |
| **data.gov.in** | Open API + datasets | https://data.gov.in |
| **iRAD** | GPS-precise (ongoing) | Government portal |

---

## Production Deployment

### Self-hosted OSRM (recommended for production)

```bash
# Download India OSM extract
wget https://download.geofabrik.de/asia/india-latest.osm.pbf

# Process with OSRM
docker run -t -v $(pwd):/data osrm/osrm-backend osrm-extract -p /opt/car.lua /data/india-latest.osm.pbf
docker run -t -v $(pwd):/data osrm/osrm-backend osrm-partition /data/india-latest.osrm
docker run -t -v $(pwd):/data osrm/osrm-backend osrm-customize /data/india-latest.osrm

# Run OSRM server
docker run -t -i -p 5000:5000 -v $(pwd):/data osrm/osrm-backend osrm-routed --algorithm mld /data/india-latest.osrm
```

Then set `OSRM_BASE_URL=http://your-osrm-server:5000` in `.env`.

### Environment variables for production

```env
ENVIRONMENT=production
DEBUG=false
ROUTING_PROVIDER=osrm
OSRM_BASE_URL=http://osrm:5000
DATABASE_URL=postgresql+asyncpg://...
REDIS_URL=redis://...
```

---

## Development (without Docker)

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Requires a running PostgreSQL + PostGIS instance (see docker-compose.yml for credentials)
alembic upgrade head
python scripts/seed_sample_data.py
uvicorn app.main:app --reload
```

Backend runs at **http://localhost:8000** — API docs at **http://localhost:8000/docs**.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at **http://localhost:5173** and proxies `/api` requests to the backend.

### Useful commands

```bash
# Tear down all containers and volumes (fresh start)
docker-compose down -v

# View logs for a specific service
docker-compose logs -f backend

# Re-run migrations after a schema change
docker-compose exec backend alembic upgrade head

# Open a psql shell
docker-compose exec db psql -U saferoute -d saferoute
```
