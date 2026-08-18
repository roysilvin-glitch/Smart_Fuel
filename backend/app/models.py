"""
SQLAlchemy ORM models for the SmartFuel database.
"""

from sqlalchemy import (
    Column, Integer, String, Float, Numeric, Date, DateTime, Boolean,
    Index, Enum as SAEnum, Text, func
)
import enum

from app.database import Base


class FuelType(str, enum.Enum):
    """Supported fuel types."""
    PETROL = "petrol"
    DIESEL = "diesel"
    CNG = "cng"


class SyncStatus(str, enum.Enum):
    """Status of a data sync operation."""
    SUCCESS = "success"
    FAILURE = "failure"
    PARTIAL = "partial"


class UserRole(str, enum.Enum):
    """User roles for RBAC."""
    ADMIN = "admin"
    USER = "user"


class FuelPrice(Base):
    """Daily fuel price record for a city."""
    __tablename__ = "fuel_prices"

    id = Column(Integer, primary_key=True, autoincrement=True)
    city = Column(String(100), nullable=False, index=True)
    state = Column(String(100), nullable=False, index=True)
    fuel_type = Column(SAEnum(FuelType), nullable=False, index=True)
    price = Column(Numeric(8, 2), nullable=False)
    recorded_date = Column(Date, nullable=False, index=True)
    source = Column(String(50), nullable=True, default="unknown")
    fetched_at = Column(DateTime(timezone=True), nullable=True, server_default=func.now())
    is_backfilled = Column(Boolean, nullable=False, default=False)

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


class SyncLog(Base):
    """Log entry for each data ingestion sync attempt."""
    __tablename__ = "sync_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    started_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
    status = Column(SAEnum(SyncStatus), nullable=False, default=SyncStatus.FAILURE)
    source = Column(String(50), nullable=False, default="unknown")
    records_fetched = Column(Integer, nullable=False, default=0)
    records_inserted = Column(Integer, nullable=False, default=0)
    duration_ms = Column(Integer, nullable=True)
    error_message = Column(Text, nullable=True)

    def __repr__(self):
        return f"<SyncLog {self.status} at {self.started_at} ({self.records_inserted} records)>"


class User(Base):
    """Application user for auth."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), nullable=False, unique=True, index=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(SAEnum(UserRole), nullable=False, default=UserRole.USER)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    def __repr__(self):
        return f"<User {self.email} ({self.role})>"

