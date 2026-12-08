# UniRide — Final Independent Verification and Discrepancy Audit Report

**Scope**: Read-only post-migration verification of the UniRide **UET Lahore** transportation migration against [`docs/UET_Lahore_Route_Schedule_Source.md`](file:///D:/UniRide_Project/docs/UET_Lahore_Route_Schedule_Source.md), database state (`backend_django/db.sqlite3`), exported CSVs (`data/synthetic/`), C# DSA service, Django IDS pipelines, backup artifacts, and executable test suites. No source route data, official timings, stop names, sequences, or totals were modified, and no unapproved coordinates were imported.

### Audit Classification Key
- **PASS**: Independently verified correct against code, database, source Markdown, and executed outputs.
- **WARNING**: Verified behavior is safe and transparent, but requires owner awareness, future approval (e.g., coordinates), or additional environment testing.
- **FAIL**: An actual error, data corruption, or source mismatch.

---

## Executive Summary & Verdict

| Audit Area | Classification | Findings Summary |
|---|---|---|
| 1. Route-1 Timing Discrepancy (`0:32` vs `50 min`) | **PASS** (Preservation) / **WARNING** (Source Anomaly) | Source `0:32` total preserved untouched; Dijkstra `50.0 min` accurately sums all 14 morning timetable intervals (`6:55 → 7:45`). `0:32` omits the final `0:18` hop (`Ganda Nala 7:27 → UET 7:45`). |
| 2. Route-Data Integrity (`Route-1..22`, no `Route-2A`) | **PASS** | `22/22` approved routes, `229` stops, `474` directional `RouteStop` entries (`237 M + 237 A`) match source verbatim; `Route-2` untouched; `Route-2A` absent everywhere; repeated/blank/`0`/Urdu entries intact. |
| 3. Synthetic Dataset Integrity (`902` vs `900` reviews) | **PASS** / **WARNING** (Legacy text) | `3,000` students, `60` buses, `60` drivers, `120` trips (`60 MORNING` + `60 AFTERNOON`), `132,000` attendance rows (`0` orphans/duplicates). `902` feedbacks = `900` synthetic + `2` preserved non-synthetic legacy accounts (`id=1,2`). |
| 4. DSA Correctness | **PASS** / **WARNING** (Coords NULL) | Directed per-shift interval routing verified (`50 min` normal, `83.6 min` busy, `closed_road` unreachable); `A*` safely disabled (`astarAvailable=False`); `KDTree` safely reports `UNAVAILABLE_NO_COORDINATES`; bilingual Trie/BK-Tree verified. |
| 5. IDS Correctness | **PASS** / **WARNING** (Scope Notes) | Chronological holdout (`<= 2026-09-22`) + shifted lags prevent data leakage; RF `MAE 1.449` vs baseline `1.82` (`R² 0.854`), LR `ROC AUC 0.628`; GPS/DBSCAN cleanly paused (`0` rows). Caveat: RF trains on `MORNING` only. |
| 6. Backup & Rollback Usability | **PASS** | SQLite backup verified (`PRAGMA integrity_check = ok`, `29,609,984` bytes); Git bundle verified cleanly via `git bundle verify`. |
| 7. Final Application Testing | **PASS** (Local Suite) / **WARNING** (Infra/Host Gaps) | Post-final-edit checks passed (`82` Django tests, `10` .NET xUnit tests, `12` CSV dataset checks, Next.js `typecheck` & `build`). Docker/Nginx runtime & Wireshark capture remain unexecuted locally. |

**Actual FAIL Count: `0`**.

---

## 1. Route-1 Timing Discrepancy (`0:32` vs `50` Minutes)

### Step-by-Step Trace
Inspection of [`docs/UET_Lahore_Route_Schedule_Source.md`](file:///D:/UniRide_Project/docs/UET_Lahore_Route_Schedule_Source.md#L59-L75) and the corresponding database `RouteStop` rows for `Route-1` (Morning):

| Seq | Exact Stop Name | Morning Clock Time | Source `Time Interval` | Cumulative Sum |
|---|---|---|---|---|
| 1 | `Ring Road` | `6:55` | `0:00` | `0 min` |
| 2 | `Askari 10` | `6:57` | `0:02` | `2 min` |
| 3 | `Bahar Shah gol chakar` | `7:00` | `0:03` | `5 min` |
| 4 | `Chongi 2 Gage` | `7:02` | `0:02` | `7 min` |
| 5 | `Joray Pul` | `7:05` | `0:03` | `10 min` |
| 6 | `Norani Stop` | `7:07` | `0:02` | `12 min` |
| 7 | `Askari 9` | `7:10` | `0:03` | `15 min` |
| 8 | `Sadar gol chakar` | `7:12` | `0:02` | `17 min` |
| 9 | `Dharam Pura` | `7:15` | `0:03` | `20 min` |
| 10 | `Dharam Pura Pul` | `7:20` | `0:05` | `25 min` |
| 11 | `Link Road/ Raam Garh` | `7:22` | `0:02` | `27 min` |
| 12 | `Shahu Wari Hospital` | `7:25` | `0:03` | `30 min` |
| 13 | `Ganda Nala` | `7:27` | `0:02` | **`32 min` (`0:32`)** |
| 14 | `UET` | `7:45` | `0:18` | **`50 min` (`0:50`)** |

### Verdict & Classification
- **[PASS — Algorithm & Preservation Correctness]**: The `50.0` minutes reported by C# `RouteGraph.FindShortestPathDijkstra` is the **valid end-to-end journey duration** from `Ring Road (6:55)` to `UET (7:45)`, matching **both** the clock span (`7:45 - 6:55 = 50 min`) and the sum of all 13 directed segment weights (`2+3+2+3+2+3+2+3+5+2+3+2+18 = 50 min`). Meanwhile, [`Route.morning_total_duration_raw`](file:///D:/UniRide_Project/backend_django/transit/models.py) and `Schedule.total_duration_raw` in SQLite strictly preserve the published string **`"0:32"`** untouched.
- **[WARNING — Published Source Inconsistency]**: On the official UET webpage, `0:32` reflects only the partial subtotal through stop #13 (`Ganda Nala` at `7:27`), omitting the final `0:18` leg to `UET`. Related published discrepancies also preserved verbatim in DB without modification:
  - `Route-1` Afternoon: row #1 (`UET 4:15`) prints interval `4:15`, row #14 (`Ring Road 5:10` after `5:05`) prints `0:11` (clock diff `5m`), total is blank (graph sums 13 edges = `61 min` vs `55 min` clock span).
  - `Route-15` Morning: final leg (`Kaleem Mor 7:12 → UET 7:45`) prints `0:36` (total `0:58`) vs `33m` (`55m`) clock span.
  - `Route-20` Morning: final leg (`Na Khuda Chowk 7:40 → UET 7:50`) prints `0:17` (total `0:57`) vs `10m` (`50m`) clock span.

---

## 2. Route-Data Integrity

- **[PASS] Route Catalogue Coverage**: Exactly `22` routes (`Route-1`..`Route-22`) exist in `db.sqlite3` and [`data/synthetic/routes.csv`](file:///D:/UniRide_Project/data/synthetic/routes.csv). Zero old `R-101`, `R-202`, or `R-01..R-12` routes remain.
- **[PASS] Route 2A Complete Exclusion**: `Route-2A` is absent from the Markdown transcription block, `db.sqlite3` (`Route.objects.filter(code__iexact="Route-2A").exists() == False`), all 12 CSVs, API responses, DSA graph nodes, and UI listings (referenced solely in exclusion guards and documentation).
- **[PASS] Route 2 Exact Preservation**: `Route-2` contains all 7 Morning rows (`Ring Road 7:10` → `Shad Bagh 7:15` → `Mughal Pura 7:20` → `Laal Pul 7:23` → `Mughal Pura  Chowk 7:25` [double space] → `Singh Pura 7:28` → `UET 7:45`, total `0:35`) and 7 Afternoon rows (`UET 4:15` → `Singh Pura` → `Mughal Pura Chowk` → `Laal Pul` → `Mughal Pura` → `Shad Bagh` → `Ring Road 4:50`, total `0:35`) verbatim.
- **[PASS] Repeated Stops & Special Entries**:
  - Repeated stops preserved cleanly in [`RouteStop`](file:///D:/UniRide_Project/backend_django/transit/models.py): `Route-3` Morning/Afternoon `Defence Mor` (2 visits each), `Route-4` Morning `R. A. Bazar` (2), `Route-12` Morning/Afternoon `Expo Center` (2 each), `Route-15` Morning/Afternoon `Kareem Markeet` (2) & `Awan Town` (2), `Route-16` Morning/Afternoon `EME` (2).
  - Exact blank stops (`9` Stop rows with `name=""`), literal `'0'` (`1` Stop row on Route-18 Afternoon `4:17`), Urdu/bilingual names (`Qainchi قینچی`, `Ghangh chowkگھنگ`, etc.), and multiline wrapped labels match 1:1 across all `474` rows.
  - All `229` `Stop` rows and `64` `Bus` rows have `NULL` coordinates.
- **Reported Mismatches**: **`0`** mismatches found across all 22 routes (`db.sqlite3` vs Markdown vs CSV exports).

---

## 3. Synthetic Dataset Integrity & `902` vs. `900` Reviews Explanation

- **[PASS] Attendance & Schedule Integrity (`3,000` students, `132,000` attendance rows)**:
  - `attendance_null_schedule = 0`, `attendance_null_stop = 0`, `duplicate_attendance_keys = 0`.
  - Every synthetic student's `default_stop` belongs to their `assigned_route` (`student_default_stop_not_on_assigned_route = 0`).
  - Schedules contain **only** approved shifts: `MORNING = 60`, `AFTERNOON = 60` (`EVENING = 0`).
  - Attendance by shift: `MORNING = 66,000`, `AFTERNOON = 66,000` (`3,000 × 22 operating weekdays × 2 shifts = 132,000`).
  - `DriverAttendance = 2,640` (`60 buses × 2 shifts × 22 days`), `gps_telemetry.csv` & `GpsTelemetryLog` = `0` rows.
  - Note: Exact `validation.json` / `seed_demo.py` hash verification passes cleanly (`12/12` CSV files verified).
- **[PASS — Math Explained] / [WARNING — Legacy Comment Text] Why `902` Reviews Were Evaluated vs. `900` Generated**:
  - `seed_demo.py` generated exactly **`900`** synthetic `Feedback` records (tied to `demo.student0001..0900` and exported verbatim as `900` rows in `data/synthetic/feedback.csv`).
  - In addition, two **pre-existing non-synthetic** feedback records were intentionally preserved alongside interactive accounts (`student_bilal`, `student_ayesha`, `BUS-01`, `BUS-02`) during migration:
    - `Feedback #1` (`student_bilal`, `POSITIVE`, `rating=5`, `route_id=None`): *"Bus was exactly on time at Saddar metro. AC working great!"*
    - `Feedback #2` (`student_ayesha`, `NEGATIVE`, `rating=3`, `route_id=None`): *"A bit crowded near Blue area stop, almost out of seats."*
  - Querying `Feedback.objects.all()` in Django evaluates `900 + 2 = 902` rows. `WARNING`: those 2 historical comments still mention `"Saddar metro"` and `"Blue area stop"` verbatim in comment text (while their `route_id` is safely `None`). Leave untouched unless you explicitly choose to clear legacy sample feedback.

---

## 4. DSA Correctness

- **[PASS] Weighted Graph Construction ([`graph.py`](file:///D:/UniRide_Project/backend_django/transit/services/graph.py))**:
  - Builds directed morning (`Shift="MORNING"`) and afternoon (`Shift="AFTERNOON"`) edges weighted strictly by source `interval_minutes` (`weight_unit = "minutes"`), excluding `Route-2A` and cleanly skipping **`4`** edges on `Route-18` whose interval cells are blank in the source (`2` Morning final edges to `UET`, `2` Afternoon final edges to `Second Gool Chakar` & `Pehla Gool Chakar`).
- **[PASS] Dijkstra Execution**:
  - Exact shortest-time paths verified in live mTLS integration: `Route-1` Morning `50.0 min` (`normal`), `83.6 min` (`busy`), `found=False` (`closed_road` closing `Joray Pul`); `Route-2` Afternoon (`UET → Shad Bagh`) `18.0 min`; `Route-3` Morning traversing repeated `Defence Mor` `42.0 min`.
- **[PASS] A\* Safeguard Without Approved Coordinates**:
  - Verified in [`RouteGraph.cs`](file:///D:/UniRide_Project/dsa_service_csharp/Algorithms/RouteGraph.cs), [`Program.cs`](file:///D:/UniRide_Project/dsa_service_csharp/Program.cs), and [`client.py`](file:///D:/UniRide_Project/backend_django/dsa_client/client.py): `FindOptimalPathAStar` refuses to invent coordinates or spatial heuristics when `!AllNodesHaveCoordinates || UsesTimeIntervals`, delegates to Dijkstra, and `/api/dsa/route/compare` & Django `/transit/routes/optimize/` explicitly report `astarAvailable: false`, `comparison.astar: null`, `algorithmUsed: "dijkstra-fallback"`.
- **[PASS] KD-Tree Disabled Without Approved Coordinates**:
  - [`transit/views.py`](file:///D:/UniRide_Project/backend_django/transit/views.py#L316-L337) filters `latitude__isnull=False, longitude__isnull=False`; with all `229` DB stops currently unapproved (`NULL`), `GET /api/v1/transit/nearest-stops/` returns `status: "UNAVAILABLE_NO_COORDINATES"`, `stopCount: 0`, `nearestStops: []`, avoiding any false claim of active spatial lookup.
- **[PASS] Trie & BK-Tree Verbatim Bilingual Search**:
  - Verified exact English+Urdu preservation (`"Qain"` → `"Qainchi قینچی"`, `"Qainche"` → `"Qainchi قینچی"` via `Trie + BK-Tree`, `"Mughal Pura  Chowk"` double space intact).
- **[WARNING] Isolated Unit-Test Coordinate Fixtures**:
  - Unit tests in [`AlgorithmTests.cs`](file:///D:/UniRide_Project/dsa_service_csharp/UniRide.DSA.Tests/AlgorithmTests.cs#L12-L15) (`Saddar/Faizabad`) and synthetic test-DB helpers in Django tests (`33.6*, 73.0*`) test coordinate-based A\* / KD-Tree / DBSCAN logic in isolated ephemeral fixtures only. They never touch `db.sqlite3` or `data/synthetic/`.

---

## 5. IDS Correctness

- **[PASS] Train/Validation Split & Zero Data Leakage ([`attendance_predictor.py`](file:///D:/UniRide_Project/backend_django/ids_analytics/attendance_predictor.py))**:
  - Chronological cutoff splits dates cleanly (`train <= 2026-09-22`, `holdout > 2026-09-22`). Rolling lag feature `lag_mean` shifts by 1 day (`s.shift(1).rolling(7)`) strictly within `(route_id, stop_id)` groups; `student_risks()` similarly shifts `prior_rate` and `prior_absent` by 1 trip. Evaluation metrics are computed strictly on the later holdout dates *before* the production refit (`line 52`).
- **[PASS] Metric Interpretation (`MAE 1.449`, `R² 0.854`, `ROC AUC 0.628`)**:
  - **Random Forest Regressor**: Outperforms the rolling-average baseline (`MAE 1.449` vs `baseline_mae 1.82`, `R² 0.854`, `3,090` train / `1,236` holdout rows). *Significance & Caveat*: Compared to the earlier 12-route/4-stop dataset (`MAE 2.681`, `R² 0.417`), distributing 3,000 students across ~199 distinct morning stops yields smaller per-stop passenger counts (`~13–15` vs `~62.5`) and stronger between-stop variance explained (`R² 0.854`), measuring faithful learning of the **synthetic generator** rather than real UET passenger counts.
  - **Logistic Regression**: `ROC AUC = 0.628`, `Brier = 0.197` on `18,000` holdout rows cleanly captures noisy probabilistic attendance factors (`weather`, `weekday`, `prior_rate`).
- **[PASS] GPS & DBSCAN Analytics Paused**:
  - `GpsTelemetryLog.objects.count() == 0`, `/api/v1/analytics/bottlenecks/` returns `status: "PAUSED_AWAITING_COORDINATES"`, `bottlenecks: []`.
- **[WARNING] IDS Feature & Shift Limitations**:
  1. `training_bundle()` and `student_risks()` filter strictly `schedule__shift_type="MORNING"` (`attendance_predictor.py:25, 93`), excluding all `66,000` generated `AFTERNOON` attendance logs from model training.
  2. `student_risks()` models morning trip **absence probability** rather than **seat-reservation no-shows**, because `Booking.objects.count() == 0` in the synthetic cohort.

---

## 6. Backup and Rollback Usability

- **[PASS] Database Backup Verified**: [`db.sqlite3.pre_uet_backup`](file:///C:/Users/ELITEBOOK/.gemini/antigravity/brain/d40b8fb5-bbd9-4d65-81f1-7be5512e297d/scratch/db.sqlite3.pre_uet_backup) exists (`29,609,984` bytes), passed SQLite `PRAGMA integrity_check` = `ok`, and confirmed pre-migration contents (`routes: 14`, `stops: 57`, `users: 3066`). Nothing was restored or overwritten.
- **[PASS] Git Bundle Verified**: [`uniride_pre_uet_migration.bundle`](file:///C:/Users/ELITEBOOK/.gemini/antigravity/brain/d40b8fb5-bbd9-4d65-81f1-7be5512e297d/scratch/uniride_pre_uet_migration.bundle) verified valid by `git bundle verify` (`HEAD 7ed5290dbd93e5cfb475fa0a8f493d23d28fc84d` intact, complete history `okay`).
- **Rollback Procedures Ready**: `python backend_django/manage.py migrate transit 0003` or filesystem restore from `db.sqlite3.pre_uet_backup` / `git clone uniride_pre_uet_migration.bundle`.

---

## 7. Application State & Testing Breakdown

### Executed & Passed Tests (Verified Directly)
- **Django Framework & Migration Checks**: `manage.py check` (`0` issues), `manage.py makemigrations --check --dry-run` (`No changes detected`).
- **Django Automated Suite**: `manage.py test core transit ids_analytics telemetry --noinput` → **82 tests passed, 0 failed, 0 skipped** (`17.969s`), covering RBAC/JWT, QR pass/capacity/waitlist, Bloom precheck, UET 22-route exact import/repeated-stops/Route-2A exclusion/interval routing/null-coord checks, IDS empty/paused & DBSCAN unit tests, DB failure 503, and CircuitBreaker fallbacks.
- **Synthetic Dataset Validator**: `scripts/validate_dataset.py` → **`status: PASS`** (`12` CSV files SHA-256 verified, `22` UET routes, `229` stops, `474` route_stops, `3,000` students, `132,000` attendance rows, `0` GPS rows).
- **C# .NET xUnit Suite**: `dotnet test UniRide.DSA.Tests.csproj --configuration Release --no-restore` → **10 passed, 0 failed, 0 skipped** (`62 ms`), covering `RouteGraph` (km A\* & time-interval Dijkstra fallback), `KDTree`, `Trie` + `BKTree` (incl. bilingual Urdu+English), and `BloomFilter`.
- **Live mTLS C# ↔ Django Loopback Check**: Verified `https://127.0.0.1:5050` with client/server certificates (`fallbackUsed: false`) on `Route-1` normal/busy/closed_road, `Route-2` afternoon, `Route-3` repeated `Defence Mor`, and bilingual `Qainche` → `Qainchi قینچی`.
- **Frontend Static Check & Production Build**: `npm run typecheck` (`0` TS errors) and `npm run build` (`13/13` routes built cleanly in `4.0s`).

### Not Executed Locally (Host Infrastructure Limitations — **WARNING**)
- **Nginx Gateway Runtime (`deploy/nginx.conf`)**: Proxy routing, self-signed TLS termination, and `X-Cache-Status: HIT` edge caching were configuration-checked only; Docker and Nginx are not installed on this Windows host.
- **Wireshark Traffic Capture (`CN-C`)**: No live `.pcapng` packet capture / RTT bandwidth trace has been captured on this host yet.

---

## Final Conclusion: Is the Migration Safe to Approve?

**YES — The UET Lahore route migration is SAFE TO APPROVE for merge and demonstration**, with zero **FAIL** issues. All `22` approved UET routes (`Route-1..Route-22`), spellings, repeated stops, blank markers, `'0'`, Urdu text, intervals, and totals (`Route-1` `0:32` inclusive) match the source document verbatim, `Route-2` is untouched, `Route-2A` is completely excluded, all Islamabad routes and GPS assumptions are gone from active data, and all DSA, IDS, database, and UI safeguards fail gracefully while stop coordinates await your review in [`docs/UET_Lahore_Stop_Coordinates_Review.md`](file:///D:/UniRide_Project/docs/UET_Lahore_Stop_Coordinates_Review.md).

