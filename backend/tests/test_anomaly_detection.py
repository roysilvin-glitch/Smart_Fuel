"""Tests for anomaly detection service."""

import pytest
from datetime import date, timedelta
from decimal import Decimal

from app.models import FuelPrice, FuelType
from app.exceptions import InsufficientDataError


class TestAnomalyDetection:
    """Tests for GET /api/prices/anomalies and related service logic."""

    @pytest.fixture
    def anomaly_prices(self, db_session):
        """Seed 30 days of flat prices, with a massive spike on day 15."""
        prices = []
        today = date.today()
        base_price = 100.0

        for day_offset in range(30):
            d = today - timedelta(days=day_offset)
            price = base_price
            
            # Inject a 20% spike on days 14, 15, 16
            if 14 <= day_offset <= 16:
                price = base_price * 1.20
                
            prices.append(FuelPrice(
                city="Delhi",
                state="Delhi",
                fuel_type=FuelType.PETROL,
                price=Decimal(str(round(price, 2))),
                recorded_date=d,
                source="test",
                is_backfilled=False,
            ))

        db_session.add_all(prices)
        db_session.commit()
        return prices

    def test_detects_injected_spike(self, client, anomaly_prices):
        """Isolation forest + Z-score should flag the 20% spike."""
        response = client.get("/api/prices/anomalies?city=Delhi&fuel_type=petrol&window=30")
        assert response.status_code == 200
        data = response.json()
        
        # It should find anomalies
        assert isinstance(data, list)
        assert len(data) > 0
        
        # Check that the flagged anomalies correspond to the spiked dates
        today = date.today()
        spiked_dates = [
            (today - timedelta(days=14)).isoformat(),
            (today - timedelta(days=15)).isoformat(),
            (today - timedelta(days=16)).isoformat(),
        ]
        
        for anomaly in data:
            assert anomaly["date"] in spiked_dates
            assert anomaly["direction"] == "spike"
            assert float(anomaly["z_score"]) > 2.0  # Should have a high z-score

    def test_empty_result_for_normal_data(self, client, sample_prices):
        """Should return empty list when no anomalies exist in the flat sample data."""
        response = client.get("/api/prices/anomalies?city=Delhi&fuel_type=petrol&window=30")
        assert response.status_code == 200
        data = response.json()
        
        # The sample_prices fixture only has tiny variations (+/- 0.2), so no anomalies
        assert data == []

    def test_insufficient_data_anomaly(self, client):
        """Should return 422 if there is no data."""
        response = client.get("/api/prices/anomalies?city=Delhi&fuel_type=petrol")
        assert response.status_code == 422
