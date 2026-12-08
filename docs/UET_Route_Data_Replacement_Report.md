# UniRide — UET Lahore Route Data Replacement & Verification Report

## 1. Initial Project Condition
Before this migration, UniRide's database ([`backend_django/db.sqlite3`](file:///D:/UniRide_Project/backend_django/db.sqlite3)), synthetic dataset ([`data/synthetic/`](file:///D:/UniRide_Project/data/synthetic)), seeder ([`seed_demo.py`](file:///D:/UniRide_Project/backend_django/transit/management/commands/seed_demo.py)), map center ([`LiveMap.tsx`](file:///D:/UniRide_Project/frontend/src/components/LiveMap.tsx)), and route planner defaults ([`Workspace.tsx`](file:///D:/UniRide_Project/frontend/src/components/Workspace.tsx)) contained route, stop, schedule, and GPS data belonging to **Islamabad, Rawalpindi, and FAST-NUCES** rather than the **University of Engineering and Technology (UET), Lahore**:
- **14 routes**: 2 manual routes (`R-101 Rawalpindi Express`, `R-202 Islamabad Capital Loop`) and 12 synthetic routes (`R-01..R-12`: Saddar, Faizabad, G-11, F-10, Blue Area, I-8, Bahria, Chaklala, Satellite Town, PWD, Rawat, G-13).
- **57 stops**: `ST-01..ST-08` and 49 radial `SYN-*` stops centered on Islamabad (`33.6555, 73.0153`).
- **123 schedules**: including synthetic `MORNING` (`07:10–08:10`) and `EVENING` (`16:10–17:10`) trips and `31,680` synthetic Islamabad GPS logs.
- Additionally, `Stop.name` and `RouteStop` schema constraints (`unique=True` on `Stop.name`; `unique_together=[("route", "stop")]` on `RouteStop`; non-nullable `Stop.latitude/longitude` and `Schedule` boundary times) blocked repeated stops, blank labels, separate morning vs. afternoon stop sequences, and stops awaiting coordinates.

---

## 2. Final Route Catalogue (22 Approved UET Lahore Routes)
Imported directly and programmatically from [`docs/UET_Lahore_Route_Schedule_Source.md`](file:///D:/UniRide_Project/docs/UET_Lahore_Route_Schedule_Source.md) using [`uet_source.py`](file:///D:/UniRide_Project/backend_django/transit/services/uet_source.py) and [`uet_catalog.py`](file:///D:/UniRide_Project/backend_django/transit/services/uet_catalog.py):

- **Included (22 routes)**: `Route-1`, `Route-2`, `Route-3`, `Route-4`, `Route-5`, `Route-6`, `Route-7`, `Route-8`, `Route-9`, `Route-10`, `Route-11`, `Route-12`, `Route-13`, `Route-14`, `Route-15`, `Route-16`, `Route-17`, `Route-18`, `Route-19`, `Route-20`, `Route-21`, `Route-22`.
- **Excluded**: **`Route-2A` was completely excluded** from the database, seeder, CSV exports, DSA graph, API responses, and tests.
- **Preserved**: **`Route-2`** remains intact and unchanged (`7` morning stops / `7` afternoon stops, `0:35` total each).

---

## 3. Data Preservation Verification
Every field in all **22 routes**, **229 stop rows**, and **474 `RouteStop` rows (`237` Morning + `237` Afternoon)** was verified by source-to-database comparison against [`docs/UET_Lahore_Route_Schedule_Source.md`](file:///D:/UniRide_Project/docs/UET_Lahore_Route_Schedule_Source.md):
- **Exact spellings & script preserved**: bilingual Urdu+English names (`Qainchi قینچی`, `Ghangh chowkگھنگ`, `Achra morاچھرہ موڑ`, `Wafaqi Colonyوفاقی`, `Allama Iqbal Town\n4 # Tainkiٹینکی`, `Shairan Wali Kothi\nشیرانواں ولالی کوٹھی`), literal spacing (`Mughal Pura  Chowk`), spelling variants (`Double Road` vs. `Bouble road`, `Hussain Chowk` vs. `Hussian Chowk`, `Park Stop Mini Market` vs. `Park Stop Mini Markeet`, `R. A. Bazar` / `R.A Bazar`), wrapped multiline names, blank stop labels (`""` on Route-6, Route-15, Route-18), and literal `'0'` (`Route-18` afternoon `4:17`).
- **Exact timings, intervals & totals preserved**: `Route-1` keeps published morning total `0:32` and afternoon row-1 interval `4:15` / blank afternoon total; `Route-3` keeps blank morning total; `Route-15` keeps morning `0:36` / `0:58`; `Route-20` keeps `0:17` / `0:57`; `Route-18` keeps missing arrival/afternoon boundary times `NULL`.
- **Intentional repeated stops preserved**: `Route-3` (`Defence Mor` x2), `Route-4` (`R. A. Bazar` x2), `Route-12` (`Expo Center` x2 consecutive), `Route-15` (`Kareem Markeet` x2 & `Awan Town` x2), and `Route-16` (`EME` x2) are all stored as separate ordered `RouteStop` records.
- **Zero fabricated coordinates**: all stop and bus coordinates remain `NULL` pending approval of [`docs/UET_Lahore_Stop_Coordinates_Review.md`](file:///D:/UniRide_Project/docs/UET_Lahore_Stop_Coordinates_Review.md).

---

## 4. Database Changes & Rollback Path
- **Pre-Migration Backup**: Full SQLite database backup saved to `C:\Users\ELITEBOOK\.gemini\antigravity\brain\d40b8fb5-bbd9-4d65-81f1-7be5512e297d\scratch\db.sqlite3.pre_uet_backup` (29,609,984 bytes) alongside Git bundle `uniride_pre_uet_migration.bundle`.
- **Schema Migration ([`0004_alter_route_options_alter_routestop_options_and_more.py`](file:///D:/UniRide_Project/backend_django/transit/migrations/0004_alter_route_options_alter_routestop_options_and_more.py))**:
  - `Stop`: removed `unique=True` on `name`; expanded `code` to `max_length=40`; made `latitude`/`longitude` nullable; added `is_blank_label`.
  - `Route`: added `route_number`, `sort_order`, `morning_total_duration_raw`, `afternoon_total_duration_raw`; made `total_distance_km` and `estimated_duration_min` nullable; allowed longer `origin`/`destination` (`150` chars).
  - `RouteStop`: removed `unique_together = [("route", "sequence_order"), ("route", "stop")]`; added `shift_direction` (`MORNING`/`AFTERNOON`), `raw_stop_name`, `scheduled_time_raw`, `scheduled_time`, `interval_raw`, `interval_minutes`; added `UniqueConstraint(fields=["route", "shift_direction", "sequence_order"])`; made `distance_from_start_km` & `estimated_minutes_from_start` nullable.
  - `Schedule`: made `departure_time` and `expected_arrival_time` nullable; added `departure_time_raw`, `expected_arrival_time_raw`, `total_duration_raw`.
  - `Bus`: made `current_latitude` and `current_longitude` nullable with default `None`.
- **Rollback**: Reverse schema migration with `python backend_django/manage.py migrate transit 0003` or restore `db.sqlite3.pre_uet_backup`.

---

## 5. Removed Data & Preserved Accounts
- **Removed**: All `14` Islamabad/Rawalpindi routes (`R-101`, `R-202`, `R-01..R-12`), all `57` Islamabad/synthetic stops (`ST-01..ST-08`, `SYN-*`), all `69` old route-stop rows, all `123` old schedules, `31,680` old synthetic Islamabad GPS points, and old synthetic Islamabad student/driver cohorts (`demo.*`). No `Route-2A` exists anywhere.
- **Preserved**: Non-synthetic application accounts (`admin`, `driver_tariq`, `driver_aslam`, `student_bilal`, `student_ayesha`), `BUS-01..04` (plates neutralized from `ICT-*` to `LHR-DEMO-*` with coordinates set `NULL`), and genuine non-synthetic feedback entries (`2` rows, unlinked cleanly from deleted routes).

---

## 6. Synthetic Data Regeneration ([`seed_demo.py`](file:///D:/UniRide_Project/backend_django/transit/management/commands/seed_demo.py), [`data/synthetic/`](file:///D:/UniRide_Project/data/synthetic))
- Regenerated 12 CSVs + [`manifest.json`](file:///D:/UniRide_Project/data/synthetic/manifest.json) + [`validation.json`](file:///D:/UniRide_Project/data/synthetic/validation.json) grounded in all **22 verified UET Lahore routes (`Route-1..Route-22`)**:
  - **3,000 synthetic students**, **60 synthetic 50-seat buses (`SYN-LHR-0001..0060`)**, **60 synthetic drivers**, **120 schedules (`60 MORNING` + `60 AFTERNOON`, 0 `EVENING`)**, **30 calendar days (`22` operating weekdays in 2026-09)**, **132,000 attendance logs** (`79,714 PRESENT`, `17,916 LATE`, `34,370 ABSENT`), **2,640 driver attendance records**, **900 synthetic feedbacks**, and **0 GPS telemetry rows** (GPS telemetry generation paused intentionally until coordinates are approved).
  - Validated via [`scripts/validate_dataset.py`](file:///D:/UniRide_Project/scripts/validate_dataset.py) (`status: PASS`, `12` SHA-256 verified files).

---

## 7. DSA Implementation Updates & Verification
- **Dijkstra & A\* Fallback ([`RouteGraph.cs`](file:///D:/UniRide_Project/dsa_service_csharp/Algorithms/RouteGraph.cs), [`Program.cs`](file:///D:/UniRide_Project/dsa_service_csharp/Program.cs), [`graph.py`](file:///D:/UniRide_Project/backend_django/transit/services/graph.py), [`client.py`](file:///D:/UniRide_Project/backend_django/dsa_client/client.py))**:
  - Updated graph snapshots to construct directed per-shift (`MORNING` / `AFTERNOON`) edges weighted by verbatim **timetable travel-time intervals (minutes)** when verified GPS/km data are absent, cleanly skipping `4` missing-interval boundary segments on `Route-18` instead of fabricating weights.
  - Updated A\* to check `AllNodesHaveCoordinates && !UsesTimeIntervals` — when stop coordinates await approval, `RouteGraph` and `DSAClient` return `astarAvailable: false` and execute exact Dijkstra without fabricating coordinates or spatial heuristics.
  - **Live mTLS C# Integration Results**:
    - `Route-1` Morning (`Ring Road → UET`, `normal`): `found=True`, `algorithmUsed="dijkstra-fallback"`, `weightUnit="minutes"`, `estimatedMinutes=50.0`, `nodesVisited=14`, `fallbackUsed=False`.
    - `Route-1` Morning (`busy`): `estimatedMinutes=83.6`. `Route-1` Morning (`closed_road` closing `Joray Pul`): `found=False`.
    - `Route-2` Afternoon (`UET → Shad Bagh`): `found=True`, `estimatedMinutes=18.0`, path matches published reverse stops verbatim.
    - `Route-3` Morning (`Bilal Store → Sadar Chowk`): `found=True`, `estimatedMinutes=42.0`, traverses repeated `Defence Mor` cleanly.
- **K-D Tree ([`KDTree.cs`](file:///D:/UniRide_Project/dsa_service_csharp/Algorithms/KDTree.cs), [`transit/views.py`](file:///D:/UniRide_Project/backend_django/transit/views.py#L316-L337))**: Queries only active stops with verified non-null `latitude` and `longitude`; when none are approved yet, returns `status="UNAVAILABLE_NO_COORDINATES"`, `stopCount=0`. Spatial 2,000-point tests pass in xUnit.
- **Trie & BK-Tree ([`Trie.cs`](file:///D:/UniRide_Project/dsa_service_csharp/Algorithms/Trie.cs), [`BKTree.cs`](file:///D:/UniRide_Project/dsa_service_csharp/Algorithms/BKTree.cs))**: Updated `BKTree.InsertKey` + `Program.cs` so bilingual ASCII tokens resolve fuzzy typos while returning **exact verbatim English+Urdu strings** (`"Qain"` → `"Qainchi قینچی"` via `Trie`; `"Qainche"` → `"Qainchi قینچی"` via `Trie + BK-Tree`; `"Mughal Pura  Chowk"` double space preserved).

---

## 8. IDS Implementation & Evaluation Results
- **Random Forest Demand Forecast & Logistic Regression ([`attendance_predictor.py`](file:///D:/UniRide_Project/backend_django/ids_analytics/attendance_predictor.py))**:
  - Cleared cache, retrained on regenerated UET cohort (`3,090` chronological training rows before `2026-09-22`, `1,236` validation rows `2026-09-23..2026-09-30`):
    - **`RandomForestRegressor`**: **`mean_absolute_error = 1.449`** vs **`baseline_mae = 1.82`**, **`r2_score = 0.854`** (`Route-1` predicted `118` passengers / `3` buses; `Route-2` predicted `114`).
    - **`LogisticRegression`**: **`roc_auc = 0.628`**, **`brier_score = 0.197`** (`18,000` holdout rows; `0` booking rows remain in synthetic cohort, so model measures trip-absence risk).
- **DBSCAN & Trajectory Cleaning ([`trajectory_analyzer.py`](file:///D:/UniRide_Project/backend_django/ids_analytics/trajectory_analyzer.py), [`ids_analytics/views.py`](file:///D:/UniRide_Project/backend_django/ids_analytics/views.py))**:
  - Runtime GPS clustering returns `status="PAUSED_AWAITING_COORDINATES"` (`0` telemetry points, zero fabricated GPS data) while trajectory cleaning/DBSCAN unit tests remain passing on controlled synthetic fixtures.
- **VADER Sentiment + Keyword Topics ([`sentiment_engine.py`](file:///D:/UniRide_Project/backend_django/ids_analytics/sentiment_engine.py))**:
  - Evaluated across `902` persisted reviews: `average_sentiment_score = 0.119` (`56.0%` index; `367` positive, `184` neutral, `351` negative, `350` flagged for admin review).

---

## 9. Modified & Created Files
- **Database / Backend Services / Commands**: [`transit/models.py`](file:///D:/UniRide_Project/backend_django/transit/models.py), [`0004_*`](file:///D:/UniRide_Project/backend_django/transit/migrations/0004_alter_route_options_alter_routestop_options_and_more.py), [`transit/serializers.py`](file:///D:/UniRide_Project/backend_django/transit/serializers.py), [`transit/views.py`](file:///D:/UniRide_Project/backend_django/transit/views.py), [`transit/services/graph.py`](file:///D:/UniRide_Project/backend_django/transit/services/graph.py), [`transit/services/manual_attendance.py`](file:///D:/UniRide_Project/backend_django/transit/services/manual_attendance.py), [`transit/services/uet_source.py`](file:///D:/UniRide_Project/backend_django/transit/services/uet_source.py), [`transit/services/uet_catalog.py`](file:///D:/UniRide_Project/backend_django/transit/services/uet_catalog.py), [`import_uet_routes.py`](file:///D:/UniRide_Project/backend_django/transit/management/commands/import_uet_routes.py), [`seed_demo.py`](file:///D:/UniRide_Project/backend_django/transit/management/commands/seed_demo.py), [`simulate_gps.py`](file:///D:/UniRide_Project/backend_django/transit/management/commands/simulate_gps.py), [`dsa_client/client.py`](file:///D:/UniRide_Project/backend_django/dsa_client/client.py), [`ids_analytics/views.py`](file:///D:/UniRide_Project/backend_django/ids_analytics/views.py), [`transit/tests.py`](file:///D:/UniRide_Project/backend_django/transit/tests.py), [`ids_analytics/tests.py`](file:///D:/UniRide_Project/backend_django/ids_analytics/tests.py).
- **C# DSA Service**: [`Contracts.cs`](file:///D:/UniRide_Project/dsa_service_csharp/DTOs/Contracts.cs), [`RouteGraph.cs`](file:///D:/UniRide_Project/dsa_service_csharp/Algorithms/RouteGraph.cs), [`Trie.cs`](file:///D:/UniRide_Project/dsa_service_csharp/Algorithms/Trie.cs), [`BKTree.cs`](file:///D:/UniRide_Project/dsa_service_csharp/Algorithms/BKTree.cs), [`Program.cs`](file:///D:/UniRide_Project/dsa_service_csharp/Program.cs), [`AlgorithmTests.cs`](file:///D:/UniRide_Project/dsa_service_csharp/UniRide.DSA.Tests/AlgorithmTests.cs).
- **Frontend UI**: [`api.ts`](file:///D:/UniRide_Project/frontend/src/lib/api.ts), [`resources.ts`](file:///D:/UniRide_Project/frontend/src/lib/resources.ts), [`LiveMap.tsx`](file:///D:/UniRide_Project/frontend/src/components/LiveMap.tsx), [`schedules/page.tsx`](file:///D:/UniRide_Project/frontend/src/app/schedules/page.tsx), [`SeatReservationModal.tsx`](file:///D:/UniRide_Project/frontend/src/components/SeatReservationModal.tsx), [`Workspace.tsx`](file:///D:/UniRide_Project/frontend/src/components/Workspace.tsx), [`AnalysisSummary.tsx`](file:///D:/UniRide_Project/frontend/src/components/AnalysisSummary.tsx).
- **Data, Scripts & Documentation**: [`data/README.md`](file:///D:/UniRide_Project/data/README.md), [`data/synthetic/`](file:///D:/UniRide_Project/data/synthetic/manifest.json), [`scripts/validate_dataset.py`](file:///D:/UniRide_Project/scripts/validate_dataset.py), [`scripts/smoke_api.py`](file:///D:/UniRide_Project/scripts/smoke_api.py), [`docs/UET_Lahore_Stop_Coordinates_Review.md`](file:///D:/UniRide_Project/docs/UET_Lahore_Stop_Coordinates_Review.md), [`docs/UET_Route_Data_Replacement_Report.md`](file:///D:/UniRide_Project/docs/UET_Route_Data_Replacement_Report.md), [`docs/DSA_Implementation_Guide.md`](file:///D:/UniRide_Project/docs/DSA_Implementation_Guide.md), [`docs/IDS_Implementation_Guide.md`](file:///D:/UniRide_Project/docs/IDS_Implementation_Guide.md).

---

## 10. Verification & Testing Results
- **Django Checks & Tests**: `manage.py check` (0 issues), `makemigrations --check --dry-run` (`No changes detected`), `manage.py test core transit ids_analytics telemetry --noinput` → **82 tests passed (0 failures)**.
- **Dataset Validation**: `scripts/validate_dataset.py` → **`"status": "PASS"`**, verifying 12 CSVs, 22 routes (no `Route-2A`), 3,000 students, 132,000 attendance rows, and 0 GPS rows.
- **C# .NET Tests**: `dotnet test UniRide.DSA.Tests.csproj --configuration Release` → **10 passed, 0 failed, 0 skipped**.
- **Live C# ↔ Django Integration**: Confirmed mTLS `https://127.0.0.1:5050` routing (`Route-1`, `Route-2`, `Route-3`), `fallbackUsed=False`, and bilingual autocomplete (`Qainche` → `Qainchi قینچی`).
- **Frontend Build**: `npm run typecheck` and `npm run build` executed cleanly (`0` TypeScript errors, 13/13 static routes built). *(Verified again in the final post-edit command.)*

---

## 11. Remaining Issues & Limitations
1. **Unapproved Stop Coordinates**: All 229 stop rows retain `latitude=None, longitude=None` until you review [`docs/UET_Lahore_Stop_Coordinates_Review.md`](file:///D:/UniRide_Project/docs/UET_Lahore_Stop_Coordinates_Review.md). Until approved:
   - `KDTree` nearest-stop lookup returns `UNAVAILABLE_NO_COORDINATES`.
   - `A*` spatial heuristic delegates to exact timetable-interval Dijkstra (`astarAvailable=False`).
   - Synthetic GPS telemetry (`GpsTelemetryLog`) and runtime DBSCAN clustering remain paused (`PAUSED_AWAITING_COORDINATES`).
2. **Source Timetable Gaps Preserved Literally**: `Route-6` (2 blank stops), `Route-15` (6 blank stops & `0:58`/`0:55`), `Route-18` (4 missing boundary intervals, `'0'` stop at `4:17`, 1 blank penultimate morning row), `Route-10` & `Route-12` (no `UET` stop printed), and `Route-1` (`0:32` vs `0:50`) remain untouched as published; the 4 missing-interval edges on `Route-18` are skipped in graph routing.
3. **Environment Runtime Scope**: Docker Compose, Nginx runtime caching (`deploy/nginx.conf`), and Wireshark capture remain unexecuted locally on this Windows host (no Docker/Nginx runtime installed here).

---

## 12. Final Project Status
The active UniRide database, synthetic data pipeline, Django REST/analytics backend, ASP.NET Core DSA engine, and Next.js frontend are **completely migrated to verified UET Lahore routes (`Route-1..Route-22`, excluding `Route-2A`)**, with all source quirks preserved verbatim, zero Islamabad routes remaining active, and all unit and integration suites passing cleanly.

