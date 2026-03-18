from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Literal


class Settings(BaseSettings):
    # App
    app_name: str = "SafeRoute India"
    app_version: str = "1.0.0"
    environment: Literal["development", "staging", "production"] = "development"
    debug: bool = False

    # Database
    database_url: str = "postgresql+asyncpg://saferoute:saferoute@localhost:5432/saferoute"
    db_pool_size: int = 20
    db_max_overflow: int = 10

    # Redis
    redis_url: str = "redis://localhost:6379/0"
    cache_ttl_seconds: int = 3600  # 1 hour for route cache

    # Routing providers
    routing_provider: Literal["osrm", "google", "ors"] = "osrm"
    osrm_base_url: str = "https://router.project-osrm.org"  # public demo, replace with self-hosted
    google_maps_api_key: str = ""
    ors_api_key: str = ""  # OpenRouteService alternative

    # Scoring
    accident_buffer_meters: int = 100       # search radius around route
    scoring_decay_days: int = 1095          # 3-year recency window
    max_routes: int = 3

    # Data ingestion
    data_gov_in_api_key: str = ""
    data_gov_in_base_url: str = "https://api.data.gov.in/resource"

    # ML Model (Predictive Risk)
    ml_model_path: str = "ml/models/risk_model.pkl"
    ml_feature_cache_ttl: int = 3600

    # LLM for Safety Briefings
    llm_provider: Literal["openai", "anthropic", "none"] = "none"
    llm_api_key: str = ""
    llm_model: str = "claude-haiku-4-5-20251001"
    llm_timeout_seconds: int = 10

    # SOS
    sos_context_timeout_ms: int = 500

    # Rate limiting
    rate_limit_requests: int = 100
    rate_limit_window_seconds: int = 60

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
