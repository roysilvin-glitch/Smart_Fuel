"""
Synthetic fuel price data generator for SmartFuel.

Generates 12 months of realistic daily fuel prices for 22 Indian cities with:
- Base prices varying by fuel type and state tax tier
- Seasonal sinusoidal variation (summer/monsoon peaks)
- Day-to-day random walk
- Occasional price spikes (crude oil surge simulation)
- Cross-city correlation within the same state

Run directly:  python -m app.etl.seed_data
"""

import random
import math
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import text
from app.database import engine, SessionLocal, Base
from app.models import FuelPrice, Vehicle, CityCoordinate, FuelType
from app.utils.geo import CITY_DATA, get_tax_multiplier


# ── Configuration ─────────────────────────────────────────────

SEED = 42
random.seed(SEED)

# 12-month window ending yesterday
END_DATE = date.today() - timedelta(days=1)
START_DATE = END_DATE - timedelta(days=364)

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

# Number of random spike events per fuel type over the year
SPIKE_COUNT = 4
SPIKE_MAGNITUDE_RANGE = (3.0, 7.0)   # ₹ jump
SPIKE_DECAY_DAYS = 15                  # days to recover from spike


# ── Popular Indian Vehicles ───────────────────────────────────

VEHICLES = [
    # Petrol vehicles
    {"name": "Maruti Suzuki Swift (Petrol)",    "fuel_type": FuelType.PETROL, "avg_mileage_kmpl": 22.0},
    {"name": "Hyundai i20 (Petrol)",            "fuel_type": FuelType.PETROL, "avg_mileage_kmpl": 20.0},
    {"name": "Tata Nexon (Petrol)",             "fuel_type": FuelType.PETROL, "avg_mileage_kmpl": 17.4},
    {"name": "Honda City (Petrol)",             "fuel_type": FuelType.PETROL, "avg_mileage_kmpl": 18.4},
    {"name": "Maruti Suzuki Baleno (Petrol)",   "fuel_type": FuelType.PETROL, "avg_mileage_kmpl": 22.9},
    # Diesel vehicles
    {"name": "Tata Nexon (Diesel)",             "fuel_type": FuelType.DIESEL, "avg_mileage_kmpl": 24.0},
    {"name": "Hyundai Creta (Diesel)",          "fuel_type": FuelType.DIESEL, "avg_mileage_kmpl": 21.4},
    {"name": "Mahindra XUV700 (Diesel)",        "fuel_type": FuelType.DIESEL, "avg_mileage_kmpl": 18.0},
    {"name": "Toyota Innova Crysta (Diesel)",   "fuel_type": FuelType.DIESEL, "avg_mileage_kmpl": 16.0},
    {"name": "Kia Seltos (Diesel)",             "fuel_type": FuelType.DIESEL, "avg_mileage_kmpl": 20.8},
    # CNG vehicles
    {"name": "Maruti Suzuki WagonR (CNG)",      "fuel_type": FuelType.CNG,    "avg_mileage_kmpl": 34.0},
    {"name": "Maruti Suzuki Alto K10 (CNG)",    "fuel_type": FuelType.CNG,    "avg_mileage_kmpl": 33.8},
    {"name": "Hyundai Aura (CNG)",              "fuel_type": FuelType.CNG,    "avg_mileage_kmpl": 30.1},
    {"name": "Tata Tiago (CNG)",                "fuel_type": FuelType.CNG,    "avg_mileage_kmpl": 28.0},
    {"name": "Maruti Suzuki Ertiga (CNG)",      "fuel_type": FuelType.CNG,    "avg_mileage_kmpl": 26.1},
]


def _generate_spike_schedule(num_days: int, count: int) -> dict[int, float]:
    """Generate random spike events: {day_offset: spike_magnitude}."""
    spikes = {}
    for _ in range(count):
        day = random.randint(30, num_days - 30)  # avoid edges
        magnitude = random.uniform(*SPIKE_MAGNITUDE_RANGE)
        sign = random.choice([1.0, -1.0])  # spikes can be up or down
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
    """
    Generate daily prices for one city + fuel_type combination.

    Combines:
    1. Base price × state tax multiplier
    2. Seasonal sinusoidal pattern (peaks in summer ~day 120-180)
    3. Random walk (day-to-day micro-changes)
    4. Shared spike events (affect all cities, with slight random offset)
    """
    tax = get_tax_multiplier(state)
    base = BASE_PRICES[fuel_type] * tax
    amplitude = SEASONAL_AMPLITUDE[fuel_type]

    records = []
    price = base
    walk = 0.0

    for day_idx in range(num_days):
        current_date = start + timedelta(days=day_idx)

        # 1. Seasonal component: sin wave peaking around day 150 (summer)
        seasonal = amplitude * math.sin(2 * math.pi * (day_idx - 60) / 365)

        # 2. Random walk: small daily change
        walk += random.gauss(0, 0.12)
        walk = max(-4.0, min(4.0, walk))  # clamp drift

        # 3. Spike component
        spike_effect = 0.0
        for spike_day, magnitude in shared_spikes.items():
            days_since = day_idx - spike_day
            if 0 <= days_since < SPIKE_DECAY_DAYS:
                # Exponential decay from spike
                decay = math.exp(-days_since / (SPIKE_DECAY_DAYS / 3))
                # Per-city jitter (±15%)
                city_jitter = 1.0 + random.uniform(-0.15, 0.15)
                spike_effect += magnitude * decay * city_jitter

        price = base + seasonal + walk + spike_effect

        # Ensure price stays reasonable
        price = max(base * 0.88, min(base * 1.15, price))

        records.append({
            "city": city,
            "state": state,
            "fuel_type": fuel_type,
            "price": Decimal(str(round(price, 2))),
            "recorded_date": current_date,
        })

    return records


def seed_database():
    """Create tables and populate with synthetic data. Idempotent."""
    print("🔧 Creating database tables...")
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        # Check if data already exists
        existing = db.query(FuelPrice).count()
        if existing > 0:
            print(f"✅ Database already seeded ({existing:,} price records). Skipping.")
            return

        num_days = (END_DATE - START_DATE).days + 1
        print(f"📊 Generating {num_days} days of prices for {len(CITY_DATA)} cities...")

        # Generate shared spike schedules per fuel type (national events)
        fuel_spikes = {ft: _generate_spike_schedule(num_days, SPIKE_COUNT) for ft in FuelType}

        # Generate price records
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

        # Bulk insert prices
        print(f"💾 Inserting {len(all_prices):,} price records...")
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
        print(f"✅ Seeding complete! {total:,} price records across {len(CITY_DATA)} cities.")

    except Exception as e:
        db.rollback()
        print(f"❌ Seeding failed: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
