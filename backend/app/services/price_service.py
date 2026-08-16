"""
Business logic for fuel price queries and analytics.
"""

from datetime import date, timedelta
from typing import Optional, List
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, and_

from app.models import FuelPrice, FuelType
from app.schemas import PriceHistoryParams, TrendDataPoint, CityComparisonItem


def get_current_prices(
    db: Session,
    city: Optional[str] = None,
    state: Optional[str] = None,
    fuel_type: Optional[str] = None
) -> List[FuelPrice]:
    """Get the latest recorded prices for all matching cities."""
    # First, find the latest recorded date
    latest_date = db.query(func.max(FuelPrice.recorded_date)).scalar()
    if not latest_date:
        return []

    query = db.query(FuelPrice).filter(FuelPrice.recorded_date == latest_date)
    
    if city:
        query = query.filter(FuelPrice.city == city)
    if state:
        query = query.filter(FuelPrice.state == state)
    if fuel_type:
        query = query.filter(FuelPrice.fuel_type == fuel_type)
        
    return query.order_by(FuelPrice.city, FuelPrice.fuel_type).all()


def get_price_history(db: Session, params: PriceHistoryParams) -> List[FuelPrice]:
    """Get historical prices based on filters."""
    query = db.query(FuelPrice)
    
    if params.city:
        query = query.filter(FuelPrice.city == params.city)
    if params.state:
        query = query.filter(FuelPrice.state == params.state)
    if params.fuel_type:
        query = query.filter(FuelPrice.fuel_type == params.fuel_type)
        
    if params.start_date:
        query = query.filter(FuelPrice.recorded_date >= params.start_date)
    if params.end_date:
        query = query.filter(FuelPrice.recorded_date <= params.end_date)
        
    return query.order_by(desc(FuelPrice.recorded_date), FuelPrice.city).limit(params.limit).all()


def get_trend_data(
    db: Session,
    fuel_type: str,
    days: int = 30,
    city: Optional[str] = None,
    state: Optional[str] = None
) -> List[TrendDataPoint]:
    """Get aggregated daily trend data for a specified period."""
    latest_date = db.query(func.max(FuelPrice.recorded_date)).scalar()
    if not latest_date:
        return []
        
    start_date = latest_date - timedelta(days=days - 1)
    
    query = db.query(
        FuelPrice.recorded_date.label("date"),
        func.avg(FuelPrice.price).label("avg_price"),
        func.min(FuelPrice.price).label("min_price"),
        func.max(FuelPrice.price).label("max_price")
    ).filter(
        FuelPrice.fuel_type == fuel_type,
        FuelPrice.recorded_date >= start_date,
        FuelPrice.recorded_date <= latest_date
    )
    
    if city:
        query = query.filter(FuelPrice.city == city)
    elif state:
        query = query.filter(FuelPrice.state == state)
        
    results = query.group_by(FuelPrice.recorded_date).order_by(FuelPrice.recorded_date).all()
    
    return [
        TrendDataPoint(
            date=r.date,
            avg_price=float(r.avg_price),
            min_price=float(r.min_price),
            max_price=float(r.max_price)
        )
        for r in results
    ]


def get_city_comparisons(db: Session, fuel_type: str) -> List[CityComparisonItem]:
    """Compare prices across all cities for the latest date."""
    latest_date = db.query(func.max(FuelPrice.recorded_date)).scalar()
    if not latest_date:
        return []
        
    results = db.query(FuelPrice).filter(
        FuelPrice.recorded_date == latest_date,
        FuelPrice.fuel_type == fuel_type
    ).order_by(FuelPrice.price).all()
    
    return [
        CityComparisonItem(
            city=r.city,
            state=r.state,
            price=float(r.price),
            recorded_date=r.recorded_date
        )
        for r in results
    ]
