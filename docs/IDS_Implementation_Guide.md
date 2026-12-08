# UniRide — Introduction to Data Science (IDS) Implementation Guide

This guide documents the **actual Data Science & Machine Learning (IDS) implementation** in UniRide today under [`backend_django/ids_analytics/`](file:///D:/UniRide_Project/backend_django/ids_analytics), [`seed_demo.py`](file:///D:/UniRide_Project/backend_django/transit/management/commands/seed_demo.py), [`validate_dataset.py`](file:///D:/UniRide_Project/scripts/validate_dataset.py), and [`AnalyticsPanel.tsx`](file:///D:/UniRide_Project/frontend/src/components/AnalyticsPanel.tsx).

> **Scope & Accuracy Notes:**
> - **IDS-A**: Random Forest route demand forecast (compared against a rolling-average baseline) & Logistic Regression trip-absence risk estimator ([`attendance_predictor.py`](file:///D:/UniRide_Project/backend_django/ids_analytics/attendance_predictor.py))
> - **IDS-B**: GPS data cleaning, Haversine DBSCAN congestion bottleneck clustering, and speeding/outlier/harsh-braking anomaly detection ([`trajectory_analyzer.py`](file:///D:/UniRide_Project/backend_django/ids_analytics/trajectory_analyzer.py)) — currently **paused cleanly (`PAUSED_AWAITING_COORDINATES`)** until UET stop coordinates are approved
> - **IDS-C**: VADER sentiment scoring + precompiled keyword topic rules for admin review ([`sentiment_engine.py`](file:///D:/UniRide_Project/backend_django/ids_analytics/sentiment_engine.py))
> - Removed earlier exploratory drafts (`digital_twin_sim.py` SimPy simulation, `causal_engine.py`, and LDA topic modeling) are absent from the codebase.

---

## 1. Synthetic Dataset & Reproducible Validation Pipeline (`data/synthetic/`)

[`seed_demo.py`](file:///D:/UniRide_Project/backend_django/transit/management/commands/seed_demo.py) generates reproducible `is_synthetic=True` CSV artifacts into `data/synthetic/` grounded verbatim in [`docs/UET_Lahore_Route_Schedule_Source.md`](file:///D:/UniRide_Project/docs/UET_Lahore_Route_Schedule_Source.md), verified via [`validate_dataset.py`](file:///D:/UniRide_Project/scripts/validate_dataset.py) and [`data/synthetic/validation.json`](file:///D:/UniRide_Project/data/synthetic/validation.json):

| Entity / Dataset File | Synthetic Seeded Count | Live `db.sqlite3` Count | Exact Scope & Notes |
|---|---|---|---|
| Students (`students.csv`) | `3,000` | `3,002` | `3,000` synthetic students across `Route-1..Route-22` + `2` non-synthetic demo students |
| Buses (`buses.csv`) / Drivers (`drivers.csv`) | `60` / `60` | `64` / `60+` active fleet | `60` synthetic `SYN-LHR-0001..0060` 50-seat vehicles + `4` non-synthetic demo buses |
| Routes / Stops / RouteStops | `22` / `229` / `474` | `22` / `229` / `474` | Active UET `Route-1..22` (`Route-2A` excluded); all stop coordinates remain `NULL` |
| Service Calendar (`service_calendar.csv`) | `30` (`22` operating) | `30` | September 2026 operating weekdays, exam days, and weather codes |
| Schedules (`schedules.csv`) | `120` | `120` | `60` `MORNING` + `60` `AFTERNOON` trips (`0` `EVENING` trips) |
| Student Attendance (`attendance.csv`) | `132,000` | `132,000` | `3,000 × 22 × 2`: `79,714` `PRESENT`, `17,916` `LATE`, `34,370` `ABSENT` |
| Driver Attendance (`driver_attendance.csv`) | `2,640` | `2,640` | Shift attendance records across `22` operating weekdays |
| GPS Telemetry (`gps_telemetry.csv`) | `0` (header-only) | `0` | Intentionally paused (`gps_telemetry_rows: 0`) because UET stop coordinates await approval |
| Student Feedback (`feedback.csv`) | `900` synthetic | `902` | `900` synthetic + `2` preserved non-synthetic feedback rows |
| Bookings / Waitlist | `0` / `0` | `0` / `0` | Seeder does not generate historical seat-reservation rows |

---

## 2. IDS-A: Demand Forecasting & Absence Risk Estimation

**Implementation:** [`backend_django/ids_analytics/attendance_predictor.py`](file:///D:/UniRide_Project/backend_django/ids_analytics/attendance_predictor.py) (133 lines) exposed at `GET /api/v1/analytics/demand-forecast/` and `GET /api/v1/analytics/student-risks/` ([`ids_analytics/views.py#L22-L40`](file:///D:/UniRide_Project/backend_django/ids_analytics/views.py#L22-L40), admin-only).

### 2.1 Random Forest Route Demand Forecast (`training_bundle`, `predict_route_demand`)
- **Problem Solved:** Estimates expected morning passenger boardings per stop on a target future operating date and recommends bus dispatch counts (`math.ceil(total / mean_morning_capacity)`).
- **Important Shift Restriction:** Queries **only morning attendance** (`Attendance.objects.filter(schedule__shift_type="MORNING", status__in=["PRESENT", "LATE", "ABSENT"])`, L25) — it does **not** train on or forecast `AFTERNOON` return trips.
- **Preprocessing & Leakage Prevention (`L28-38`):**
  - Aggregates boardings (`PRESENT` + `LATE` as `present`, total records as `enrolled`) by `(date, schedule__route_id, stop_id, weather, is_exam_day)`.
  - Requires at least `10` distinct service dates (`L29-30`), returning `{"status": "INSUFFICIENT_DATA"}` when insufficient.
  - Features (`FEATURES`, L15): `["weekday", "route_id", "stop_id", "weather_code", "exam", "lag_mean"]`, mapping `WEATHER = {"CLEAR": 0, "RAIN": 1, "FOG": 2, "STORM": 3}`.
  - Computes `lag_mean` strictly from prior dates via `groupby(["route_id", "stop_id"])["present"].transform(lambda s: s.shift(1).rolling(7, min_periods=1).mean())` and drops the first-day NaN rows (`L37-38`), preventing target leakage.
- **Model, Chronological Holdout & Prediction (`L39-86`):**
  - Splits sorted dates chronologically at the 75% cutoff (`cutoff = dates[max(1, int(len(dates) * .75)) - 1]`).
  - Fits `RandomForestRegressor(n_estimators=80, max_depth=8, min_samples_leaf=3, random_state=42, n_jobs=1)` on earlier dates (`<= cutoff`), evaluates MAE (`mean_absolute_error`), $R^2$ (`r2_score`), and baseline rolling-average MAE (`baseline_mae`) on later holdout dates (`> cutoff`), then refits on the full historical dataframe and caches the bundle for `900s`.
  - For a requested `target_date` (which must be strictly after the latest historical attendance date, enforced in `demand_forecast_view` L31–32), predicts per stop using that stop's last 7 observations for `lag_mean`, clamps non-negative predictions to historical `enrolled` ceiling (or `0` on non-operating days).
- **Verified Live Results (`Route-1` & `Route-2`, target `2026-10-05`):**
  - `training_end: "2026-09-22"`, `validation_start: "2026-09-23"`, `validation_end: "2026-09-30"` (`training_rows: 3,090`, `validation_rows: 1,236`).
  - **`mean_absolute_error`: `1.449`** vs. **`baseline_mae`: `1.82`**; **`r2_score`: `0.854`**.
  - `Route-1`: `total_predicted_passengers = 118`, `recommended_bus_count = 3`.
  - `Route-2`: `total_predicted_passengers = 114`.
- **Limitations:** Trained on one synthetic month (`2026-09`); metrics reflect synthetic generator structure rather than empirical UET semester dynamics, and predictions cover morning inbound demand only.

### 2.2 Logistic Regression Trip-Absence Risk (`student_risks`, L88–129)
- **Problem Solved:** Ranks students by estimated probability of missing their next morning transport trip.
- **Model & Features (`L93-127`):**
  - Uses morning attendance records (`PRESENT`/`LATE` → `1`, `ABSENT` → `0`), requiring $\ge 10$ unique dates (`INSUFFICIENT_DATA` otherwise).
  - Extracts `weekday`, 7-day shifted `prior_rate` (`s.shift(1).rolling(7, min_periods=1).mean()`), and `prior_absent` (whether absent on previous trip).
  - Fits `make_pipeline(StandardScaler(), LogisticRegression(random_state=42, max_iter=300))` on target `1 - present` using the same 75% chronological cutoff, evaluates ROC AUC and Brier loss on the holdout window, refits on all trainable rows (cached `900s`), and returns top `25` highest-risk profiles.
- **Verified Live Results (`18,000` holdout rows):**
  - **`roc_auc`: `0.628`**, **`brier_score`: `0.197`** (`training_end: "2026-09-22"`).
- **Critical Scope Distinctions & Limitations:**
  - Estimates **morning trip boarding absence**, **not seat-booking no-show behavior** (because `Booking` has `0` seeded rows) and **not academic dropout** (explicitly documented in the API's `interpretation` field).

---

## 3. IDS-B: GPS Data Cleaning, DBSCAN Clustering & Trajectory Anomalies

**Implementation:** [`backend_django/ids_analytics/trajectory_analyzer.py`](file:///D:/UniRide_Project/backend_django/ids_analytics/trajectory_analyzer.py) (129 lines) + [`bottlenecks_view`](file:///D:/UniRide_Project/backend_django/ids_analytics/views.py#L43-L88) (`GET /api/v1/analytics/bottlenecks/`, admin-only).

### 3.1 Implemented Pipeline (`TrajectoryAnalyzer`)
1. **GPS Data Cleaning (`clean_trajectory_points`, L18–78):**
   - Drops `None`/out-of-range coordinates (`|lat| > 90`, `|lng| > 180`), Null Island `(0, 0)`, and out-of-range speeds (`< 0` or `> 160 km/h`).
   - Deduplicates identical `(bus_id, timestamp)` records.
   - Removes **GPS teleportation jumps** where Haversine distance divided by `dt_hours` from the prior point of the same `bus_id` exceeds `180.0 km/h`.
2. **DBSCAN Congestion Clustering (`discover_bottlenecks`, L80–101):**
   - Filters cleaned points to low-speed observations (`speed < 12 km/h`), requires $\ge 5$ slow points (returning `[]` otherwise), converts coordinates to radians, and runs `DBSCAN(eps=0.25 / 6371, min_samples=5, metric="haversine", algorithm="ball_tree")` (~250 m radius). Computes cluster centroids, `average_speed_kmh`, severity (`SEVERE` if `< 8 km/h` else `MODERATE`), and estimated delay (`0.25 / max(speed, 1) * 60`).
3. **Anomaly Detection (`detect_trajectory_anomalies`, L103–126):**
   - `SPEEDING_VIOLATION` (`> 60 km/h` Warning, `> 75 km/h` Critical).
   - `STATISTICAL_OUTLIER` via `IsolationForest(contamination=0.05, random_state=42)` on `[lat, lng, speed]` whenever `len(cleaned) >= 20`.
   - `HARSH_BRAKING` when consecutive points within `0 < seconds <= 10` show deceleration `(prev_speed - cur_speed) / 3.6 / seconds > 4 m/s²`.

### 3.2 Current Production Status & Limitation
- **Status:** **Code Verified / Runtime Paused (`PAUSED_AWAITING_COORDINATES`)**.
- Because official UET stop coordinates remain unapproved (`NULL` in DB) in [`docs/UET_Lahore_Stop_Coordinates_Review.md`](file:///D:/UniRide_Project/docs/UET_Lahore_Stop_Coordinates_Review.md), `GpsTelemetryLog` contains `0` rows (`bottlenecks_view` limits queries to 5,000 points and immediately returns `"status": "PAUSED_AWAITING_COORDINATES"` with `"bottlenecks": []` when empty). No fake GPS pings are generated. All three `TrajectoryAnalyzer` methods are verified by `TrajectoryAnalyzerTests` in [`ids_analytics/tests.py`](file:///D:/UniRide_Project/backend_django/ids_analytics/tests.py) using synthetic coordinate fixtures.

---

## 4. IDS-C: VADER Sentiment Scoring & Topic Rules

**Implementation:** [`backend_django/ids_analytics/sentiment_engine.py`](file:///D:/UniRide_Project/backend_django/ids_analytics/sentiment_engine.py) (79 lines) wired into [`FeedbackViewSet.perform_create`](file:///D:/UniRide_Project/backend_django/transit/views.py#L162-L169) and [`sentiment_analysis_view`](file:///D:/UniRide_Project/backend_django/ids_analytics/views.py#L91-L110) (`GET`/`POST /api/v1/analytics/sentiment/`).

### 4.1 How It Works
- **Hybrid Polarity Score (`analyze_feedback`, L36–47):**
  - Lazily builds `SentimentIntensityAnalyzer` (`vaderSentiment`) extended with domain lexicon weights (`reckless: -3.0`, `unsafe: -3.0`, `overcrowded: -2.2`, `punctual: +2.2`, `delayed: -1.8`, `late: -1.5`).
  - Computes `score = round(max(-1, min(1, 0.8 * vader_compound + 0.2 * (star_rating - 3) / 2)), 3)`, labeled `POSITIVE` (`> 0.15`), `NEGATIVE` (`< -0.15`), or `NEUTRAL`.
- **Precompiled Topic Rules (`_TOPIC_PATTERNS`, L15–34):**
  - Compiles one case-insensitive word-boundary regex (`re.compile(r"\b(?:" + "|".join(...) + r")\b", re.IGNORECASE)`) per operational topic (`PUNCTUALITY`, `DRIVING_SAFETY`, `COMFORT_AC`, `OVERCROWDING`) at class definition time rather than recompiling per keyword on every review; `_detect_topics` falls back to `["GENERAL"]`.
- **Efficient Fleet Summary (`generate_fleet_sentiment_summary`, L49–75):**
  - Aggregates `sentiment_label`, runs `_detect_topics(comment)`, flags `requires_admin_review` (`score < -0.4 or rating <= 2`), and **reuses persisted `sentiment_score`** values instead of re-running VADER polarity across every database row on `GET` summaries (invoking `analyze_feedback` only if a row lacks `sentiment_score`).
- **Verified Live Results (`902` persisted `Feedback` rows):**
  - `average_sentiment_score: 0.119`, `satisfaction_index_percent: 56.0`
  - Distribution: `POSITIVE: 367`, `NEUTRAL: 184`, `NEGATIVE: 351`
  - Topic counts: `COMFORT_AC: 546`, `PUNCTUALITY: 528`, `OVERCROWDING: 185`, `DRIVING_SAFETY: 171`
  - `flagged_for_admin_review: 350` (note `sentiment_analysis_view` `GET` also includes individual `analyze_feedback` topic/method details for the first `30` records).

---

## 5. Verification Status Matrix

| IDS Component | Implementation & Test Status | Verified Output / Current Scope Limit |
|---|---|---|
| Dataset Generator & Validator (`seed_demo.py`, `validate_dataset.py`) | **Completed & Verified (`PASS`)** | `3,000` synthetic students, `132,000` attendance rows, `22` UET routes, `0` GPS rows, `12` CSV SHA-256 checksums verified. |
| IDS-A Demand Forecast (`RandomForestRegressor`) | **Completed & Verified** | `MAE 1.449` vs baseline `1.82`, `R² 0.854`; **morning-shift only**, trained on 1 synthetic month (`2026-09`). |
| IDS-A Absence Risk (`LogisticRegression`) | **Completed (Scope Bounded)** | `ROC AUC 0.628`, `Brier 0.197` on `18,000` validation rows; models **morning boarding absence**, not booking no-shows (`0` bookings seeded). |
| IDS-B Cleaning, DBSCAN & Anomalies | **Unit Tested / Live Paused** | Tested cleanly in `TrajectoryAnalyzerTests`; live `/analytics/bottlenecks/` returns `PAUSED_AWAITING_COORDINATES` while GPS/stop coordinates await approval. |
| IDS-C VADER Sentiment & Topics | **Completed & Verified** | `902` reviews summarized (`350` flagged) + unit tested in `SentimentEngineTests` & live API tests. |
| UI Integration ([`AnalyticsPanel.tsx`](file:///D:/UniRide_Project/frontend/src/components/AnalyticsPanel.tsx), [`AnalysisSummary.tsx`](file:///D:/UniRide_Project/frontend/src/components/AnalysisSummary.tsx)) | **Completed & Verified** | Displays 4 admin analysis tabs (`Demand forecast`, `Usage risk`, `Bottleneck discovery`, `Feedback sentiment`), explicitly surfacing paused GPS notices. |
