# UniRide Complete Codebase Audit & Refactoring Report

**Project:** UniRide Campus Transportation Management System (UET Lahore Edition)  
**Date:** 2026-12-08  
**Pre-Cleanup Audit:** [CODEBASE_AUDIT_REPORT.md](file:///D:/UniRide_Project/docs/CODEBASE_AUDIT_REPORT.md)  
**File Changelog:** [CODEBASE_REFACTORING_CHANGELOG.md](file:///D:/UniRide_Project/docs/CODEBASE_REFACTORING_CHANGELOG.md)

---

## 1. Executive Summary

A repository-wide audit and refactoring pass was executed across all layers of the UniRide system: the Django REST / Channels backend (`backend_django/`), the C# .NET 10 Data Structures & Algorithms microservice (`dsa_service_csharp/`), the Next.js 15 / React 19 / TypeScript frontend (`frontend/`), operational scripts (`scripts/`), deployment manifests (`deploy/`, `docker-compose.yml`, `.github/workflows/ci.yml`), and generated datasets (`data/synthetic/`).

All verified dead code, orphaned database files, unused imports across Python modules, dead CSS rulesets, unused client dependencies, N+1 ORM queries, duplicated formatting/query filters, and repeated runtime regex compilation overhead were systematically resolved while preserving every UET Lahore transport rule (`Route-1`–`Route-22`, excluding `Route-2A`, exact bilingual stop names, timings, intervals, totals, and unapproved `NULL` coordinates), every DSA/IDS academic algorithm, and all authentication/RBAC/mTLS contracts.

---

## 2. Refactoring Objectives & Constraints

1. **Preserve Authoritative UET Lahore Data:** Zero mutations to `docs/UET_Lahore_Route_Schedule_Source.md`, approved route stop spellings (English/Urdu, blank labels, repeated stops, `'0'` and blank intervals), morning/afternoon shifts, and unapproved coordinate `NULL` guards.
2. **Preserve Academic & Domain Modules:** Retain all DSA (`RouteGraph`, `KDTree`, `Trie`, `BKTree`, `BloomFilter`) and IDS (`AttendancePredictor`, `TrajectoryAnalyzer`, `FeedbackSentimentEngine`) public methods and tests, even when not triggered directly from every UI view.
3. **Audit Before Deleting:** Produce a complete Category A / B / C / D pre-cleanup audit ([CODEBASE_AUDIT_REPORT.md](file:///D:/UniRide_Project/docs/CODEBASE_AUDIT_REPORT.md)) prior to any file deletion or refactoring.
4. **Full Regression & Integration Proof:** Re-verify backend unit/workflow tests, C# xUnit tests, live mTLS C# ↔ Django calls, synthetic dataset validation, TypeScript type checking, and Next.js production builds on the final edited tree.

---

## 3. Pre-Refactor Safety Baseline & Version Control State

- **Active Branch State:** Working on `main` preserving prior uncommitted UET Lahore migration and guide changes.
- **Sandbox Git Constraint Documented:** Creating a local branch via `git checkout -b refactor/codebase-cleanup` failed inside the sandbox due to `.git/refs/` write protection (`unable to create directory for .git/refs/heads/...`). To maintain full reversibility without weakening sandbox boundaries, three pre-refactor backup artifacts were captured in the conversation scratch workspace prior to edits:
  - `db.sqlite3.pre_refactor_backup` (exact 29,609,984-byte copy of `backend_django/db.sqlite3`)
  - `uniride_pre_refactor.bundle` (`git bundle create ... HEAD`)
  - `pre_refactor_working.patch` (`git diff > ...`)

---

## 4. Complete Repository Audit Methodology

- **Python AST & Reference Scan:** Parsed all tracked and workspace Python modules (excluding `.venv` and `migrations/`) to detect unreferenced imports, top-level single-reference helpers, long functions (>45 lines), bare/silent exception handlers, and N+1 ORM query loops.
- **Dependency & Infrastructure Cross-Check:** Verified every package pinned in `backend_django/requirements.txt` and `frontend/package.json` against imports, `Dockerfile`, `docker-compose.yml`, `scripts/`, and `.github/workflows/ci.yml`.
- **CSS Selector Cross-Reference:** Extracted every class selector in `frontend/src/app/globals.css` and `frontend/src/app/experience.css` and cross-checked usage across all `.ts`/`.tsx` files.
- **C# Method & Endpoint Verification:** Audited all `dsa_service_csharp/` classes, methods, DTOs, and Minimal API routes (`Program.cs`), plus xUnit test suites.
- **API Route & UI Duplication Inspection:** Traced URL prefixes (`/api/v1/ids/`, `/api/v1/analytics/`, `/api/v1/transit/`) and repeated React helpers across `frontend/src/`.

---

## 5. Category A: Deleted Files, Dead Code & Pruned Dependencies

| Finding | Action Taken | Verification |
|---|---|---|
| Empty 0-byte orphan root `db.sqlite3` | Removed (`backend_django/db.sqlite3` untouched) | Verified `backend_django/db.sqlite3` active & intact |
| Unused Python imports across 8 files (`core/tests.py`, `transit/tests.py`, `transit/views.py`, `dsa_client/client.py`, `uniride/asgi.py`, `ids_analytics/admin.py`, `telemetry/admin.py`, `scripts/smoke_api.py`) | Removed all unused imports; preserved module docstrings/comments | Re-ran AST check: only Django compatibility alias `seed_data.py` (`from .seed_demo import Command`) remains |
| Redundant duplicate URL prefix `/api/v1/ids/` in `backend_django/uniride/urls.py` | Removed `/api/v1/ids/` duplicate include (`ids_analytics` remains at `/api/v1/analytics/`) | Verified `/api/v1/ids/sentiment/` returns 404 while `/api/v1/analytics/sentiment/` returns 200 |
| Unused npm packages `clsx` & `tailwind-merge` | Uninstalled cleanly via `npm uninstall clsx tailwind-merge --offline`, keeping `package-lock.json` consistent | `npm run typecheck` and `npm run build` pass cleanly |
| Unused ASGI/transitive pins in `backend_django/requirements.txt` | Removed unused `daphne==4.1.2` (`uvicorn` used everywhere) and unimported transitive pins `PyJWT==2.10.1` & `python-dateutil==2.9.0.post0` | `.venv\Scripts\python.exe -m pip check` reports `No broken requirements found.` |
| Unused frontend export `autocompleteStops` (`frontend/src/lib/api.ts`) | Removed unused export (`autocompleteStopsDetailed` is the active API function) | `tsc --noEmit` confirms zero broken callers |
| Dead CSS classes (`14` in `globals.css`, `.brand-divider` + superseded `.brand { font-size: 0; }` in `experience.css`) | Removed 348 lines of dead CSS in `globals.css` and 9 lines in `experience.css` | Post-cleanup CSS audit reports `0` unused TSX class selectors in both `globals.css` (82/82) and `experience.css` (80/80) |

---

## 6. Category B: Architectural Refactoring & DRY Consolidations

1. **Shared Date-Range Filtering (`backend_django/transit/views.py`, `reports.py`):**
   Extracted `filter_date_range(queryset, params)` to deduplicate identical `from` / `to` ISO date parsing (`YYYY-MM-DD`) and validation errors shared between `AttendanceViewSet.get_queryset` and `export_report` (`driver_attendance` branch), removing an inline `from datetime import date` import inside `reports.py`.
2. **Compiled NLP Topic Matcher (`backend_django/ids_analytics/sentiment_engine.py`):**
   Added precompiled `_TOPIC_PATTERNS` dictionary from `TOPIC_KEYWORDS` and helper `_detect_topics(text)`, replacing dynamic per-keyword `re.search` calls on every review.
3. **Frontend Component Modularization (`frontend/src/components/RoutePlannerPanel.tsx`, `Workspace.tsx`):**
   Extracted the 344-line inline `RoutePlanner` function out of `Workspace.tsx` (reducing `Workspace.tsx` from 1,716 to 1,373 lines) into `RoutePlannerPanel.tsx`, adding `formatStopOptionLabel` to unify three identical stop `<option>` label formatting blocks.
4. **Shared Timetable Formatting Helper (`frontend/src/lib/api.ts`, `schedules/page.tsx`, `SeatReservationModal.tsx`, `Workspace.tsx`):**
   Added `formatScheduleTime(raw, isoTime)` in `api.ts` and replaced three duplicated fallback expressions across public schedules, seat reservation modal, and dashboard trip cards.

---

## 7. Category C: Performance Optimizations & Bug Fixes

1. **Eliminated N+1 M2M SQL Writes in `mark_all_notifications_read` (`backend_django/core/views.py`):**
   - **Before:** Iterated `for notification in unread: notification.read_by.add(request.user)`, issuing one M2M `INSERT` statement per unread notification.
   - **After:** Materializes `unread = list(queryset.exclude(read_by=request.user))` and executes a single batched relation assignment `if unread: request.user.read_notifications.add(*unread)`.
   - **Regression Test Added:** Added `NotificationTests.test_mark_all_notifications_read` in `backend_django/core/tests.py` verifying role-filtered read-all persistence and empty-unread repeat calls.
2. **Removed Redundant VADER Re-Scoring in `generate_fleet_sentiment_summary` (`backend_django/ids_analytics/sentiment_engine.py`):**
   - **Before:** Re-invoked full `analyze_feedback` (VADER polarity scoring + ~32 uncompiled regex scans) across all ~902 database reviews on every `GET /api/v1/analytics/sentiment/` even though `sentiment_score` was already persisted.
   - **After:** Uses precompiled `_TOPIC_PATTERNS` for topic counts and reuses stored `sentiment_score` for admin-review thresholding (`score < -0.4 or rating <= 2`), computing `analyze_feedback` only if `sentiment_score` is absent. Identical output structure and classification metrics preserved.

---

## 8. Category D: Explicitly Protected & Retained Modules

- **UET Lahore Data Pipeline & Authority:** `docs/UET_Lahore_Route_Schedule_Source.md`, `uet_source.py`, `uet_catalog.py`, `import_uet_routes.py`, `seed_demo.py`, `seed_data.py` (compatibility CLI alias), and `validate_dataset.py`.
- **Academic DSA Algorithms & Fallbacks:** All public C# DSA algorithms and methods (`RouteGraph` Dijkstra/A*/`UpdateCongestion`/3-tuple `PathResult.Deconstruct`, `KDTree` `FindNearest`/`FindKNearestLinear`/`RangeSearch`, `Trie` `FuzzySearch`/`SmartSearch`, `BKTree`, `BloomFilter.Clear`/`TheoreticalFalsePositiveRate`), `AlgorithmTests.cs`, `RegressionTests.cs`, and `dsa_client` fallback logic.
- **IDS Predictive & Safety-Gated Modules:** `AttendancePredictor` (RandomForest + LogisticRegression chronological holdout), `TrajectoryAnalyzer` (trajectory cleaning, DBSCAN, IsolationForest), `FeedbackSentimentEngine`, and explicit `PAUSED_AWAITING_COORDINATES` / `UNAVAILABLE_NO_COORDINATES` GPS guards.
- **Runtime & Infrastructure Dependencies:** `Pillow` (PNG rendering for `qrcode` passes), `psycopg` & `dj-database-url` (PostgreSQL support in `docker-compose.yml` & CI), `channels-redis`, `uvicorn`, `reportlab`, `openpyxl`, `cryptography`, `drf-spectacular`, `uniride/wsgi.py`, `app/admin/page.tsx`, `app/driver/page.tsx`, and REST/UI route aliases (`nearest-stops/` & `stops/nearest/`, `autocomplete-stops/` & `stops/autocomplete/`, `optimize-route/` & `routes/optimize/`).

---

## 9. Backend (Django / Python) Changes Detail

- `uniride/asgi.py`: Cleaned legacy WebSocket auth/origin imports; kept active `OriginValidator(JWTWebSocketMiddleware(...), settings.CORS_ALLOWED_ORIGINS)`.
- `uniride/urls.py`: Canonicalized IDS analytics under `/api/v1/analytics/`.
- `core/views.py` & `core/tests.py`: Batched notification read-all writes + added API coverage.
- `transit/views.py`, `transit/reports.py`, `transit/tests.py`, `dsa_client/client.py`: Deduplicated date filtering, removed unused imports (`Conflict`, `timedelta`, `Attendance`, `Waitlist`, `math`).
- `ids_analytics/sentiment_engine.py`, `ids_analytics/admin.py`, `telemetry/admin.py`: Precompiled topic regex patterns, optimized fleet sentiment summary scoring, removed unused `admin` imports from model-less app stubs.

---

## 10. DSA Microservice (C# / .NET 10) Verification & Retention Rationale

Every C# file in `dsa_service_csharp/` was inspected. No unused classes or broken code exist:
- Public methods flagged by naive call-count heuristics (`BloomFilter.Clear`, `BloomFilter.TheoreticalFalsePositiveRate`, `KDTree.FindNearest`, `KDTree.RangeSearch`, `Trie.FuzzySearch`, `Trie.SmartSearch`, `PathResult.Deconstruct`) were verified to be intentional DSA academic/API capabilities or convenience record deconstructors and were retained in Category D.
- **C# Unit Tests Result (post-edit):** `UniRide.DSA.Tests` (`--configuration Release --no-restore`): **10 passed, 0 failed, 0 skipped** (74 ms).

---

## 11. Frontend (Next.js / TypeScript / CSS) Modularization & Cleanup Detail

- Modularized dashboard DSA planner (`RoutePlannerPanel.tsx`) and dropped `Workspace.tsx` from 1,716 lines to 1,373 lines.
- Consolidated duplicate timetable formatting via `formatScheduleTime` across `api.ts`, `schedules/page.tsx`, `SeatReservationModal.tsx`, and `Workspace.tsx`.
- Pruned `14` dead landing/legacy analytics CSS selectors from `globals.css` (-348 lines) and `.brand-divider`/overwritten `.brand` rule from `experience.css` (-9 lines), preserving `.metric`, `.landing-section`, `.section-title`, `.map-section`, and `.analysis-results`.
- **Frontend Verification Result (post-edit):** `npm run typecheck` (`tsc --noEmit`) passed cleanly with zero errors; `npm run build` compiled in 3.3s and generated all 13/13 static routes cleanly.

---

## 12. Dependency Audit & Supply Chain Hygiene

- **Python (`backend_django/requirements.txt`):** Removed unused `daphne==4.1.2` and unimported transitive pins `PyJWT==2.10.1` and `python-dateutil==2.9.0.post0`. Verified `.venv\Scripts\python.exe -m pip check` exits cleanly (`No broken requirements found.`).
- **Node (`frontend/package.json` & `package-lock.json`):** Uninstalled `clsx` and `tailwind-merge` via `npm uninstall clsx tailwind-merge --offline` (`2` packages removed cleanly, lockfile synchronized for `npm ci`, zero vulnerabilities reported).

---

## 13. UET Lahore Data Integrity Verification Results

Validated directly against `docs/UET_Lahore_Route_Schedule_Source.md` and SQLite after refactoring:
- Active routes: **22** (`Route-1` to `Route-22`), with `Route-2` preserved intact and `Route-2A` completely absent.
- Active stops: **229**; ordered route stops: **474** across morning and afternoon shifts.
- Stop coordinates: **0** stops with fabricated latitude/longitude (`NULL` preserved awaiting verification).
- Synthetic GPS logs: **0** (`gps_telemetry_rows: 0`, bottleneck analytics report `PAUSED_AWAITING_COORDINATES`).
- Synthetic ridership dataset: **3,000** students, **132,000** attendance logs (`PRESENT: 79,714`, `LATE: 17,916`, `ABSENT: 34,370`), **30** service calendar days (**22** operating days), **60** buses, **60** drivers, **12** synthetic CSV files verified via `scripts/validate_dataset.py` (`PASS`).

---

## 14. Regression Test & Live Integration Verification Results

All checks below ran cleanly after the final code edit:

| Check / Command | Outcome | Notes |
|---|---|---|
| `manage.py check` | **PASS** | `0 silenced`, zero system issues |
| `manage.py makemigrations --check --dry-run` | **PASS** | `No changes detected` |
| `manage.py test core transit ids_analytics telemetry --noinput` | **PASS (83/83)** | Includes new `test_mark_all_notifications_read`; ran in 23.484s |
| `scripts/validate_dataset.py` | **PASS** | Verified all 12 CSV exports & 22 UET routes parity |
| `dotnet test ...UniRide.DSA.Tests.csproj --configuration Release --no-restore` | **PASS (10/10)** | 0 failed, 0 skipped (74 ms) |
| Live mTLS C# ↔ Django integration + `scripts/verify_mtls.py` | **PASS** | Client-cert accepted, certless rejected, bad key returns `401`; Route-1 shortest-time = 50 min (14 stops, `dijkstra-fallback`), fuzzy autocomplete `"Qanchi"` -> `"Qainchi قینچی"`, Bloom `fallbackUsed: false`, `/api/v1/analytics/sentiment/` checked 902 reviews |
| `npm run typecheck` (`tsc --noEmit`) | **PASS** | Zero TypeScript errors |
| `npm run build` | **PASS** | Compiled in 3.3s, 13/13 Next.js routes generated |
| `pip check` | **PASS** | `No broken requirements found.` |
| Post-cleanup CSS & Python AST checks | **PASS** | 0 unused CSS classes across 162 remaining selectors; 0 dead Python imports |

---

## 15. Traceability & Repository Inventory Synchronization

- Regenerated [RTM_REPORT.md](file:///D:/UniRide_Project/docs/RTM_REPORT.md) using `TraceabilityScanner` (`core/rtm.py`): **16** `@requirement(...)` keys scanned and linked across source and automated tests.
- Re-indexed [SOURCE_INVENTORY.md](file:///D:/UniRide_Project/docs/SOURCE_INVENTORY.md) via `scripts/audit_sources.py` after writing final documentation deliverables.

---

## 16. Operational & Security Invariants Verified

- Mutual TLS enforcement (`DSA_REQUIRE_MTLS=true`) rejects unauthenticated TLS handshakes and invalid `X-Internal-Api-Key` headers (`401`).
- Cache isolation preserved (`PublicEdgeCacheMixin` public 5-minute edge cache vs `PrivateNoCacheMixin` `private, no-store` on passenger/staff records).
- Telemetry & coordinates remain strictly paused without synthetic fabrication (`PAUSED_AWAITING_COORDINATES`, `UNAVAILABLE_NO_COORDINATES`).
- Genuine accounts and role permissions unchanged.

---

## 17. Residual Recommendations & Maintenance Guidelines

1. **Docker & CI Check on Push:** Docker Engine and Nginx are not installed on this Windows host; run `docker compose build` and observe GitHub Actions CI (`backend`, `algorithms`, `frontend` workflows) upon push to confirm container image assembly (`daphne`-free pip build and `npm ci`).
2. **Coordinate Approval Workflow:** Only populate `Stop.latitude`/`Stop.longitude` when officially surveyed UET Lahore stop coordinates are approved; A* heuristics, KD-Tree matching, and DBSCAN bottleneck analytics will activate automatically without code changes.
3. **Commit Cleanup Branch Outside Sandbox:** Once ready to commit, stage changes and merge outside the sandbox where `.git/refs/` can be updated.

