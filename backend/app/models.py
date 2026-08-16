"""
SQLAlchemy ORM models for the SmartFuel database.
"""

from sqlalchemy import (
    Column, Integer, String, Float, Numeric, Date, Index, Enum as SAEnum
)
import enum

from app.database import Base


class FuelType(str, enum.Enum):
    """Supported fuel types."""
    PETROL = "petrol"
    DIESEL = "diesel"
    CNG = "cng"


class FuelPrice(Base):
    """Daily fuel price record for a city."""
    __tablename__ = "fuel_prices"

    id = Column(Integer, primary_key=True, autoincrement=True)
    city = Column(String(100), nullable=False, index=True)
    state = Column(String(100), nullable=False, index=True)
    fuel_type = Column(SAEnum(FuelType), nullable=False, index=True)
    price = Column(Numeric(8, 2), nullable=False)
    recorded_date = Column(Date, nullable=False, index=True)

    __table_args__ = (
        Index("ix_fuel_prices_lookup", "city", "fuel_type", "recorded_date"),
    )

    def __repr__(self):
        return f"<FuelPrice {self.city} {self.fuel_type} ₹{self.price} on {self.recorded_date}>"


class Vehicle(Base):
    """Vehicle with its fuel type and average mileage."""
    __tablename__ = "vehicles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False, unique=True)
    fuel_type = Column(SAEnum(FuelType), nullable=False)
    avg_mileage_kmpl = Column(Float, nullable=False)

    def __repr__(self):
        return f"<Vehicle {self.name} ({self.fuel_type}) {self.avg_mileage_kmpl} km/l>"


class Route(Base):
    """Stored route between two cities."""
    __tablename__ = "routes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    origin = Column(String(100), nullable=False)
    destination = Column(String(100), nullable=False)
    distance_km = Column(Float, nullable=False)

    __table_args__ = (
        Index("ix_routes_pair", "origin", "destination"),
    )

    def __repr__(self):
        return f"<Route {self.origin} → {self.destination} ({self.distance_km} km)>"


class CityCoordinate(Base):
    """Geographic coordinates for Indian cities."""
    __tablename__ = "city_coordinates"

    id = Column(Integer, primary_key=True, autoincrement=True)
    city = Column(String(100), nullable=False, unique=True, index=True)
    state = Column(String(100), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)

    def __repr__(self):
        return f"<CityCoordinate {self.city} ({self.latitude}, {self.longitude})>"
