"""
Script to backfill synthetic historical fuel prices for ML model testing.
Generates realistic price movements over the last 90 days for all cities.
"""

import sys
import os
import random
import argparse
from datetime import date, timedelta
from decimal import Decimal

# Add backend dir to path so we can import app modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models import FuelPrice, FuelType
from app.utils.geo import CITY_DATA

def generate_random_walk(start_price: float, days: int, volatility: float = 0.5, drift: float = 0.05) -> list[float]:
    """Generate a random walk time series for prices."""
    prices = [start_price]
    current_price = start_price
    for _ in range(1, days):
        # Add random normal noise + slight upward drift
        change = random.gauss(drift, volatility)
        current_price += change
        # Keep prices sane
        current_price = max(60.0, min(current_price, 150.0))
        prices.append(round(current_price, 2))
    return prices

def backfill(days: int = 90, confirm: bool = False):
    if not confirm:
        print("Warning: This will generate synthetic historical data.")
        print(f"It will generate {days} days of data for all cities.")
        print("Run with --confirm to proceed.")
        return

    db: Session = SessionLocal()
    today = date.today()
    start_date = today - timedelta(days=days)

    print(f"Backfilling {days} days of data starting from {start_date}...")

    # Base prices for a realistic starting point
    base_prices = {
        FuelType.PETROL: 96.50,
        FuelType.DIESEL: 89.20,
        FuelType.CNG: 75.00
    }

    total_inserted = 0

    try:
        for city_name, city_info in CITY_DATA.items():
            print(f"Processing {city_name}...")
            
            for fuel_type in [FuelType.PETROL, FuelType.DIESEL, FuelType.CNG]:
                # Fetch all existing dates for this city and fuel type
                existing_records = db.query(FuelPrice.recorded_date).filter(
                    FuelPrice.city == city_name,
                    FuelPrice.fuel_type == fuel_type,
                    FuelPrice.recorded_date >= start_date
                ).all()
                existing_dates = {r[0] for r in existing_records}
                
                # Add regional variance
                regional_variance = random.uniform(-5.0, 5.0)
                city_start_price = base_prices[fuel_type] + regional_variance
                
                prices = generate_random_walk(city_start_price, days)
                
                records = []
                for i in range(days):
                    record_date = start_date + timedelta(days=i)
                    
                    if record_date not in existing_dates:
                        records.append({
                            "city": city_name,
                            "state": city_info["state"],
                            "fuel_type": fuel_type,
                            "price": Decimal(str(prices[i])),
                            "recorded_date": record_date,
                            "source": "synthetic_backfill",
                            "is_backfilled": True
                        })
                
                if records:
                    db.bulk_insert_mappings(FuelPrice, records)
                    total_inserted += len(records)
                    
        db.commit()
        print(f"Successfully inserted {total_inserted} historical price records.")

    except Exception as e:
        db.rollback()
        print(f"Error during backfill: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Backfill historical data")
    parser.add_argument("--days", type=int, default=90, help="Number of days to backfill")
    parser.add_argument("--confirm", action="store_true", help="Confirm execution")
    args = parser.parse_args()
    
    backfill(args.days, args.confirm)
