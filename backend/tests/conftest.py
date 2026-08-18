"""
Test fixtures and configuration for SmartFuel backend tests.

Uses SQLite in-memory database for fast, isolated tests.
"""

import pytest
from datetime import date, timedelta
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import FuelPrice, FuelType, Vehicle, CityCoordinate, SyncLog


# ── Test Database Setup ───────────────────────────────────────

TEST_DATABASE_URL = "sqlite://"  # In-memory SQLite

engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    """Dependency override for test database."""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


# ── Fixtures ──────────────────────────────────────────────────

@pytest.fixture(autouse=True)
def setup_database():
    """Create fresh tables before each test, drop after."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session():
    """Provide a test database session."""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def client():
    """Provide a test HTTP client with DB override."""
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def sample_cities(db_session):
    """Seed test city coordinates."""
    cities = [
        CityCoordinate(city="Delhi", state="Delhi", latitude=28.6139, longitude=77.2090),
        CityCoordinate(city="Mumbai", state="Maharashtra", latitude=19.0760, longitude=72.8777),
        CityCoordinate(city="Chennai", state="Tamil Nadu", latitude=13.0827, longitude=80.2707),
        CityCoordinate(city="Bangalore", state="Karnataka", latitude=12.9716, longitude=77.5946),
    ]
    db_session.add_all(cities)
    db_session.commit()
    return cities


@pytest.fixture
def sample_vehicles(db_session):
    """Seed test vehicles."""
    vehicles = [
        Vehicle(name="Test Swift (Petrol)", fuel_type=FuelType.PETROL, avg_mileage_kmpl=22.0),
        Vehicle(name="Test Creta (Diesel)", fuel_type=FuelType.DIESEL, avg_mileage_kmpl=21.4),
        Vehicle(name="Test WagonR (CNG)", fuel_type=FuelType.CNG, avg_mileage_kmpl=34.0),
    ]
    db_session.add_all(vehicles)
    db_session.commit()
    return vehicles


@pytest.fixture
def sample_prices(db_session):
    """Seed 30 days of test price data for Delhi and Mumbai."""
    prices = []
    today = date.today()

    for day_offset in range(30):
        d = today - timedelta(days=day_offset)
        for city, state, petrol_base, diesel_base in [
            ("Delhi", "Delhi", 94.72, 87.62),
            ("Mumbai", "Maharashtra", 103.44, 92.15),
        ]:
            for fuel_type, base_price in [
                (FuelType.PETROL, petrol_base),
                (FuelType.DIESEL, diesel_base),
            ]:
                # Add small variation per day
                variation = (day_offset % 5) * 0.1 - 0.2
                prices.append(FuelPrice(
                    city=city,
                    state=state,
                    fuel_type=fuel_type,
                    price=Decimal(str(round(base_price + variation, 2))),
                    recorded_date=d,
                    source="test",
                    is_backfilled=False,
                ))

    db_session.add_all(prices)
    db_session.commit()
    return prices


@pytest.fixture
def sample_prices_90_days(db_session):
    """Seed 90 days of data — enough for ML forecasting tests."""
    prices = []
    today = date.today()

    for day_offset in range(90):
        d = today - timedelta(days=day_offset)
        import math
        seasonal = 2.0 * math.sin(2 * math.pi * day_offset / 90)
        for city, state, petrol_base, diesel_base in [
            ("Delhi", "Delhi", 94.72, 87.62),
            ("Mumbai", "Maharashtra", 103.44, 92.15),
        ]:
            for fuel_type, base_price in [
                (FuelType.PETROL, petrol_base),
                (FuelType.DIESEL, diesel_base),
            ]:
                variation = seasonal + (day_offset % 7) * 0.05
                prices.append(FuelPrice(
                    city=city,
                    state=state,
                    fuel_type=fuel_type,
                    price=Decimal(str(round(base_price + variation, 2))),
                    recorded_date=d,
                    source="test",
                    is_backfilled=False,
                ))

    db_session.add_all(prices)
    db_session.commit()
    return prices
