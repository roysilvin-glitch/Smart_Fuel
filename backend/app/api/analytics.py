"""
API endpoints for analytics and trends.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import TrendResponse, CityComparisonItem, VehicleOut, CityOut
from app.services.price_service import get_trend_data, get_city_comparisons
from app.models import FuelType, Vehicle, CityCoordinate

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/trends", response_model=TrendResponse)
def read_trends(
    fuel_type: str = Query(..., description="Fuel type to analyze"),
    days: int = Query(30, description="Number of days to look back"),
    city: Optional[str] = Query(None, description="Filter by city"),
    state: Optional[str] = Query(None, description="Filter by state"),
    db: Session = Depends(get_db)
):
    """
    Get aggregated daily price trends over a specified period.
    Returns average, min, and max prices per day.
    """
    if fuel_type not in [ft.value for ft in FuelType]:
         raise HTTPException(status_code=400, detail="Invalid fuel type")

    data = get_trend_data(db, fuel_type=fuel_type, days=days, city=city, state=state)
    
    return TrendResponse(
        city=city,
        state=state,
        fuel_type=fuel_type,
        period_days=days,
        data=data
    )


@router.get("/comparison", response_model=List[CityComparisonItem])
def read_city_comparison(
    fuel_type: str = Query(..., description="Fuel type to compare"),
    db: Session = Depends(get_db)
):
    """
    Get the latest price for a fuel type across all cities 
    for easy cross-city comparison.
    """
    if fuel_type not in [ft.value for ft in FuelType]:
         raise HTTPException(status_code=400, detail="Invalid fuel type")
         
    return get_city_comparisons(db, fuel_type=fuel_type)


@router.get("/vehicles", response_model=List[VehicleOut])
def list_vehicles(db: Session = Depends(get_db)):
    """List all supported vehicles."""
    return db.query(Vehicle).order_by(Vehicle.name).all()


@router.get("/cities", response_model=List[CityOut])
def list_cities(db: Session = Depends(get_db)):
    """List all cities and their coordinates."""
    return db.query(CityCoordinate).order_by(CityCoordinate.city).all()
