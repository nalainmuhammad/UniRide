# UniRide — Computer Networks (CN) Implementation Guide

This guide covers the **Computer Networks (CN)** architecture implemented in UniRide under Section 6.3 of [`UniRide_Combined_Project_Proposal_Updated.docx`](file:///D:/UniRide_Project/docs/UniRide_Combined_Project_Proposal_Updated.docx): JWT security & throttling, Nginx reverse proxy with TLS & edge caching, private inter-service networking with mTLS & timeouts, and telemetry transport / Wireshark verification methodology.

---

## 1. Network Architecture & Protocol Flow

```mermaid
flowchart LR
    B["Client Browser<br/>Next.js SPA / Driver Tablet"] -->|"HTTPS (:443) or HTTP (:8080)<br/>TLSv1.2/1.3 + JWT Bearer"| NG["Nginx Gateway (:80/:443)<br/>deploy/nginx.conf"]
    NG -->|"Proxy / -> HTTP :3000"| FE["Next.js Frontend"]
    NG -->|"Proxy /api/v1/transit/(routes|stops|route-stops)/<br/>proxy_cache 5m (bypassed if Authorization set)"| BE["Django + Uvicorn ASGI (:8000)"]
    NG -->|"Proxy /api/* & /admin/ & /health/<br/>proxy_no_cache 1"| BE
    NG -->|"Upgrade: websocket<br/>Sec-WebSocket-Protocol: token.<JWT>"| WS["Django Channels (/ws/)"]
    BE -->|"TCP :5432"| DB["PostgreSQL 16 (Internal Network)"]
    BE -->|"TCP :6379"| RD["Redis 7.4 (Internal Cache & Channel Layer)"]
    BE -->|"HTTPS mTLS (:5050) + X-Internal-Api-Key<br/>2.0s Timeout + CircuitBreaker"| CS["C# DSA Service (.NET 10 Kestrel)"]
```

---

## 2. CN-A: JWT Authentication, RBAC & Rate Limiting

**Files**: [`uniride/settings.py:121-152`](file:///D:/UniRide_Project/backend_django/uniride/settings.py#L121-L152), [`core/views.py:31-54`](file:///D:/UniRide_Project/backend_django/core/views.py#L31-L54), [`core/permissions.py`](file:///D:/UniRide_Project/backend_django/core/permissions.py).

1. **Signed JWT Lifecycle**:
   - Uses `rest_framework_simplejwt.authentication.JWTAuthentication` with `AUTH_HEADER_TYPES = ("Bearer",)`.
   - `ACCESS_TOKEN_LIFETIME` defaults to **60 minutes**; `REFRESH_TOKEN_LIFETIME` defaults to **14 days** with `ROTATE_REFRESH_TOKENS = True` and `BLACKLIST_AFTER_ROTATION = True` (sign-out in `logout_view` calls `refresh.blacklist()` after ownership check).
2. **Role-Based Access Control (`core/permissions.py`)**:
   - `IsAdmin`, `IsDriverOrAdmin`, `IsStudent`, and `AdminWritePublicRead` reject unauthorized roles with HTTP `403` and unauthenticated private requests with HTTP `401`.
3. **Request Rate Limiting (`uniride/settings.py:129-136`)**:
   - `AnonRateThrottle`: **`60/minute`**
   - `UserRateThrottle`: **`300/minute`**
   - Excess requests are rejected with HTTP **`429 Too Many Requests`**.
   - **Verified**: [`core/tests.py`](file:///D:/UniRide_Project/backend_django/core/tests.py) verifies login JWT issuance (`test_login_and_jwt_token`), rejected expired JWT (`test_expired_jwt_rejected`), and `429` throttling (`test_rate_limiting_blocks_excess_requests`).

---

## 3. CN-B: Nginx Reverse Proxy, HTTPS, Edge Caching & Internal Network Isolation

**Files**: [`deploy/nginx.conf`](file:///D:/UniRide_Project/deploy/nginx.conf) (160 lines), [`docker-compose.yml`](file:///D:/UniRide_Project/docker-compose.yml) (96 lines), [`transit/views.py:25-44`](file:///D:/UniRide_Project/backend_django/transit/views.py#L25-L44), [`telemetry/views.py`](file:///D:/UniRide_Project/backend_django/telemetry/views.py).

### 3.1 Nginx Configuration (`deploy/nginx.conf`)
- **HTTP (`:80`) and HTTPS (`:443 ssl`)**: Terminates TLS using `TLSv1.2` / `TLSv1.3` with the demo certificate (`/etc/nginx/certs/server.crt`, generated locally by [`scripts/create_certificates.py`](file:///D:/UniRide_Project/scripts/create_certificates.py)).
- **Security Headers (`L12-15, L92-95`)**: `server_tokens off;`, `X-Content-Type-Options nosniff`, `Referrer-Policy strict-origin-when-cross-origin`, `X-Frame-Options DENY`.
- **Selective Edge Caching (`L1, L18-31, L97-110`)**:
  - Defines `proxy_cache_path /var/cache/nginx/uniride levels=1:2 keys_zone=uniride_public_cache:10m max_size=100m inactive=10m`.
  - Applies `proxy_cache uniride_public_cache; proxy_cache_valid 200 5m;` **only** on `GET`/`HEAD` requests matching `/api/v1/transit/(routes|stops|route-stops)/`, **bypassed immediately** whenever `$http_authorization` is present (`proxy_cache_bypass $http_authorization; proxy_no_cache $http_authorization;`) and instrumented via `X-Cache-Status` (`HIT`/`MISS`/`BYPASS`).
  - Explicitly **disables caching** (`proxy_no_cache 1; proxy_cache_bypass 1;`) on `/api/`, `/admin/`, and `/health/`.
- **Origin Response Headers (`transit/views.py:25-44`, `core/views.py:78`)**:
  - `PublicEdgeCacheMixin` emits `Cache-Control: public, max-age=300` on un-personalized `GET/HEAD` `200` responses (and `private, no-store` if `mine=true`).
  - `PrivateNoCacheMixin`, `profile_view`, `boarding_pass`, `verify_and_checkin_attendance`, and `live_fleet_telemetry_view` enforce `Cache-Control: private, no-store` or `no-store`. (Tested in `transit/tests.py::test_edge_cache_control_headers`.)

### 3.2 Private Internal Network & Microservice Isolation
- In [`docker-compose.yml`](file:///D:/UniRide_Project/docker-compose.yml), **only `gateway` (`nginx:1.27-alpine`) maps host ports** (`8080:80`, `443:443`). PostgreSQL (`db`), Redis (`redis`), Next.js (`frontend`), Django (`backend`), and ASP.NET Core (`dsa:5050`) sit strictly inside Docker's internal bridge network with zero public host port bindings.
- **Service-to-Service Mutual TLS (`Program.cs:13-37` & `dsa_client/client.py:52-60`)**:
  - Kestrel loads PKCS#12 server credentials (`DSA_SERVER_CERT`/`DSA_SERVER_KEY`), sets `ClientCertificateMode.RequireCertificate`, validates client chains against custom `DSA_CA_CERT` with client-auth EKU `1.3.6.1.5.5.7.3.2`, and verifies `X-Internal-Api-Key` via constant-time SHA-256 comparison (`CryptographicOperations.FixedTimeEquals`).
  - `DSAClient` enforces `timeout = 2.0s` (`self.timeout = 2.0`) and fails over to local Python computation via `CircuitBreaker` on timeout/connection failure (verified both live over mTLS on `https://127.0.0.1:5050` and during mocked outage tests).

---

## 4. Location Polling, WebSockets & Wireshark Verification Methodology (`CN-POLL`, `CN-C`)

### 4.1 Live Fleet Polling & WebSockets
- **Regular Polling Endpoint (`CN-POLL`)**: `GET /api/v1/telemetry/live-fleet/` ([`telemetry/views.py`](file:///D:/UniRide_Project/backend_django/telemetry/views.py)) returns active bus coordinates, speed, occupancy, capacity, and `last_telemetry_at` with `Cache-Control: no-store` (consumed every few seconds by the frontend live map via `fetchBuses`, verified in `transit/tests.py::test_live_fleet_polling_endpoint`).
- **Preserved RFC 6455 WebSocket Channels ([`telemetry/consumers.py`](file:///D:/UniRide_Project/backend_django/telemetry/consumers.py), [`telemetry/middleware.py`](file:///D:/UniRide_Project/backend_django/telemetry/middleware.py))**:
  - Supports `/ws/bus-tracking/...`, `/ws/driver/telemetry/`, and `/ws/notifications/` alongside polling.
  - Passes JWT inside WebSocket `Sec-WebSocket-Protocol` (`token.<JWT>`, keeping tokens out of URL query strings/server logs) and enforces `OriginValidator`.

### 4.2 Wireshark Traffic Analysis Guide (Section 6.3-C)
When demonstrating traffic capture on loopback (`lo0` / `Npcap Loopback Adapter` in Windows Wireshark) against Docker Nginx (`localhost:8080` HTTP / `localhost:443` HTTPS):

1. **TCP 3-Way Handshake Inspection**:
   - Filter: `tcp.port == 8080 || tcp.port == 443`
   - Capture frames showing `[SYN]` → `[SYN, ACK]` → `[ACK]` before the first HTTP request or TLS handshake, confirming TCP MSS and window scaling.
2. **TLS 1.2 / 1.3 Handshake Analysis**:
   - Filter: `tls.handshake` on port `443` (`https://localhost`)
   - Inspect `ClientHello` (supported cipher suites, SNI/ALPN), `ServerHello` + self-signed `Certificate` (`.local/certs/server.crt`), key exchange (`ECDHE`), and encrypted `Application Data`. On internal mTLS (`127.0.0.1:5050`), note that client certificate `Certificate` + `CertificateVerify` also appear from `DSAClient`.
3. **Polling Request Size, Delay & Throughput Measurement**:
   - Filter: `http.request.uri contains "/api/v1/telemetry/live-fleet/"` (over `:8080` HTTP for plaintext payload inspection).
   - Measure single poll request frame bytes (~400–600 B depending on cookies/headers), response JSON payload size (`Bus.objects.filter(is_active=True)`), HTTP round-trip delta (`http.time`), and edge caching difference on `GET /api/v1/transit/routes/` (`X-Cache-Status: MISS` vs `HIT`).
   - Clearly label: simulated GPS telemetry (`source="SYNTHETIC"`) vs live browser polling vs mTLS internal RPC traffic.

---

## 5. Honest Verification Status & Remaining CN Work

| Requirement | Status | Verification / Gap Note |
|---|---|---|
| **CN-A**: JWT login, refresh blacklist, RBAC, throttling | **Completed & Verified** | Covered by `core/tests.py` & `transit/test_workflows.py` in passing Django suite. |
| **CN-B (App & Origin)**: Public/private `Cache-Control` + mTLS + `2.0s` timeout + `CircuitBreaker` | **Completed & Verified** | Verified via unit/API tests AND live mTLS `https://127.0.0.1:5050` integration run (`9` RPC calls, all `200 OK`). |
| **CN-B (Infra)**: Nginx config + Docker network isolation | **Prepared (Runtime Unverified Locally)** | [`deploy/nginx.conf`](file:///D:/UniRide_Project/deploy/nginx.conf) and [`docker-compose.yml`](file:///D:/UniRide_Project/docker-compose.yml) are written and aligned, **but Docker and Nginx are not installed on this Windows machine**, so container startup & live `X-Cache-Status: HIT` must be verified in a Docker environment. |
| **CN-POLL**: Live fleet polling REST endpoint | **Completed & Verified** | `GET /api/v1/telemetry/live-fleet/` tested cleanly (`Cache-Control: no-store`). |
| **CN-C**: Wireshark `.pcapng` capture & measured polling throughput report | **Not Yet Executed** | Wireshark protocol capture & measured frame latency/throughput tables must be recorded live against the running stack during demo prep. |

