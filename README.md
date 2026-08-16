# SmartFuel: Price & Travel Cost Intelligence System

A full-stack data analytics web application that tracks fuel prices (petrol, diesel, CNG) across Indian cities, analyzes historical trends, forecasts near-term prices, and calculates accurate trip fuel costs for a user-specified route and vehicle.

## Architecture

```mermaid
graph TD
    subgraph Frontend [React + Vite]
        A[Dashboard UI] --> B[API Client]
        C[Trip Planner] --> B
        D[Leaflet Map] --> B
        E[Forecast Charts] --> B
    end

    subgraph Backend [FastAPI]
        B --> F[API Routers]
        F --> G[Trip Service]
        F --> H[Price Service]
        F --> I[ML Engine]
        
        I -.-> J(ARIMA)
        I -.-> K(XGBoost)
        I -.-> L(Isolation Forest)
        
        G --> M[(PostgreSQL)]
        H --> M
        I --> M
        
        N[ETL Scheduler] --> O[Seed Data Generator]
        O --> M
    end
```

## Features

- **Synthetic Data Engine**: Generates 12 months of realistic daily prices for 22 Indian cities factoring in state taxes, seasonal trends, and random spikes.
- **ML Forecasting**: Automatically evaluates ARIMA and XGBoost models on a holdout set and uses the most accurate one to predict prices 7-14 days ahead.
- **Anomaly Detection**: Uses Z-scores and Isolation Forests to detect sudden price spikes or drops.
- **Trip Cost Calculator**: Calculates distance via Haversine formula, estimates fuel required based on vehicle mileage, and compares costs across Petrol, Diesel, and CNG.
- **Interactive Dashboards**: Built with React, TailwindCSS v4, Recharts, and Leaflet for a premium glassmorphism visual identity.

---

## Manual Setup Instructions

As requested, this project is designed to run locally without Docker. 

### Prerequisites
- Python 3.12+
- Node.js 20+
- PostgreSQL 16+ running locally on port `5432`

### 1. Database Setup
Create a PostgreSQL database matching the credentials in `.env`:
```sql
CREATE DATABASE smartfuel;
CREATE USER smartfuel WITH PASSWORD 'smartfuel_secret_2024';
GRANT ALL PRIVILEGES ON DATABASE smartfuel TO smartfuel;
```
*(If you use different credentials, update the `.env` file in the project root).*

### 2. Backend Setup
Open a terminal in the `backend` directory:
```bash
cd backend
python -m venv .venv
# Activate venv (Windows)
.venv\Scripts\activate
# Activate venv (Mac/Linux)
# source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Seed the Database
Generate the 12-month synthetic dataset (this will create tables and insert data):
```bash
# Ensure you are in the backend directory and venv is active
python -m app.etl.seed_data
```

### 4. Run the API Server
```bash
# Starts the FastAPI server on http://localhost:8000
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
You can view the interactive API documentation at `http://localhost:8000/docs`.

### 5. Frontend Setup
Open a *new* terminal in the `frontend` directory:
```bash
cd frontend
npm install
npm run dev
```
The dashboard will be available at `http://localhost:5173`.

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/prices/current` | Latest prices filterable by city/state/fuel_type |
| `GET` | `/api/prices/history` | Historical prices with date ranges |
| `GET` | `/api/prices/forecast` | 7-14 day ML forecast for a city/fuel combo |
| `GET` | `/api/prices/anomalies` | Detected price spikes/drops (Isolation Forest) |
| `GET` | `/api/analytics/trends` | Aggregated 30/90-day trend data |
| `GET` | `/api/analytics/comparison`| Cross-city price comparison |
| `POST` | `/api/trip/estimate` | Calculate fuel cost for a route and vehicle |
| `POST` | `/api/trip/compare` | Compare costs across all fuel types for a route |

## Screenshots

*(Screenshots to be added after initial run)*
