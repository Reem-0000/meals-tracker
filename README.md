# Meals Tracker

A modern, multi-user, mobile-first nutrition, weight, and habit tracker built with **Python (FastAPI + Pydantic v2)** and **React + TypeScript + Tailwind CSS (PWA + Capacitor iOS)**, powered by **Antigravity (AGY)** as its AI nutrition engine.

## Features

- **Multi-User & Friend-Ready:** Private per-user accounts (JWT auth + scrypt password hashing + rate-limited auth endpoints) with optional `INVITE_CODE` gating so you can safely share your self-hosted instance with friends.
- **AGY-Powered AI Nutritionist:** Log meals via text or meal photos (camera or gallery), ask AI to fix/refine any meal, and generate personalized daily insights—using **Antigravity (`google-antigravity` Python SDK in read-only mode or sandboxed `agy` CLI)** behind a clean `AIProvider` interface.
- **Modern iOS-Style Mobile UI:** Circular calorie ring, macro & micronutrient bars, Dr. Greger's Daily Dozen score, 1-click supplements/habits, interactive weight trend sparkline (`kg` or `lb`), calendar date picker, and light/dark mode.
- **iPhone PWA + Native iOS Ready:** Install directly on iPhone via Safari (**Share → Add to Home Screen** with 180×180 Apple touch icon), or wrap into a native iOS app using the included **Capacitor** setup.
- **Privacy-First & Durable:** Meal photos are validated and resized off the event loop in an ephemeral temp folder and deleted immediately after analysis. Background analysis jobs are persisted in SQLite (WAL mode) / PostgreSQL.

---

## System Architecture

```mermaid
flowchart LR
    subgraph Client["Mobile & Web Clients"]
        PWA["iPhone Safari PWA\n(React 19 + Tailwind v4)"]
        IOS["Capacitor iOS Wrapper\n(Native Shell)"]
    end

    subgraph Backend["Python Backend (FastAPI + Pydantic v2)"]
        API["REST API (/api/v1)\nJWT + Rate Limiter"]
        SVC["Services Layer\nTracking · Auth · Analysis"]
        AI["AIProvider Interface\n(Pydantic JSON Schema)"]
        AGY["AgyProvider\n(Read-Only SDK / Sandboxed CLI)"]
        MOCK["MockAIProvider\n(Tests & Offline Dev)"]
    end

    subgraph Storage["Persistence (SQLAlchemy 2.0 Async)"]
        DB[("SQLite (WAL + FK)\nor PostgreSQL")]
        TMP["Ephemeral Temp Dir\n(Resized Meal Photos\nDeleted Immediately)"]
    end

    PWA -->|HTTPS + Bearer JWT| API
    IOS -->|HTTPS + Bearer JWT| API
    API --> SVC
    SVC --> DB
    SVC --> AI
    AI --> AGY
    AI --> MOCK
    SVC -.->|Pillow resize in thread| TMP
    AGY -.->|Read-only photo inspect| TMP
```

### Async AI Meal & Photo Analysis Flow

```mermaid
sequenceDiagram
    participant U as iPhone App
    participant API as FastAPI (/api/v1/meals/analyze)
    participant DB as SQLite / Postgres
    participant BG as AnalysisService Worker
    participant AGY as AgyProvider (Sandboxed)

    U->>API: POST text + optional base64 photos + local HH:MM
    API->>DB: Insert AnalysisJob (status=queued)
    API-->>U: 202 Accepted (job_id)
    API->>BG: Schedule async task
    BG->>BG: Validate & resize photos in thread (temp dir)
    BG->>AGY: Injection-hardened prompt + JSON schema (read-only)
    AGY-->>BG: Structured MealAnalysisResult JSON
    BG->>BG: Reconcile totals from items via Pydantic
    BG->>DB: Save Meal + mark AnalysisJob done
    BG->>BG: Delete temp photo directory (finally)
    U->>API: Poll GET /api/v1/meals/jobs/{job_id}
    API-->>U: 200 OK (status=done, meal, reply)
```

---

## Project Layout

```
meals-tracker/
├── backend/                     # Python 3.11+ / FastAPI / Pydantic v2 / SQLAlchemy 2.0
│   ├── app/
│   │   ├── api/v1/              # Versioned REST endpoints (auth, profile, days, meals, weight, habits, insights)
│   │   ├── ai/                  # Pluggable AIProvider (AgyProvider, MockAIProvider, hardened prompts)
│   │   ├── core/                # Settings (prod guards), scrypt/JWT security, rate limiter, SQLite WAL DB
│   │   ├── db/                  # SQLAlchemy 2.0 async ORM models (including durable AnalysisJobORM)
│   │   ├── domain/              # Strict Pydantic v2 schemas for API & structured AI outputs
│   │   ├── repositories/        # User-scoped data access layer
│   │   └── services/            # Aggregation, weight trends, and durable async AI job runner
│   └── tests/                   # pytest + httpx async unit, security & reliability tests
├── frontend/                    # React 19 + TypeScript + Tailwind v4 + Vite PWA + Capacitor
│   ├── capacitor.config.ts      # Native iOS wrapper configuration
│   └── src/                     # Modern mobile UI components & typed API client
├── docker-compose.yml           # Self-contained multi-stage build (frontend + backend)
└── start.sh                     # One-command local host launcher (recommended for local AGY CLI)
```

## Quick Start (Local / Self-Hosted)

### 1. Configure environment

```bash
cp .env.example .env
# Edit .env to set a strong random JWT_SECRET (>= 32 chars) and optional INVITE_CODE for friends
```

### 2. Run on Host (Recommended for Local AGY CLI)

```bash
# One-command build + launch (serves both API and PWA on http://localhost:8000)
./start.sh
```

Or run with Docker (self-contained multi-stage build):

```bash
docker compose up --build
```

*(Note: Docker defaults `AI_PROVIDER=mock` unless `google-antigravity` or `agy` is installed inside the container. Use `./start.sh` on your host machine to connect directly to your local `agy` installation.)*

### 3. Connecting Antigravity (AGY)

Set `AI_PROVIDER=agy` in `.env` (the default for host runs). `AgyProvider` will:
1. Use the `google-antigravity` Python SDK in strict **read-only mode** if installed (`uv pip install -e ".[agy]"`), or
2. Fall back to your local `agy` CLI binary (`AGY_BINARY=agy`, `AGY_EFFORT=medium`), scoped to an ephemeral working directory without `--dangerously-skip-permissions`.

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
.venv/bin/ruff check app tests
.venv/bin/pytest -v

cd ../frontend
npm run build
```
