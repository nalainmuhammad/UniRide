# Implementation audit — 27 October 2026

This is the current implementation record. The semester-three masterplan contains
alternative technology choices and research targets; its example metrics are not
verification evidence. The original semester-two project at
`E:\2nd Semester\Programs\UniRide\CTMS` was reviewed as a reference and left intact.

## Findings and corrections

| Initial problem | Delivered correction |
|---|---|
| Local UI simulations reported writes without persistence | Role dashboards and CRUD use Django APIs and show server errors |
| API client excluded by a broad lib/ ignore rule | Ignore rule narrowed; frontend source is included |
| Public registration accepted privileged roles | Public student-only registration; admin-only staff management |
| QR scan trusted its own submitted token | Signed 30-second trip/student tokens, correct passenger attribution, replay and capacity checks |
| Reservations ignored trip/date capacity and retained cancelled seats | Transactional trip locks, conditional uniqueness, seat reuse, priority waitlist promotion |
| Walk-in passengers could be omitted from availability | Walk-ins consume reservation capacity; cancellation after boarding is rejected |
| Missing driver shifts and historical GPS | Persistent driver attendance, bulk corrections, timestamped source-labelled GPS |
| C# caller/server contracts diverged; algorithm state shared | Request snapshots, matching DTOs, internal key, mTLS, bounded inputs and fallback |
| Forecasts and model metrics were fabricated | Fitted Random Forest/logistic models with chronological validation and a baseline |
| Sparse GPS returned invented congestion | DBSCAN on recorded observations; empty result when insufficient data |
| NLP used simplistic substitute scoring | VADER with transport vocabulary and fitted LDA topics; honest data limits |
| Docker/Redis commands and backend image were incomplete | All images, gateway, health checks, private networking, volumes and setup supplied |
| Production superuser had a student application role | Custom user manager creates ADMIN superusers |
| Inconsistent proposed visual themes | User's navy/sapphire/ice/powder/white design applied to active pages |

## Delivered workflows

- User, student and driver profiles; route/bus/stop/schedule management; archival.
- Student seat selection, reservation, cancellation, waitlist and signed boarding pass.
- Assigned-driver check-in, QR camera or token input, shift start/end and incidents.
- Administrator individual and bulk student attendance, driver attendance/leave.
- Role-scoped announcements, read receipts, feedback, incident resolution, reports.
- GPS ingestion over authenticated HTTP/WebSockets, map updates and stale labels.
- Explicitly enabled GPS simulator and network-frame teaching tools.
- AVL allocation, Dijkstra/A* routing, K-D nearest stops, Trie autocomplete,
  heap waitlist priority, genetic stop-order candidates and Bloom membership lab.
- Synthetic student, service-calendar, attendance, driver, GPS and feedback exports.
- Data-derived forecasting, usage-risk estimates, DBSCAN, VADER/LDA, SimPy and
  a clearly labelled assumption-based causal scenario.
- Responsive role workspaces, public schedules/help, accessible dialogs and motion.
- Docker preparation, CI definitions, startup scripts, documentation and regression tests.

## Decisions resolving conflicting proposals

1. Next.js remains the single website. HTMX/Alpine templates in parts of the
   masterplan are alternatives, not a second UI to operate alongside it.
2. Django is the auth/data authority. HS256 JWT signing is used within that
   authority; C# receives no user session and verifies a private certificate/key.
   RS256 distribution to multiple token verifiers is not implemented.
3. Exact database checks decide attendance. A Bloom positive can never grant
   boarding: probabilistic membership is exposed only as a computation lab.
4. Trie prefix search is implemented. Radix compression, BK-tree fuzzy search,
   Skip Lists and Counting Bloom deletion are unimplemented optional variants.
5. Genetic scheduling returns a stop-order candidate using geographic distance.
   It is not a full CVRPTW vehicle/driver/time-window solver and does not silently
   rewrite operating schedules.
6. Usage risk means transport non-use. It is not a university dropout diagnosis,
   and it must not determine academic or disciplinary decisions.
7. Simulation parameters and causal conditional probabilities are assumptions.
   Model accuracy, sub-millisecond latency, 10,000-client throughput and claimed
   percentage fuel savings are not proven by this implementation.
8. Caddy is the supplied single-origin gateway. No external hosting account,
   publication, SMS/email provider, payment system, or real RFID hardware is configured.

## Evidence and remaining verification

See VERIFICATION.md for executed tests, RTM_REPORT.md for feature mapping, and
SOURCE_INVENTORY.md for project source coverage. Eighty backend tests currently
pass. The prepared Docker/PostgreSQL stack still needs a first container run on a
Docker-enabled machine. Real camera/geolocation hardware, load behaviour,
production hosting, and institution-specific data policies need deployment-time
verification. No statement here claims that every optional research variant in
the proposal has been implemented or externally validated.
