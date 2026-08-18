"""
FastAPI application entry point.
"""

import contextlib
import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import sentry_sdk

from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from app.config import settings
from app.api import prices, trips, analytics, auth, admin
from app.middleware.logging import StructuredLoggingMiddleware, setup_logging
from app.exceptions import SmartFuelError
from app.etl.scheduler import start_scheduler, stop_scheduler


# Configure global logging
setup_logging(settings.is_production)
logger = logging.getLogger("app.main")


# Initialize Sentry if configured
if settings.sentry_dsn:
    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        traces_sample_rate=1.0,
        environment=settings.env,
    )
    logger.info("Sentry integration initialized.")


# Setup Rate Limiter
limiter = Limiter(key_func=get_remote_address)


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup actions
    logger.info(f"🚀 Starting {settings.app_name} API in {settings.env} mode...")
    
    # Start the APScheduler for daily ETL
    scheduler = start_scheduler()
    
    yield
    
    # Shutdown actions
    logger.info("🛑 Shutting down...")
    stop_scheduler(scheduler)


app = FastAPI(
    title=settings.app_name,
    description="Smart Fuel Price & Travel Cost Intelligence System API",
    version="1.0.0",
    lifespan=lifespan
)

# Attach rate limiter to app
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Exception handlers
@app.exception_handler(SmartFuelError)
async def smartfuel_error_handler(request: Request, exc: SmartFuelError):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
    )

# Middleware
app.add_middleware(StructuredLoggingMiddleware)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/api")
app.include_router(admin.router, prefix="/api")
app.include_router(prices.router, prefix="/api")
app.include_router(trips.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")


@app.get("/health", tags=["system"])
def health_check():
    """Simple health check endpoint."""
    return {"status": "ok", "app": settings.app_name}

