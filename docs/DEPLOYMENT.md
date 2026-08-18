# Deployment Guide

## Docker Setup

### Dockerfile (Backend)

A `Dockerfile` for the backend:

```dockerfile
FROM python:3.12-slim

WORKDIR /app

# Install system dependencies for psycopg2 and lxml
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libpq-dev libxml2-dev libxslt1-dev && \
    rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Run migrations and start server
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
```

### docker-compose.yml

```yaml
version: "3.9"

services:
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: smartfuel
      POSTGRES_USER: smartfuel
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-smartfuel_secret_2024}
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U smartfuel"]
      interval: 5s
      timeout: 5s
      retries: 5

  backend:
    build:
      context: ./backend
    ports:
      - "8000:8000"
    environment:
      DATABASE_URL: postgresql://smartfuel:${POSTGRES_PASSWORD:-smartfuel_secret_2024}@db:5432/smartfuel
      ENV: ${ENV:-production}
      SECRET_KEY: ${SECRET_KEY:?SECRET_KEY must be set}
      CORS_ORIGINS: ${CORS_ORIGINS:-http://localhost:5173}
      FUEL_API_KEY: ${FUEL_API_KEY:-}
      ALERT_WEBHOOK_URL: ${ALERT_WEBHOOK_URL:-}
      REDIS_URL: ${REDIS_URL:-}
      SENTRY_DSN: ${SENTRY_DSN:-}
    depends_on:
      db:
        condition: service_healthy

  frontend:
    build:
      context: ./frontend
      args:
        VITE_API_URL: ${VITE_API_URL:-http://localhost:8000/api}
    ports:
      - "3000:80"
    depends_on:
      - backend

  # Optional: Redis for production caching
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    profiles:
      - with-redis

volumes:
  pgdata:
```

### Running with Docker Compose

```bash
# Basic setup (no Redis)
docker compose up -d

# With Redis caching
docker compose --profile with-redis up -d

# View logs
docker compose logs -f backend

# Run migrations manually
docker compose exec backend alembic upgrade head

# Run backfill
docker compose exec backend python -m scripts.backfill_historical
```

## Production Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | ✅ | PostgreSQL connection string |
| `SECRET_KEY` | ✅ | JWT signing key (generate with `openssl rand -hex 32`) |
| `ENV` | ✅ | Must be `production` |
| `CORS_ORIGINS` | ✅ | Comma-separated allowed origins |
| `FUEL_API_KEY` | ❌ | RapidAPI key for fallback data source |
| `ALERT_WEBHOOK_URL` | ❌ | Slack/Discord webhook for failure alerts |
| `REDIS_URL` | ❌ | Redis connection string (e.g., `redis://redis:6379/0`) |
| `SENTRY_DSN` | ❌ | Sentry error tracking DSN |
| `VITE_API_URL` | ✅ | Frontend API URL (baked at build time) |

### Generating a Secure Secret Key

```bash
# Python
python -c "import secrets; print(secrets.token_hex(32))"

# OpenSSL
openssl rand -hex 32
```

## Database Migrations

```bash
# Apply all pending migrations
alembic upgrade head

# Check current migration version
alembic current

# Generate a new migration after model changes
alembic revision --autogenerate -m "description of changes"

# Rollback last migration
alembic downgrade -1

# Rollback all migrations
alembic downgrade base
```

## Cache Configuration

| Setting | Default | Production Recommendation |
|---------|---------|--------------------------|
| Backend | In-memory dict | Redis |
| Current prices TTL | 5 minutes | 5 minutes |
| Forecasts TTL | 1 hour | 1 hour |
| City list TTL | 24 hours | 24 hours |

To enable Redis caching:
```env
REDIS_URL=redis://redis:6379/0
```

The cache is automatically invalidated after each successful daily data sync.

## Health Check

```bash
curl http://localhost:8000/health
# {"status": "ok", "app": "SmartFuel"}
```

## Production Checklist

- [ ] `ENV=production` is set
- [ ] `SECRET_KEY` is a strong random value (not the default)
- [ ] `DATABASE_URL` points to production Postgres
- [ ] `CORS_ORIGINS` is restricted to your frontend domain
- [ ] `alembic upgrade head` has been run
- [ ] Backfill script has been run at least once
- [ ] SSL/TLS is configured (reverse proxy)
- [ ] Log aggregation is set up
- [ ] `SENTRY_DSN` is configured for error tracking
- [ ] `ALERT_WEBHOOK_URL` is configured for sync failure alerts
- [ ] Database backups are scheduled
