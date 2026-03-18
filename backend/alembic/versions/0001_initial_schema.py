"""Initial schema with PostGIS accident table

Revision ID: 0001
Revises:
Create Date: 2024-01-01 00:00:00
"""
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis_topology")

    op.execute("DO $$ BEGIN CREATE TYPE severity_enum AS ENUM ('fatal','grievous','minor','damage_only','unknown'); EXCEPTION WHEN duplicate_object THEN null; END $$")
    op.execute("DO $$ BEGIN CREATE TYPE road_type_enum AS ENUM ('national_highway','state_highway','district_road','city_road','expressway','other'); EXCEPTION WHEN duplicate_object THEN null; END $$")
    op.execute("DO $$ BEGIN CREATE TYPE data_source_enum AS ENUM ('irad','ncrb','data_gov_in','morth','manual'); EXCEPTION WHEN duplicate_object THEN null; END $$")

    op.execute("""
        CREATE TABLE IF NOT EXISTS accidents (
            id SERIAL PRIMARY KEY,
            latitude DOUBLE PRECISION NOT NULL,
            longitude DOUBLE PRECISION NOT NULL,
            geom geometry(Point,4326) NOT NULL,
            state VARCHAR(100),
            district VARCHAR(100),
            city VARCHAR(100),
            road_name VARCHAR(255),
            accident_date DATE,
            accident_hour INTEGER,
            severity severity_enum NOT NULL DEFAULT 'unknown',
            road_type road_type_enum,
            fatalities INTEGER DEFAULT 0,
            injuries INTEGER DEFAULT 0,
            cause VARCHAR(200),
            weather_condition VARCHAR(100),
            junction_type VARCHAR(100),
            source data_source_enum NOT NULL DEFAULT 'manual',
            external_id VARCHAR(200) UNIQUE,
            raw_data JSONB,
            created_at TIMESTAMP NOT NULL DEFAULT NOW(),
            updated_at TIMESTAMP NOT NULL DEFAULT NOW()
        )
    """)

    op.execute("CREATE INDEX IF NOT EXISTS idx_accidents_geom ON accidents USING GIST (geom)")
    op.execute("CREATE INDEX IF NOT EXISTS idx_accidents_state_district ON accidents (state, district)")
    op.execute("CREATE INDEX IF NOT EXISTS idx_accidents_severity_date ON accidents (severity, accident_date)")
    op.execute("CREATE INDEX IF NOT EXISTS idx_accidents_source ON accidents (source)")

    op.execute("""
        CREATE TABLE IF NOT EXISTS route_cache (
            id SERIAL PRIMARY KEY,
            cache_key VARCHAR(64) UNIQUE NOT NULL,
            origin_lat DOUBLE PRECISION NOT NULL,
            origin_lon DOUBLE PRECISION NOT NULL,
            dest_lat DOUBLE PRECISION NOT NULL,
            dest_lon DOUBLE PRECISION NOT NULL,
            routes_json JSONB NOT NULL,
            scored_at TIMESTAMP NOT NULL DEFAULT NOW(),
            expires_at TIMESTAMP NOT NULL
        )
    """)

    op.execute("CREATE INDEX IF NOT EXISTS idx_route_cache_key ON route_cache (cache_key)")
    op.execute("CREATE INDEX IF NOT EXISTS idx_route_cache_expires ON route_cache (expires_at)")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS route_cache")
    op.execute("DROP TABLE IF EXISTS accidents")
    op.execute("DROP TYPE IF EXISTS severity_enum")
    op.execute("DROP TYPE IF EXISTS road_type_enum")
    op.execute("DROP TYPE IF EXISTS data_source_enum")
