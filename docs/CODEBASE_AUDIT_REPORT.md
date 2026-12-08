# UniRide Codebase Audit Report (Pre-Cleanup Classification)

**Date:** 2026-12-08  
**Scope:** Complete repository audit across `backend_django/`, `dsa_service_csharp/`, `frontend/`, `scripts/`, `deploy/`, `.github/workflows/`, and root configuration files prior to executing refactoring or cleanup edits.  
**Protection Baseline:** Preserve all 22 official UET Lahore routes (`Route-1` to `Route-22`, excluding `Route-2A`), exact `Route-2`, exact bilingual stop names/timings/intervals/totals, `NULL` unapproved coordinates, academic DSA/IDS algorithms, authentication, RBAC, and WebSocket/ASGI infrastructure.

---

## 1. Repository Inventory & Pre-Refactor Safety Snapshot

- **Files audited:** 193 tracked/source files (`83` Python modules/tests, `28` TypeScript/React source files, `9` C# source/test files, plus CSS, deployment, CI, scripts, and documentation).
- **Pre-refactor backups saved in scratch:**
  - `db.sqlite3.pre_refactor_backup` (copy of active `backend_django/db.sqlite3`, 29,609,984 bytes)
  - `uniride_pre_refactor.bundle` (`git bundle create ... HEAD`)
  - `pre_refactor_working.patch` (`git diff > ...`)
- **Sandbox constraint noted:** `.git/refs/` cannot be written inside the execution sandbox (`git checkout -b` blocked with ref-lock error), so clean pre-refactor state is protected via the Git bundle, working-tree patch, and database copy above rather than branch mutation inside `.git`.

---

## 2. Classification Summary

### Category A — Safe to Delete / Prune (Zero Active Consumers)

| Item | Location | Evidence / Reason | Planned Action |
|---|---|---|---|
| Empty root database file | `db.sqlite3` (0 bytes at repo root) | Active SQLite database is `backend_django/db.sqlite3`; root file is empty orphan | Remove 0-byte file |
| Unused Python test imports | `backend_django/core/tests.py:16` (`RegisterSerializer`, `UserSerializer`, `NotificationSerializer`) | Imported at top of test module with zero references in `core/tests.py` | Remove unused imports |
| Unused Python test imports | `backend_django/transit/tests.py:7, 16` (`timedelta`, `Attendance`, `Waitlist`) | Imported unused in `transit/tests.py` | Remove unused imports |
| Unused Python client import | `backend_django/dsa_client/client.py:5` (`import math`) | `math` is unused; distance calculation uses `transit.services.graph.haversine` | Remove unused import |
| Unused Python view import | `backend_django/transit/views.py:21` (`Conflict`) | Never referenced in `views.py`; raised inside service modules cleanly | Remove unused import |
| Unused ASGI middleware imports | `backend_django/uniride/asgi.py:7, 9` (`AuthMiddlewareStack`, `AllowedHostsOriginValidator`) | Superseded by `OriginValidator(JWTWebSocketMiddleware(...), settings.CORS_ALLOWED_ORIGINS)` | Remove unused imports |
| Unused smoke script imports | `scripts/smoke_api.py:2` (`csv`, `hashlib`, `sys`, `urllib.error`) | Never referenced in `smoke_api.py` | Remove unused imports |
| Unused admin module imports | `backend_django/ids_analytics/admin.py:7`, `backend_django/telemetry/admin.py:6` (`from django.contrib import admin`) | Both apps store no standalone models (`ids_analytics` and `telemetry` operate on `transit`/`core` models); keep module docstrings, remove unused imports | Remove unused `admin` imports |
| Unused Python ASGI dependency | `backend_django/requirements.txt` (`daphne`) | Server runs exclusively via `uvicorn` in `Dockerfile`, `docker-compose.yml`, and `scripts/run-local.ps1`; zero code/deploy references to `daphne` | Remove `daphne` from `requirements.txt` |
| Redundant duplicate route prefix | `backend_django/uniride/urls.py:21` (`path("api/v1/ids/", include("ids_analytics.urls"))`) | Zero references across frontend, tests, scripts, or docs (`frontend` & tests use `/api/v1/analytics/`) | Remove duplicate `/api/v1/ids/` route include |
| Unused frontend API helper | `frontend/src/lib/api.ts:292-294` (`autocompleteStops`) | All UI callers use `autocompleteStopsDetailed`; zero imports of `autocompleteStops` | Remove unused export |
| Unused frontend npm dependencies | `frontend/package.json` (`clsx`, `tailwind-merge`) | Zero imports anywhere in `frontend/src/` | Remove only if `package-lock.json` remains valid for offline CI (`npm ci`) |
| Dead CSS selectors (legacy landing & analytics tabs) | `frontend/src/app/globals.css` (`14` classes) and `frontend/src/app/experience.css:121-131` (`.brand-divider`) | Superseded by current `experience.css` landing classes and `AnalysisSummary.tsx` / `AnimatedTabs`; zero TSX references | Remove confirmed dead selectors while keeping `.metric`, `.landing-section`, `.section-title`, `.boarding-pass`, `.analysis-results` |

### Category B — Refactor / Consolidate / Optimize (Preserve Exact Functionality)

| Area | Location | Issue Identified | Planned Refactoring |
|---|---|---|---|
| Repeated regex compilation in NLP loop | `backend_django/ids_analytics/sentiment_engine.py` | `analyze_feedback` compiles `re.search(r"\b" + re.escape(w) + r"\b", text.lower())` per keyword inside nested topic loops across ~902 reviews (~28k+ compiles per summary) | Precompile one case-insensitive regex pattern per topic once while keeping `TOPIC_KEYWORDS` and exact response fields unchanged |
| Duplicated date-range query parsing | `backend_django/transit/views.py:183-189` and `backend_django/transit/reports.py:37-43` | Identical `from`/`to` ISO date filtering with inline `from datetime import date` in `reports.py` | Extract shared `filter_date_range(queryset, params)` helper and clean up imports in `reports.py` |
| Duplicated schedule time display fallback | `frontend/src/app/schedules/page.tsx`, `frontend/src/components/SeatReservationModal.tsx`, `frontend/src/components/Workspace.tsx` | Three copies of `(t.departure_time_raw \|\| (t.departure_time ? t.departure_time.slice(0, 5) : "—"))` and matching arrival-time fallback | Extract `formatScheduleTime(raw, isoTime)` into `frontend/src/lib/api.ts` and reuse across all three files |
| Oversized frontend workspace module (1,716 lines) | `frontend/src/components/Workspace.tsx:1373-1716` | `RoutePlanner` sub-component lives inline inside `Workspace.tsx` | Extract `RoutePlanner` cleanly into `frontend/src/components/RoutePlannerPanel.tsx` matching `AnalyticsPanel.tsx` separation |

### Category C — Performance & Bug Fixes

| Issue | Location | Root Cause | Fix |
|---|---|---|---|
| N+1 SQL writes when marking notifications read | `backend_django/core/views.py:169-177` (`mark_all_notifications_read`) | Loops `for notification in unread: notification.read_by.add(request.user)` issuing one M2M query per unread announcement | Convert to batch relation addition via `request.user.read_notifications.add(*unread_ids)` when non-empty |
| Redundant VADER scoring on GET summary | `backend_django/ids_analytics/sentiment_engine.py` & `ids_analytics/views.py` | `generate_fleet_sentiment_summary` calls full `analyze_feedback` (running VADER sentiment scoring again) on every persisted row even though `sentiment_score` & `sentiment_label` are already persisted | Separate lightweight topic/flag analysis for stored feedback summaries while keeping POST & individual `analyze_feedback` output identical |

### Category D — KEEP (Protected Scope — Do Not Remove)

- **UET Lahore Authoritative Source & Data Layer:** `docs/UET_Lahore_Route_Schedule_Source.md`, `backend_django/transit/services/uet_source.py`, `backend_django/transit/services/uet_catalog.py`, `import_uet_routes.py`, `seed_demo.py`, compatibility alias `seed_data.py`, `scripts/validate_dataset.py`, and all 22 official routes (`Route-1..Route-22`, zero `Route-2A`, exact spellings/Urdu/blanks/repeated stops/timings/`NULL` coordinates).
- **Academic DSA Implementations & Fallbacks:** All public C# algorithms & utility methods (`RouteGraph.FindShortestPathDijkstra`, `FindOptimalPathAStar`, `UpdateCongestion`, 3-tuple `PathResult.Deconstruct`, `KDTree.FindNearest`, `FindKNearest`, `FindKNearestLinear`, `RangeSearch`, `Trie.FuzzySearch`, `SmartSearch`, `BKTree`, `BloomFilter.Clear`, `TheoreticalFalsePositiveRate`), `AlgorithmTests.cs`, `RegressionTests.cs`, and Python `dsa_client` fallback logic.
- **IDS ML & Trajectory Pipeline:** `AttendancePredictor` (RandomForest + LogisticRegression chronological holdout), `TrajectoryAnalyzer` (trajectory cleaning, DBSCAN, IsolationForest), `FeedbackSentimentEngine`, and `PAUSED_AWAITING_COORDINATES` / `UNAVAILABLE_NO_COORDINATES` guards.
- **Infrastructure, Runtime Drivers, Route Wrappers & Docs:**
  - `Pillow` (used by `qrcode` PNG generation in `transit/services/passes.py`)
  - `psycopg` & `dj-database-url` (PostgreSQL backend in `docker-compose.yml` & CI)
  - `channels-redis`, `uvicorn`, `reportlab`, `openpyxl`, `vaderSentiment`, `cryptography`, `drf-spectacular`
  - `uniride/wsgi.py` (standard WSGI entry point), `frontend/src/app/admin/page.tsx` & `driver/page.tsx` (URL convenience routes)
  - `transit/urls.py` route pairs actively referenced by UI/tests/scripts (`nearest-stops/` & `stops/nearest/`, `autocomplete-stops/` & `stops/autocomplete/`, `optimize-route/` & `routes/optimize/`)
  - `@types/react-dom`, `tailwindcss`, `postcss`, `autoprefixer` (used by `layout.tsx`, `globals.css`, `postcss.config.mjs`, TypeScript build)

