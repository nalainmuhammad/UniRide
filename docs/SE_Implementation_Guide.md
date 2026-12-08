# UniRide — Software Engineering (SE) Implementation Guide

This guide documents the **actual Software Engineering (SE) architecture, design patterns, quality practices, testing strategy, requirements traceability, and current codebase structure** of UniRide today.

---

## 1. System Architecture & Module Organization

UniRide separates user interface, business logic/persistence, and CPU-bound algorithmic workloads across three cleanly isolated tiers:

| Layer / Directory | Stack & Runtime | Primary Responsibilities | Key Files & Modules |
|---|---|---|---|
| **Presentation (`frontend/`)** | Next.js 15 App Router, React 19, TypeScript (strict), Leaflet CSS + custom CSS | Public landing & live map, searchable UET schedules, authentication pages, and role-specific operational workspaces (`STUDENT`, `DRIVER`, `ADMIN`) | [`api.ts`](file:///D:/UniRide_Project/frontend/src/lib/api.ts), [`resources.ts`](file:///D:/UniRide_Project/frontend/src/lib/resources.ts), [`Workspace.tsx`](file:///D:/UniRide_Project/frontend/src/components/Workspace.tsx) (1,373 lines), [`RoutePlannerPanel.tsx`](file:///D:/UniRide_Project/frontend/src/components/RoutePlannerPanel.tsx), [`AnalyticsPanel.tsx`](file:///D:/UniRide_Project/frontend/src/components/AnalyticsPanel.tsx), [`RecordManager.tsx`](file:///D:/UniRide_Project/frontend/src/components/RecordManager.tsx), [`LiveMap.tsx`](file:///D:/UniRide_Project/frontend/src/components/LiveMap.tsx) |
| **Application & Analytics (`backend_django/`)** | Django 5.2.18, DRF 3.16.1, Channels 4.2.0, Uvicorn ASGI 0.34.0, scikit-learn, pandas, VADER | Owns relational persistence, authentication/RBAC, atomic seat & boarding rules, exports, IDS ML pipelines, WebSockets, and mTLS RPC client | [`core/`](file:///D:/UniRide_Project/backend_django/core), [`transit/`](file:///D:/UniRide_Project/backend_django/transit), [`ids_analytics/`](file:///D:/UniRide_Project/backend_django/ids_analytics), [`telemetry/`](file:///D:/UniRide_Project/backend_django/telemetry), [`dsa_client/`](file:///D:/UniRide_Project/backend_django/dsa_client) |
| **Algorithm Engine (`dsa_service_csharp/`)** | .NET 10 ASP.NET Core Minimal API | Stateless per-request graph routing (`Dijkstra`/`A*`), `KDTree`, `Trie` + `BKTree`, and `BloomFilter` over mTLS `:5050` | [`Program.cs`](file:///D:/UniRide_Project/dsa_service_csharp/Program.cs), [`Contracts.cs`](file:///D:/UniRide_Project/dsa_service_csharp/DTOs/Contracts.cs), [`Algorithms/`](file:///D:/UniRide_Project/dsa_service_csharp/Algorithms) |
| **Ops, Validation & Infra (`scripts/`, `deploy/`)** | PowerShell, Python, Docker Compose, Nginx | Setup, mTLS certificate generation, reproducible seeding & validation, CI pipeline, and Nginx TLS/caching gateway | [`docker-compose.yml`](file:///D:/UniRide_Project/docker-compose.yml), [`nginx.conf`](file:///D:/UniRide_Project/deploy/nginx.conf), [`ci.yml`](file:///D:/UniRide_Project/.github/workflows/ci.yml), [`validate_dataset.py`](file:///D:/UniRide_Project/scripts/validate_dataset.py) |

### Backend App Responsibilities & Module Relationships
- **`core`:** Custom [`User`](file:///D:/UniRide_Project/backend_django/core/models.py#L12-L46) (via custom [`UserManager`](file:///D:/UniRide_Project/backend_django/core/managers.py) assigning `ADMIN` role on `create_superuser`), `StudentProfile`, `DriverProfile`, `Notification`, `IncidentAlert`, JWT login/refresh/blacklist, batched `mark_all_notifications_read`, [`permissions.py`](file:///D:/UniRide_Project/backend_django/core/permissions.py), RFC 7807 [`exceptions.py`](file:///D:/UniRide_Project/backend_django/core/exceptions.py), JSON [`logging.py`](file:///D:/UniRide_Project/backend_django/core/logging.py), [`health.py`](file:///D:/UniRide_Project/backend_django/core/health.py), and AST [`rtm.py`](file:///D:/UniRide_Project/backend_django/core/rtm.py).
- **`transit`:** Models (`Bus`, `Stop`, `Route`, `RouteStop`, `Schedule`, `Attendance`, `Booking`, `Waitlist`, `Feedback`, `DriverAttendance`, `GpsTelemetryLog`, `ServiceDay`), atomic workflows in `services/`, CSV/XLSX/PDF report exports ([`reports.py`](file:///D:/UniRide_Project/backend_django/transit/reports.py)), bulk attendance admin actions ([`attendance_admin.py`](file:///D:/UniRide_Project/backend_django/transit/attendance_admin.py)), and ViewSets/DSA endpoints ([`views.py`](file:///D:/UniRide_Project/backend_django/transit/views.py)).
- **`ids_analytics`:** Analytics over `transit` & `core` data (`AttendancePredictor`, `TrajectoryAnalyzer`, `FeedbackSentimentEngine`, dashboard summary) — defines zero standalone DB models.
- **`telemetry`:** `live_fleet_telemetry_view`, shared `publish_position`, `JWTWebSocketMiddleware`, and Channels consumers — persists location updates via `transit.Bus` and `transit.GpsTelemetryLog`.
- **`dsa_client`:** Decoupled HTTPS mTLS RPC client + `CircuitBreaker` + deterministic Python fallbacks; prevents tight coupling or runtime dependency failures against C#.

---

## 2. Database Schema & Data Integrity Decisions

Designed cleanly in [`core/models.py`](file:///D:/UniRide_Project/backend_django/core/models.py) and [`transit/models.py`](file:///D:/UniRide_Project/backend_django/transit/models.py) (`transit` migration `0004` handles UET Lahore catalog structures):
- **Shift-Separated Ordered Stops (`RouteStop`):** Replaces earlier unique `(route, stop)` constraints with `UniqueConstraint(fields=["route", "shift_direction", "sequence_order"], name="route_shift_sequence_unique")`, supporting intentional repeated stops (`Defence Mor` on `Route-3`, `Expo Center` x2 on `Route-12`, etc.), bilingual/multiline labels, blank source labels (`is_blank_label`), and separate `MORNING` vs. `AFTERNOON` stop directions.
- **Unapproved Coordinate & Timing Nullability:** `Stop.latitude/longitude`, `Bus.current_latitude/current_longitude`, `Route.total_distance_km`, `Route.estimated_duration_min`, `RouteStop.scheduled_time/interval_minutes`, and `Schedule.departure_time/expected_arrival_time` remain nullable while raw published timetable strings (`*_raw`) preserve source text verbatim.
- **Database-Level Concurrency Invariants:**
  - `Booking` uses conditional partial unique constraints (`booking_active_seat` on `(schedule, seat_number, booking_date)` where `status="CONFIRMED"`, and `booking_active_student` on `(student, schedule, booking_date)`).
  - `Attendance` enforces `attendance_student_trip_date` `(student, schedule, date)` and `attendance_token_once` on non-empty `qr_hash_token`, guaranteeing zero replay/duplicate check-ins even under concurrent driver scans.
- *(Note on legacy model comments: class docstrings inside [`transit/models.py`](file:///D:/UniRide_Project/backend_django/transit/models.py#L172-L243) still mention earlier C# AVL Tree / Max-Heap / Counting Bloom phrasing; actual booking/waitlist execution happens strictly via SQL row locking in [`reservations.py`](file:///D:/UniRide_Project/backend_django/transit/services/reservations.py), and Bloom filtering is a standard bit-array precheck in [`BloomFilter.cs`](file:///D:/UniRide_Project/dsa_service_csharp/Algorithms/BloomFilter.cs).)*

---

## 3. Design Patterns & Engineering Principles Genuinely Reflected in Code

| Principle / Pattern | Concrete Implementation in UniRide | Engineering Purpose |
|---|---|---|
| **Service Layer & Transactional Atomicity** | [`boarding.py`](file:///D:/UniRide_Project/backend_django/transit/services/boarding.py), [`reservations.py`](file:///D:/UniRide_Project/backend_django/transit/services/reservations.py), [`manual_attendance.py`](file:///D:/UniRide_Project/backend_django/transit/services/manual_attendance.py), [`graph.py`](file:///D:/UniRide_Project/backend_django/transit/services/graph.py), [`uet_catalog.py`](file:///D:/UniRide_Project/backend_django/transit/services/uet_catalog.py) | Isolates `@transaction.atomic` and `select_for_update()` row locking, capacity checks, waitlist promotion, and snapshot transformation out of DRF controllers. *(Single Responsibility)* |
| **Circuit Breaker + Deterministic Fallback** | [`DSAClient`](file:///D:/UniRide_Project/backend_django/dsa_client/client.py#L15-L70) (`CLOSED` → `OPEN` after `5` failures → `HALF_OPEN` after `30s`) | Prevents cascading latency when the C# engine is offline (`fallbackUsed: true`) without swallowing genuine logic bugs. |
| **RBAC Policy Composition** | [`core/permissions.py`](file:///D:/UniRide_Project/backend_django/core/permissions.py) (`IsAdmin`, `AdminWritePublicRead`, `IsDriverOrAdmin`, `IsStudent`) | Enforces explicit role boundaries across every API endpoint and viewset (`401`/`403`) rather than checking roles ad hoc inside view methods. *(Open/Closed & SRP)* |
| **View Mixins & Archive Soft-Deletes** | [`PublicEdgeCacheMixin`, `PrivateNoCacheMixin`, `ArchiveViewSet`](file:///D:/UniRide_Project/backend_django/transit/views.py#L25-L54) | Separates cache-control response policies cleanly from resource CRUD logic and converts `DELETE` actions on catalog entities to `is_active = False` preservation. |
| **RFC 7807 Problem Details + Safe Serialization** | [`core/exceptions.py`](file:///D:/UniRide_Project/backend_django/core/exceptions.py), [`reports.py:safe_cell`](file:///D:/UniRide_Project/backend_django/transit/reports.py#L14-L16) | Normalizes all API exceptions to `application/problem+json` and sanitizes spreadsheet formula-injection prefixes (`=`, `+`, `-`, `@`, `\t`, `\r`) in CSV/XLSX exports. |
| **DRY Shared Helpers & UI Modularity** | `filter_date_range` (`transit/views.py` + `reports.py`), `_TOPIC_PATTERNS` (`sentiment_engine.py`), `formatScheduleTime` (`frontend/src/lib/api.ts`), [`RoutePlannerPanel.tsx`](file:///D:/UniRide_Project/frontend/src/components/RoutePlannerPanel.tsx), [`AnalyticsPanel.tsx`](file:///D:/UniRide_Project/frontend/src/components/AnalyticsPanel.tsx) | Eliminated duplicated date-range query parsing, redundant regex compilations, N+1 notification M2M inserts, inline time formatting copies, `348` lines of dead CSS, and monolithic component bloat inside `Workspace.tsx`. |
| **Stateless Snapshot Boundary (DIP/Isolation)** | [`Contracts.cs`](file:///D:/UniRide_Project/dsa_service_csharp/DTOs/Contracts.cs) + [`Program.cs`](file:///D:/UniRide_Project/dsa_service_csharp/Program.cs) | C# microservice holds no DB connections or domain ORM coupling; Django transforms DB rows into bounded JSON DTOs per request. |

---

## 4. API Design, Health Checks & Traceability

- **Canonical Versioned REST API ([`uniride/urls.py`](file:///D:/UniRide_Project/backend_django/uniride/urls.py)):**
  - `/api/v1/auth/` (`core.urls` — login, refresh, register, logout, profile, users, notifications + `read-all/`, incidents + `resolve/`)
  - `/api/v1/transit/` (`transit.urls` — CRUD viewsets + `reports/export/`, `pass/`, `passes/precheck/`, `attendance/check-in/`, `attendance/bulk/`, `attendance/manual/`, `driver-attendance/bulk/`, `driver-shift/`, `seats/reserve/`, `nearest-stops/`, `autocomplete-stops/`, `optimize-route/`)
  - `/api/v1/telemetry/` (`telemetry.urls` — `live-fleet/`)
  - `/api/v1/analytics/` (`ids_analytics.urls` — `demand-forecast/`, `student-risks/`, `bottlenecks/`, `sentiment/`, `dashboard-summary/`) — duplicate `/api/v1/ids/` mount was removed during cleanup.
  - `/api/schema/` & `/api/docs/` (`drf-spectacular` OpenAPI 3 & Swagger UI).
- **Readiness Health Endpoint (`SE-REC`, [`core/health.py`](file:///D:/UniRide_Project/backend_django/core/health.py)):** Verifies DB (`SELECT 1`) and cache round-trip; returns `200 {"status": "healthy"}` or `503 {"status": "unavailable"}`.
- **Automated AST Requirements Traceability Matrix ([`core/rtm.py`](file:///D:/UniRide_Project/backend_django/core/rtm.py) → [`docs/RTM_REPORT.md`](file:///D:/UniRide_Project/docs/RTM_REPORT.md)):**
  - `TraceabilityScanner` scans `@requirement("REQ-ID", ...)` decorators across production modules and test cases, linking **all `16/16` tracked requirements** (`CN-A`, `CN-B`, `CN-POLL`, `CORE-AUTH`, `CORE-BOARD`, `CORE-PASS`, `CORE-PROFILE`, `CORE-RESERVE`, `DSA-A`, `DSA-B`, `DSA-C`, `DSA-D`, `IDS-A`, `IDS-B`, `IDS-C`, `SE-REC`) to both implementation code and passing tests.

---

## 5. Testing, CI/CD & Verification Status

GitHub Actions ([`.github/workflows/ci.yml`](file:///D:/UniRide_Project/.github/workflows/ci.yml)) defines three jobs:
1. **`backend`** (`ubuntu-latest` + PostgreSQL 16): `manage.py check`, `makemigrations --check --dry-run`, `manage.py test core transit ids_analytics telemetry --noinput`, `manage.py migrate`, `seed_demo --students 3000 --month 2026-09`, and `scripts/validate_dataset.py`.
2. **`algorithms`** (`ubuntu-latest` + .NET `10.0.x`): `dotnet test dsa_service_csharp/UniRide.DSA.Tests/UniRide.DSA.Tests.csproj --configuration Release`.
3. **`frontend`** (`ubuntu-latest` + Node 22): `npm ci`, `npm run typecheck` (`tsc --noEmit`), and `npm run build`.

### Latest Locally Executed Post-Refactor Verification Results

| Check | Outcome | Exact Result |
|---|---|---|
| Django System & Migrations (`manage.py check`, `makemigrations --check`) | **PASS** | `System check identified no issues (0 silenced).`; `No changes detected`. |
| Django Unit & Workflow Suite (`core`, `transit`, `ids_analytics`, `telemetry`) | **PASS** | **83 tests** passed in 23.484s (`0` failures, includes concurrency, RBAC, expiry, `mark_all_notifications_read`, health `503`, `CircuitBreaker` recovery). |
| C# DSA xUnit Suite (`UniRide.DSA.Tests`) | **PASS** | **10 passed, 0 failed, 0 skipped** (`74 ms` in Release config). |
| Live mTLS Integration (`:5050`) + `verify_mtls.py` | **PASS** | Client cert accepted, certless rejected, bad API key → `401`; UET parity + Graph/Autocomplete/Bloom confirmed `fallbackUsed: false`. |
| Dataset Integrity (`scripts/validate_dataset.py`) | **PASS** | Verified `22` UET routes (no `Route-2A`), `229` stops, `474` route stops, `3,000` synthetic students, `132,000` attendance rows, `0` GPS rows, and `12` SHA-256 matched CSVs. |
| Frontend Typecheck & Production Build (`tsc --noEmit`, `next build`) | **PASS** | `0` TS errors; built `13/13` static Next.js routes cleanly in 3.3s. |
| Code Hygiene (`pip check` & `scripts/audit_sources.py`) | **PASS** | Zero broken pip requirements; `178` files indexed / `83` Python files syntax-parsed cleanly; `0` dead CSS selectors across `globals.css` & `experience.css`. |
| **Not Run Locally** | **Blocked / External** | Remote GitHub Actions re-run awaits push; Docker/Nginx container runtime (`docker-compose.yml`, `deploy/nginx.conf`) could not run locally because Docker/Nginx are not installed on this Windows machine. Note also [`docs/SRS.md`](file:///D:/UniRide_Project/docs/SRS.md) and [`docs/SDD.md`](file:///D:/UniRide_Project/docs/SDD.md) remain preserved original baseline specs rather than rewritten to match v2 post-cleanup edits. |
