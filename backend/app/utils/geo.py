"""
Geographic utilities: Haversine distance and Indian city coordinates.
"""

import math
from typing import Optional


# ── Indian City Coordinates (lat, lon) ─────────────────────────
# Covers 22 major cities across India for comprehensive coverage
CITY_DATA = {
    "Delhi":                {"state": "Delhi",              "lat": 28.6139, "lon": 77.2090},
    "Mumbai":               {"state": "Maharashtra",        "lat": 19.0760, "lon": 72.8777},
    "Chennai":              {"state": "Tamil Nadu",         "lat": 13.0827, "lon": 80.2707},
    "Kolkata":              {"state": "West Bengal",        "lat": 22.5726, "lon": 88.3639},
    "Bangalore":            {"state": "Karnataka",          "lat": 12.9716, "lon": 77.5946},
    "Hyderabad":            {"state": "Telangana",          "lat": 17.3850, "lon": 78.4867},
    "Ahmedabad":            {"state": "Gujarat",            "lat": 23.0225, "lon": 72.5714},
    "Pune":                 {"state": "Maharashtra",        "lat": 18.5204, "lon": 73.8567},
    "Jaipur":               {"state": "Rajasthan",          "lat": 26.9124, "lon": 75.7873},
    "Lucknow":              {"state": "Uttar Pradesh",      "lat": 26.8467, "lon": 80.9462},
    "Chandigarh":           {"state": "Chandigarh",         "lat": 30.7333, "lon": 76.7794},
    "Bhopal":               {"state": "Madhya Pradesh",     "lat": 23.2599, "lon": 77.4126},
    "Patna":                {"state": "Bihar",              "lat": 25.6093, "lon": 85.1376},
    "Bhubaneswar":          {"state": "Odisha",             "lat": 20.2961, "lon": 85.8245},
    "Thiruvananthapuram":   {"state": "Kerala",             "lat": 8.5241,  "lon": 76.9366},
    "Guwahati":             {"state": "Assam",              "lat": 26.1445, "lon": 91.7362},
    "Dehradun":             {"state": "Uttarakhand",        "lat": 30.3165, "lon": 78.0322},
    "Ranchi":               {"state": "Jharkhand",          "lat": 23.3441, "lon": 85.3096},
    "Raipur":               {"state": "Chhattisgarh",       "lat": 21.2514, "lon": 81.6296},
    "Visakhapatnam":        {"state": "Andhra Pradesh",     "lat": 17.6868, "lon": 83.2185},
    "Coimbatore":           {"state": "Tamil Nadu",         "lat": 11.0168, "lon": 76.9558},
    "Nagpur":               {"state": "Maharashtra",        "lat": 21.1458, "lon": 79.0882},
}

# State-level tax tiers affecting fuel prices
# Higher tier = higher state taxes = more expensive fuel
STATE_TAX_TIER = {
    "Maharashtra":      1.08,   # high VAT
    "Rajasthan":        1.07,
    "Madhya Pradesh":   1.06,
    "Telangana":        1.05,
    "Andhra Pradesh":   1.05,
    "Karnataka":        1.04,
    "Tamil Nadu":       1.04,
    "Kerala":           1.06,
    "West Bengal":      1.04,
    "Bihar":            1.05,
    "Jharkhand":        1.03,
    "Odisha":           1.03,
    "Chhattisgarh":     1.02,
    "Uttar Pradesh":    1.04,
    "Gujarat":          1.03,
    "Delhi":            1.00,   # low VAT (UT)
    "Chandigarh":       1.00,
    "Uttarakhand":      1.02,
    "Assam":            1.03,
}


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the great-circle distance between two points on Earth
    using the Haversine formula.

    Args:
        lat1, lon1: Coordinates of point 1 (degrees)
        lat2, lon2: Coordinates of point 2 (degrees)

    Returns:
        Distance in kilometers
    """
    R = 6371.0  # Earth's radius in km

    lat1_r, lat2_r = math.radians(lat1), math.radians(lat2)
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)

    a = (math.sin(dlat / 2) ** 2 +
         math.cos(lat1_r) * math.cos(lat2_r) * math.sin(dlon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R * c


def get_distance_between_cities(origin: str, destination: str) -> Optional[float]:
    """
    Get the straight-line distance between two Indian cities.
    Applies a 1.3x road factor to approximate driving distance.

    Returns:
        Approximate driving distance in km, or None if cities not found.
    """
    ROAD_FACTOR = 1.3  # roads are ~30% longer than straight-line

    o = CITY_DATA.get(origin)
    d = CITY_DATA.get(destination)
    if not o or not d:
        return None

    straight_line = haversine_distance(o["lat"], o["lon"], d["lat"], d["lon"])
    return round(straight_line * ROAD_FACTOR, 1)


def get_city_state(city: str) -> Optional[str]:
    """Get the state for a given city."""
    data = CITY_DATA.get(city)
    return data["state"] if data else None


def get_tax_multiplier(state: str) -> float:
    """Get the tax tier multiplier for a state."""
    return STATE_TAX_TIER.get(state, 1.03)
