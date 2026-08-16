"""
Business logic for trip cost estimation and cross-fuel comparison.
"""

from typing import Optional, List
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models import Vehicle, FuelPrice, FuelType
from app.schemas import (
    TripEstimateRequest, TripEstimateResponse,
    TripCompareRequest, TripCompareResponse, FuelComparisonItem
)
from app.utils.geo import get_distance_between_cities
from app.services.price_service import get_current_prices


def calculate_trip_estimate(db: Session, request: TripEstimateRequest) -> TripEstimateResponse:
    """Calculate the estimated fuel cost for a trip."""
    # 1. Calculate distance
    distance_km = get_distance_between_cities(request.origin, request.destination)
    if distance_km is None:
        raise ValueError(f"Could not calculate distance between {request.origin} and {request.destination}. Check city names.")

    # 2. Get vehicle info
    if request.vehicle_id:
        vehicle = db.query(Vehicle).filter(Vehicle.id == request.vehicle_id).first()
        if not vehicle:
            raise ValueError(f"Vehicle with ID {request.vehicle_id} not found.")
        v_name = vehicle.name
        f_type = vehicle.fuel_type
        mileage = vehicle.avg_mileage_kmpl
    else:
        # Fallback defaults if no vehicle specified
        v_name = "Generic Car"
        f_type = request.fuel_type
        # Generic mileage assumptions based on fuel type
        mileage_map = {
            FuelType.PETROL: 18.0,
            FuelType.DIESEL: 20.0,
            FuelType.CNG: 28.0
        }
        mileage = mileage_map.get(f_type, 18.0)

    # 3. Get fuel price (using origin city for the estimate)
    prices = get_current_prices(db, city=request.origin, fuel_type=f_type)
    if not prices:
        # Fallback to national average if origin city not found for that fuel
        latest_date = db.query(func.max(FuelPrice.recorded_date)).scalar()
        avg_price = db.query(func.avg(FuelPrice.price)).filter(
            FuelPrice.recorded_date == latest_date,
            FuelPrice.fuel_type == f_type
        ).scalar()
        
        if not avg_price:
             raise ValueError(f"No price data available for {f_type}.")
        price_per_litre = float(avg_price)
        price_city = "National Average"
    else:
        price_per_litre = float(prices[0].price)
        price_city = request.origin

    # 4. Compute costs
    fuel_required = distance_km / mileage
    estimated_cost = fuel_required * price_per_litre

    return TripEstimateResponse(
        origin=request.origin,
        destination=request.destination,
        distance_km=distance_km,
        vehicle_name=v_name,
        fuel_type=f_type,
        mileage_kmpl=mileage,
        fuel_required_litres=round(fuel_required, 2),
        price_per_litre=round(price_per_litre, 2),
        estimated_cost=round(estimated_cost, 2),
        price_city=price_city
    )


def compare_trip_costs(db: Session, request: TripCompareRequest) -> TripCompareResponse:
    """Compare estimated trip costs across all fuel types."""
    distance_km = get_distance_between_cities(request.origin, request.destination)
    if distance_km is None:
        raise ValueError(f"Could not calculate distance between {request.origin} and {request.destination}.")

    # Define representative generic vehicles for comparison
    generic_vehicles = {
        FuelType.PETROL: {"name": "Generic Petrol Car", "mileage": 18.0},
        FuelType.DIESEL: {"name": "Generic Diesel Car", "mileage": 20.0},
        FuelType.CNG: {"name": "Generic CNG Car", "mileage": 28.0}
    }

    comparisons = []
    
    for f_type, v_info in generic_vehicles.items():
        # Get price
        prices = get_current_prices(db, city=request.origin, fuel_type=f_type)
        if prices:
            price_per_litre = float(prices[0].price)
        else:
             latest_date = db.query(func.max(FuelPrice.recorded_date)).scalar()
             avg_price = db.query(func.avg(FuelPrice.price)).filter(
                 FuelPrice.recorded_date == latest_date,
                 FuelPrice.fuel_type == f_type
             ).scalar()
             if not avg_price:
                 continue # Skip if no price data at all
             price_per_litre = float(avg_price)

        fuel_required = distance_km / v_info["mileage"]
        cost = fuel_required * price_per_litre
        
        comparisons.append(
            FuelComparisonItem(
                fuel_type=f_type,
                mileage_kmpl=v_info["mileage"],
                fuel_required_litres=round(fuel_required, 2),
                price_per_litre=round(price_per_litre, 2),
                estimated_cost=round(cost, 2),
                vehicle_name=v_info["name"]
            )
        )

    if not comparisons:
         raise ValueError("No fuel price data available for comparison.")

    # Sort by cost ascending
    comparisons.sort(key=lambda x: x.estimated_cost)
    
    cheapest = comparisons[0]
    most_expensive = comparisons[-1]
    savings = most_expensive.estimated_cost - cheapest.estimated_cost

    return TripCompareResponse(
        origin=request.origin,
        destination=request.destination,
        distance_km=distance_km,
        comparisons=comparisons,
        cheapest_fuel=cheapest.fuel_type,
        savings_vs_most_expensive=round(savings, 2)
    )
