from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import ORJSONResponse, JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from app.core.config import get_settings
from app.core.logging import configure_logging, logger
from app.routers import routes, accidents, health, reports, sos, briefing, departure, forecast, corridor

settings = get_settings()

limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    logger.info("startup", app=settings.app_name, env=settings.environment)

    # Load ML risk model from pickle if available
    try:
        import pickle
        from pathlib import Path

        model_path = Path(settings.ml_model_path)
        if model_path.exists():
            with open(model_path, "rb") as f:
                app.state.risk_model = pickle.load(f)
            logger.info("ml_model_loaded", path=str(model_path))
        else:
            app.state.risk_model = None
            logger.info("ml_model_not_found", path=str(model_path))
    except Exception as e:
        app.state.risk_model = None
        logger.warning("ml_model_load_failed", error=str(e))

    yield
    logger.info("shutdown")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Production-grade route safety scoring for Indian roads. "
        "Uses accident data from MoRTH, NCRB, and iRAD to score route alternatives."
    ),
    default_response_class=ORJSONResponse,
    lifespan=lifespan,
    docs_url="/docs" if settings.environment != "production" else None,
    redoc_url="/redoc" if settings.environment != "production" else None,
)

# ---------------------------------------------------------------------------
# Rate limiting
# ---------------------------------------------------------------------------
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# ---------------------------------------------------------------------------
# Middleware
# ---------------------------------------------------------------------------
app.add_middleware(GZipMiddleware, minimum_size=1024)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "https://saferoute.india"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Prometheus metrics (optional — comment out if not using)
# ---------------------------------------------------------------------------
try:
    from prometheus_fastapi_instrumentator import Instrumentator
    Instrumentator().instrument(app).expose(app, endpoint="/metrics")
except ImportError:
    pass

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------
app.include_router(routes.router, prefix="/api/v1")
app.include_router(accidents.router, prefix="/api/v1")
app.include_router(health.router, prefix="/api/v1")
app.include_router(reports.router, prefix="/api/v1")
app.include_router(sos.router, prefix="/api/v1")
app.include_router(briefing.router, prefix="/api/v1")
app.include_router(departure.router, prefix="/api/v1")
app.include_router(forecast.router, prefix="/api/v1")
app.include_router(corridor.router, prefix="/api/v1")


@app.get("/", include_in_schema=False)
async def root():
    return {"name": settings.app_name, "version": settings.app_version, "docs": "/docs"}
