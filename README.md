# 🎓 Faculty Workload Management System (FWMS)

> A full-stack web app for managing faculty teaching workload allocation
> at Hindustan University — replacing manual Excel-based tracking.

[![Recruiter Demo](https://img.shields.io/badge/Recruiter%20Demo-Visit%20App-blue?style=for-the-badge)](https://fwms-recruiter-demo.vercel.app/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?style=for-the-badge)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/Frontend-React%2019-61DAFB?style=for-the-badge)](https://react.dev)
[![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL-4169E1?style=for-the-badge)](https://neon.tech)

## 🔗 Public deployments

| | |
|---|---|
| **Recruiter-demo frontend (isolated synthetic data)** | https://fwms-recruiter-demo.vercel.app/ |
| **Recruiter-demo backend health** | https://fwms-workload-system-1.onrender.com/api/health |
| **Institutional application** | https://fwms-workload-system.vercel.app |
| **Institutional API docs** | https://fwms-workload-system.onrender.com/docs |
| **Recruiter-demo sign-in** | Select a synthetic demo role; no institutional account is used |

> ⚠️ Backend on Render free tier — first load after inactivity takes ~30s.
> The login page will show a "waking up" notice automatically.

The recruiter demo is a separate synthetic-data environment. It is not evidence
of institutional adoption or production readiness. See
[Recruiter demo notes](docs/RECRUITER_DEMO.md) for release evidence and limits.
The dedicated backend does not publish interactive API documentation.

---

## ✨ Features

- 🔐 **Google OAuth** login for university staff (@hindustanuniv.ac.in)
- 👥 **Role-based access** — Admin / HOD / Coordinator / Faculty
- 📋 **Subject preference system** — faculty rank preferences (1–5)
- 📊 **Workload allocation** with teaching norm enforcement:
  Professor 12h · Associate Professor 14h · Assistant Professor 16h
- 📤 **Excel export** of finalized semester workload reports
- 🔄 **Multi-semester cycle** management (Odd / Even switching)
- 🏫 **Multi-shift, multi-section, multi-department** support
- ⏳ **Cold start detection** — login page auto-detects backend wake-up

---

## 📸 Screenshots

> 💡 **Institutional application:** Visit the [institutional login](https://fwms-workload-system.vercel.app/login) only for its configured university workflow. Use the recruiter-demo link above for the isolated synthetic-data experience.

| Login Page | HOD Dashboard |
|---|---|
| ![Login](docs/screenshots/login.png) | ![Dashboard](docs/screenshots/dashboard.png) |

| Workload Allocation | Subject Preferences |
|---|---|
| ![Workload](docs/screenshots/workload.png) | ![Preferences](docs/screenshots/preferences.png) |

---

## 📊 Analytics Dashboard (Power BI)

- 🖥️ **3-page interactive dashboard** built on top of the FWMS workload data
- 1️⃣ **Page 1 — Faculty Workload Overview**: KPI cards, overload distribution, faculty-level detail table
- 2️⃣ **Page 2 — Department Summary**: designation-wise workload comparison, deviation analysis
- 3️⃣ **Page 3 — Program Analysis**: UG vs PG workload split, program-level teaching hour distribution
- 🧮 **Built using DAX measures**, custom KPI cards, and cross-page navigation
- 🗄️ **Data sourced** from the FWMS Neon PostgreSQL database via CSV export

> 📸 **Dashboard screenshots below**
> *(to be added)*

---

## 📌 Current status (21 Dec 2026)

Production runs commit [`b6c88e2`](https://github.com/Nithish-kumar-git/fwms-workload-system/commit/b6c88e20c2ff85fc9a3232f27acecae29b3ec9c1) (security containment, [PR #2](https://github.com/Nithish-kumar-git/fwms-workload-system/pull/2)) on Vercel + Render, with the Neon database credential rotated on 20 Dec 2026. Demo login is disabled on the institutional deployment. See **[docs/PROJECT_HANDOFF.md](docs/PROJECT_HANDOFF.md)** for deployments, the December security timeline, open items and release steps.

---

## 🛠 Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 19 + TypeScript + Vite 7 |
| Backend | FastAPI (Python 3.11) + Uvicorn |
| Database | PostgreSQL on Neon (serverless) |
| Auth | Google OAuth 2.0 + JWT (HS256) |
| Containerization | Docker + Docker Compose |
| Frontend Hosting | Vercel (auto-deploy from main) |
| Backend Hosting | Render (Docker, free tier) |
| Schema Management | Raw SQL migrations 001–039 (+ `schema.sql`), each applied once via the `schema_migrations` ledger — no ORM |

---

## 🚀 Local Development

```bash
# Clone
git clone https://github.com/Nithish-kumar-git/fwms-workload-system
cd fwms-workload-system

# Backend
cp .env.example .env    # fill in DATABASE_URL, SECRET_KEY, etc.
docker-compose up --build
# API at http://localhost:8000 | Docs at http://localhost:8000/docs

# Frontend (separate terminal)
cd frontend && npm install && npm run dev
# App at http://localhost:5173
```

See [docs/DOCKER.md](docs/DOCKER.md) and [docs/OAUTH_SETUP.md](docs/OAUTH_SETUP.md).

---

## 📁 Project Structure

```
fwms-workload-system/
 ├── app/                   # FastAPI backend
 │   ├── auth/              # Google OAuth + JWT
 │   ├── core/              # Config, DB, middleware
 │   └── routers/           # API route handlers
 ├── frontend/src/          # React + TypeScript
 │   ├── api/               # Axios API client
 │   ├── components/        # Reusable UI components
 │   └── pages/             # Page components
 ├── migrations/            # SQL schema files 001–039 + schema.sql
 ├── docs/                  # Setup guides
 ├── Dockerfile
 ├── docker-compose.yml
 └── startup.sh             # Runs migrations then starts API
```

---

## 🧪 Testing

```bash
# Install test dependencies
pip install pytest httpx

# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_health.py -v

# Run with coverage
pip install pytest-cov
pytest tests/ --cov=app --cov-report=html
```

**Test Coverage:**
- Health endpoint (service status)
- Demo login gate (disabled unless `DEMO_LOGIN_ENABLED=true`; refused in production)
- Security gates (`tests/test_security_gates.py`, run in CI without a database)
- Authentication & authorization (JWT validation)
- Integration tests (window lifecycle, FCFS)

---

## 🔑 Key Environment Variables

| Variable | Description |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string |
| `SECRET_KEY` | JWT signing secret |
| `GOOGLE_CLIENT_ID` | OAuth client ID |
| `FRONTEND_URL` | Allowed CORS origin |
| `VITE_API_URL` | Backend URL (set in Vercel dashboard) |

Full list in `.env.example`.

---

## 📄 License

MIT

