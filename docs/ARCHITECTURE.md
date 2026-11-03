# UniRide — implemented architecture

Updated 26 October 2026. This document describes executable behavior.

```mermaid
flowchart LR
  Browser["Browser: Next.js / React"] --> Gateway["Caddy: HTTPS and WebSocket proxy"]
  Gateway --> Next["Next.js standalone"]
  Gateway --> Django["Django REST + Channels ASGI"]
  Django --> DB[("PostgreSQL 16")]
  Django --> Redis[("Redis: cache, rate limits, channel groups")]
  Django -->|"mTLS + internal API key"| DSA["C# .NET 10: request-local algorithms"]
  Django --> IDS["pandas / scikit-learn / VADER / SimPy"]
```

Local development runs Next.js on 3000, Django on 8000 and C# on 5050. SQLite and
an in-memory Channels layer work for a single Django process. The local launcher
uses mTLS when generated certificates are present. Production refuses SQLite,
missing Redis, or an unsuitable Django secret.

## State and authorization

Django owns all persistent state. C# receives bounded snapshots and returns
calculations; it has no database credentials and no shared mutable graph.

Roles are STUDENT, DRIVER and ADMIN. Public registration only creates students.
Staff creation and fleet writes require ADMIN. Student records are scoped to their
account, and drivers can publish GPS or scan only their assigned trip. Admins can
operate assigned trips for support. Public reads expose fleet, stops and schedules.

JWT access tokens use HS256 within Django's single authentication authority.
Refresh tokens rotate and are blacklisted. Browsers keep tokens in sessionStorage.
WebSockets carry the access token in a subprotocol, check the allowed Origin and
authorize the user. Tokens are not placed in URL query strings. Public production
traffic requires HTTPS; internal C# traffic requires a private CA/client
certificate plus a random API key. Private keys are never part of the image.

## Transactional transport workflows

Reservations lock the schedule row before selecting capacity, with database
uniqueness for confirmed seats and student/trip/date. Cancellation preserves the
record and promotes an eligible waitlist member in the same transaction.
SQLite cannot prove concurrent production locking: use PostgreSQL for multiuser
deployments and run the PostgreSQL CI job.

Boarding passes are HMAC-signed timestamped payloads containing student, trip,
date and a nonce. They expire after 30 seconds. Exact signature, assignment,
duplicate and seating checks determine admission. A Bloom positive never grants
access. Attendance records refer to the passenger, not the scanning driver.

Driver shifts and manual attendance are separate audited records. Batch marking
is all-or-nothing; manual changes retain the marking account and method.

## Algorithms and analytics

Graph edges are derived from ordered route stops. Distances are schematic; no road
or external traffic provider is connected. A* scales its geodesic heuristic to
remain admissible for supplied edges. Physical distance and congestion-adjusted
travel time are separate. KD-tree longitude pruning is conservative, including
near poles and the date line.

The Python circuit breaker opens after five failures and allows a recovery probe
after 30 seconds. Deterministic local calculations return `fallbackUsed=true`;
they never report fabricated microservice timings.

Forecasting uses shifted historical features and a chronological holdout. Models
are refitted on available history after validation and cached for 15 minutes.
One synthetic month is not evidence of real-world seasonal accuracy. The usage
model predicts transport absence, not academic dropout. NLP uses VADER plus
ratings and a fitted LDA model. The digital twin is a seeded discrete-event
scenario, and causal results are explicitly conditional on assumed probabilities.

## Source map

- `core/`: accounts, profiles, notifications, incidents, permissions and errors.
- `transit/services/`: reservations, signed boarding and manual attendance.
- `transit/attendance_admin.py`: bulk marking and trip rosters.
- `transit/reports.py`: scoped CSV/XLSX/PDF summary downloads.
- `telemetry/`: JWT/Origin-aware sockets, GPS history and frame laboratory.
- `ids_analytics/`: reproducible model fitting and scenario analysis.
- `dsa_client/`: typed snapshot calls, circuit breaker and local fallback.
- `dsa_service_csharp/Algorithms/`: independent educational C# structures.
- `frontend/src/components/Workspace.tsx`: role navigation and API workflows.
- `RecordManager.tsx`, `resources.ts`: common paginated management forms.
- `scripts/`: configuration, certificate generation, launcher and validation.

