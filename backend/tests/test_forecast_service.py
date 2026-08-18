"""Tests for the machine learning forecasting service."""

import pytest
from datetime import date, timedelta
from decimal import Decimal

from app.models import FuelType
from app.exceptions import InsufficientDataError, InvalidCityError


class TestForecastService:
    """Tests for GET /api/prices/forecast and related service logic."""

    def test_forecast_runs_end_to_end(self, client, sample_prices_90_days):
        """Should successfully generate a forecast for a city with sufficient data."""
        response = client.get("/api/prices/forecast?city=Delhi&fuel_type=petrol&days=7")
        assert response.status_code == 200
        data = response.json()
        
        # Verify schema
        assert data["city"] == "Delhi"
        assert data["fuel_type"] == "petrol"
        assert "model_used" in data
        assert "mae" in data
        assert "rmse" in data
        
        # Verify predictions
        assert len(data["predictions"]) == 7
        assert "date" in data["predictions"][0]
        assert "predicted_price" in data["predictions"][0]
        
        # Predictions should be positive floats
        for pred in data["predictions"]:
            assert isinstance(pred["predicted_price"], float)
            assert pred["predicted_price"] > 0

    def test_forecast_insufficient_data(self, client, sample_prices):
        """Should return 422 if there isn't enough historical data (need ~60 days, sample_prices only has 30)."""
        response = client.get("/api/prices/forecast?city=Delhi&fuel_type=petrol")
        assert response.status_code == 422
        data = response.json()
        assert "Insufficient data" in data["detail"]

    def test_forecast_missing_city(self, client, sample_prices_90_days):
        """Should return 404 for an unknown city."""
        response = client.get("/api/prices/forecast?city=UnknownCity&fuel_type=petrol")
        assert response.status_code == 404

    def test_forecast_reports_actual_accuracy(self, client, sample_prices_90_days):
        """
        The forecast service should compute and report real accuracy metrics (MAE/RMSE) 
        based on the holdout set, rather than returning hardcoded fabricated numbers.
        """
        response = client.get("/api/prices/forecast?city=Mumbai&fuel_type=diesel&days=3")
        assert response.status_code == 200
        data = response.json()
        
        mae = data["mae"]
        rmse = data["rmse"]
        
        # Metrics should be real floats
        assert isinstance(mae, float)
        assert isinstance(rmse, float)
        # RMSE is mathematically >= MAE
        assert rmse >= mae
        # Neither should be exactly zero unless the data is perfectly flat (which sample_prices_90_days is not)
        assert mae > 0.0
