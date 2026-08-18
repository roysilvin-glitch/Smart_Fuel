"""Tests for the trip calculator service."""

import pytest
from app.models import FuelType


class TestTripCalculator:
    """Tests for POST /api/trip/estimate and /api/trip/compare."""

    def test_haversine_distance_calculation(self, client, sample_cities, sample_prices):
        """Should calculate correct great-circle distance + road factor between cities."""
        payload = {
            "origin": "Delhi",
            "destination": "Mumbai",
            "fuel_type": "petrol",
            "vehicle_id": 1
        }
        response = client.post("/api/trip/estimate", json=payload)
        assert response.status_code == 200
        data = response.json()
        
        # Delhi to Mumbai straight line is ~1148 km. With 1.3 road factor = ~1492 km
        distance = data["distance_km"]
        assert 1400 <= distance <= 1600
        
    def test_haversine_same_point(self, client, sample_cities, sample_prices):
        """Distance between the same city should be 0."""
        payload = {
            "origin": "Delhi",
            "destination": "Delhi",
            "fuel_type": "petrol",
            "vehicle_id": 1
        }
        response = client.post("/api/trip/estimate", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["distance_km"] == 0.0
        assert data["estimated_cost"] == 0.0

    def test_trip_cost_math(self, client, sample_cities, sample_prices, sample_vehicles):
        """Should correctly calculate: (distance / mileage) * price."""
        payload = {
            "origin": "Delhi",
            "destination": "Mumbai",
            "fuel_type": "petrol",
            "vehicle_id": 1  # Test Swift (Petrol) - 22.0 kmpl
        }
        response = client.post("/api/trip/estimate", json=payload)
        assert response.status_code == 200
        data = response.json()
        
        distance = data["distance_km"]
        mileage = 22.0
        expected_litres = distance / mileage
        
        # Verify litres
        assert abs(data["fuel_required_litres"] - expected_litres) < 0.1
        
        # Verify cost
        price = data["price_per_litre"]
        expected_cost = expected_litres * price
        assert abs(data["estimated_cost"] - expected_cost) < 1.0

    def test_trip_unknown_city(self, client, sample_cities):
        """Should return 422/404 for unknown city."""
        payload = {
            "origin": "Delhi",
            "destination": "UnknownCity",
            "fuel_type": "petrol",
            "vehicle_id": 1
        }
        response = client.post("/api/trip/estimate", json=payload)
        assert response.status_code in (422, 404)

    def test_trip_comparison(self, client, sample_cities, sample_prices, sample_vehicles):
        """Should compare trip costs across all fuel types."""
        payload = {
            "origin": "Delhi",
            "destination": "Mumbai"
        }
        response = client.post("/api/trip/compare", json=payload)
        assert response.status_code == 200
        data = response.json()
        
        assert "distance_km" in data
        assert "comparisons" in data
        assert isinstance(data["comparisons"], list)
        assert len(data["comparisons"]) > 0
        
        # Should identify the cheapest fuel
        assert "cheapest_fuel" in data
        assert "savings_vs_most_expensive" in data
