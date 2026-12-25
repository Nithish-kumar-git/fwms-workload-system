![Faculty Workload Management System: preferences, allocation and approval](docs/header.jpg)

# Faculty Workload Management System (FWMS)

Replaces spreadsheet tracking of a university department's teaching workload. Faculty rank the subjects they want, an allocation engine assigns them within workload norms, and the head of department approves the result.

**[Open the demo](https://fwms-recruiter-demo.vercel.app/)** (synthetic data, pick a role to sign in) · [Case study](https://nithish-portfolio-seven.vercel.app/work/fwms/) · [Project handoff](docs/PROJECT_HANDOFF.md) · [Changelog](CHANGELOG.md)

> The demo's backend sleeps when idle, so the first load can take about 30 seconds.

## What it does

- **Preferences:** faculty rank up to five subjects while a preference window is open.
- **Allocation:** first preferences are handled first, then the rest, then a five-pass fallback that relaxes one constraint at a time.
- **Workload norms:** Professor 12 hours, Associate Professor 14, Assistant Professor 16.
- **Review:** coordinators and the head of department can override any assignment.
- **Final approval:** stored as a permanent snapshot for each semester, and locked until every subject is assigned.
- **Reports:** faculty workload with Excel and PDF export.
- **Curriculum upload:** subjects from XLSX or DOCX files.
- **Several departments, shifts and sections**, with odd and even semester cycles.

## Screenshots

| Login | Head of department dashboard |
|---|---|
| ![Login page](docs/screenshots/login.png) | ![Dashboard](docs/screenshots/dashboard.png) |

| Workload allocation | Subject preferences |
|---|---|
| ![Workload allocation](docs/screenshots/workload.png) | ![Subject preferences](docs/screenshots/preferences.png) |

## How it fits together

```mermaid
flowchart LR
    F[Faculty] -->|ranked preferences| UI[React app]
    C[Timetable coordinator] -->|run and override| UI
    H[Head of department] -->|review and approve| UI
    UI -->|signed token| API[FastAPI]
    G[Google sign-in] --> API
    API --> E[Allocation engine]
    E --> DB[(PostgreSQL)]
    API --> DB
    DB --> R[Reports and exports]
```

| Layer | Technology |
|---|---|
| Frontend | React 19, TypeScript, Vite 7 |
| Backend | FastAPI, Python 3.12, raw SQL with no ORM |
| Database | PostgreSQL on Neon |
| Sign-in | Google OAuth 2.0, limited to university accounts, then a signed JWT |
| Schema | SQL migrations `001` to `040`, each applied once and recorded in a `schema_migrations` ledger |
| Hosting | Vercel (frontend), Render with Docker (backend) |

There are three roles, checked on the server: `faculty`, `tt_coordinator` and `hod`.

## Deployments

| | Address | Data |
|---|---|---|
| **Demo** | [fwms-recruiter-demo.vercel.app](https://fwms-recruiter-demo.vercel.app/) | Synthetic, with its own backend and database |
| **Institutional app** | [fwms-workload-system.vercel.app](https://fwms-workload-system.vercel.app) | University sign-in only |

The demo is not evidence of institutional adoption or production readiness. See the [demo notes](docs/RECRUITER_DEMO.md). A push to `main` deploys the institutional app.

## Run it locally

```bash
git clone https://github.com/Nithish-kumar-git/fwms-workload-system
cd fwms-workload-system
cp .env.example .env          # fill in the values below
docker-compose up --build     # API on http://localhost:8000, docs at /docs

# in a second terminal
cd frontend && npm ci && npm run dev   # http://localhost:5173
```

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | PostgreSQL connection |
| `SECRET_KEY` | Signs the login tokens |
| `GOOGLE_CLIENT_ID` | Google sign-in |
| `FRONTEND_URL` | Allowed browser origin |
| `VITE_API_URL` | Backend address, read when the frontend is built |

The full list is in `.env.example`. More setup help: [Docker](docs/DOCKER.md) and [Google sign-in](docs/OAUTH_SETUP.md).

## Tests

```bash
pip install -r requirements.txt
python -m pytest -q tests/test_security_gates.py   # no database needed
python -m pytest -q tests/                         # needs DATABASE_URL
cd frontend && npm run build
```

GitHub Actions runs the security, final approval and allocation tests, the frontend build and dependency audits on every pull request. The dependency audit is currently red because of a Pillow advisory with no fixed release; FWMS does not use the affected function.

## Project layout

```text
app/          FastAPI backend, one folder per area (auth, allocation, preference, reports, ...)
frontend/     React and TypeScript client
migrations/   SQL migrations and schema.sql
tests/        pytest suite
docs/         Setup guides, handoff and demo notes
startup.sh    Applies new migrations, then starts the API
```

A three-page Power BI dashboard (faculty overview, department summary and programme analysis) was built on data exported from FWMS. It is not part of this repository.

## License

MIT
