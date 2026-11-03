# Requirement and legacy feature traceability

Verified behaviour is supported by executed tests, not by finding a decorator or
class name. The original documents reuse FR identifiers for different meanings;
this mapping uses concrete workflows to avoid false one-to-one ID claims.
The AST utility in core/rtm.py reports source links only and explicitly requires tests.

| Semester-two / semester-three workflow | Current implementation | Verification |
|---|---|---|
| Account registration, sign-in, role routing | core serializers/views, API client, login/signup | core tests; API three-role smoke; browser admin sign-in |
| Student/driver/fleet CRUD and assignment | UserViewSet, profile serializers, ArchiveViewSet, RecordManager | workflow role/assignment/profile tests |
| Route/stop order and morning/evening schedules | RouteStop, Schedule, resource forms | serializer conflict checks; API/workspace inspection |
| Student attendance and QR boarding | boarding service, StudentPassModal, DriverScannerModal | invalid/expired/replayed/wrong-driver/capacity regression tests |
| Driver attendance and trip completion | DriverAttendance, driver_shift | shift and bulk/manual regression tests |
| Bulk student attendance / absent and late | attendance_admin, manual_attendance, BulkAttendanceModal | atomic bulk correction and capacity tests |
| Student bus pass | signed trip/date QR and print view | pass issue/verify tests; expiry preserved when printed |
| Seat reservations and cancellation | reservations service, seat grid | uniqueness, capacity, cancellation, waitlist, walk-in tests |
| Priority waiting list | trip/date waitlist, priority ordering | cancellation/promotion test; C# heap tests |
| Announcements and read status | Notification, scoped APIs, read-all | role scoping and read-receipt tests |
| Feedback and ratings | Feedback, VADER, LDA | sentiment tests; real API records |
| Emergency/incident reporting | IncidentAlert, driver ownership/admin resolve | authorization regression tests |
| Tracking and map | authenticated ASGI consumers, telemetry service, Leaflet | HTTP scope tests; observed live connection; synthetic GPS data |
| Exports | reports.py, CSV/XLSX/PDF | content/signature/permissions tests |
| Route optimization and nearest stops | C# graph and K-D tree, Python fallback | .NET tests; fallback tests; running C# API smoke |
| Fleet allocation and autocomplete | AVL snapshot allocation, Trie | .NET tests and bounded API contracts |
| Forecasting and usage risk | attendance_predictor | IDS tests; chronological validation metrics from full cohort |
| GPS bottlenecks and anomalous movement | trajectory_analyzer | sparse-data tests; DBSCAN on recorded dataset |
| Digital twin and causal scenario | SimPy service, assumption-labelled causal model | conservation/range tests; running scenario API smoke |
| Secure private service boundary | client/server certificates and internal key | live trusted/no-certificate/wrong-key checks |
| Network protocol teaching | protocol_dissector and admin panel | binary length/opcode/control-frame regression tests |
| Home, schedule info, help/privacy | Next.js public pages | TypeScript/build and browser review |
| One-month research dataset | seed_demo, manifest, validator | 3,000 students; 132,000 attendance rows; 12 files/hash/relationship checks |
| Deployment | Dockerfiles, Compose, Caddy, CI, setup scripts | local launcher and component builds; container execution pending |

The original ASP.NET controllers and views are retained in the reference folder.
Existing records in the current development database are preserved; the synthetic
cohort is exported separately. The changes do not constitute an automatic import
of every record from the old SQL Server database.

The proposal's advanced variants and unverified performance targets are recorded
in IMPLEMENTATION_AUDIT.md. Physical camera, GPS permission prompts, real RFID,
public TLS issuance, PostgreSQL concurrency under load and the hosted end-to-end
path have not been verified on this machine.
