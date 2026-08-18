"""
Development-only synthetic data fixture generator.

⚠️  This file generates FAKE data for local development and testing ONLY.
    It will REFUSE to run if ENV=production.
    It requires USE_SYNTHETIC_DATA=true to be explicitly set.

Usage:
    ENV=dev USE_SYNTHETIC_DATA=true python -m app.etl.seed_dev_fixtures
"""

import os
import sys
import random
import math
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import text
from app.database import engine, SessionLocal, Base
from app.models import FuelPrice, Vehicle, CityCoordinate, FuelType
from app.utils.geo import CITY_DATA, get_tax_multiplier
from app.config import settings


# ── Safety Guards ─────────────────────────────────────────────

def _check_environment():
    """Prevent accidental execution in production."""
    if settings.is_production:
        print("❌ FATAL: Cannot run synthetic data seeder in production!")
        print("   ENV is set to 'production'. This script generates FAKE data.")
        print("   Use the backfill script for real data: python -m scripts.backfill_historical")
        sys.exit(1)

    if not settings.use_synthetic_data:
        print("❌ FATAL: USE_SYNTHETIC_DATA is not set to 'true'.")
        print("   To generate synthetic data for development, set:")
        print("     ENV=dev USE_SYNTHETIC_DATA=true")
        print("   Or use real data: python -m scripts.backfill_historical")
        sys.exit(1)

    print("⚠️  WARNING: Generating SYNTHETIC data for development use only.")
    print(f"   Environment: {settings.env}")
    print(f"   USE_SYNTHETIC_DATA: {settings.use_synthetic_data}")
    print()


# ── Configuration ─────────────────────────────────────────────

SEED = 42
random.seed(SEED)

# 60-day window for dev (not 365 — clearly limited synthetic scope)
END_DATE = date.today() - timedelta(days=1)
START_DATE = END_DATE - timedelta(days=59)

# Base national prices (before state tax multiplier)
BASE_PRICES = {
    FuelType.PETROL: 96.00,
    FuelType.DIESEL: 86.00,
    FuelType.CNG:    76.00,
}

# Seasonal amplitude (peak-to-trough swing in ₹)
SEASONAL_AMPLITUDE = {
    FuelType.PETROL: 3.5,
    FuelType.DIESEL: 2.8,
    FuelType.CNG:    2.0,
}

SPIKE_COUNT = 2
SPIKE_MAGNITUDE_RANGE = (3.0, 7.0)
SPIKE_DECAY_DAYS = 15


# ── Popular Indian Vehicles ───────────────────────────────────

VEHICLES = [
    # Petrol
    {"name": "Maruti Suzuki Swift (Petrol)", "fuel_type": FuelType.PETROL, "avg_mileage_kmpl": 22.0},
    {"name": "Hyundai i20 (Petrol)", "fuel_type": FuelType.PETROL, "avg_mileage_kmpl": 20.0},
    {"name": "Tata Nexon (Petrol)", "fuel_type": FuelType.PETROL, "avg_mileage_kmpl": 17.4},
    {"name": "Honda City (Petrol)", "fuel_type": FuelType.PETROL, "avg_mileage_kmpl": 18.4},
    {"name": "Maruti Suzuki Baleno (Petrol)", "fuel_type": FuelType.PETROL, "avg_mileage_kmpl": 22.9},
    # Diesel
    {"name": "Tata Nexon (Diesel)", "fuel_type": FuelType.DIESEL, "avg_mileage_kmpl": 24.0},
    {"name": "Hyundai Creta (Diesel)", "fuel_type": FuelType.DIESEL, "avg_mileage_kmpl": 21.4},
    {"name": "Mahindra XUV700 (Diesel)", "fuel_type": FuelType.DIESEL, "avg_mileage_kmpl": 18.0},
    {"name": "Toyota Innova Crysta (Diesel)", "fuel_type": FuelType.DIESEL, "avg_mileage_kmpl": 16.0},
    {"name": "Kia Seltos (Diesel)", "fuel_type": FuelType.DIESEL, "avg_mileage_kmpl": 20.8},
    # CNG
    {"name": "Maruti Suzuki WagonR (CNG)", "fuel_type": FuelType.CNG, "avg_mileage_kmpl": 34.0},
    {"name": "Maruti Suzuki Alto K10 (CNG)", "fuel_type": FuelType.CNG, "avg_mileage_kmpl": 33.8},
    {"name": "Hyundai Aura (CNG)", "fuel_type": FuelType.CNG, "avg_mileage_kmpl": 30.1},
    {"name": "Tata Tiago (CNG)", "fuel_type": FuelType.CNG, "avg_mileage_kmpl": 28.0},
    {"name": "Maruti Suzuki Ertiga (CNG)", "fuel_type": FuelType.CNG, "avg_mileage_kmpl": 26.1},
]


def _generate_spike_schedule(num_days: int, count: int) -> dict[int, float]:
    """Generate random spike events: {day_offset: spike_magnitude}."""
    spikes = {}
    for _ in range(count):
        day = random.randint(10, num_days - 10)
        magnitude = random.uniform(*SPIKE_MAGNITUDE_RANGE)
        sign = random.choice([1.0, -1.0])
        spikes[day] = magnitude * sign
    return spikes


def _generate_prices_for_city(
    city: str,
    state: str,
    fuel_type: FuelType,
    start: date,
    num_days: int,
    shared_spikes: dict[int, float],
) -> list[dict]:
    """Generate daily prices for one city + fuel_type combination."""
    tax = get_tax_multiplier(state)
    base = BASE_PRICES[fuel_type] * tax
    amplitude = SEASONAL_AMPLITUDE[fuel_type]

    records = []
    price = base
    walk = 0.0

    for day_idx in range(num_days):
        current_date = start + timedelta(days=day_idx)
        seasonal = amplitude * math.sin(2 * math.pi * (day_idx - 60) / 365)
        walk += random.gauss(0, 0.12)
        walk = max(-4.0, min(4.0, walk))

        spike_effect = 0.0
        for spike_day, magnitude in shared_spikes.items():
            days_since = day_idx - spike_day
            if 0 <= days_since < SPIKE_DECAY_DAYS:
                decay = math.exp(-days_since / (SPIKE_DECAY_DAYS / 3))
                city_jitter = 1.0 + random.uniform(-0.15, 0.15)
                spike_effect += magnitude * decay * city_jitter

        price = base + seasonal + walk + spike_effect
        price = max(base * 0.88, min(base * 1.15, price))

        records.append({
            "city": city,
            "state": state,
            "fuel_type": fuel_type,
            "price": Decimal(str(round(price, 2))),
            "recorded_date": current_date,
            "source": "synthetic",
            "is_backfilled": False,
        })

    return records


def seed_dev_fixtures():
    """Create tables and populate with synthetic dev fixtures. Idempotent."""
    _check_environment()

    print("🔧 Creating database tables...")
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        existing = db.query(FuelPrice).count()
        if existing > 0:
            print(f"✅ Database already has data ({existing:,} price records). Skipping synthetic seed.")
            print("   To re-seed, clear the fuel_prices table first.")
            return

        num_days = (END_DATE - START_DATE).days + 1
        print(f"📊 Generating {num_days} days of SYNTHETIC prices for {len(CITY_DATA)} cities...")
        print(f"   Date range: {START_DATE} to {END_DATE}")

        fuel_spikes = {ft: _generate_spike_schedule(num_days, SPIKE_COUNT) for ft in FuelType}

        all_prices = []
        for city, info in CITY_DATA.items():
            for fuel_type in FuelType:
                records = _generate_prices_for_city(
                    city=city,
                    state=info["state"],
                    fuel_type=fuel_type,
                    start=START_DATE,
                    num_days=num_days,
                    shared_spikes=fuel_spikes[fuel_type],
                )
                all_prices.extend(records)

        print(f"💾 Inserting {len(all_prices):,} SYNTHETIC price records...")
        db.bulk_insert_mappings(FuelPrice, all_prices)

        # Seed vehicles
        print(f"🚗 Inserting {len(VEHICLES)} vehicles...")
        for v in VEHICLES:
            db.add(Vehicle(**v))

        # Seed city coordinates
        print(f"🗺️  Inserting {len(CITY_DATA)} city coordinates...")
        for city, info in CITY_DATA.items():
            db.add(CityCoordinate(
                city=city,
                state=info["state"],
                latitude=info["lat"],
                longitude=info["lon"],
            ))

        db.commit()
        total = db.query(FuelPrice).count()
        print(f"✅ Dev seeding complete! {total:,} SYNTHETIC price records across {len(CITY_DATA)} cities.")
        print("⚠️  Remember: this is SYNTHETIC data for development only!")

    except Exception as e:
        db.rollback()
        print(f"❌ Seeding failed: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_dev_fixtures()
