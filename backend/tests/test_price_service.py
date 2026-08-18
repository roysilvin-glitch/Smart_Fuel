"""Tests for price-related API endpoints and service logic."""

import pytest
from datetime import date, timedelta
from decimal import Decimal

from app.models import FuelPrice, FuelType


class TestGetCurrentPrices:
    """Tests for GET /api/prices/current."""

    def test_returns_latest_prices(self, client, sample_prices):
        """Should return prices for the most recent date."""
        response = client.get("/api/prices/current")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0
        # All prices should be from today
        today_str = date.today().isoformat()
        for record in data:
            assert record["recorded_date"] == today_str

    def test_filter_by_city(self, client, sample_prices):
        """Should filter results when city parameter is provided."""
        response = client.get("/api/prices/current?city=Delhi")
        assert response.status_code == 200
        data = response.json()
        for record in data:
            assert record["city"] == "Delhi"

    def test_filter_by_fuel_type(self, client, sample_prices):
        """Should filter by fuel type."""
        response = client.get("/api/prices/current?fuel_type=petrol")
        assert response.status_code == 200
        data = response.json()
        for record in data:
            assert record["fuel_type"] == "petrol"

    def test_empty_result_for_unknown_city(self, client, sample_prices):
        """Should return empty list for a city with no data."""
        response = client.get("/api/prices/current?city=NoSuchCity")
        assert response.status_code == 200
        data = response.json()
        assert data == []


class TestGetPriceHistory:
    """Tests for GET /api/prices/history."""

    def test_returns_history_data(self, client, sample_prices):
        """Should return historical price data."""
        response = client.get("/api/prices/history")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

    def test_date_range_filter(self, client, sample_prices):
        """Should filter by date range."""
        today = date.today()
        week_ago = today - timedelta(days=7)
        response = client.get(
            f"/api/prices/history?start_date={week_ago}&end_date={today}"
        )
        assert response.status_code == 200
        data = response.json()
        for record in data:
            record_date = date.fromisoformat(record["recorded_date"])
            assert week_ago <= record_date <= today

    def test_city_and_fuel_filter(self, client, sample_prices):
        """Should combine city and fuel_type filters."""
        response = client.get("/api/prices/history?city=Mumbai&fuel_type=diesel")
        assert response.status_code == 200
        data = response.json()
        for record in data:
            assert record["city"] == "Mumbai"
            assert record["fuel_type"] == "diesel"


class TestPriceComparison:
    """Tests for city comparison endpoint."""

    def test_cross_city_comparison(self, client, sample_prices):
        """Should return prices sorted for comparison."""
        response = client.get("/api/analytics/comparison?fuel_type=petrol")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        # Mumbai petrol should be more expensive than Delhi
        cities_prices = {r["city"]: float(r["price"]) for r in data}
        if "Mumbai" in cities_prices and "Delhi" in cities_prices:
            assert cities_prices["Mumbai"] > cities_prices["Delhi"]


class TestPriceDataIntegrity:
    """Tests for data integrity of price records."""

    def test_price_within_valid_range(self, db_session, sample_prices):
        """All prices should be within the expected range."""
        prices = db_session.query(FuelPrice).all()
        for p in prices:
            assert 60 <= float(p.price) <= 200, f"Price {p.price} out of range for {p.city}"

    def test_no_duplicate_city_date_fuel(self, db_session, sample_prices):
        """Should have no duplicate city+date+fuel_type combos."""
        prices = db_session.query(FuelPrice).all()
        seen = set()
        for p in prices:
            key = (p.city, p.recorded_date, p.fuel_type)
            assert key not in seen, f"Duplicate found: {key}"
            seen.add(key)

    def test_source_field_populated(self, db_session, sample_prices):
        """All records should have a source."""
        prices = db_session.query(FuelPrice).all()
        for p in prices:
            assert p.source is not None
            assert p.source != ""
