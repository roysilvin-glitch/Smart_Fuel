# Troubleshooting

## Database Issues

### `psycopg2.OperationalError: could not connect to server`
**Cause**: PostgreSQL is not running or the connection string is wrong.

**Fix**:
1. Verify PostgreSQL is running:
   ```bash
   # Windows
   pg_isready -h localhost -p 5432

   # Mac
   brew services list | grep postgresql

   # Linux
   sudo systemctl status postgresql
   ```
2. Check your `DATABASE_URL` in `.env` matches your Postgres credentials.
3. Ensure the `smartfuel` database exists:
   ```bash
   psql -U postgres -c "\l" | grep smartfuel
   ```

### `alembic.util.exc.CommandError: Can't locate revision`
**Cause**: Migration history is out of sync with the database.

**Fix**:
```bash
# Check current state
alembic current

# If the versions table is corrupt, stamp it manually:
alembic stamp head

# Then try upgrading again:
alembic upgrade head
```

### `sqlalchemy.exc.ProgrammingError: relation "fuel_prices" does not exist`
**Cause**: Tables haven't been created yet.

**Fix**:
```bash
cd backend
alembic upgrade head
```

Or for initial setup without Alembic:
```python
python -c "from app.database import Base, engine; Base.metadata.create_all(bind=engine)"
```

---

## Data Ingestion Issues

### `DataSourceUnavailableError: IOCL page parsed but no valid price data found`
**Cause**: IOCL website structure may have changed, or the page is temporarily unavailable.

**Fix**:
1. Check if [iocl.com/petrol-diesel-price](https://www.iocl.com/petrol-diesel-price) loads in your browser.
2. If the page structure changed, the scraper adapter needs updating.
3. Configure the RapidAPI fallback:
   ```env
   FUEL_API_KEY=your-rapidapi-key
   ```
4. Check sync logs: `GET /api/admin/sync-logs`

### `FUEL_API_KEY not configured for RapidAPI source`
**Cause**: Fallback source needs an API key.

**Fix**: Sign up at [rapidapi.com](https://rapidapi.com), subscribe to a fuel price API, and add the key to `.env`:
```env
FUEL_API_KEY=your-key-here
```

### Empty price data after backfill
**Cause**: The backfill script only fetches what sources actually provide — typically just today's prices.

**Info**: This is by design. Historical data accumulates over time as the daily sync runs. See [DATA_SOURCES.md](./DATA_SOURCES.md) for details on historical depth.

---

## ML/Forecasting Issues

### `ValueError: Not enough historical data to generate a forecast`
**Cause**: The forecast service requires at least 60 days of price data.

**Fix**:
- Wait for more data to accumulate from daily syncs, OR
- For development, use synthetic data:
  ```bash
  ENV=dev USE_SYNTHETIC_DATA=true python -m app.etl.seed_dev_fixtures
  ```

### `RuntimeError: ML dependencies not installed`
**Cause**: Optional ML packages (statsmodels, xgboost, scikit-learn) are missing.

**Fix**:
```bash
pip install statsmodels xgboost scikit-learn
```

---

## Authentication Issues

### `401 Unauthorized` on protected endpoints
**Fix**:
1. Ensure you're sending the access token:
   ```
   Authorization: Bearer <your_access_token>
   ```
2. Tokens expire after 30 minutes. Use the refresh endpoint:
   ```
   POST /api/auth/refresh
   {"refresh_token": "your_refresh_token"}
   ```

### `403 Forbidden` on admin endpoints
**Cause**: Your user account doesn't have admin role.

**Fix**:
```sql
UPDATE users SET role='admin' WHERE email='your@email.com';
```

---

## Frontend Issues

### API calls returning CORS errors
**Cause**: Backend CORS origins don't include the frontend URL.

**Fix**: Update `.env`:
```env
CORS_ORIGINS=http://localhost:5173,https://your-domain.com
```

### Blank screen or white page
**Possible causes**:
1. Backend is not running → Start with `uvicorn app.main:app --reload`
2. `VITE_API_URL` is wrong → Check `.env` in project root
3. JavaScript error → Check browser console (F12)

### `npm install` fails on Windows
**Fix**:
```bash
# Clear npm cache
npm cache clean --force

# Delete node_modules and lock file
rmdir /s /q node_modules
del package-lock.json

# Reinstall
npm install
```

---

## Rate Limiting

### `429 Too Many Requests`
**Cause**: You've exceeded the per-IP or per-user rate limit.

**Default limits**:
- Public endpoints: 60 requests/minute
- Authenticated: 120 requests/minute

**Fix**: Wait a minute and retry, or authenticate for higher limits.

---

## Performance

### Slow forecast generation
**Cause**: ML model training is CPU-intensive, especially with >6 months of data.

**Mitigations**:
- Forecasts are cached for 1 hour
- Consider reducing forecast history window
- Use Redis cache for production (`REDIS_URL`)

### Slow database queries
**Fix**: Ensure indexes exist:
```sql
-- These should be created by Alembic, but verify:
SELECT indexname FROM pg_indexes WHERE tablename = 'fuel_prices';
```

Expected indexes: `ix_fuel_prices_lookup`, `ix_fuel_prices_city`, `ix_fuel_prices_fuel_type`, `ix_fuel_prices_recorded_date`.
