# UniRide — Implemented Architecture

Describes the **currently executing architecture** across Next.js 15, Django 5 / Uvicorn ASGI, and the stateless ASP.NET Core .NET 10 DSA microservice.

```mermaid
flowchart LR
  Browser["Browser: Next.js 15 / React 19"] --> Gateway["Nginx Reverse Proxy (:80 / :443)<br/>deploy/nginx.conf"]
  Gateway --> Next["Next.js App Router Frontend"]
  Gateway --> Django["Django 5 REST + Channels Uvicorn ASGI"]
  Django --> DB[("PostgreSQL 16 (Prod) / SQLite (Local Dev)")]
  Django --> Redis[("Redis 7.4 (Prod Cache & Channel Layer) / LocMem (Local)")]
  Django -->|"mTLS :5050 + X-Internal-Api-Key + 2.0s Timeout"| DSA["C# .NET 10 Minimal API: Request-Local DSA"]
  Django --> IDS["pandas / scikit-learn / VADER Analytics"]
```

Local development (`scripts/run-local.ps1`) runs Next.js on `127.0.0.1:3000`, Django/Uvicorn ASGI on `127.0.0.1:8000`, and C# Kestrel on `:5050` with generated local mTLS certificates in `.local/certs/`. Production (`DEBUG=False`) enforces strong `SECRET_KEY`, PostgreSQL, Redis, HSTS, and TLS headers (`uniride/settings.py`).

## State & Authorization

Django owns all persistent relational state. The C# service receives bounded per-request JSON snapshots (`Program.cs`) and holds zero database credentials or shared mutable state.

Roles are `STUDENT`, `DRIVER`, and `ADMIN`. Public registration (`/api/v1/auth/register/`) creates students only; staff provisioning and fleet mutations require `ADMIN`. Drivers scan and report telemetry strictly for their assigned schedules; admins can manage fleet operations, bulk corrections, and exports. Public unauthenticated reads expose fleet buses, UET routes, stops, and schedules.

JWT access tokens use HS256 within Django (`60m` access, `14d` rotating/blacklisted refresh) stored in browser `sessionStorage`. WebSockets authenticate via `JWTWebSocketMiddleware` reading subprotocol `token.<JWT>` (keeping tokens out of query strings) wrapped in `OriginValidator` (`uniride/asgi.py`).

## Transactional Transport Workflows

- **Reservations & Waitlists (`transit/services/reservations.py`):** Acquire `Schedule.objects.select_for_update()` before evaluating active bookings and walk-in boardings, enforced with partial unique SQL constraints (`booking_active_seat`, `booking_active_student`). Cancelling promotes eligible waitlisted students atomically inside the same transaction. *(PostgreSQL is required for multi-worker concurrency in production.)*
- **Boarding Passes (`transit/services/boarding.py`):** Signs 30-second timestamped payloads (`student`, `schedule`, `date`, `nonce`) using `django.core.signing`. Optional Bloom pre-screening (`POST /api/v1/transit/passes/precheck/`) hashes tokens via SHA-256 and queries C# (`MightContain`); admission is always decided solely by cryptographic expiry checks, eligibility checks, duplicate protection (`attendance_token_once`), and row-locked capacity checks.
- **Manual Corrections & Shifts (`manual_attendance.py`, `attendance_admin.py`):** Individual and atomic bulk student/driver attendance edits retain the marking administrator account and method (`MANUAL` vs `QR_SIGNED` vs `DRIVER`).

## UET Lahore Route Data, DSA & IDS

- **Authoritative UET Data (`docs/UET_Lahore_Route_Schedule_Source.md`):** `22` verified active routes (`Route-1`..`Route-22`, excluding `Route-2A`), `229` active stops (preserving bilingual English+Urdu, intentional duplicates, blank labels, `'0'`, and spacing verbatim), `474` morning/afternoon `RouteStop` entries, and `120` schedules.
- **Coordinates & Telemetry Pause:** Stop coordinates remain `NULL` (`latitude=None, longitude=None`) awaiting review in [`UET_Lahore_Stop_Coordinates_Review.md`](file:///D:/UniRide_Project/docs/UET_Lahore_Stop_Coordinates_Review.md); synthetic GPS telemetry is paused at `0` rows (`PAUSED_AWAITING_COORDINATES`), `KDTree` lookup returns `UNAVAILABLE_NO_COORDINATES`, and `RouteGraph` runs exact timetable-interval Dijkstra (`astarAvailable: false`) until coordinates are approved.
- **Algorithms & Resilience:** `DSAClient` trips `CircuitBreaker` after `5` consecutive failures (`30s` recovery cooldown) and executes local Python fallbacks (`fallbackUsed: true`). `Trie` + `BKTree` handle prefix and Levenshtein fuzzy stop autocomplete live over mTLS.
- **IDS Analytics (`ids_analytics/`):** Demand forecasting (`RandomForestRegressor` vs rolling baseline) and absence risk (`LogisticRegression`) evaluate `MORNING` attendance with strictly lagged past features and a `75%` chronological holdout (`900s` bundle cache). `FeedbackSentimentEngine` combines VADER lexicon scoring with precompiled word-boundary topic patterns (`_TOPIC_PATTERNS`).

## Repository Source Map

- `core/`: custom `User`, profiles, RBAC (`permissions.py`), RFC 7807 exceptions (`exceptions.py`), readiness probe (`health.py`), AST RTM scanner (`rtm.py`), notifications & incidents.
- `transit/`: UET source parser/importer (`uet_source.py`, `uet_catalog.py`), graph/boarding/reservations/manual services, bulk admin endpoints (`attendance_admin.py`), CSV/XLSX/PDF exports (`reports.py`), DRF views (`views.py`).
- `ids_analytics/`: `attendance_predictor.py`, `trajectory_analyzer.py`, `sentiment_engine.py`, `views.py`.
- `telemetry/`: `JWTWebSocketMiddleware`, `BusTrackingConsumer`, `DriverTelemetryConsumer`, `NotificationConsumer`, live fleet polling endpoint.
- `dsa_client/`: async HTTP/mTLS snapshot client, `CircuitBreaker`, deterministic Python fallbacks.
- `dsa_service_csharp/`: `Program.cs`, `DTOs/Contracts.cs`, `Algorithms/` (`RouteGraph`, `KDTree`, `Trie`, `BKTree`, `BloomFilter`), `UniRide.DSA.Tests/`.
- `frontend/src/`: `lib/api.ts`, `lib/resources.ts`, `components/` (`Workspace.tsx`, `RoutePlannerPanel.tsx`, `AnalyticsPanel.tsx`, `RecordManager.tsx`, `LiveMap.tsx`, `DriverScannerModal.tsx`, etc.).
- `scripts/` & `deploy/`: setup/launcher scripts, mTLS cert tool, dataset generator/validator, `deploy/nginx.conf`, `.github/workflows/ci.yml`.
