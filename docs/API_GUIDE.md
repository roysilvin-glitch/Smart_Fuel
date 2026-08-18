# SmartFuel API Guide

> Base URL: `http://localhost:8000/api`
> Interactive docs: `http://localhost:8000/docs` (Swagger UI)

## Authentication

Most read endpoints are **public**. Admin endpoints require a JWT bearer token.

```
Authorization: Bearer <access_token>
```

Obtain tokens via `POST /api/auth/login`.

---

## Endpoints

### Prices

#### `GET /api/prices/current`
Get the latest recorded prices for all cities.

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `city` | string | No | Filter by city name |
| `state` | string | No | Filter by state |
| `fuel_type` | string | No | `petrol`, `diesel`, or `cng` |

**Response** `200 OK`
```json
[
  {
    "id": 1,
    "city": "Delhi",
    "state": "Delhi",
    "fuel_type": "petrol",
    "price": 94.72,
    "recorded_date": "2026-08-18"
  }
]
```

---

#### `GET /api/prices/history`
Get historical prices with date range filters.

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `city` | string | No | Filter by city |
| `state` | string | No | Filter by state |
| `fuel_type` | string | No | `petrol`, `diesel`, or `cng` |
| `start_date` | date | No | Start of range (YYYY-MM-DD) |
| `end_date` | date | No | End of range (YYYY-MM-DD) |
| `limit` | int | No | Max records (default 500, max 5000) |

**Response** `200 OK` — Same schema as `/current`, sorted by date descending.

---

#### `GET /api/prices/forecast`
Get 7–14 day price predictions for a city/fuel type.

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `city` | string | **Yes** | City to forecast |
| `fuel_type` | string | **Yes** | `petrol`, `diesel`, or `cng` |
| `days` | int | No | Days ahead (default 7, max 14) |

**Response** `200 OK`
```json
{
  "city": "Delhi",
  "fuel_type": "petrol",
  "model_used": "ARIMA",
  "mae": 0.4231,
  "rmse": 0.5892,
  "predictions": [
    {"date": "2026-08-19", "predicted_price": 94.85},
    {"date": "2026-08-20", "predicted_price": 94.91}
  ]
}
```

**Error** `422` — Insufficient historical data.
**Error** `503` — Forecast service unavailable.

---

#### `GET /api/prices/anomalies`
Detect price anomalies using Z-score and Isolation Forest.

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `city` | string | **Yes** | City to analyze |
| `fuel_type` | string | **Yes** | Fuel type |
| `window` | int | No | Rolling window in days (default 30) |

**Response** `200 OK`
```json
[
  {
    "city": "Mumbai",
    "fuel_type": "petrol",
    "date": "2026-08-10",
    "price": 107.50,
    "z_score": 3.82,
    "direction": "spike",
    "severity": "extreme"
  }
]
```

---

### Analytics

#### `GET /api/analytics/trends`
Aggregated daily price trends over a period.

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `fuel_type` | string | **Yes** | Fuel type |
| `days` | int | No | Lookback period (default 30) |
| `city` | string | No | Filter by city |
| `state` | string | No | Filter by state |

**Response** `200 OK`
```json
{
  "city": "Delhi",
  "state": null,
  "fuel_type": "petrol",
  "period_days": 30,
  "data": [
    {"date": "2026-07-20", "avg_price": 94.50, "min_price": 92.10, "max_price": 96.80}
  ]
}
```

---

#### `GET /api/analytics/comparison`
Cross-city price comparison for the latest date.

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `fuel_type` | string | **Yes** | Fuel type |

**Response** `200 OK`
```json
[
  {"city": "Delhi", "state": "Delhi", "price": 94.72, "recorded_date": "2026-08-18"},
  {"city": "Mumbai", "state": "Maharashtra", "price": 103.44, "recorded_date": "2026-08-18"}
]
```

---

#### `GET /api/analytics/vehicles`
List all supported vehicles.

**Response** `200 OK`
```json
[
  {"id": 1, "name": "Maruti Suzuki Swift (Petrol)", "fuel_type": "petrol", "avg_mileage_kmpl": 22.0}
]
```

---

#### `GET /api/analytics/cities`
List all supported cities with coordinates.

**Response** `200 OK`
```json
[
  {"id": 1, "city": "Ahmedabad", "state": "Gujarat", "latitude": 23.0225, "longitude": 72.5714}
]
```

---

### Trip Planning

#### `POST /api/trip/estimate`
Calculate fuel cost for a specific trip and vehicle.

**Request Body**
```json
{
  "origin": "Delhi",
  "destination": "Jaipur",
  "vehicle_id": 1,
  "fuel_type": "petrol"
}
```

**Response** `200 OK`
```json
{
  "origin": "Delhi",
  "destination": "Jaipur",
  "distance_km": 350.5,
  "vehicle_name": "Maruti Suzuki Swift (Petrol)",
  "fuel_type": "petrol",
  "mileage_kmpl": 22.0,
  "fuel_required_litres": 15.93,
  "price_per_litre": 94.72,
  "estimated_cost": 1508.89,
  "price_city": "Delhi"
}
```

---

#### `POST /api/trip/compare`
Compare trip costs across all fuel types.

**Request Body**
```json
{
  "origin": "Delhi",
  "destination": "Mumbai"
}
```

**Response** `200 OK`
```json
{
  "origin": "Delhi",
  "destination": "Mumbai",
  "distance_km": 1850.2,
  "comparisons": [
    {"fuel_type": "cng", "mileage_kmpl": 28.0, "fuel_required_litres": 66.08, "price_per_litre": 76.59, "estimated_cost": 5059.87, "vehicle_name": "Generic CNG Car"},
    {"fuel_type": "diesel", "mileage_kmpl": 20.0, "fuel_required_litres": 92.51, "price_per_litre": 87.62, "estimated_cost": 8105.10, "vehicle_name": "Generic Diesel Car"},
    {"fuel_type": "petrol", "mileage_kmpl": 18.0, "fuel_required_litres": 102.79, "price_per_litre": 94.72, "estimated_cost": 9736.33, "vehicle_name": "Generic Petrol Car"}
  ],
  "cheapest_fuel": "cng",
  "savings_vs_most_expensive": 4676.46
}
```

---

### Auth

#### `POST /api/auth/register`
Create a new user account.

**Request Body**
```json
{"email": "user@example.com", "password": "securepassword123"}
```

**Response** `201 Created`
```json
{"id": 1, "email": "user@example.com", "role": "user"}
```

---

#### `POST /api/auth/login`
Authenticate and receive tokens.

**Request Body**
```json
{"email": "user@example.com", "password": "securepassword123"}
```

**Response** `200 OK`
```json
{"access_token": "eyJ...", "refresh_token": "eyJ...", "token_type": "bearer"}
```

---

#### `POST /api/auth/refresh`
Exchange a refresh token for a new access token.

**Request Body**
```json
{"refresh_token": "eyJ..."}
```

---

#### `GET /api/auth/me` 🔒
Get current user info. Requires authentication.

---

### Admin 🔒

#### `POST /api/admin/sync`
Trigger a manual data sync. Admin only.

#### `GET /api/admin/sync-logs`
View sync log history. Admin only.

---

## Error Responses

All errors return a consistent JSON format:

```json
{
  "detail": "Human-readable error message"
}
```

| Status | Meaning |
|--------|---------|
| `400` | Bad request (invalid fuel type, malformed input) |
| `401` | Authentication required or token expired |
| `403` | Insufficient permissions (not admin) |
| `404` | Resource not found (unknown city) |
| `422` | Validation error (field-level details provided) |
| `429` | Rate limit exceeded |
| `500` | Internal server error |
| `503` | Service temporarily unavailable (data source down) |

## Rate Limiting

Public endpoints: 60 requests/minute per IP.
Authenticated endpoints: 120 requests/minute per user.
Admin endpoints: No rate limit.
