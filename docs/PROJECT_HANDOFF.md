# FWMS — project handoff

**Last updated: 25 December 2026.** This is the single starting point for anyone resuming work on FWMS. It replaces `PROGRESS.md` (a historical task log, now marked as such) as the description of the current state.

Evidence labels: **[V]** verified from GitHub, the hosting APIs or a local run on the date shown; **[H]** recorded by the owner or an earlier session and not re-checked; **[?]** unknown.

No credentials, connection strings or personal data belong in this file.

---

## 1. What FWMS is

Faculty Workload Management System for an academic department. Faculty submit subject preferences during an allocation window, the timetable (TT) coordinator runs allocation and overrides, and the HOD approves and reports. Three roles: `faculty`, `tt_coordinator`, `hod`.

| Layer | Technology |
|---|---|
| Frontend | React 19 + TypeScript 5.9 + Vite 7 (`frontend/`) |
| Backend | FastAPI (Python 3.12 in Docker, 3.11 in CI) + Uvicorn, raw SQL (no ORM) (`app/`) |
| Database | PostgreSQL 18 on Neon |
| Auth | Google OAuth 2.0 + JWT (HS256); domain-restricted |
| Schema | `migrations/001…040` + `schema.sql`, applied once each and recorded in the `schema_migrations` ledger (since PR #2) |
| CI | GitHub Actions `ci.yml`: security-gate tests, `pip-audit`, frontend build, `npm audit --audit-level=high` |

Backend modules (`app/`): `auth`, `admin`, `allocation`, `audit`, `coordinator`, `curriculum`, `notifications`, `preference`, `reports`, `selection`, `staff`, `subjects`, `health`, `core` (config, DB, middleware).

## 2. Deployments (two separate tracks)

| Track | Surface | Service | Deployed commit | Auto-deploys from |
|---|---|---|---|---|
| **Institutional** | Frontend | Vercel `fwms-workload-system` → <https://fwms-workload-system.vercel.app> | [`fed73ba`](https://github.com/Nithish-kumar-git/fwms-workload-system/commit/fed73ba) or later (PR #6, 22 Dec) | `main` |
| | Backend | Render web service `fwms-workload-system` (Docker, free plan, Oregon) → `fwms-workload-system.onrender.com` | `fed73ba` or later; live 22 Dec [H] | `main` (auto-deploy on commit) [V 21 Dec] |
| | Database | Neon (PostgreSQL) | — | — |
| **Recruiter demo** (synthetic data) | Frontend | Vercel `fwms-recruiter-demo` → <https://fwms-recruiter-demo.vercel.app> | CLI upload, no git metadata [?] | — |
| | Backend | Render `fwms-workload-system-1` (`demo/Dockerfile`) | `dcd403e` [V] | `feature/recruiter-demo` |
| | Database | Neon (synthetic data) | — | — |

Branch → deployment rules that matter:

- A push to **`main`** deploys the institutional frontend (Vercel production) **and** backend (Render). Treat any push to `main` as a production release.
- A push to **`feature/recruiter-demo`** redeploys the demo backend.
- Any other branch only creates a Vercel **preview**.

## 3. Recent changes (December 2026)

| Date | Change | Reference |
|---|---|---|
| 19 Dec | Security hardening release. | [PR #2](https://github.com/Nithish-kumar-git/fwms-workload-system/pull/2) |
| 21 Dec | Startup script now times out and retries database connections, so a stalled connection can no longer stop the server from starting. Migrations are unchanged. | [PR #3](https://github.com/Nithish-kumar-git/fwms-workload-system/pull/3) |
| 22 Dec | Frontend production build configured with the backend URL (`VITE_API_URL` must be set for the Production environment in Vercel). | — |
| 22 Dec | Documentation finished and repository root tidied. | [PR #4](https://github.com/Nithish-kumar-git/fwms-workload-system/pull/4) |
| 22 Dec | Final Approval fixed; migration 040 applied. | [PR #5](https://github.com/Nithish-kumar-git/fwms-workload-system/pull/5) |
| 22 Dec | Allocation keeps semesters separate and reports failures. | [PR #6](https://github.com/Nithish-kumar-git/fwms-workload-system/pull/6) |

**Access:** sign-in is restricted to institutional accounts that are registered as staff.

**Good to know**

- The free backend instance sleeps when idle. The first request can take up to about a minute.
- `VITE_API_URL` is read at build time: after changing it, redeploy the frontend without the build cache.
- A full staff sign-in needs an authorised staff account.
- The frontend signs in with a signed 4-hour token (`frontend/src/api/client.ts`), so a backend restart does not sign users out. The in-memory session store only backs the optional cookie, and Redis is not needed.

## 4. Open items

Open security, operational and access items are tracked in the owner's private status record and are intentionally not listed in this public repository.

| # | Item | Who decides |
|---|---|---|
| 1 | `feature/recruiter-demo` has diverged from `main` and holds the demo documentation. | Owner: keep as a long-lived demo branch or merge selectively. |
| 2 | The CI dependency audit is red: Pillow (through `reportlab`) has advisory CVE-2026-137940 with no fixed release as of 25 Dec. Its affected `ImageMath` function is not used here. Upgrade when a fix is published. | — |
| 3 | The recruiter-demo frontend was uploaded by CLI and has no commit metadata; redeploy from the branch when convenient. | Owner |

## 5. Development

```bash
git clone https://github.com/Nithish-kumar-git/fwms-workload-system
cd fwms-workload-system
cp .env.example .env        # fill DATABASE_URL, SECRET_KEY, GOOGLE_CLIENT_ID, ... (never commit)
docker-compose up --build   # API http://localhost:8000, docs /docs
cd frontend && npm ci && npm run dev   # http://localhost:5173
```

Tests:

```bash
pip install -r requirements.txt pytest httpx
python -m pytest -q tests/test_security_gates.py   # no database needed (what CI runs)
python -m pytest -q tests/                          # needs DATABASE_URL for DB tests
cd frontend && npm run build && npm audit --audit-level=high
```

Database rules: never run one-off migration, seed or repair scripts against production. Take a backup before any schema change and verify the data afterwards.

### Migration 040 (`workload_snapshot.semester_id`)

Final Approval needs this migration. The startup script applies it on the first start after the merge, before the server accepts requests.

1. Before merging, check that `SELECT count(*) FROM workload_snapshot;` returns 0. A snapshot that already exists cannot be mapped from ODD/EVEN to one semester, so the migration would roll back and change nothing.
2. Take a database backup.
3. After the deployment, check the column itself. The startup script records a migration as applied even when its SQL failed:

   ```sql
   SELECT is_nullable FROM information_schema.columns
   WHERE table_name = 'workload_snapshot' AND column_name = 'semester_id';   -- expect one row: NO
   ```

If the code has to be rolled back, the new column can stay: the previous version could not save snapshots with or without it.

## 6. Release procedure (institutional)

1. Work on a branch; open a PR to `main`; CI must be green; check the Vercel preview.
2. Merging to `main` deploys Vercel + Render. Watch the Render deploy log for "Already applied" / new migration lines.
3. Verify the health endpoints, the access checks and a staff sign-in.

## 7. Key links

- Merged: [PR #1](https://github.com/Nithish-kumar-git/fwms-workload-system/pull/1) (recruiter-demo docs), [PR #2](https://github.com/Nithish-kumar-git/fwms-workload-system/pull/2) (security hardening).
- Commits: [`b6c88e2`](https://github.com/Nithish-kumar-git/fwms-workload-system/commit/b6c88e20c2ff85fc9a3232f27acecae29b3ec9c1) (19 Dec release), [`dcd403e`](https://github.com/Nithish-kumar-git/fwms-workload-system/commit/dcd403e5607a31b31ba6f8255d3d7eb12319395c) (demo backend).
- Demo docs: [docs/RECRUITER_DEMO.md](RECRUITER_DEMO.md), [demo handoff on its branch](https://github.com/Nithish-kumar-git/fwms-workload-system/blob/feature/recruiter-demo/docs/FWMS_RECRUITER_DEMO_HANDOFF.md).
- Old one-off scripts: [scripts/legacy](../scripts/legacy/README.md). Early blueprint: [docs/history](history/README.md).
- History: [CHANGELOG.md](../CHANGELOG.md).
- Setup: [docs/DOCKER.md](DOCKER.md), [docs/OAUTH_SETUP.md](OAUTH_SETUP.md).
- Ecosystem overview: the owner's private `MASTER_PROJECT_STATUS.md` (not published).
