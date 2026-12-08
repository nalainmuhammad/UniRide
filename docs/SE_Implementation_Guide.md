# UniRide — Software Engineering (SE) Implementation Guide

This guide documents how UniRide implements the Software Engineering requirements defined in Section 6.4 of [`UniRide_Combined_Project_Proposal_Updated.docx`](file:///D:/UniRide_Project/docs/UniRide_Combined_Project_Proposal_Updated.docx): structured architecture & design documentation, automated CI testing, OpenAPI contracts, failure & recovery testing, and an AST-generated Requirements Traceability Matrix (RTM).

---

## 1. System Architecture & Engineering Patterns

UniRide separates responsibilities across **three runtimes** with clear security and domain boundaries:

1. **Presentation Layer (`frontend/`)**: Next.js 15 (App Router, React 19, TypeScript) rendering role-specific dashboards (`/admin`, `/driver`, `/dashboard/student`, `/schedules`) and consuming REST endpoints through a single typed wrapper ([`api.ts`](file:///D:/UniRide_Project/frontend/src/lib/api.ts)).
2. **Core Application & Analytics Layer (`backend_django/`)**: Modular Django 5 + DRF + Channels (ASGI via Uvicorn):
   - **`core`**: Custom `User`, `StudentProfile`, `DriverProfile`, `Notification`, `IncidentAlert`, JWT authentication, RBAC policies, RFC 7807 error formatting, `/health/` readiness probe, and AST RTM scanner.
   - **`transit`**: Domain models (`Bus`, `Route`, `Stop`, `RouteStop`, `Schedule`, `Attendance`, `Booking`, `Waitlist`, `Feedback`, `DriverAttendance`, `GpsTelemetryLog`, `ServiceDay`), atomic service layer, CRUD viewsets, CSV/Excel report exports, and DSA orchestration endpoints.
   - **`ids_analytics`**: Data cleaning, demand forecasting, absence risk scoring, DBSCAN congestion clustering, and VADER sentiment analytics.
   - **`telemetry`**: Live fleet polling REST view + authenticated Django Channels WebSockets (`BusTrackingConsumer`, `DriverTelemetryConsumer`, `NotificationConsumer`).
   - **`dsa_client`**: Resilient asynchronous service client with circuit breaker and local deterministic fallbacks.
3. **Algorithm Compute Microservice (`dsa_service_csharp/`)**: Stateless .NET 10 ASP.NET Core Minimal API exposing C# DSA structures (`RouteGraph`, `KDTree`, `Trie`, `BKTree`, `BloomFilter`) over mTLS + `X-Internal-Api-Key`.

### Design Patterns Applied

| Pattern | Exact File(s) | Purpose & Engineering Benefit |
|---|---|---|
| **Service Layer** | [`boarding.py`](file:///D:/UniRide_Project/backend_django/transit/services/boarding.py), [`reservations.py`](file:///D:/UniRide_Project/backend_django/transit/services/reservations.py), [`graph.py`](file:///D:/UniRide_Project/backend_django/transit/services/graph.py), [`manual_attendance.py`](file:///D:/UniRide_Project/backend_django/transit/services/manual_attendance.py) | Keeps transactions (`@transaction.atomic`, `select_for_update`), duplicate-scan rules, waitlist promotion, and snapshot builders out of DRF views. |
| **Circuit Breaker + Fallback** | [`dsa_client/client.py:15-70`](file:///D:/UniRide_Project/backend_django/dsa_client/client.py#L15-L70) | Prevents cascading timeouts when the C# microservice goes down (`CLOSED` → opens after 5 failures → `HALF_OPEN` probe after `30s` → local Python fallback). |
| **Role-Based Access Control (RBAC)** | [`core/permissions.py:1-22`](file:///D:/UniRide_Project/backend_django/core/permissions.py#L1-L22) | Centralized policy classes (`IsAdmin`, `AdminWritePublicRead`, `IsDriverOrAdmin`, `IsStudent`) reused uniformly across ViewSets and `@api_view`s. |
| **RFC 7807 Problem Details** | [`core/exceptions.py:10-54`](file:///D:/UniRide_Project/backend_django/core/exceptions.py#L10-L54) | Normalizes all DRF errors into structured JSON (`application/problem+json` with `type`, `title`, `status`, `detail`, `instance`, `code`). |
| **View Mixins for Edge Caching** | [`transit/views.py:25-43`](file:///D:/UniRide_Project/backend_django/transit/views.py#L25-L43) | Separates `PublicEdgeCacheMixin` (`public, max-age=300`) from `PrivateNoCacheMixin` (`private, no-store`) without duplicating header logic. |
| **AST Requirement Traceability** | [`core/rtm.py:1-94`](file:///D:/UniRide_Project/backend_django/core/rtm.py#L1-L94) | Links `@requirement("REQ-ID", ...)` decorators on production views and test methods into [`docs/RTM_REPORT.md`](file:///D:/UniRide_Project/docs/RTM_REPORT.md). |

---

## 2. Automated CI Pipeline & Verification (`ci.yml`)

GitHub Actions ([`.github/workflows/ci.yml`](file:///D:/UniRide_Project/.github/workflows/ci.yml)) automates checks on every push and pull request across three independent jobs:

1. **`backend`** (`ubuntu-latest` + PostgreSQL 16 service):
   - Installs dependencies (`backend_django/requirements.txt`).
   - Runs `manage.py check`, `manage.py makemigrations --check --dry-run`, `manage.py test core transit ids_analytics telemetry --noinput`, `manage.py migrate --noinput`, `manage.py seed_demo --students 3000 --month 2026-09`, and `python scripts/validate_dataset.py`.
2. **`algorithms`** (`ubuntu-latest` + .NET `10.0.x`):
   - Runs `dotnet test dsa_service_csharp/UniRide.DSA.Tests/UniRide.DSA.Tests.csproj --configuration Release`.
3. **`frontend`** (`ubuntu-latest` + Node 22):
   - Runs `npm ci`, `npm run typecheck`, and `npm run build` inside `frontend/`.

> **Root-Cause Diagnosis of Previous GitHub CI Failure**:
> In commit `7ed5290`, `RouteGraph.BuildResult` began returning `EstimatedMinutes = (cost / 30.0) * 60.0` (`36.0` min for an `18.0`-cost path), while `AlgorithmTests.RouteGraph_AStar_SelectsMinimumCongestionCost` still asserted `Assert.Equal(18.0, cost, precision: 6)` on the 3rd tuple field (`AlgorithmTests.cs:line 27`), causing the `algorithms` job to fail (`Expected: 18, Actual: 36`). Updating the assertion to verify both `TotalDistanceKm == 18.0` and `EstimatedMinutes == 36.0` resolved the failure; all 8 xUnit tests now pass.

---

## 3. Failure & Recovery Verification (`SE-REC`)

Section 6.4 explicitly requires failure and recovery tests (such as stopping the C# service or database unavailability):

1. **Readiness / Database Outage Probe ([`core/health.py:7-18`](file:///D:/UniRide_Project/backend_django/core/health.py#L7-L18))**:
   - Executes `SELECT 1` on PostgreSQL/SQLite and read/write verification on Redis/LocMem cache.
   - Returns HTTP `200 {"status": "healthy"}` normally, or **HTTP `503 {"status": "unavailable"}`** when database or cache checks raise an exception.
   - Verified in `telemetry/tests.py::test_health_endpoint_healthy_and_db_failure`.
2. **C# Microservice Outage & Circuit Breaker Recovery ([`dsa_client/client.py:15-70`](file:///D:/UniRide_Project/backend_django/dsa_client/client.py#L15-L70))**:
   - When the C# service refuses connections or exceeds its `2.0s` timeout, `DSAClient._call` logs the outage, increments `CircuitBreaker.record_failure()`, trips `OPEN` after `5` consecutive failures (preventing wasted socket timeouts for `30s`), transitions to `HALF_OPEN` after cooldown, and returns `CLOSED` once a probe succeeds.
   - Meanwhile, callers still receive valid outputs via deterministic Python fallbacks (`fallbackUsed: True`), verified across `telemetry/tests.py` (`test_circuit_breaker_open_half_open_closed`, `test_dsa_service_outage_falls_back_gracefully`) and `transit/tests.py` (`test_optimize_route_scenarios_and_comparison` runs with `DSA_SERVICE_URL=""`).

---

## 4. API Documentation & Traceability Artifacts

- **OpenAPI / Swagger Schema**: Enabled via `drf-spectacular` (`DEFAULT_SCHEMA_CLASS: "drf_spectacular.openapi.AutoSchema"` in `uniride/settings.py:138`, exposed in `uniride/urls.py`).
- **Requirements Traceability Matrix (`core/rtm.py` → `docs/RTM_REPORT.md`)**:
  - `TraceabilityScanner` parses Python ASTs (excluding migrations/venvs), distinguishes production functions/classes (`kind="code"`) from tests (`kind="test"`), and outputs a Markdown RTM table.
  - **Current Coverage**: **16 requirement IDs** (`CN-A`, `CN-B`, `CN-POLL`, `CORE-AUTH`, `CORE-BOARD`, `CORE-PASS`, `CORE-PROFILE`, `CORE-RESERVE`, `DSA-A`, `DSA-B`, `DSA-C`, `DSA-D`, `IDS-A`, `IDS-B`, `IDS-C`, `SE-REC`) — all **16/16** linked to both implementation code and passing automated tests.
- **Software Engineering Docs**: [`docs/SRS.md`](file:///D:/UniRide_Project/docs/SRS.md), [`docs/SDD.md`](file:///D:/UniRide_Project/docs/SDD.md), [`docs/ARCHITECTURE.md`](file:///D:/UniRide_Project/docs/ARCHITECTURE.md), [`docs/PRD.md`](file:///D:/UniRide_Project/docs/PRD.md).

---

## 5. Completed vs. Remaining SE Work

| Area | Status | Notes |
|---|---|---|
| Clean modular architecture & Service Layer | **Completed** | Old extra code (`operations.py`, `chaos_engine.py`, `digital_twin_sim.py`, etc.) cleanly removed. |
| GitHub Actions CI & automated tests | **Completed (Verified Locally)** | `77` Django tests + `8` xUnit tests + Next.js typecheck/build pass locally after alignment. Remote GitHub Actions re-run awaits `git push`. |
| Failure & recovery tests | **Completed** | C# outage fallback, CircuitBreaker states, and DB failure 503 verified. |
| Automated AST RTM | **Completed** | `16/16` requirements verified in [`docs/RTM_REPORT.md`](file:///D:/UniRide_Project/docs/RTM_REPORT.md). |
| OpenAPI docs | **Completed** | Configured via `drf-spectacular`. |
| SRS/UML doc alignment & weekly review logs | **Partial** | Legacy [`docs/SRS.md`](file:///D:/UniRide_Project/docs/SRS.md) and [`docs/SDD.md`](file:///D:/UniRide_Project/docs/SDD.md) date from earlier revisions and should have final UML/weekly-review entries refreshed against the simplified proposal. |

