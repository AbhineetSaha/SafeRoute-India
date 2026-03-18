"""Women safety schema – community reports and safety POIs

Revision ID: 0002
Revises: 0001
Create Date: 2024-01-15 00:00:00
"""
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("DO $$ BEGIN CREATE TYPE report_type_enum AS ENUM ('harassment','poor_lighting','unsafe_area','stalking','unsafe_transport','positive_safe_area','other'); EXCEPTION WHEN duplicate_object THEN null; END $$")
    op.execute("DO $$ BEGIN CREATE TYPE report_status_enum AS ENUM ('pending','verified','dismissed'); EXCEPTION WHEN duplicate_object THEN null; END $$")
    op.execute("DO $$ BEGIN CREATE TYPE safety_poi_type_enum AS ENUM ('police_station','hospital','fire_station','pharmacy','street_light','bus_stop','metro_station'); EXCEPTION WHEN duplicate_object THEN null; END $$")

    op.execute("""
        CREATE TABLE IF NOT EXISTS community_reports (
            id SERIAL PRIMARY KEY,
            report_type report_type_enum NOT NULL,
            latitude DOUBLE PRECISION NOT NULL,
            longitude DOUBLE PRECISION NOT NULL,
            geom geometry(Point,4326) NOT NULL,
            description TEXT,
            severity SMALLINT DEFAULT 3,
            time_of_incident TIMESTAMP,
            hour_of_incident INTEGER,
            reporter_id VARCHAR(64),
            upvotes INTEGER DEFAULT 0,
            status report_status_enum NOT NULL DEFAULT 'pending',
            created_at TIMESTAMP NOT NULL DEFAULT NOW(),
            expires_at TIMESTAMP NOT NULL DEFAULT (NOW() + INTERVAL '6 months')
        )
    """)

    op.execute("""
        CREATE TABLE IF NOT EXISTS safety_pois (
            id SERIAL PRIMARY KEY,
            poi_type safety_poi_type_enum NOT NULL,
            name VARCHAR(255),
            latitude DOUBLE PRECISION NOT NULL,
            longitude DOUBLE PRECISION NOT NULL,
            geom geometry(Point,4326) NOT NULL,
            osm_id BIGINT UNIQUE,
            state VARCHAR(100),
            city VARCHAR(100),
            metadata JSONB,
            created_at TIMESTAMP NOT NULL DEFAULT NOW()
        )
    """)

    op.execute("CREATE INDEX IF NOT EXISTS idx_community_reports_geom ON community_reports USING GIST (geom)")
    op.execute("CREATE INDEX IF NOT EXISTS idx_community_reports_type_created ON community_reports (report_type, created_at)")
    op.execute("CREATE INDEX IF NOT EXISTS idx_community_reports_status ON community_reports (status)")

    op.execute("CREATE INDEX IF NOT EXISTS idx_safety_pois_geom ON safety_pois USING GIST (geom)")
    op.execute("CREATE INDEX IF NOT EXISTS idx_safety_pois_type ON safety_pois (poi_type)")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS safety_pois")
    op.execute("DROP TABLE IF EXISTS community_reports")
    op.execute("DROP TYPE IF EXISTS safety_poi_type_enum")
    op.execute("DROP TYPE IF EXISTS report_status_enum")
    op.execute("DROP TYPE IF EXISTS report_type_enum")
