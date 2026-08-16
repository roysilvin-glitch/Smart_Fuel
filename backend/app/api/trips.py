"""
API endpoints for trip cost estimation.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import (
    TripEstimateRequest, TripEstimateResponse,
    TripCompareRequest, TripCompareResponse
)
from app.services.trip_service import calculate_trip_estimate, compare_trip_costs
from app.models import FuelType

router = APIRouter(prefix="/trip", tags=["trips"])


@router.post("/estimate", response_model=TripEstimateResponse)
def estimate_trip(request: TripEstimateRequest, db: Session = Depends(get_db)):
    """
    Calculate the estimated fuel cost for a trip between two cities.
    Can specify a specific vehicle or just a fuel type.
    """
    if request.fuel_type and request.fuel_type not in [ft.value for ft in FuelType]:
         raise HTTPException(status_code=400, detail="Invalid fuel type")

    try:
        return calculate_trip_estimate(db, request)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail="An error occurred calculating the trip estimate.")


@router.post("/compare", response_model=TripCompareResponse)
def compare_trip(request: TripCompareRequest, db: Session = Depends(get_db)):
    """
    Compare estimated trip costs across different fuel types 
    for the same route.
    """
    try:
        return compare_trip_costs(db, request)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
         raise HTTPException(status_code=500, detail="An error occurred comparing trip costs.")
