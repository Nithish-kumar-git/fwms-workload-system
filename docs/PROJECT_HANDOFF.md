# FWMS — project handoff

**Last updated: 22 December 2026.** This is the single starting point for anyone resuming work on FWMS. It replaces `PROGRESS.md` (a historical task log, now marked as such) as the description of the current state.

Evidence labels: **[V]** verified from GitHub, the hosting APIs or a local run on the date shown; **[H]** recorded by the owner or an earlier session and not re-checked; **[?]** unknown.

No credentials, connection strings or personal data belong in this file.

---

## 1. What FWMS is

Faculty Workload Management System for an academic department. Faculty submit subject preferences during an allocation window, the timetable (TT) coordinator runs allocation and overrides, and the HOD approves and reports. Three roles: `faculty`, `tt_coordinator`, `hod`.

| Layer | Technology |
|---|---|
| Frontend | React 19 + TypeScript 5.9 + Vite 7 (`frontend/`) |
| Backend | FastAPI (Python 3.11) + Uvicorn, raw SQL (no ORM) (`app/`) |
| Database | PostgreSQL 18 on Neon |
| Auth | Google OAuth 2.0 + JWT (HS256); domain-restricted |
| Schema | `migrations/001…039` + `schema.sql`, applied once each and recorded in the `schema_migrations` ledger (since PR #2) |
| CI | GitHub Actions `ci.yml`: security-gate tests, `pip-audit`, frontend build, `npm audit --audit-level=high` |

Backend modules (`app/`): `auth`, `admin`, `allocation`, `audit`, `coordinator`, `curriculum`, `notifications`, `preference`, `reports`, `selection`, `staff`, `subjects`, `health`, `core` (config, DB, middleware).

## 2. Deployments (two separate tracks)

| Track | Surface | Service | Deployed commit | Auto-deploys from |
|---|---|---|---|---|
| **Institutional** | Frontend | Vercel `fwms-workload-system` → <https://fwms-workload-system.vercel.app> | [`5a030dc`](https://github.com/Nithish-kumar-git/fwms-workload-system/commit/5a030dc0ddb929278eb2fc4d891f5cd192c7f738), deployment `dpl_9NF85CLjGjQSirw4U959hrMtnCdU` (rebuilt 22 Dec with `VITE_API_URL`) [V 22 Dec] | `main` |
| | Backend | Render web service `fwms-workload-system` (Docker, free plan, Oregon) → `fwms-workload-system.onrender.com` | `5a030dc`, deploy `dep-dckrhrk9v7es739jcg5g`, live 21 Dec 23:41:20Z [V] | `main` (auto-deploy on commit) [V 21 Dec] |
| | Database | Neon project `fwms-production` (PG 18) | — | — |
| **Recruiter demo** (synthetic data) | Frontend | Vercel `fwms-recruiter-demo` → <https://fwms-recruiter-demo.vercel.app> | CLI upload, no git metadata [?] | — |
| | Backend | Render `fwms-workload-system-1` (`demo/Dockerfile`) | `dcd403e` [V] | `feature/recruiter-demo` |
| | Database | Neon project `fwms-synthetic-demo` | — | — |
| **Retired** | Railway project `reasonable-caring` | Disconnected from GitHub 19 Dec; Postgres service stopped, no live deployment [H] | — | none |

Branch → deployment rules that matter:

- A push to **`main`** deploys the institutional frontend (Vercel production) **and** backend (Render). Treat any push to `main` as a production release.
- A push to **`feature/recruiter-demo`** redeploys the demo backend.
- Any other branch only creates a Vercel **preview**.

## 3. December 2026 security work (complete)

| When (UTC) | Event | Evidence |
|---|---|---|
| 16 Dec | Audit found: ungated demo-login issuing an HOD JWT, ~10 unauthenticated `/api/reports/admin/*` mutations, traceback leak, a committed database URL in a helper script, 28 real staff emails in migrations. Fixes prepared on `audit-fixes/2026-12-16`. | [PR #2](https://github.com/Nithish-kumar-git/fwms-workload-system/pull/2) |
| 16–19 Dec | Railway found as a second deployer; repo removed from the Railway GitHub App (19 Dec). Railway Postgres stopped. | [H] |
| 19 Dec 22:21Z | Neon branches `backup-2026-12-19` and `rehearsal-2026-12-19` created; role-script rehearsal passed on the rehearsal branch. | [H] |
| 19 Dec 22:42Z | **PR #2 merged → `b6c88e2`.** CI green. Render deploy `dep-dcjggsm0tbcc738ki0j0` live 22:44:33Z; all 40 migrations reported "Already applied". | [V] |
| 19 Dec 22:56Z | Live checks: `/api/health` ok, `/api/health/deep` DB ok, **demo-login 404**, admin db-state 401. | [H] |
| 20 Dec 15:57Z | Read-only production baseline: row counts + md5 fingerprints of all **21 tables**, roles and ownership. | [H] |
| 20 Dec 16:12:58Z | **Unexplained** Neon `create_branch` + `timeline_archive` (`br-shy-cloud-aqw93saj`, no longer present). Not performed by any of this project's sessions. | [H] open item |
| 20 Dec 18:30:43Z | **Neon `neondb_owner` password rotated** on the production branch; Render `DATABASE_URL` updated; redeploy `dep-dck1tpl9el5s73b85al0` live 18:32:18Z on `b6c88e2`. | [V] Render API, [H] Neon operation |
| 20 Dec 18:43Z | Post-rotation checks passed: health, deep health, demo-login 404, db-state 401. **HOD Google login verified working.** | [H] owner report |
| 20 Dec 18:47Z | Production compute suspended (last activity 18:41:54Z), so no session opened with the old password survives. **All 21 table fingerprints identical to the baseline** (no data change). | [H] |
| 20 Dec 23:27 IST | Owner took a full `pg_dump` of production (21 public tables incl. `schema_migrations`), held offline. | [H] |
| 21 Dec | Railway `Postgres-s6ns` backed up (20 tables) and returned to its stopped state. | [H] |

### Current security posture

- **Demo login is disabled on the institutional backend.** `POST /api/auth/demo-login` returns 404 unless `DEMO_LOGIN_ENABLED=true`, and `app/core/config.py` refuses to start in production with that flag on. It is meant only for the isolated recruiter-demo backend.
- `DEV_AUTH_BYPASS` and debug routes default to off. Their Render values were checked by the owner in the dashboard, not by a tool [H].
- Admin/report mutation endpoints require an authenticated HOD/coordinator ([`54bad65`](https://github.com/Nithish-kumar-git/fwms-workload-system/commit/54bad65)).
- Migrations run once each via the ledger; the baseline is recorded atomically ([`9922230`](https://github.com/Nithish-kumar-git/fwms-workload-system/commit/9922230), [`6cccc1c`](https://github.com/Nithish-kumar-git/fwms-workload-system/commit/6cccc1c)).
- Real staff emails removed from migrations 020, 033, 034 ([`f8c2fde`](https://github.com/Nithish-kumar-git/fwms-workload-system/commit/f8c2fde)).
- Dependencies: `pip-audit` and `npm audit` clean on `main` (20–21 Dec) [V].

### 21–22 December 2026 updates

| When (UTC) | Event | Evidence |
|---|---|---|
| 21 Dec 16:54–17:12Z | A Render deploy triggered by an environment update failed with "no open ports". `startup.sh` hung on a database connection during the migration ledger checks, because `psql` has no connect timeout, so Uvicorn never started. The previous deploy stayed live. | Render deploy `dep-dckljfon74is73dei1bg` |
| 21 Dec 23:40Z | **[PR #3](https://github.com/Nithish-kumar-git/fwms-workload-system/pull/3) merged → `5a030dc`.** `startup.sh` now sets `PGCONNECT_TIMEOUT` (15 s), retries the read-only ledger queries up to 3 times, and reads the ledger once instead of once per file. Migrations and safety checks are unchanged. CI green. | [V] |
| 21 Dec 23:41Z | Render deploy `dep-dckrhrk9v7es739jcg5g` live. Uvicorn on `0.0.0.0:$PORT`; `/api/health` and `/api/health/deep` ok. | [V] |
| 21 Dec | The Google OAuth client secret was rotated by the owner. The callback was verified against Google's token endpoint with a probe code, and **previously exposed secrets are rejected** (`invalid_client`). The related GitHub secret-scanning alerts are closed. | [V] |
| 22 Dec 00:40Z | Login page "Failed to connect to server": Vercel Production had no `VITE_API_URL`; it was scoped to one preview branch only. It was added for Production and the frontend was rebuilt. The Google button now reaches Google sign-in. | [V] |
| 22 Dec 01:15Z | Owner's real sign-in attempt was rejected by the domain rule, as designed. | [V] |

**Access rules enforced in production** (`DEV_AUTH_BYPASS=false`). A user must pass all three:

1. The Google ID token's hosted domain (`hd`) is `hindustanuniv.ac.in`.
2. The email is verified by Google and ends in `@hindustanuniv.ac.in`.
3. The email matches an **active row in the `staff` table**. Otherwise the response is 403 "Unauthorized faculty. Email not registered."

**Known limitations**

- **End-to-end staff login is not yet verified.** It needs an authorised institutional staff account.
- Production uses the **in-memory session backend**: `SESSION_BACKEND` is unset, and the production guard in `app/core/config.py` is commented out. Sessions are lost on every restart or free-plan spin-down. The fix is a Redis instance plus `SESSION_BACKEND=redis` and `REDIS_URL`; that is the owner's decision.
- The free Render instance sleeps. The first request can take up to about a minute, and the login page shows "Connecting..." meanwhile.

## 4. Open items and known risks

| # | Item | Risk | Who decides |
|---|---|---|---|
| 1 | **Credential hygiene follow-ups** for the retired Railway database, pre-rotation Neon backup/rehearsal branches and older application secrets. Details are kept in the owner's private status record, not in this public repository. | Medium until closed. | Owner. |
| 2 | **Unexplained Neon branch activity** at 20 Dec 16:12:58Z. | Medium until explained. | Owner: review Neon account access, API keys and integrations. |
| 3 | Neon branches `backup-2026-12-19` and `rehearsal-2026-12-19` (pre-rotation copies) still exist. | See item 1. | Owner: keep or remove once the offline dump is confirmed sufficient. |
| 4 | Old configuration files exist in git history before PR #2. | See item 1. | Optional history rewrite on a fresh mirror clone, after approval. |
| 5 | Staff emails remain in git history before `f8c2fde`. | Low (privacy). | Optional history rewrite. |
| 6 | `feature/recruiter-demo` is 19 commits ahead / 12 behind `main` and holds `docs/SECURITY_CONTAINMENT.md` and `docs/FWMS_RECRUITER_DEMO_HANDOFF.md`. | Drift. | Owner: keep as long-lived demo branch or merge selectively. |
| 7 | Recruiter-demo Vercel production is a CLI upload with no commit metadata. | Source of live demo frontend is unknown. | Redeploy from the branch when convenient. |
| 8 | Repo root holds one-off scripts and fixtures (`test_*.py`, `test_*.json`, `run_preservation_tests*.sh`, `run_bug_test.py`, `system_blueprint.md.resolved`, `run_migrations.bat`). | Clutter, confusion. | Move to `scripts/legacy/` in a later cleanup PR. |
| 9 | Render free plan sleeps after inactivity; first request is slow. | UX. | — |
| 10 | Merged branches `audit-fixes/2026-12-16`, `codex/recruiter-demo-docs-resilience-20261026`, `docs/recruiter-demo-links-20261023` can be deleted. | None. | Owner. |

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

Database rules: never run `run_migrations.bat`, seed or repair scripts against production. Take a Neon branch or `pg_dump` before any schema change; verify the 21-table fingerprint after.

## 6. Release procedure (institutional)

1. Work on a branch; open a PR to `main`; CI must be green; check the Vercel preview.
2. Merging to `main` deploys Vercel + Render. Watch the Render deploy log for "Already applied" / new migration lines.
3. Verify: `/api/health`, `/api/health/deep`, `POST /api/auth/demo-login` → 404, an admin endpoint without a token → 401, HOD login.

## 7. Key links

- Merged: [PR #1](https://github.com/Nithish-kumar-git/fwms-workload-system/pull/1) (recruiter-demo docs), [PR #2](https://github.com/Nithish-kumar-git/fwms-workload-system/pull/2) (security containment).
- Commits: [`b6c88e2`](https://github.com/Nithish-kumar-git/fwms-workload-system/commit/b6c88e20c2ff85fc9a3232f27acecae29b3ec9c1) (production), [`dcd403e`](https://github.com/Nithish-kumar-git/fwms-workload-system/commit/dcd403e5607a31b31ba6f8255d3d7eb12319395c) (demo backend).
- Demo docs: [docs/RECRUITER_DEMO.md](RECRUITER_DEMO.md), [demo handoff on its branch](https://github.com/Nithish-kumar-git/fwms-workload-system/blob/feature/recruiter-demo/docs/FWMS_RECRUITER_DEMO_HANDOFF.md).
- Setup: [docs/DOCKER.md](DOCKER.md), [docs/OAUTH_SETUP.md](OAUTH_SETUP.md).
- Ecosystem overview: the owner's private `MASTER_PROJECT_STATUS.md` (not published).
