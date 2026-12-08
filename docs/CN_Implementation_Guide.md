# UniRide — Computer Networks (CN) Implementation Guide

This guide documents the **actual Computer Networks (CN) architecture, protocols, security controls, and fault-tolerance mechanisms** implemented in UniRide today, verified directly against [`backend_django/`](file:///D:/UniRide_Project/backend_django), [`dsa_service_csharp/Program.cs`](file:///D:/UniRide_Project/dsa_service_csharp/Program.cs), [`frontend/src/lib/api.ts`](file:///D:/UniRide_Project/frontend/src/lib/api.ts), [`deploy/nginx.conf`](file:///D:/UniRide_Project/deploy/nginx.conf), and [`docker-compose.yml`](file:///D:/UniRide_Project/docker-compose.yml).

---

## 1. Network Communication Architecture

UniRide separates external client traffic, application state/WebSockets, and internal DSA RPC calls across distinct trust zones:

```mermaid
flowchart LR
    B["Browser / Driver Client<br/>Next.js 15 App (frontend/src/lib/api.ts)"] -->|"HTTP :80 / HTTPS :443<br/>REST JSON + JWT Bearer"| NG["Nginx Gateway (deploy/nginx.conf)<br/>TLS 1.2/1.3 + Security Headers"]
    NG -->|"Proxy / -> HTTP :3000"| FE["Next.js Server"]
    NG -->|"GET /api/v1/transit/(routes|stops|route-stops)/<br/>proxy_cache 5m (bypassed if Authorization set)"| BE["Django + Uvicorn ASGI (:8000)"]
    NG -->|"Proxy /api/*, /admin/, /health/<br/>proxy_no_cache 1"| BE
    NG -->|"Upgrade: websocket (/ws/)<br/>Sec-WebSocket-Protocol: uniride, token.<JWT>"| WS["Django Channels<br/>OriginValidator + JWTWebSocketMiddleware"]
    BE -->|"TCP :5432"| DB["PostgreSQL 16 (Prod) / SQLite (Local Dev)"]
    BE -->|"TCP :6379"| RD["Redis 7.4 (Prod Cache + Channel Layer) / LocMem (Local Dev)"]
    BE -->|"HTTPS mTLS (:5050) + X-Internal-Api-Key<br/>2.0s Timeout + CircuitBreaker"| CS["C# DSA Microservice (.NET 10 Kestrel)"]
```

- **Local Development Topology ([`scripts/run-local.ps1`](file:///D:/UniRide_Project/scripts/run-local.ps1)):** Next.js listens on `127.0.0.1:3000` (proxying `/api/*` via [`next.config.ts`](file:///D:/UniRide_Project/frontend/next.config.ts) `API_PROXY_TARGET`), Django/Uvicorn runs on `127.0.0.1:8000` (note `daphne` was removed from `requirements.txt`; `uvicorn` is the single ASGI runtime), and Kestrel C# listens on `:5050` with local mTLS certificates in `.local/certs/`.
- **Production Fail-Safe Settings ([`uniride/settings.py:215-228`](file:///D:/UniRide_Project/backend_django/uniride/settings.py#L215-L228)):** Refuses startup when `DEBUG=False` if `SECRET_KEY` is weak (`< 50` chars), `DATABASE_URL` uses SQLite, or `REDIS_URL` is missing, and enforces `SECURE_HSTS_SECONDS=31536000`, `SECURE_HSTS_PRELOAD=True`, secure cookies, and `SECURE_CONTENT_TYPE_NOSNIFF=True`.

---

## 2. Client-Server API Communication, Authentication & Throttling (`CN-A`)

### 2.1 Frontend Transport Wrapper ([`frontend/src/lib/api.ts`](file:///D:/UniRide_Project/frontend/src/lib/api.ts))
- Routes versioned API requests under `/api/v1` (`API_BASE`). Canonical endpoints live under `/api/v1/auth/`, `/api/v1/transit/`, `/api/v1/telemetry/`, and `/api/v1/analytics/` (`uniride/urls.py`; the redundant duplicate `/api/v1/ids/` route alias was removed).
- Stores access and refresh JWTs in browser `sessionStorage` and attaches `Authorization: Bearer <access>` on authenticated requests.
- Implements a single shared `refreshing` promise so concurrent `401` responses trigger only one `/auth/refresh/` rotation request before retrying failed calls.

### 2.2 JWT Security, RBAC & Rate Limiting
**Files:** [`uniride/settings.py:121-159`](file:///D:/UniRide_Project/backend_django/uniride/settings.py#L121-L159), [`core/views.py:31-53`](file:///D:/UniRide_Project/backend_django/core/views.py#L31-L53), [`core/permissions.py`](file:///D:/UniRide_Project/backend_django/core/permissions.py).

1. **JWT Configuration (`SIMPLE_JWT`):**
   - `ACCESS_TOKEN_LIFETIME`: `60` minutes default (`JWT_ACCESS_TOKEN_LIFETIME_MINUTES`).
   - `REFRESH_TOKEN_LIFETIME`: `14` days default (`JWT_REFRESH_TOKEN_LIFETIME_DAYS`).
   - `ROTATE_REFRESH_TOKENS = True` and `BLACKLIST_AFTER_ROTATION = True`; [`logout_view`](file:///D:/UniRide_Project/backend_django/core/views.py#L42-L53) validates token ownership (`str(refresh["user_id"]) == str(request.user.id)`) before calling `refresh.blacklist()`.
2. **RBAC Policies (`core/permissions.py`):**
   - `IsAdmin`, `IsDriverOrAdmin`, `IsStudent`, and `AdminWritePublicRead` reject unauthorized calls cleanly with HTTP `401` / `403`.
3. **Rate Limiting (`REST_FRAMEWORK`):**
   - `AnonRateThrottle`: **`60/minute`**
   - `UserRateThrottle`: **`300/minute`**
   - Exceeded limits return HTTP **`429 Too Many Requests`** (verified in [`core/tests.py#L154-L165`](file:///D:/UniRide_Project/backend_django/core/tests.py#L154-L165)).
4. **Structured Error Envelope (`RFC 7807`):**
   - [`core/exceptions.py`](file:///D:/UniRide_Project/backend_django/core/exceptions.py) serializes all DRF errors as `application/problem+json` containing `type`, `title`, `status`, `detail`, `instance`, and optional `code`.

---

## 3. Reverse Proxy, Caching Policies & Internal mTLS (`CN-B`)

### 3.1 Nginx Reverse Proxy & Edge Cache Isolation (`deploy/nginx.conf`, 161 lines)
- **TLS & Security Headers (`L12-15, L85-95`):** Configures HTTP (`:80`) and HTTPS (`:443 ssl`) listeners using `ssl_protocols TLSv1.2 TLSv1.3;`, `server_tokens off;`, `X-Content-Type-Options nosniff`, `Referrer-Policy strict-origin-when-cross-origin`, and `X-Frame-Options DENY`, forwarding `X-Real-IP`, `X-Forwarded-For`, and `X-Forwarded-Proto`.
- **Selective Proxy Caching (`L1, L18-31, L97-110`):**
  - Defines `proxy_cache_path /var/cache/nginx/uniride levels=1:2 keys_zone=uniride_public_cache:10m max_size=100m inactive=10m use_temp_path=off;`.
  - Caches **only** `GET`/`HEAD` `200` responses matching `/api/v1/transit/(routes|stops|route-stops)/` for `5m`, immediately bypassing cache when `$http_authorization` is set (`proxy_cache_bypass $http_authorization; proxy_no_cache $http_authorization;`), exposing `X-Cache-Status`.
  - Forces `proxy_no_cache 1; proxy_cache_bypass 1;` on all `/api/`, `/admin/`, and `/health/` locations.
- **Origin `Cache-Control` Enforcement ([`transit/views.py:25-46`](file:///D:/UniRide_Project/backend_django/transit/views.py#L25-L46), [`core/views.py:77-79`](file:///D:/UniRide_Project/backend_django/core/views.py#L77-L79), [`telemetry/views.py`](file:///D:/UniRide_Project/backend_django/telemetry/views.py)):**
  - `PublicEdgeCacheMixin` sets `public, max-age=300` for un-personalized `200` `GET/HEAD` route/stop reads, switching to `private, no-store` whenever `mine=true`.
  - `PrivateNoCacheMixin`, `profile_view`, `ScheduleViewSet.seats`, `boarding_pass`, `pass_precheck`, `verify_and_checkin_attendance`, and `live_fleet_telemetry_view` explicitly set `private, no-store` or `no-store`.
- **Container Network Isolation ([`docker-compose.yml`](file:///D:/UniRide_Project/docker-compose.yml), 96 lines):**
  - Only `gateway` (`nginx:1.27-alpine`) exposes host ports (`8080:80`, `443:443`). `db`, `redis`, `backend`, `frontend`, and `dsa` communicate strictly on Compose's private bridge network.

### 3.2 Mutual TLS & Resilient Service-to-Service Communication
**Files:** [`dsa_service_csharp/Program.cs:13-51`](file:///D:/UniRide_Project/dsa_service_csharp/Program.cs#L13-L51), [`dsa_client/client.py:15-70`](file:///D:/UniRide_Project/backend_django/dsa_client/client.py#L15-L70), [`scripts/create_certificates.py`](file:///D:/UniRide_Project/scripts/create_certificates.py), [`scripts/verify_mtls.py`](file:///D:/UniRide_Project/scripts/verify_mtls.py).

1. **Kestrel Mutual TLS Enforcement (`Program.cs:13-37`):** When `DSA_REQUIRE_MTLS=true`, Kestrel loads the PKCS#12 server certificate (`DSA_SERVER_CERT`/`DSA_SERVER_KEY`), enforces `ClientCertificateMode.RequireCertificate`, builds an offline X.509 trust chain anchored to `DSA_CA_CERT` (`CustomRootTrust`, `NoCheck` revocation for private CA), and requires client-auth EKU `1.3.6.1.5.5.7.3.2`.
2. **Internal Shared Secret (`Program.cs:38-51`):** Validates `DSA_INTERNAL_API_KEY` ($\ge 32$ chars at startup) against incoming `X-Internal-Api-Key` headers using SHA-256 + constant-time comparison (`CryptographicOperations.FixedTimeEquals`), returning `401` on mismatch (bypassed only on `/api/dsa/health`). Request bodies are capped at `2 MB` (`MaxRequestBodySize = 2 * 1024 * 1024`).
3. **Timeout & Circuit Breaker Failover (`dsa_client/client.py:15-70`):** `DSAClient` configures `httpx.AsyncClient(timeout=2.0, verify=ssl_context)` with the CA and client certificate. `CircuitBreaker` tracks failures (`failure_threshold=5`, `recovery_time_sec=30`), returning `None` cleanly so callers run deterministic Python fallbacks (`fallbackUsed: true`) rather than propagating `500`/`502` errors.

---

## 4. Real-Time Telemetry Transport: Polling & WebSockets (`CN-POLL`)

- **Live Fleet REST Polling (`CN-POLL`, [`telemetry/views.py`](file:///D:/UniRide_Project/backend_django/telemetry/views.py)):**
  - `GET /api/v1/telemetry/live-fleet/` (`AllowAny`) returns active bus positions, speeds, occupancies, capacities, and `last_telemetry_at` with `Cache-Control: no-store`.
- **Authenticated RFC 6455 WebSockets (`uniride/asgi.py`, `telemetry/routing.py`, [`telemetry/middleware.py`](file:///D:/UniRide_Project/backend_django/telemetry/middleware.py), [`telemetry/consumers.py`](file:///D:/UniRide_Project/backend_django/telemetry/consumers.py)):**
  - `ProtocolTypeRouter` wraps WebSocket connections in `OriginValidator(..., settings.CORS_ALLOWED_ORIGINS)` + `JWTWebSocketMiddleware` (legacy `AuthMiddlewareStack` and `AllowedHostsOriginValidator` imports were removed as unused).
  - Browsers pass tokens via WebSocket subprotocol headers (`["uniride", "token.<JWT>"]` in [`frontend/src/lib/api.ts#L309-L312`](file:///D:/UniRide_Project/frontend/src/lib/api.ts#L309-L312)) instead of query strings, keeping JWTs out of HTTP access logs.
  - Endpoints: `/ws/bus-tracking/<route_id>/` (authenticated viewers), `/ws/driver/telemetry/` (`DRIVER` / `ADMIN`, throttled to $\ge 1\text{s}$ between broadcasts via `DriverTelemetryConsumer`), and `/ws/notifications/` (`notifications_all` + `notifications_<role>`). Inbound WebSocket frames > `4,096` bytes close with code `4400`; unauthenticated sockets close with `4401`/`4403`.
- **Shared Telemetry Persistence ([`telemetry/services.py`](file:///D:/UniRide_Project/backend_django/telemetry/services.py)):** Both WebSocket (`DriverTelemetryConsumer`) and HTTP (`BusViewSet.update_telemetry`) validate schedule ownership via `require_driver`, enforce coordinate/speed ranges, persist `GpsTelemetryLog` rows, and fan out `fleet_location_update` channel group messages. *(Currently runtime GPS generation is paused at `0` rows while stop coordinates remain `NULL`.)*

---

## 5. Honest Verification & Testing Matrix

| Requirement / Layer | Actual Execution Evidence | Status |
|---|---|---|
| **CN-A**: JWT Auth, Refresh Blacklist, RBAC & Rate Limiting | Verified in [`core/tests.py`](file:///D:/UniRide_Project/backend_django/core/tests.py) & [`transit/test_workflows.py`](file:///D:/UniRide_Project/backend_django/transit/test_workflows.py) (`83` Django tests passing, including `test_expired_jwt_rejected`, `test_rate_limiting_blocks_excess_requests`). | **Implemented & Tested** |
| **CN-B (App & mTLS)**: `Cache-Control` headers, `2.0s` timeout, `CircuitBreaker` & `:5050` mTLS | Origin headers verified in `transit/tests.py::test_edge_cache_control_headers`; outage fallback verified in `telemetry/tests.py`; live mTLS verified via `https://127.0.0.1:5050` (`scripts/verify_mtls.py` → trusted cert+key accepted, certless rejected, bad API key → `401`). | **Implemented & Tested Live** |
| **CN-POLL**: Live fleet polling endpoint (`no-store`) | Verified in `transit/tests.py::test_live_fleet_polling_endpoint` (`Cache-Control: no-store`). | **Implemented & Tested** |
| **CN (WebSockets)**: `JWTWebSocketMiddleware` & Consumers | Configured in `asgi.py`, `middleware.py`, `consumers.py`, `routing.py`. | **Implemented (Unit/E2E WS load test not yet executed)** |
| **CN-B (Infra)**: Nginx reverse proxy caching & Docker Compose network isolation | [`deploy/nginx.conf`](file:///D:/UniRide_Project/deploy/nginx.conf) & [`docker-compose.yml`](file:///D:/UniRide_Project/docker-compose.yml) are configured and aligned, **but Docker Engine and Nginx are not installed on this Windows machine**. Runtime `X-Cache-Status: HIT` and TLS termination through Nginx were not executed locally. | **Configured / Runtime Unverified Locally** |
| **CN-C**: Wireshark `.pcapng` packet capture & throughput measurement | No `.pcapng` capture or loopback packet benchmark has been executed yet. Capture requires running the stack under Nginx/Docker or local loopback during live demonstration. | **Not Yet Executed** |
