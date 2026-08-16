"""
API endpoints for fuel prices.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from datetime import date

from app.database import get_db
from app.schemas import PriceOut, PriceHistoryParams, ForecastOut, AnomalyOut
from app.services.price_service import get_current_prices, get_price_history
from app.services.forecast_service import generate_forecast
from app.services.anomaly_service import detect_anomalies
from app.models import FuelType

router = APIRouter(prefix="/prices", tags=["prices"])


@router.get("/current", response_model=List[PriceOut])
def read_current_prices(
    city: Optional[str] = None,
    state: Optional[str] = None,
    fuel_type: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Get the latest recorded prices. 
    Can be filtered by city, state, or fuel type.
    """
    if fuel_type and fuel_type not in [ft.value for ft in FuelType]:
         raise HTTPException(status_code=400, detail="Invalid fuel type")
    
    return get_current_prices(db, city=city, state=state, fuel_type=fuel_type)


@router.get("/history", response_model=List[PriceOut])
def read_price_history(
    city: Optional[str] = Query(None, description="Filter by city"),
    state: Optional[str] = Query(None, description="Filter by state"),
    fuel_type: Optional[str] = Query(None, description="Filter by fuel type"),
    start_date: Optional[date] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[date] = Query(None, description="End date (YYYY-MM-DD)"),
    limit: int = Query(500, le=5000, description="Max number of records to return"),
    db: Session = Depends(get_db)
):
    """
    Get historical prices based on filters.
    """
    if fuel_type and fuel_type not in [ft.value for ft in FuelType]:
         raise HTTPException(status_code=400, detail="Invalid fuel type")

    params = PriceHistoryParams(
        city=city,
        state=state,
        fuel_type=fuel_type,
        start_date=start_date,
        end_date=end_date,
        limit=limit
    )
    return get_price_history(db, params)


@router.get("/forecast", response_model=ForecastOut)
def read_price_forecast(
    city: str = Query(..., description="City to forecast"),
    fuel_type: str = Query(..., description="Fuel type to forecast"),
    days: int = Query(7, le=14, description="Days ahead to forecast"),
    db: Session = Depends(get_db)
):
    """
    Get a 7-14 day price forecast for a specific city and fuel type.
    Uses ARIMA or XGBoost (whichever performs better).
    """
    if fuel_type not in [ft.value for ft in FuelType]:
         raise HTTPException(status_code=400, detail="Invalid fuel type")
         
    try:
        return generate_forecast(db, city=city, fuel_type=fuel_type, days_ahead=days)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/anomalies", response_model=List[AnomalyOut])
def read_price_anomalies(
    city: str = Query(..., description="City to analyze"),
    fuel_type: str = Query(..., description="Fuel type to analyze"),
    window: int = Query(30, description="Rolling window size in days"),
    db: Session = Depends(get_db)
):
    """
    Detect price anomalies (spikes/drops) using Z-score and Isolation Forest.
    """
    if fuel_type not in [ft.value for ft in FuelType]:
         raise HTTPException(status_code=400, detail="Invalid fuel type")
         
    try:
        return detect_anomalies(db, city=city, fuel_type=fuel_type, window_days=window)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
