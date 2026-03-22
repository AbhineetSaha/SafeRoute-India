# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

SafeRoute India is a road safety routing web application that scores routes based on accident statistics for Indian roads. It uses geospatial data, ML predictions, and optional LLM-powered safety briefings.

## Commands

### Frontend (in `frontend/`)
```bash
npm install          # Install dependencies
npm run dev          # Dev server on port 5173
npm run build        # Production build (tsc + vite build)
npm run lint         # ESLint
npm run test         # Vitest single run
npm run test:watch   # Vitest watch mode
```

### Backend (in `backend/`)
```bash
# Full stack via Docker (recommended)
docker-compose up --build
docker-compose exec backend alembic upgrade head
docker-compose exec backend python scripts/seed_sample_data.py

# Direct (requires PostgreSQL + Redis)
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload     # Port 8000

# Tests
pytest                            # All tests
pytest tests/test_scoring.py     # Single test file
pytest -k "test_name"            # Single test by name
```

## Architecture

### Data Flow
1. Frontend `SearchForm` → `POST /api/v1/routes/score` → `RoutePanel` + `MapView`
2. Backend fetches geometry from routing provider (OSRM/Google/ORS), queries PostGIS for accidents within buffer radius, computes weighted safety score, caches result in Redis

### Backend Layers (`backend/app/`)
- **routers/**: FastAPI endpoint handlers with Pydantic validation — thin, delegate to services
- **services/**: All business logic. Key services:
  - `scoring.py`: Core safety score algorithm (accident density + severity weighting + recency decay)
  - `routing.py`: Abstraction over OSRM/Google Maps/OpenRouteService providers
  - `forecast.py`: LightGBM ML risk predictions (features: time-of-day, road type, traffic patterns)
  - `briefing.py`: LLM integration (OpenAI/Anthropic) for natural language safety summaries
  - `departure_optimizer.py`: Finds optimal departure times based on risk forecasts
  - `safety_corridor.py`: Real-time monitoring of road segments
- **models/**: SQLAlchemy async ORM with PostGIS geometry columns
- **schemas/**: Pydantic v2 request/response models (separate from ORM models)
- **db/**: Async SQLAlchemy session management with asyncpg driver

### Frontend Structure (`frontend/src/`)
- **components/**: All UI — `MapView` (Leaflet), `SearchForm`, `RoutePanel`, `SOSButton`, `CommunityReportForm`
- **services/api.ts**: All backend API calls via Axios
- **types/**: TypeScript interfaces matching backend Pydantic schemas
- Vite dev proxy forwards `/api` to `http://localhost:8000`

### Database
PostgreSQL 16 + PostGIS 3.4. Spatial queries use `ST_DWithin` for accident radius searches. Migrations in `alembic/versions/`. The `accident` table is the core dataset; `safety_poi` stores hospitals/police stations.

### ML Pipeline (`backend/ml/`)
LightGBM model trained via `ml/train.py`. Feature engineering in `ml/features.py`. Trained artifacts stored in `ml/models/` as pickle files. The forecast service loads these at startup.

## Key Configuration

Copy `.env.example` to `.env`. Critical variables:
- `ROUTING_PROVIDER`: `osrm` (default, uses public demo) | `google` | `ors`
- `DATABASE_URL`: async PostgreSQL URL (`postgresql+asyncpg://...`)
- `ACCIDENT_BUFFER_METERS`: radius for accident queries (default 100m)
- `SCORING_DECAY_DAYS`: recency window for accident weighting (default 1095 = 3 years)
- `LLM_PROVIDER`: `openai` | `anthropic` | `none`

For production OSRM, self-host using the India OSM extract from geofabrik.
