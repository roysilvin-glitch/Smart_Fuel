# SmartFuel Architecture

## System Overview

SmartFuel is a full-stack fuel price intelligence platform for India. It tracks petrol, diesel, and CNG prices across 22 major cities, detects anomalies, forecasts near-term prices, and calculates trip costs.

## Architecture Diagram

```mermaid
graph TB
    subgraph External ["External Data Sources"]
        IOCL["🏛️ IOCL Website<br/>(Primary)"]
        RAPI["🔌 RapidAPI<br/>(Fallback)"]
    end

    subgraph Backend ["Backend (FastAPI + Python)"]
        subgraph ETL ["Data Pipeline"]
            SCHED["⏰ APScheduler<br/>Daily 06:00 IST"]
            ING["📥 Ingestion Service<br/>Adapter Pattern"]
            VAL["✅ Validator<br/>Price range, nulls, dupes"]
        end

        subgraph Services ["Business Logic"]
            PS["Price Service"]
            FS["Forecast Service<br/>ARIMA / XGBoost"]
            AS["Anomaly Service<br/>Z-Score + Isolation Forest"]
            TS["Trip Service<br/>Haversine + Cost Calc"]
            AUTH["Auth Service<br/>JWT + RBAC"]
        end

        subgraph API ["API Layer"]
            PR["/api/prices"]
            AN["/api/analytics"]
            TR["/api/trip"]
            AU["/api/auth"]
            AD["/api/admin"]
        end

        CACHE["🗄️ Cache Layer<br/>In-Memory / Redis"]
        LOG["📋 Structured Logging<br/>JSON + Request ID"]
        EXC["⚠️ Exception Handlers<br/>Custom error classes"]
    end

    subgraph Storage ["Data Layer"]
        PG[("🐘 PostgreSQL<br/>fuel_prices, sync_log,<br/>users, vehicles")]
    end

    subgraph Frontend ["Frontend (React + Vite)"]
        DASH["📊 Dashboard"]
        FORE["📈 Forecast"]
        MAP["🗺️ Price Map"]
        TRIP["🚗 Trip Planner"]
        UX["🎨 UX Layer<br/>ErrorBoundary, Toast,<br/>Loading, EmptyState"]
    end

    IOCL --> ING
    RAPI --> ING
    SCHED --> ING
    ING --> VAL
    VAL --> PG

    PG --> PS
    PG --> FS
    PG --> AS
    PG --> TS
    PG --> AUTH

    PS --> CACHE
    FS --> CACHE
    CACHE --> PR
    AS --> AN
    TS --> TR
    AUTH --> AU
    AUTH --> AD

    PR --> DASH
    PR --> MAP
    AN --> DASH
    TR --> TRIP
    PR --> FORE

    style IOCL fill:#1e40af,color:#fff
    style RAPI fill:#7c3aed,color:#fff
    style PG fill:#0f766e,color:#fff
    style CACHE fill:#b45309,color:#fff
```

## Daily Data Flow

```mermaid
sequenceDiagram
    participant S as APScheduler
    participant I as Ingestion Service
    participant IOCL as IOCL Website
    participant V as Validator
    participant DB as PostgreSQL
    participant C as Cache
    participant API as FastAPI
    participant FE as Frontend

    Note over S: 06:00 IST Daily
    S->>I: run_daily_sync()
    I->>IOCL: HTTP GET price page
    alt IOCL available
        IOCL-->>I: HTML response
        I->>V: Parse & validate records
        V-->>I: Valid records (₹60-200, no nulls)
        I->>DB: Deduplicate & insert
        I->>DB: Log sync (success)
        I->>C: invalidate_prices()
    else IOCL unavailable
        I->>I: Try RapidAPI fallback
        alt RapidAPI available
            I->>V: Validate
            V->>DB: Insert
            I->>C: invalidate_prices()
        else All sources fail
            I->>DB: Log sync (failure)
            I->>I: Send alert webhook
            Note over I: Last known prices preserved
        end
    end

    FE->>API: GET /api/prices/current
    API->>C: Check cache (5 min TTL)
    alt Cache hit
        C-->>API: Cached response
    else Cache miss
        API->>DB: Query latest prices
        DB-->>API: Price records
        API->>C: Store in cache
    end
    API-->>FE: JSON response
```

## Key Design Decisions

### 1. Adapter Pattern for Data Sources
No official government API exists for Indian fuel prices. We use an adapter pattern (`FuelPriceSource` ABC) so sources can be swapped without changing orchestration logic. Current adapters:
- **IOCLScraperSource** — scrapes IOCL's public price page
- **RapidAPISource** — uses a third-party aggregator (requires API key)

### 2. Model Selection for Forecasting
The forecast service automatically evaluates ARIMA and XGBoost on a 14-day holdout set and selects whichever achieves lower RMSE. This is reported honestly — no hardcoded accuracy claims.

### 3. Graceful Degradation
- Data source failures → fall back to secondary source → preserve last known prices
- ML model failures → return clear error, never fabricated predictions
- Missing data for a city → show honest "no data" state, never synthetic fill

### 4. Cache Invalidation Strategy
Cache is invalidated immediately after a successful daily sync. TTLs ensure stale data expires even if invalidation fails:
- Current prices: 5 min TTL
- Forecasts: 1 hour TTL
- City list: 24 hour TTL

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Backend Framework | FastAPI (Python 3.12+) |
| Database | PostgreSQL 16+ |
| ORM | SQLAlchemy 2.0 |
| Migrations | Alembic |
| ML/Forecasting | ARIMA (statsmodels), XGBoost, scikit-learn |
| Scheduling | APScheduler |
| Auth | JWT (python-jose), bcrypt (passlib) |
| Cache | In-memory (default), Redis (optional) |
| Frontend | React 19, Vite, TailwindCSS v4, Recharts, Leaflet |
| HTTP Client | httpx (backend), Axios (frontend) |
