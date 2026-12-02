# VERITY - Deployment Guide

## 1. Local Development (Zero Friction)

### Backend:
```bash
# Initialize Python environment
pip install -r backend/requirements.txt

# Run migrations and start API server
python -m uvicorn app.main:app --app-dir backend --reload --port 8000
```

### Frontend:
```bash
cd frontend
npm install
npm run dev
```

### Automated Tests:
```bash
python -m pytest backend/tests -v
```

## 2. Production Deployment via Docker Compose

```bash
# Copy and configure environment variables
cp .env.example .env

# Build and start all 7 services (backend, worker, frontend, postgres, redis, minio, evm-node)
docker-compose up -d --build

# Verify container health
docker-compose ps
```

Services exposed:
- Frontend Web App: `http://localhost:3000`
- Backend REST API: `http://localhost:8000` / Swagger Docs: `http://localhost:8000/docs`
- MinIO Storage Console: `http://localhost:9001`
- PostgreSQL: `localhost:5432`
- Redis: `localhost:6379`
- EVM Local Node: `http://localhost:8545`

