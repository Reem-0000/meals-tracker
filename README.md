# Meals Tracker

A modern, multi-user, mobile-first nutrition, weight, and habit tracker built with **Python (FastAPI + Pydantic v2)** and **React + TypeScript + Tailwind CSS (PWA + Capacitor iOS)**, powered by **Antigravity (AGY)** as its AI nutrition engine.

## Features

- **Multi-User & Friend-Ready:** Private per-user accounts (JWT auth + scrypt password hashing) with optional `INVITE_CODE` gating so you can share your self-hosted instance with friends.
- **AGY-Powered AI Nutritionist:** Log meals via text or meal photos (camera or gallery), ask AI to fix/refine any meal, and generate personalized daily insights—using **Antigravity (`google-antigravity` Python SDK or `agy` CLI)** behind a clean `AIProvider` interface.
- **Modern iOS-Style Mobile UI:** Circular calorie ring, macro & micronutrient bars, Dr. Greger's Daily Dozen score, 1-click supplements/habits, interactive weight trend sparkline, calendar date picker, and light/dark mode.
- **iPhone PWA + Native iOS Ready:** Install directly on iPhone via Safari (**Share → Add to Home Screen**), or wrap into a native iOS app using the included **Capacitor** setup.
- **Privacy-First:** Meal photos are resized in an ephemeral temporary folder and deleted immediately after analysis.

## Architecture

```
meals-tracker/
├── backend/                     # Python 3.11+ / FastAPI / Pydantic v2 / SQLAlchemy 2.0
│   ├── app/
│   │   ├── api/v1/              # Versioned REST endpoints (auth, profile, days, meals, weight, habits, insights)
│   │   ├── ai/                  # Pluggable AIProvider (AgyProvider, MockAIProvider)
│   │   ├── core/                # Settings (pydantic-settings), scrypt/JWT security, async DB manager
│   │   ├── db/                  # SQLAlchemy 2.0 async ORM models (SQLite default, Postgres-ready)
│   │   ├── domain/              # Strict Pydantic v2 schemas for API & structured AI outputs
│   │   ├── repositories/        # User-scoped data access layer
│   │   └── services/            # Aggregation, weight trends, and async AI job runner
│   └── tests/                   # pytest + httpx async test suite
├── frontend/                    # React 19 + TypeScript + Tailwind v4 + Vite PWA + Capacitor
│   ├── capacitor.config.ts      # Native iOS wrapper configuration
│   └── src/                     # Modern mobile UI components & typed API client
├── docker-compose.yml
└── start.sh                     # One-command local launcher
```

## Quick Start (Local / Self-Hosted)

### 1. Configure environment

```bash
cp .env.example .env
# Edit .env to set a strong JWT_SECRET and optional INVITE_CODE for friends
```

### 2. Run Backend & Frontend

```bash
# One-command build + launch (serves both API and PWA on http://localhost:8000)
./start.sh
```

Or run them separately during development:

```bash
# Backend (port 8000)
cd backend
uv venv && uv pip install -e ".[dev]"
.venv/bin/uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Frontend dev server (port 5173, proxies /api to :8000)
cd frontend
npm install
npm run dev
```

### 3. Connecting Antigravity (AGY)

Set `AI_PROVIDER=agy` in `.env` (the default). The backend will:
1. Use the `google-antigravity` Python SDK if installed (`uv pip install -e ".[agy]"`), or
2. Automatically fall back to your local `agy` CLI binary (`AGY_BINARY=agy`, `AGY_EFFORT=medium`).

For offline UI development or CI without AGY, set `AI_PROVIDER=mock`.

## Installing on iPhone & Sharing with Friends

### Option A: Instant iPhone App (PWA)
1. Expose your self-hosted backend over HTTPS (e.g., `cloudflared tunnel --url http://localhost:8000` or Tailscale Funnel).
2. Open the HTTPS URL in **Safari** on your iPhone (or send it to friends along with your `INVITE_CODE`).
3. Tap **Share → Add to Home Screen** — it launches full-screen like a native iOS app.

### Option B: Native iOS App via Capacitor
On a Mac with Xcode (or cloud macOS CI):
```bash
cd frontend
VITE_API_BASE_URL=https://your-server.example.com npm run ios:init
npx cap open ios
```

## Running Tests & Linting

```bash
cd backend
.venv/bin/pytest -v
.venv/bin/ruff check app tests

cd ../frontend
npm run build
```
