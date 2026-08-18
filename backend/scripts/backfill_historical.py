"""
One-time historical backfill script.

Fetches whatever historical price data the configured source actually offers
and labels it is_backfilled=True. Does NOT fabricate any data.

Safe to re-run — skips existing date+city+fuel_type combinations.

Usage:
    cd backend
    python -m scripts.backfill_historical
"""

import logging
import sys
import time
from datetime import date, datetime, timezone
from decimal import Decimal

from app.database import SessionLocal, Base, engine
from app.models import FuelPrice, FuelType, SyncLog, SyncStatus
from app.utils.geo import CITY_DATA
from app.services.data_ingestion import (
    DataIngestionService,
    PriceRecord,
    IOCLScraperSource,
    RapidAPISource,
)
from app.config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def backfill():
    """
    Fetch and store whatever historical data sources actually provide.

    Most free sources only provide today's prices. If a source offers
    multi-day history, we'll ingest all available dates. All records
    are tagged is_backfilled=True.
    """
    logger.info("=" * 60)
    logger.info("SmartFuel Historical Backfill")
    logger.info("=" * 60)

    # Ensure tables exist
    logger.info("Ensuring database tables exist...")
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    start_time = time.time()
    total_fetched = 0
    total_inserted = 0
    errors = []

    try:
        service = DataIngestionService()

        for source in service.sources:
            source_name = source.name
            logger.info(f"\n--- Attempting backfill from {source_name} ---")

            try:
                raw_records = source.fetch_prices()
                logger.info(f"Fetched {len(raw_records)} records from {source_name}.")
                total_fetched += len(raw_records)

                # Validate records
                valid_records = service._validate_records(raw_records)
                logger.info(f"{len(valid_records)} records passed validation.")

                # Mark as backfilled and insert
                inserted_count = 0
                skipped_count = 0

                for record in valid_records:
                    # Check for existing record
                    exists = db.query(FuelPrice).filter(
                        FuelPrice.city == record.city,
                        FuelPrice.fuel_type == record.fuel_type,
                        FuelPrice.recorded_date == record.recorded_date,
                    ).first()

                    if exists:
                        skipped_count += 1
                        continue

                    price_entry = FuelPrice(
                        city=record.city,
                        state=record.state,
                        fuel_type=record.fuel_type,
                        price=Decimal(str(round(record.price, 2))),
                        recorded_date=record.recorded_date,
                        source=record.source,
                        fetched_at=datetime.now(timezone.utc),
                        is_backfilled=True,
                    )
                    db.add(price_entry)
                    inserted_count += 1

                db.commit()
                total_inserted += inserted_count
                logger.info(
                    f"Backfill from {source_name}: "
                    f"{inserted_count} inserted, {skipped_count} skipped (already exist)."
                )

                # If we got data from this source, don't try the fallback
                if inserted_count > 0 or skipped_count > 0:
                    break

            except Exception as e:
                logger.error(f"Backfill from {source_name} failed: {e}")
                errors.append(f"{source_name}: {e}")
                continue

        # Also seed reference data (vehicles, city coordinates) if missing
        _seed_reference_data(db)

        # Log the sync
        duration_ms = int((time.time() - start_time) * 1000)
        status = SyncStatus.SUCCESS if total_inserted > 0 else (
            SyncStatus.PARTIAL if total_fetched > 0 else SyncStatus.FAILURE
        )
        log_entry = SyncLog(
            status=status,
            source="backfill",
            records_fetched=total_fetched,
            records_inserted=total_inserted,
            duration_ms=duration_ms,
            completed_at=datetime.now(timezone.utc),
            error_message="; ".join(errors) if errors else None,
        )
        db.add(log_entry)
        db.commit()

        # Summary
        logger.info("\n" + "=" * 60)
        logger.info("BACKFILL SUMMARY")
        logger.info("=" * 60)
        logger.info(f"Total fetched:  {total_fetched}")
        logger.info(f"Total inserted: {total_inserted}")
        logger.info(f"Duration:       {duration_ms}ms")
        logger.info(f"Status:         {status.value}")

        if errors:
            logger.warning(f"Errors:         {'; '.join(errors)}")

        # Report date range of actual data
        earliest = db.query(FuelPrice.recorded_date).order_by(
            FuelPrice.recorded_date.asc()
        ).first()
        latest = db.query(FuelPrice.recorded_date).order_by(
            FuelPrice.recorded_date.desc()
        ).first()

        if earliest and latest:
            logger.info(f"Data range:     {earliest[0]} to {latest[0]}")
            days = (latest[0] - earliest[0]).days + 1
            logger.info(f"Coverage:       {days} day(s) of real data")
        else:
            logger.warning("No price data in database after backfill.")

        logger.info("=" * 60)

    except Exception as e:
        db.rollback()
        logger.critical(f"Backfill failed with unexpected error: {e}", exc_info=True)
        sys.exit(1)
    finally:
        db.close()


def _seed_reference_data(db):
    """Seed vehicles and city coordinates if not already present."""
    from app.models import Vehicle, CityCoordinate

    # Check if vehicles exist
    vehicle_count = db.query(Vehicle).count()
    if vehicle_count == 0:
        logger.info("Seeding vehicle reference data...")
        vehicles = [
            # Petrol vehicles
            {"name": "Maruti Suzuki Swift (Petrol)", "fuel_type": FuelType.PETROL, "avg_mileage_kmpl": 22.0},
            {"name": "Hyundai i20 (Petrol)", "fuel_type": FuelType.PETROL, "avg_mileage_kmpl": 20.0},
            {"name": "Tata Nexon (Petrol)", "fuel_type": FuelType.PETROL, "avg_mileage_kmpl": 17.4},
            {"name": "Honda City (Petrol)", "fuel_type": FuelType.PETROL, "avg_mileage_kmpl": 18.4},
            {"name": "Maruti Suzuki Baleno (Petrol)", "fuel_type": FuelType.PETROL, "avg_mileage_kmpl": 22.9},
            # Diesel vehicles
            {"name": "Tata Nexon (Diesel)", "fuel_type": FuelType.DIESEL, "avg_mileage_kmpl": 24.0},
            {"name": "Hyundai Creta (Diesel)", "fuel_type": FuelType.DIESEL, "avg_mileage_kmpl": 21.4},
            {"name": "Mahindra XUV700 (Diesel)", "fuel_type": FuelType.DIESEL, "avg_mileage_kmpl": 18.0},
            {"name": "Toyota Innova Crysta (Diesel)", "fuel_type": FuelType.DIESEL, "avg_mileage_kmpl": 16.0},
            {"name": "Kia Seltos (Diesel)", "fuel_type": FuelType.DIESEL, "avg_mileage_kmpl": 20.8},
            # CNG vehicles
            {"name": "Maruti Suzuki WagonR (CNG)", "fuel_type": FuelType.CNG, "avg_mileage_kmpl": 34.0},
            {"name": "Maruti Suzuki Alto K10 (CNG)", "fuel_type": FuelType.CNG, "avg_mileage_kmpl": 33.8},
            {"name": "Hyundai Aura (CNG)", "fuel_type": FuelType.CNG, "avg_mileage_kmpl": 30.1},
            {"name": "Tata Tiago (CNG)", "fuel_type": FuelType.CNG, "avg_mileage_kmpl": 28.0},
            {"name": "Maruti Suzuki Ertiga (CNG)", "fuel_type": FuelType.CNG, "avg_mileage_kmpl": 26.1},
        ]
        for v in vehicles:
            db.add(Vehicle(**v))
        logger.info(f"  Inserted {len(vehicles)} vehicles.")
    else:
        logger.info(f"Vehicles already exist ({vehicle_count} records). Skipping.")

    # Check if city coordinates exist
    coord_count = db.query(CityCoordinate).count()
    if coord_count == 0:
        logger.info("Seeding city coordinate reference data...")
        for city, info in CITY_DATA.items():
            db.add(CityCoordinate(
                city=city,
                state=info["state"],
                latitude=info["lat"],
                longitude=info["lon"],
            ))
        logger.info(f"  Inserted {len(CITY_DATA)} city coordinates.")
    else:
        logger.info(f"City coordinates already exist ({coord_count} records). Skipping.")

    db.commit()


if __name__ == "__main__":
    backfill()
