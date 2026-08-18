"""Tests for the data ingestion pipeline."""

import pytest
from datetime import date
from unittest.mock import patch, MagicMock

from app.models import FuelPrice, SyncLog, FuelType, SyncStatus
from app.services.data_ingestion import (
    DataIngestionService,
    PriceRecord,
    RapidAPISource,
    IOCLScraperSource,
)
from app.exceptions import DataSourceUnavailableError


@pytest.fixture
def mock_valid_records():
    today = date.today()
    return [
        PriceRecord(city="Delhi", state="Delhi", fuel_type=FuelType.PETROL, price=95.0, recorded_date=today, source="Mock"),
        PriceRecord(city="Mumbai", state="Maharashtra", fuel_type=FuelType.DIESEL, price=90.0, recorded_date=today, source="Mock"),
    ]


class TestDataIngestionValidation:
    """Tests for the validation logic in the orchestrator."""

    def test_validation_rejects_nulls(self):
        service = DataIngestionService()
        records = [
            PriceRecord(city="", state="Delhi", fuel_type=FuelType.PETROL, price=95.0, recorded_date=date.today(), source="Mock"),
        ]
        valid = service._validate_records(records)
        assert len(valid) == 0

    def test_validation_rejects_out_of_range_prices(self):
        service = DataIngestionService()
        records = [
            PriceRecord(city="Delhi", state="Delhi", fuel_type=FuelType.PETROL, price=10.0, recorded_date=date.today(), source="Mock"),  # Too low
            PriceRecord(city="Delhi", state="Delhi", fuel_type=FuelType.PETROL, price=500.0, recorded_date=date.today(), source="Mock"), # Too high
        ]
        valid = service._validate_records(records)
        assert len(valid) == 0

    def test_deduplication(self, db_session, mock_valid_records):
        service = DataIngestionService()
        
        # Insert records first
        service._store_records(db_session, mock_valid_records)
        
        # Try to deduplicate the same records
        new_records = service._deduplicate(db_session, mock_valid_records)
        assert len(new_records) == 0  # All should be filtered out


class TestDataIngestionOrchestrator:
    """Tests for the daily sync orchestrator."""

    @patch.object(IOCLScraperSource, "fetch_prices")
    def test_successful_ingestion(self, mock_fetch, db_session, mock_valid_records):
        """Should fetch, validate, store, and log success."""
        mock_fetch.return_value = mock_valid_records
        
        service = DataIngestionService()
        # Override sources to only use our mocked one
        service.sources = [IOCLScraperSource()]
        
        # Run sync
        result = service.run_daily_sync()
        
        assert result["status"] == "success"
        assert result["records_inserted"] == 2
        
        # Check DB
        prices = db_session.query(FuelPrice).all()
        assert len(prices) == 2
        
        logs = db_session.query(SyncLog).all()
        assert len(logs) == 1
        assert logs[0].status == SyncStatus.SUCCESS

    @patch.object(IOCLScraperSource, "fetch_prices")
    def test_fallback_on_primary_failure(self, mock_fetch_primary, db_session, mock_valid_records):
        """Should fall back to RapidAPI if IOCL fails."""
        mock_fetch_primary.side_effect = DataSourceUnavailableError("IOCL down")
        
        # Need a mock RapidAPI source too
        mock_rapidapi = MagicMock(spec=RapidAPISource)
        mock_rapidapi.name = "RapidAPI"
        mock_rapidapi.fetch_prices.return_value = mock_valid_records
        
        service = DataIngestionService()
        service.sources = [IOCLScraperSource(), mock_rapidapi]
        
        result = service.run_daily_sync()
        
        assert result["status"] == "success"
        assert result["source"] == "RapidAPI"
        assert mock_rapidapi.fetch_prices.called

    @patch.object(IOCLScraperSource, "fetch_prices")
    def test_total_failure_logging(self, mock_fetch, db_session):
        """Should not crash on total failure, but log to sync_log."""
        mock_fetch.side_effect = Exception("Network error")
        
        service = DataIngestionService()
        service.sources = [IOCLScraperSource()]
        
        result = service.run_daily_sync()
        
        assert result["status"] == "failure"
        
        # Check DB for failure log
        logs = db_session.query(SyncLog).all()
        assert len(logs) == 1
        assert logs[0].status == SyncStatus.FAILURE
        assert "Network error" in logs[0].error_message
