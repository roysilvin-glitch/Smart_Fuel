"""
FastAPI application entry point.
"""

import contextlib
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.api import prices, trips, analytics


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup actions
    print(f"🚀 Starting {settings.app_name} API...")
    
    # Normally we'd start the APScheduler for the daily ETL here.
    # We will hook this up in the ML/Scheduler phase.
    
    yield
    
    # Shutdown actions
    print("🛑 Shutting down...")


app = FastAPI(
    title=settings.app_name,
    description="Smart Fuel Price & Travel Cost Intelligence System API",
    version="1.0.0",
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(prices.router, prefix="/api")
app.include_router(trips.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")


@app.get("/health", tags=["system"])
def health_check():
    """Simple health check endpoint."""
    return {"status": "ok", "app": settings.app_name}
