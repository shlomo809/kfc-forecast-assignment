# KFC Sales Forecast Assignment

This repository contains a FastAPI backend and a React + Vite frontend for the KFC sales forecasting assignment.

## Quick Start (Docker)

1. Build and run everything:

```bash
docker compose up --build
```

2. Open the UI:

- Frontend: `http://localhost:5173`
- Backend API: `http://localhost:8000`

The backend seeds demo data on startup if the database is empty, so the UI will show stores and forecasts.

## Seed Data Script

You can run the seed script inside the backend container to create demo stores, products, and sales history:

```bash
docker compose exec backend python -m app.seed_data
```

This script is located at `backend/app/seed_data.py`.

## Forecast Generation

The system generates forecasts for the **next day** using a daily average-based algorithm.

- Automatic: runs daily at the UTC hour defined in `backend/config.yaml`.
- Manual: call the endpoint below to generate forecasts for a specific date.

```bash
curl -X POST "http://localhost:8000/api/forecasts/generate?target_date=2026-02-10"
```

## API Overview

- `GET /api/stores` list stores
- `GET /api/forecasts?forecast_date=YYYY-MM-DD&store_id=1` get forecasts by date (optional store filter)

## Local Development (Optional)

Backend:

```bash
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -e .
uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

If you run the frontend outside Docker, it uses a dev proxy to `http://localhost:8000`.
If you run it in Docker, the dev proxy targets `http://backend:8000` via `VITE_API_PROXY_TARGET`.
