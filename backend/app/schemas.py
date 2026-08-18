"""
Pydantic schemas for API request/response validation.
"""

from pydantic import BaseModel, Field, EmailStr
from datetime import date
from typing import Optional


# ── Price Schemas ──────────────────────────────────────────────

class PriceOut(BaseModel):
    """Single fuel price record."""
    id: int
    city: str
    state: str
    fuel_type: str
    price: float
    recorded_date: date

    model_config = {"from_attributes": True}


class PriceHistoryParams(BaseModel):
    """Query parameters for historical price lookup."""
    city: Optional[str] = None
    state: Optional[str] = None
    fuel_type: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    limit: int = Field(default=500, le=5000)


class ForecastOut(BaseModel):
    """Price forecast result for a city + fuel type."""
    city: str
    fuel_type: str
    model_used: str
    mae: float
    rmse: float
    predictions: list[dict]  # [{date, predicted_price}, ...]


# ── Trip Schemas ──────────────────────────────────────────────

class TripEstimateRequest(BaseModel):
    """Request body for trip cost estimation."""
    origin: str = Field(..., min_length=2, max_length=100)
    destination: str = Field(..., min_length=2, max_length=100)
    vehicle_id: Optional[int] = Field(None, gt=0)
    fuel_type: Optional[str] = Field("petrol", pattern="^(petrol|diesel|cng)$")


class TripEstimateResponse(BaseModel):
    """Trip cost estimation result."""
    origin: str
    destination: str
    distance_km: float
    vehicle_name: str
    fuel_type: str
    mileage_kmpl: float
    fuel_required_litres: float
    price_per_litre: float
    estimated_cost: float
    price_city: str  # city whose price was used


class FuelComparisonItem(BaseModel):
    """Cost breakdown for a single fuel type."""
    fuel_type: str
    mileage_kmpl: float
    fuel_required_litres: float
    price_per_litre: float
    estimated_cost: float
    vehicle_name: str


class TripCompareRequest(BaseModel):
    """Request body for cross-fuel trip comparison."""
    origin: str = Field(..., min_length=2, max_length=100)
    destination: str = Field(..., min_length=2, max_length=100)


class TripCompareResponse(BaseModel):
    """Cross-fuel trip comparison result."""
    origin: str
    destination: str
    distance_km: float
    comparisons: list[FuelComparisonItem]
    cheapest_fuel: str
    savings_vs_most_expensive: float


# ── Vehicle Schemas ───────────────────────────────────────────

class VehicleOut(BaseModel):
    """Vehicle info."""
    id: int
    name: str
    fuel_type: str
    avg_mileage_kmpl: float

    model_config = {"from_attributes": True}


# ── City Schemas ──────────────────────────────────────────────

class CityOut(BaseModel):
    """City with coordinates."""
    id: int
    city: str
    state: str
    latitude: float
    longitude: float

    model_config = {"from_attributes": True}


# ── Analytics Schemas ─────────────────────────────────────────

class TrendDataPoint(BaseModel):
    """Single point in a trend series."""
    date: date
    avg_price: float
    min_price: float
    max_price: float


class TrendResponse(BaseModel):
    """Aggregated trend data."""
    city: Optional[str]
    state: Optional[str]
    fuel_type: str
    period_days: int
    data: list[TrendDataPoint]


class AnomalyOut(BaseModel):
    """Detected price anomaly."""
    city: str
    fuel_type: str
    date: date
    price: float
    z_score: float
    direction: str  # "spike" or "drop"
    severity: str   # "moderate" or "extreme"


class CityComparisonItem(BaseModel):
    """City-wise price for comparison."""
    city: str
    state: str
    price: float
    recorded_date: date

# ── Auth Schemas ──────────────────────────────────────────────

class UserCreate(BaseModel):
    """User registration payload."""
    email: EmailStr
    password: str = Field(..., min_length=8, description="Password must be at least 8 characters long")


class UserOut(BaseModel):
    """User profile response."""
    id: int
    email: str
    role: str
    is_active: bool

    model_config = {"from_attributes": True}


class Token(BaseModel):
    """JWT token response."""
    access_token: str
    token_type: str

