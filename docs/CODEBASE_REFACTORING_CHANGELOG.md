# UniRide Codebase Refactoring Changelog

**Date:** 2026-12-08  
**Base Audit Report:** [CODEBASE_AUDIT_REPORT.md](file:///D:/UniRide_Project/docs/CODEBASE_AUDIT_REPORT.md)  
**Detailed Report:** [CODEBASE_REFACTORING_REPORT.md](file:///D:/UniRide_Project/docs/CODEBASE_REFACTORING_REPORT.md)

---

## Deleted / Pruned Files

| Path | Category | Reason |
|---|---|---|
| `db.sqlite3` (root) | Category A | 0-byte orphaned empty SQLite file at repo root; active database is `backend_django/db.sqlite3`. |

---

## Added Files

| Path | Category | Purpose |
|---|---|---|
| `frontend/src/components/RoutePlannerPanel.tsx` | Category B | Extracted self-contained route optimization, Trie/BK-Tree autocomplete, and K-D tree nearest-stop UI component out of `Workspace.tsx`, unifying 3 duplicate stop `<option>` label expressions via `formatStopOptionLabel`. |
| `docs/CODEBASE_AUDIT_REPORT.md` | Governance | Pre-cleanup audit classification report documenting Categories A/B/C/D prior to destructive modifications. |
| `docs/CODEBASE_REFACTORING_REPORT.md` | Governance | Complete 17-section post-refactoring technical report & verification record. |
| `docs/CODEBASE_REFACTORING_CHANGELOG.md` | Governance | File-by-file summary of all additions, edits, removals, and protected assets. |

---

## Modified Files

### Backend (Django / Python)

| File | Category | Summary of Changes |
|---|---|---|
| `backend_django/uniride/asgi.py` | Category A | Removed unused `AuthMiddlewareStack` and `AllowedHostsOriginValidator` imports (superseded by `OriginValidator(JWTWebSocketMiddleware(...), ...)`). |
| `backend_django/uniride/urls.py` | Category A | Removed unreferenced duplicate `/api/v1/ids/` URL prefix (`ids_analytics` remains canonically mounted at `/api/v1/analytics/`). |
| `backend_django/core/views.py` | Category C | Replaced N+1 loop (`for notification in unread: notification.read_by.add(request.user)`) in `mark_all_notifications_read` with batched M2M assignment `request.user.read_notifications.add(*unread)` guarded by non-empty check. |
| `backend_django/core/tests.py` | Category A & C | Removed unused `RegisterSerializer`, `UserSerializer`, and `NotificationSerializer` imports; added `NotificationTests.test_mark_all_notifications_read` covering role scoping, read-all persistence, and empty-unread repeat calls. |
| `backend_django/dsa_client/client.py` | Category A | Removed unused `import math` (`haversine` is imported from `transit.services.graph`). |
| `backend_django/transit/views.py` | Category A & B | Removed unused `Conflict` import; extracted shared `filter_date_range(queryset, params)` helper and applied it in `AttendanceViewSet.get_queryset`. |
| `backend_django/transit/reports.py` | Category B | Replaced inline duplicated `from`/`to` date parsing (and local `from datetime import date`) with shared `filter_date_range` helper imported from `transit.views`. |
| `backend_django/transit/tests.py` | Category A | Removed unused `timedelta`, `Attendance`, and `Waitlist` imports. |
| `backend_django/ids_analytics/sentiment_engine.py` | Category B & C | Precompiled combined case-insensitive regex patterns per topic (`_TOPIC_PATTERNS`) via helper `_detect_topics`; updated `generate_fleet_sentiment_summary` to reuse stored `sentiment_score` rather than re-running VADER scoring across every feedback record on GET summaries (while preserving identical schema, thresholds, and POST/single-review behavior). |
| `backend_django/ids_analytics/admin.py` | Category A | Removed unused `from django.contrib import admin` import while retaining architectural explanatory comment. |
| `backend_django/telemetry/admin.py` | Category A | Removed unused `from django.contrib import admin` import while retaining architectural explanatory comment. |
| `backend_django/requirements.txt` | Category A | Removed unused `daphne==4.1.2` (project uses `uvicorn`) and unimported transitive pins `PyJWT==2.10.1` and `python-dateutil==2.9.0.post0` (pulled automatically by `djangorestframework-simplejwt` and `pandas`); verified `pip check` reports zero broken dependencies. |

### Frontend (Next.js / TypeScript / CSS)

| File | Category | Summary of Changes |
|---|---|---|
| `frontend/package.json` & `frontend/package-lock.json` | Category A | Uninstalled unused packages `clsx` and `tailwind-merge` cleanly via `npm uninstall --offline` so `package-lock.json` stays synchronized for CI `npm ci`. |
| `frontend/src/lib/api.ts` | Category A & B | Removed unused export `autocompleteStops`; added shared `formatScheduleTime(raw, isoTime)` utility. |
| `frontend/src/app/schedules/page.tsx` | Category B | Replaced inline departure/arrival raw/ISO time formatting fallbacks with `formatScheduleTime`. |
| `frontend/src/components/SeatReservationModal.tsx` | Category B | Replaced inline schedule departure time fallback with `formatScheduleTime`. |
| `frontend/src/components/Workspace.tsx` | Category B | Reduced size from 1,716 to 1,373 lines by extracting inline `RoutePlanner` to `RoutePlannerPanel.tsx`, removing unused `autocompleteStopsDetailed` import, and adopting `formatScheduleTime`. |
| `frontend/src/app/globals.css` | Category A | Removed 348 lines of verified dead CSS selectors across 14 unused classes (`.landing-hero`, `.hero-copy`, `.hero-footnote`, `.hero-art`, `.art-label`, `.art-ticket`, `.landing-stats`, `.feature-grid`, `.landing-cta`, `.pass-meta`, `.analysis-tabs`, `.result-value`, `.analytics-panel`, `.metrics-grid`) while retaining active selectors including `.metric`, `.landing-section`, `.section-title`, `.map-section`, `.analysis-results`, and `.boarding-pass`. |
| `frontend/src/app/experience.css` | Category A | Removed superseded `.public-header .brand { font-size: 0; }` declaration and unused `.brand-divider` rules (`+0/-9` lines). |

### Scripts & Documentation

| File | Category | Summary of Changes |
|---|---|---|
| `scripts/smoke_api.py` | Category A | Removed unused `csv`, `hashlib`, `sys`, and `urllib.error` imports. |
| `docs/RTM_REPORT.md` | Governance | Regenerated from AST `@requirement(...)` annotations via `TraceabilityScanner` (`16` requirement keys tracked). |
| `docs/SOURCE_INVENTORY.md` | Governance | Re-indexed repository files and SHA-256 checksums via `scripts/audit_sources.py`. |

---

## Explicitly Unchanged Protected Modules (Category D)

- `docs/UET_Lahore_Route_Schedule_Source.md`
- `backend_django/transit/services/uet_source.py`, `uet_catalog.py`, `graph.py`, `boarding.py`, `reservations.py`, `manual_attendance.py`
- `backend_django/transit/management/commands/import_uet_routes.py`, `seed_demo.py`, `seed_data.py`
- `dsa_service_csharp/**` (`RouteGraph`, `KDTree`, `Trie`, `BKTree`, `BloomFilter`, `Program.cs`, `UniRide.DSA.Tests`)
- `backend_django/ids_analytics/attendance_predictor.py`, `trajectory_analyzer.py`
- `backend_django/core/{models,serializers,permissions,health,urls,managers,middleware}.py`
- `backend_django/uniride/{wsgi,settings}.py`
- `scripts/{validate_dataset,verify_mtls,audit_sources,configure,create_certificates}.py` & `docker-compose.yml`, `deploy/nginx.conf`, `.github/workflows/ci.yml`

