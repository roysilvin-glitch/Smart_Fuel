# Data Sources

## Overview

SmartFuel uses a **multi-source adapter pattern** for fuel price data. There is **no free, official government API** for Indian fuel prices — OMCs (IOCL, HPCL, BPCL) do not expose public REST endpoints.

## Primary Source: IOCL Website Scraper

| Property | Value |
|----------|-------|
| **Source** | [iocl.com/petrol-diesel-price](https://www.iocl.com/petrol-diesel-price) |
| **Method** | HTML scraping via BeautifulSoup |
| **Fuel Types** | Petrol, Diesel only (CNG not available from OMCs) |
| **Update Frequency** | Daily — prices revised at 06:00 IST |
| **Ingestion Schedule** | Daily at 06:00 IST via APScheduler |
| **Reliability** | Medium — HTML structure may change without notice |
| **Cost** | Free |
| **Authentication** | None required |

### How It Works
1. HTTP GET to the IOCL price page
2. Parse HTML table rows with BeautifulSoup
3. Map city names to our canonical list (22 cities)
4. Validate prices (₹60–₹200 range, no nulls)
5. Deduplicate against existing records
6. Insert into `fuel_prices` table

### Known Limitations
- **No historical data**: IOCL page only shows today's prices. Historical depth depends entirely on how long the daily ingestion has been running.
- **CNG not available**: CNG prices are set by city gas distribution companies (IGL, MGL, etc.), not OMCs. CNG data coverage depends on the fallback source.
- **JavaScript rendering**: Some price data may require JS execution. Our scraper handles the static HTML version. If IOCL changes their rendering, the adapter may need updating.
- **City coverage**: Only 22 major cities are tracked. Smaller cities/districts are not covered.

## Fallback Source: RapidAPI

| Property | Value |
|----------|-------|
| **Source** | RapidAPI Fuel Price India providers |
| **Method** | REST API (JSON) |
| **Fuel Types** | Petrol, Diesel, CNG (where available) |
| **Cost** | Free tier: ~100 requests/month |
| **Authentication** | API key required (`FUEL_API_KEY` env var) |

### Setup
1. Sign up at [rapidapi.com](https://rapidapi.com) (free, no credit card)
2. Search for "Fuel Price India" and subscribe to a provider
3. Copy your API key to `.env`:
   ```
   FUEL_API_KEY=your-rapidapi-key-here
   ```

## Historical Data Depth

> **Important**: Real historical data only goes as far back as the daily ingestion has been running. When SmartFuel is first set up, it has at most 1 day of real data.

| Scenario | Data Available |
|----------|---------------|
| Fresh install | Today's prices only |
| After 1 week | 7 days of real data |
| After 1 month | 30 days of real data |
| After 3 months | ~90 days (sufficient for ML forecasting) |

The backfill script (`python -m scripts.backfill_historical`) fetches whatever the source provides — typically only today's prices. It does **not** fabricate historical data.

### For Development
If you need more data for development/testing of the ML pipeline, you can use the synthetic data seeder:
```bash
ENV=dev USE_SYNTHETIC_DATA=true python -m app.etl.seed_dev_fixtures
```
This generates 60 days of clearly-labeled synthetic data. It is **impossible** to run this in production mode.

## Data Quality & Validation

Every ingested record passes through validation:

| Check | Criteria |
|-------|----------|
| Price range | ₹60 – ₹200 per litre/kg |
| Non-null | City, state, fuel_type, price, date all required |
| Deduplication | No duplicate city+fuel_type+date combinations |
| City whitelist | Only our 22 canonical cities are accepted |

Records failing validation are logged and rejected. Sync results are tracked in the `sync_log` table.

## Monitoring

Every sync attempt is logged:
- **Success**: Source, record count, duration
- **Failure**: Error message, duration, alert sent via webhook

View sync history via the admin API: `GET /api/admin/sync-logs` (requires admin auth).
