# SmartFuel Setup Guide

## Prerequisites

| Requirement | Version | Notes |
|------------|---------|-------|
| Python | 3.12+ | [python.org](https://www.python.org/downloads/) |
| Node.js | 20+ | [nodejs.org](https://nodejs.org/) |
| PostgreSQL | 16+ | [postgresql.org](https://www.postgresql.org/download/) |
| Git | Latest | [git-scm.com](https://git-scm.com/) |

Optional:
- **Redis** — for production caching (in-memory cache used by default)
- **RapidAPI Key** — fallback data source if IOCL scraping is unstable

---

## 1. Clone the Repository

```bash
git clone https://github.com/your-username/SmartFuel.git
cd SmartFuel
```

## 2. Database Setup

### Windows (pgAdmin or psql)
```sql
CREATE DATABASE smartfuel;
CREATE USER smartfuel WITH PASSWORD 'smartfuel_secret_2024';
GRANT ALL PRIVILEGES ON DATABASE smartfuel TO smartfuel;
-- PostgreSQL 15+ also requires:
\c smartfuel
GRANT ALL ON SCHEMA public TO smartfuel;
```

### Mac (Homebrew)
```bash
brew install postgresql@16
brew services start postgresql@16
createdb smartfuel
psql smartfuel -c "CREATE USER smartfuel WITH PASSWORD 'smartfuel_secret_2024';"
psql smartfuel -c "GRANT ALL PRIVILEGES ON DATABASE smartfuel TO smartfuel;"
```

### Linux (apt)
```bash
sudo apt install postgresql postgresql-contrib
sudo -u postgres createdb smartfuel
sudo -u postgres psql -c "CREATE USER smartfuel WITH PASSWORD 'smartfuel_secret_2024';"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE smartfuel TO smartfuel;"
```

## 3. Environment Variables

Copy the example env file and customize:

```bash
cp .env.example .env
```

Edit `.env`:
```env
# Database
DATABASE_URL=postgresql://smartfuel:smartfuel_secret_2024@localhost:5432/smartfuel

# Environment (dev / staging / production)
ENV=dev

# Backend
BACKEND_PORT=8000
CORS_ORIGINS=http://localhost:5173

# Auth (CHANGE THIS in production!)
SECRET_KEY=your-secret-key-here-change-in-production

# Frontend
VITE_API_URL=http://localhost:8000/api

# Optional: RapidAPI fallback data source
# Sign up free at https://rapidapi.com and subscribe to a fuel price API
# FUEL_API_KEY=your-rapidapi-key

# Optional: Alert webhook (Slack/Discord)
# ALERT_WEBHOOK_URL=https://hooks.slack.com/services/xxx

# Optional: Redis cache
# REDIS_URL=redis://localhost:6379/0

# Optional: Sentry error tracking
# SENTRY_DSN=https://xxx@sentry.io/xxx
```

## 4. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv .venv

# Activate (Windows PowerShell)
.venv\Scripts\activate

# Activate (Mac/Linux)
# source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Run Database Migrations
```bash
alembic upgrade head
```

### Seed Data

**Option A: Real data** (recommended)
```bash
python -m scripts.backfill_historical
```
This fetches real fuel prices from IOCL and seeds vehicle/city reference data.

**Option B: Synthetic dev data**
```bash
# Only works with these env vars explicitly set:
set ENV=dev            # Windows
set USE_SYNTHETIC_DATA=true
python -m app.etl.seed_dev_fixtures
```

## 5. Start the Backend

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

API available at: http://localhost:8000
Interactive docs: http://localhost:8000/docs

## 6. Frontend Setup

Open a **new terminal**:

```bash
cd frontend
npm install
npm run dev
```

Dashboard available at: http://localhost:5173

## 7. Create an Admin User (Optional)

```bash
# Via the API:
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@smartfuel.dev", "password": "admin123"}'

# Then promote to admin via psql:
psql smartfuel -c "UPDATE users SET role='admin' WHERE email='admin@smartfuel.dev';"
```

---

## Running Tests

```bash
cd backend
python -m pytest --tb=short -v
```

Or via npm (from the project root):
```bash
cd frontend
npm run test:backend
```

---

## Troubleshooting

See [TROUBLESHOOTING.md](./TROUBLESHOOTING.md) for common issues and fixes.
