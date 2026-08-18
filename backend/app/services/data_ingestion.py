"""
Data ingestion service for fetching real fuel prices.

Uses an adapter pattern so data sources can be swapped without changing
the orchestration logic. Primary: IOCL website scraper. Fallback: RapidAPI.

All sync attempts are logged to the sync_log table.
"""

import abc
import logging
import time
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Optional

import httpx
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log,
)

from app.config import settings
from app.database import SessionLocal
from app.cache import cache
from app.exceptions import DataSourceUnavailableError
from app.models import FuelPrice, FuelType, SyncLog, SyncStatus
from app.utils.geo import CITY_DATA

logger = logging.getLogger(__name__)

# ── Price Validation Constants ────────────────────────────────
MIN_PRICE = 60.0
MAX_PRICE = 200.0
VALID_FUEL_TYPES = {FuelType.PETROL, FuelType.DIESEL, FuelType.CNG}

# ── City name mapping (handle variant spellings from sources) ─
# Maps source-reported names to our canonical city names
CITY_NAME_ALIASES = {
    "bengaluru": "Bangalore",
    "bangalore": "Bangalore",
    "new delhi": "Delhi",
    "delhi": "Delhi",
    "mumbai": "Mumbai",
    "chennai": "Chennai",
    "kolkata": "Kolkata",
    "hyderabad": "Hyderabad",
    "ahmedabad": "Ahmedabad",
    "pune": "Pune",
    "jaipur": "Jaipur",
    "lucknow": "Lucknow",
    "chandigarh": "Chandigarh",
    "bhopal": "Bhopal",
    "patna": "Patna",
    "bhubaneswar": "Bhubaneswar",
    "thiruvananthapuram": "Thiruvananthapuram",
    "trivandrum": "Thiruvananthapuram",
    "guwahati": "Guwahati",
    "dehradun": "Dehradun",
    "ranchi": "Ranchi",
    "raipur": "Raipur",
    "visakhapatnam": "Visakhapatnam",
    "vizag": "Visakhapatnam",
    "coimbatore": "Coimbatore",
    "nagpur": "Nagpur",
}


def normalize_city_name(raw_name: str) -> Optional[str]:
    """Map a source-reported city name to our canonical city name."""
    if not raw_name:
        return None
    cleaned = raw_name.strip()
    # Exact match first
    if cleaned in CITY_DATA:
        return cleaned
    # Case-insensitive alias lookup
    return CITY_NAME_ALIASES.get(cleaned.lower())


def validate_price(price: float) -> bool:
    """Check that a price is within the sane range."""
    return MIN_PRICE <= price <= MAX_PRICE


# ── Price Record Schema ───────────────────────────────────────

class PriceRecord:
    """Normalized price record from any source."""

    def __init__(
        self,
        city: str,
        state: str,
        fuel_type: FuelType,
        price: float,
        recorded_date: date,
        source: str,
    ):
        self.city = city
        self.state = state
        self.fuel_type = fuel_type
        self.price = price
        self.recorded_date = recorded_date
        self.source = source

    def is_valid(self) -> bool:
        """Validate the record."""
        if not self.city or not self.state:
            return False
        if self.fuel_type not in VALID_FUEL_TYPES:
            return False
        if not validate_price(self.price):
            return False
        if not self.recorded_date:
            return False
        return True

    def to_dict(self) -> dict:
        return {
            "city": self.city,
            "state": self.state,
            "fuel_type": self.fuel_type,
            "price": Decimal(str(round(self.price, 2))),
            "recorded_date": self.recorded_date,
            "source": self.source,
            "fetched_at": datetime.now(timezone.utc),
            "is_backfilled": False,
        }


# ── Abstract Data Source ──────────────────────────────────────

class FuelPriceSource(abc.ABC):
    """Abstract base class for fuel price data sources."""

    @property
    @abc.abstractmethod
    def name(self) -> str:
        """Human-readable name of this data source."""
        ...

    @abc.abstractmethod
    def fetch_prices(self) -> list[PriceRecord]:
        """Fetch current fuel prices for all supported cities.

        Returns a list of PriceRecord objects. May raise exceptions on
        network/parsing failures — the orchestrator handles retries.
        """
        ...


# ── IOCL Scraper Source ───────────────────────────────────────

class IOCLScraperSource(FuelPriceSource):
    """
    Scrapes fuel prices from the IOCL public website.

    IOCL publishes daily petrol/diesel prices on their website. This adapter
    fetches the page and parses the price table. CNG is not available from
    this source (CNG is distributed by city gas companies, not OMCs).
    """

    BASE_URL = "https://www.iocl.com/petrol-diesel-price"

    @property
    def name(self) -> str:
        return "IOCL"

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        retry=retry_if_exception_type((httpx.HTTPError, httpx.TimeoutException)),
        before_sleep=before_sleep_log(logger, logging.WARNING),
    )
    def _fetch_page(self) -> str:
        """Fetch the IOCL price page HTML with retries."""
        with httpx.Client(timeout=30.0, follow_redirects=True) as client:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.5",
            }
            resp = client.get(self.BASE_URL, headers=headers)
            resp.raise_for_status()
            return resp.text

    def fetch_prices(self) -> list[PriceRecord]:
        """Parse fuel prices from the IOCL webpage."""
        records = []
        try:
            html = self._fetch_page()
            soup = BeautifulSoup(html, "lxml")
            today = date.today()

            # IOCL's price page renders data in a table.
            # We look for table rows containing city names and prices.
            tables = soup.find_all("table")
            for table in tables:
                rows = table.find_all("tr")
                for row in rows:
                    cells = row.find_all("td")
                    if len(cells) < 3:
                        continue

                    raw_city = cells[0].get_text(strip=True)
                    canonical_city = normalize_city_name(raw_city)
                    if not canonical_city:
                        continue

                    city_info = CITY_DATA.get(canonical_city)
                    if not city_info:
                        continue

                    # Try to parse petrol and diesel prices from columns
                    try:
                        petrol_text = cells[1].get_text(strip=True).replace("₹", "").replace(",", "").strip()
                        petrol_price = float(petrol_text)
                        records.append(PriceRecord(
                            city=canonical_city,
                            state=city_info["state"],
                            fuel_type=FuelType.PETROL,
                            price=petrol_price,
                            recorded_date=today,
                            source="IOCL",
                        ))
                    except (ValueError, IndexError):
                        pass

                    try:
                        diesel_text = cells[2].get_text(strip=True).replace("₹", "").replace(",", "").strip()
                        diesel_price = float(diesel_text)
                        records.append(PriceRecord(
                            city=canonical_city,
                            state=city_info["state"],
                            fuel_type=FuelType.DIESEL,
                            price=diesel_price,
                            recorded_date=today,
                            source="IOCL",
                        ))
                    except (ValueError, IndexError):
                        pass

        except Exception as e:
            logger.error(f"IOCL scraping failed: {e}")
            raise

        if not records:
            raise DataSourceUnavailableError("IOCL page parsed but no valid price data found.")

        return records


# ── RapidAPI Source ────────────────────────────────────────────

class RapidAPISource(FuelPriceSource):
    """
    Fetches fuel prices from a RapidAPI provider.

    Requires FUEL_API_KEY to be set in environment. Uses a documented
    third-party aggregator that provides city-wise daily fuel prices.
    """

    BASE_URL = "https://daily-petrol-diesel-lpg-cng-fuel-prices-in-india.p.rapidapi.com"

    @property
    def name(self) -> str:
        return "RapidAPI"

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        retry=retry_if_exception_type((httpx.HTTPError, httpx.TimeoutException)),
        before_sleep=before_sleep_log(logger, logging.WARNING),
    )
    def _fetch_data(self, city: str) -> dict:
        """Fetch price data for a specific city from RapidAPI."""
        if not settings.fuel_api_key:
            raise DataSourceUnavailableError("FUEL_API_KEY not configured for RapidAPI source.")

        with httpx.Client(timeout=15.0) as client:
            headers = {
                "X-RapidAPI-Key": settings.fuel_api_key,
                "X-RapidAPI-Host": settings.fuel_api_host,
            }
            resp = client.get(
                f"{self.BASE_URL}/v1/fuel-prices/today/city/{city.lower()}",
                headers=headers,
            )
            resp.raise_for_status()
            return resp.json()

    def fetch_prices(self) -> list[PriceRecord]:
        """Fetch prices for all supported cities from RapidAPI."""
        records = []
        today = date.today()

        for city_name, city_info in CITY_DATA.items():
            try:
                data = self._fetch_data(city_name)

                # Parse the response — exact structure depends on API provider
                # Most providers return something like:
                # {"city": "Delhi", "petrol": "94.72", "diesel": "87.62", ...}
                fuel_prices = data if isinstance(data, dict) else {}

                # Try multiple common response formats
                for fuel_key, fuel_type in [
                    ("petrol", FuelType.PETROL),
                    ("diesel", FuelType.DIESEL),
                    ("cng", FuelType.CNG),
                ]:
                    price_val = fuel_prices.get(fuel_key) or fuel_prices.get(fuel_key.capitalize())
                    if price_val:
                        try:
                            price = float(str(price_val).replace("₹", "").replace(",", "").strip())
                            records.append(PriceRecord(
                                city=city_name,
                                state=city_info["state"],
                                fuel_type=fuel_type,
                                price=price,
                                recorded_date=today,
                                source="RapidAPI",
                            ))
                        except (ValueError, TypeError):
                            logger.warning(f"Could not parse {fuel_key} price for {city_name}: {price_val}")

            except Exception as e:
                logger.warning(f"RapidAPI fetch failed for {city_name}: {e}")
                continue

        if not records:
            raise DataSourceUnavailableError("RapidAPI returned no valid price data.")

        return records


# ── Data Ingestion Orchestrator ───────────────────────────────

class DataIngestionService:
    """
    Orchestrates the daily data ingestion pipeline.

    Tries the primary source first, falls back to secondary. Validates data,
    deduplicates, stores to DB, and logs every sync attempt.
    """

    def __init__(self):
        self.sources: list[FuelPriceSource] = [IOCLScraperSource()]
        # Add RapidAPI as fallback if API key is configured
        if settings.fuel_api_key:
            self.sources.append(RapidAPISource())

    def _validate_records(self, records: list[PriceRecord]) -> list[PriceRecord]:
        """Filter out invalid records and log rejections."""
        valid = []
        rejected = 0
        for r in records:
            if r.is_valid():
                valid.append(r)
            else:
                rejected += 1
                logger.warning(
                    f"Rejected invalid record: city={r.city}, fuel={r.fuel_type}, "
                    f"price={r.price}, date={r.recorded_date}"
                )
        if rejected:
            logger.info(f"Validation: {len(valid)} valid, {rejected} rejected out of {len(records)} total.")
        return valid

    def _deduplicate(self, db: Session, records: list[PriceRecord]) -> list[PriceRecord]:
        """Remove records that already exist in the database."""
        new_records = []
        for r in records:
            exists = db.query(FuelPrice).filter(
                FuelPrice.city == r.city,
                FuelPrice.fuel_type == r.fuel_type,
                FuelPrice.recorded_date == r.recorded_date,
            ).first()
            if not exists:
                new_records.append(r)
        return new_records

    def _store_records(self, db: Session, records: list[PriceRecord]) -> int:
        """Bulk insert validated, deduplicated records."""
        if not records:
            return 0
        mappings = [r.to_dict() for r in records]
        db.bulk_insert_mappings(FuelPrice, mappings)
        db.commit()
        return len(mappings)

    def _log_sync(
        self,
        db: Session,
        status: SyncStatus,
        source: str,
        records_fetched: int,
        records_inserted: int,
        duration_ms: int,
        error_message: str | None = None,
    ) -> SyncLog:
        """Write a sync log entry."""
        log_entry = SyncLog(
            status=status,
            source=source,
            records_fetched=records_fetched,
            records_inserted=records_inserted,
            duration_ms=duration_ms,
            completed_at=datetime.now(timezone.utc),
            error_message=error_message,
        )
        db.add(log_entry)
        db.commit()
        return log_entry

    def run_daily_sync(self) -> dict:
        """
        Execute the daily price ingestion pipeline.

        Tries each configured source in order. On success, returns stats.
        On total failure, logs the error and falls back gracefully (no crash).
        """
        start_time = time.time()
        db = SessionLocal()
        last_error = None

        try:
            for source in self.sources:
                source_name = source.name
                try:
                    logger.info(f"Attempting data fetch from {source_name}...")
                    raw_records = source.fetch_prices()
                    logger.info(f"Fetched {len(raw_records)} raw records from {source_name}.")

                    # Validate
                    valid_records = self._validate_records(raw_records)
                    if not valid_records:
                        logger.warning(f"No valid records from {source_name} after validation.")
                        continue

                    # Deduplicate
                    new_records = self._deduplicate(db, valid_records)
                    logger.info(f"{len(new_records)} new records after deduplication (from {len(valid_records)} valid).")

                    # Store
                    inserted = self._store_records(db, new_records)

                    duration_ms = int((time.time() - start_time) * 1000)
                    self._log_sync(
                        db,
                        status=SyncStatus.SUCCESS,
                        source=source_name,
                        records_fetched=len(raw_records),
                        records_inserted=inserted,
                        duration_ms=duration_ms,
                    )

                    if inserted > 0:
                        logger.info("New records inserted. Invalidating forecast cache...")
                        cache.clear_namespace("forecast:")

                    result = {
                        "status": "success",
                        "source": source_name,
                        "records_fetched": len(raw_records),
                        "records_inserted": inserted,
                        "duration_ms": duration_ms,
                    }
                    logger.info(f"Daily sync SUCCESS: {result}")
                    return result

                except Exception as e:
                    last_error = str(e)
                    logger.error(f"Source {source_name} failed: {e}")
                    continue

            # All sources failed
            duration_ms = int((time.time() - start_time) * 1000)
            self._log_sync(
                db,
                status=SyncStatus.FAILURE,
                source="all",
                records_fetched=0,
                records_inserted=0,
                duration_ms=duration_ms,
                error_message=f"All sources failed. Last error: {last_error}",
            )

            result = {
                "status": "failure",
                "source": "none",
                "records_fetched": 0,
                "records_inserted": 0,
                "duration_ms": duration_ms,
                "error": last_error,
            }
            logger.error(f"Daily sync FAILED: {result}")
            return result

        except Exception as e:
            logger.critical(f"Unexpected error in daily sync pipeline: {e}", exc_info=True)
            duration_ms = int((time.time() - start_time) * 1000)
            try:
                self._log_sync(
                    db,
                    status=SyncStatus.FAILURE,
                    source="system",
                    records_fetched=0,
                    records_inserted=0,
                    duration_ms=duration_ms,
                    error_message=f"System error: {e}",
                )
            except Exception:
                pass  # Don't let logging failure mask the original error
            return {
                "status": "failure",
                "error": str(e),
                "duration_ms": duration_ms,
            }
        finally:
            db.close()


# ── Module-level convenience ──────────────────────────────────

def run_ingestion() -> dict:
    """Convenience function for running the ingestion pipeline."""
    service = DataIngestionService()
    return service.run_daily_sync()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    result = run_ingestion()
    print(f"\nIngestion result: {result}")
