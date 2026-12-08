# UniRide — Introduction to Data Science (IDS) Implementation Guide

This guide explains the **Introduction to Data Science (IDS)** modules actually implemented in UniRide under `backend_django/ids_analytics/`, aligned with Section 6.2 of [`UniRide_Combined_Project_Proposal_Updated.docx`](file:///D:/UniRide_Project/docs/UniRide_Combined_Project_Proposal_Updated.docx).

> **Scope Alignment**: Unused legacy features from earlier drafts (`digital_twin_sim.py` SimPy simulation, `causal_engine.py`, and LDA `discover_topics`) were removed so only the three proposal-mandated modules remain:
> - **IDS-A**: Random Forest route demand forecasting (vs. historical-average baseline) & Logistic Regression absence/no-show risk
> - **IDS-B**: GPS trajectory cleaning + DBSCAN slow-point congestion clustering + anomaly detection
> - **IDS-C**: VADER sentiment scoring + keyword rule topic tagging for admin review

---

## 1. Synthetic Dataset & Reproducible Pipeline (`data/synthetic/`)

The synthetic transport generator ([`seed_demo.py`](file:///D:/UniRide_Project/backend_django/transit/management/commands/seed_demo.py)) and validator ([`validate_dataset.py`](file:///D:/UniRide_Project/scripts/validate_dataset.py)) populate explicit `is_synthetic=True` demonstration records (verified in [`data/synthetic/validation.json`](file:///D:/UniRide_Project/data/synthetic/validation.json) and live `db.sqlite3`):

| Table / Metric | Seeded CSV Verified Count | Live `db.sqlite3` Count | Notes |
|---|---|---|---|
| Students | `3,000` | `3,002` | 2 preserved demo accounts + 3,000 synthetic students assigned across UET routes |
| Attendance Logs (`MORNING` + `AFTERNOON`) | `132,000` | `132,000` | `79,714` `PRESENT`, `17,916` `LATE`, `34,370` `ABSENT` over 2026-09 (22 operating days) |
| Service Calendar Days | `30` (`22` operating) | `30` | Weekdays/exam/weather patterns recorded in `ServiceDay` |
| Routes / Buses / Stops / RouteStops | `22` / `60` / `229` / `474` | `22` / `64` / `229` / `474` | Confirmed UET Lahore `Route-1..Route-22` (`Route-2A` excluded); coordinates `NULL` until approved |
| GPS Telemetry Logs | `0` (`gps_telemetry.csv` header-only) | `0` | Paused cleanly until UET stop coordinates are reviewed & approved |
| Student Feedback | `900` synthetic | `902` | Scored via `FeedbackSentimentEngine` (2 preserved non-synthetic + 900 synthetic) |
| Bookings / Waitlist | — | `0` / `0` | Seed generator does not create historical `Booking` rows yet |

---

## 2. IDS-A: Demand Forecasting (Random Forest vs. Baseline) & Absence Risk (Logistic Regression)

**Implementation**: [`backend_django/ids_analytics/attendance_predictor.py`](file:///D:/UniRide_Project/backend_django/ids_analytics/attendance_predictor.py) (133 lines) + Views [`demand_forecast_view`](file:///D:/UniRide_Project/backend_django/ids_analytics/views.py#L19-L33) & [`student_risk_view`](file:///D:/UniRide_Project/backend_django/ids_analytics/views.py#L36-L40).

### 2.1 Random Forest Demand Forecast (`training_bundle`, `predict_route_demand`)
- **Feature Engineering (`L25-38`)**: Aggregates morning (`shift_type="MORNING"`) attendance by `(date, route_id, stop_id, weather, is_exam_day)`, extracting `weekday`, ordinal `weather_code` (`CLEAR=0, RAIN=1, FOG=2, STORM=3`), binary `exam`, and strictly past-only rolling lag average:
  ```python
  frame["lag_mean"] = frame.groupby(["route_id", "stop_id"])["present"].transform(
      lambda s: s.shift(1).rolling(7, min_periods=1).mean()
  )
  ```
  `s.shift(1)` ensures zero data leakage from the target day itself.
- **Chronological Validation (`L39-53`)**: Sorts unique dates, splits at the **75% chronological cutoff** (`2026-09-22`), trains `RandomForestRegressor(n_estimators=80, max_depth=8, min_samples_leaf=3, random_state=42, n_jobs=1)` on earlier dates, evaluates on later dates (`2026-09-23..2026-09-30`), compares against the historical rolling-average baseline (`baseline_mae = MAE(y_true, lag_mean)`), and then refits on the full historical frame for production inference (cached for `900s`).
- **Live Verified Output on Regenerated UET Routes (`Route-1` / `Route-2`, target `2026-10-05`)**:
  - `Route-1` (`total_predicted_passengers`: `118`, `recommended_bus_count: 3`); `Route-2` (`total_predicted_passengers`: `114`)
  - **`mean_absolute_error`**: **`1.449`** vs **`baseline_mae`**: **`1.82`** (Random Forest outperforms the rolling historical-average baseline)
  - **`r2_score`**: **`0.854`** (`training_rows: 3,090`, `validation_rows: 1,236` across UET morning corridor stops)
  - Dates on or before the last historical record raise a `400` validation error (`views.py:31-32`).

### 2.2 Logistic Regression Risk Model (`student_risks`)
- **Pipeline (`L88-129`)**: Computes per-student `prior_rate` (7-day shifted rolling attendance rate), `prior_absent` (whether missed previous trip), and `weekday`. Uses `make_pipeline(StandardScaler(), LogisticRegression(random_state=42, max_iter=300))` trained chronologically with binary target `1 - present` (probability of missing the next transport trip).
- **Live Verified Output (`18,000` chronological holdout rows)**:
  - **`roc_auc`**: **`0.628`**, **`brier_score`**: **`0.197`**, returns top 25 highest-risk students (`student_id`, `name`, `roll_number`, `absence_probability`, `recent_attendance_rate`).
  - Explicitly states ethical scope in metadata: *"Probability of missing the next transport trip, not university dropout or a student diagnosis."*
  - **Honest Gap Note**: Because seeded `Booking` rows are `0`, `student_risks()` predicts **morning-route boarding absence** rather than **seat-booking no-shows** directly; once real reservation histories exist, the same `LogisticRegression` pipeline can include `booking_id` no-show targets.

---

## 3. IDS-B: GPS Data Cleaning, DBSCAN Congestion & Travel Anomalies

**Implementation**: [`backend_django/ids_analytics/trajectory_analyzer.py`](file:///D:/UniRide_Project/backend_django/ids_analytics/trajectory_analyzer.py) (129 lines) + [`bottlenecks_view`](file:///D:/UniRide_Project/backend_django/ids_analytics/views.py#L43-L76).

### Pipeline Stages
1. **GPS Cleaning (`clean_trajectory_points`, L18–78)**:
   - Rejects `None` or out-of-range coordinates (`|lat| > 90`, `|lng| > 180`), Null Island `(0, 0)`, and impossible speeds (`speed < 0` or `> 160` km/h).
   - Deduplicates identical `(bus_id, recorded_at)` timestamps.
   - Drops **GPS teleportation jumps**: tracks per-bus previous `(lat, lng, ts)` and removes points where Haversine distance divided by `dt_hours` implies `> 180 km/h`.
   - Returns `(cleaned, stats)` with exact `raw_points`, `cleaned_points`, `dropped_invalid`, `dropped_duplicates`, `dropped_jumps`.
2. **DBSCAN Bottleneck Clustering (`discover_bottlenecks`, L80–101)**:
   - Filters cleaned logs to slow points (`speed < 12 km/h`), requires $\ge 5$ points, converts `(lat, lng)` to radians, and clusters with:
     `DBSCAN(eps=0.25 / 6371, min_samples=5, metric="haversine", algorithm="ball_tree")`
     (grouping slow pings within a **250 m radius** into congestion hotspots, ignoring noise `-1`).
   - Outputs cluster centroids, `average_speed_kmh`, severity (`SEVERE` if `< 8 km/h` else `MODERATE`), `sample_count`, and estimated delay.
3. **Unusual Travel Pattern Detection (`detect_trajectory_anomalies`, L103–126)**:
   - `SPEEDING_VIOLATION` (`> 60 km/h` Warning, `> 75 km/h` Critical)
   - `STATISTICAL_OUTLIER` (`IsolationForest(contamination=0.05, random_state=42)` on `[lat, lng, speed]` when `len(cleaned) >= 20`)
   - `HARSH_BRAKING` (deceleration $> 4\text{ m/s}^2$ within `<= 10s`)
- **Current Runtime State on UET DB (`bottlenecks_view`)**:
  - Because UET stop coordinates await approval in [`docs/UET_Lahore_Stop_Coordinates_Review.md`](file:///D:/UniRide_Project/docs/UET_Lahore_Stop_Coordinates_Review.md), no fabricated GPS telemetry was generated (`GpsTelemetryLog` = `0`). `/api/v1/analytics/bottlenecks/` cleanly returns `"status": "PAUSED_AWAITING_COORDINATES"`, `"bottlenecks": []`, and `ids_analytics/tests.py` verifies both the paused production state and DBSCAN/anomaly unit behavior on controlled synthetic test fixtures.

---

## 4. IDS-C: VADER Sentiment & Keyword Topic Rules

**Implementation**: [`backend_django/ids_analytics/sentiment_engine.py`](file:///D:/UniRide_Project/backend_django/ids_analytics/sentiment_engine.py) (71 lines) + [`sentiment_analysis_view`](file:///D:/UniRide_Project/backend_django/ids_analytics/views.py#L79-L98).

- **Hybrid Score (`analyze_feedback`, L29–45)**:
  - Extends `SentimentIntensityAnalyzer` lexicon with transport terms (`reckless: -3.0`, `unsafe: -3.0`, `overcrowded: -2.2`, `punctual: +2.2`, `delayed: -1.8`, `late: -1.5`).
  - Combines text polarity with normalized 1–5 star rating:
    `sentiment_score = 0.8 * vader_compound + 0.2 * ((star_rating - 3) / 2)`
  - Labels: `POSITIVE` (`> 0.15`), `NEGATIVE` (`< -0.15`), else `NEUTRAL`.
- **Rule-Based Topic Tagging & Admin Flagging (`L9-43`)**:
  - Word-boundary regex matches against four operational categories: `PUNCTUALITY`, `DRIVING_SAFETY`, `COMFORT_AC`, `OVERCROWDING` (falling back to `GENERAL`).
  - Sets `requires_admin_review = True` if `sentiment_score < -0.4` OR `star_rating <= 2`.
- **Live Verified Output (`902` persisted `Feedback` rows)**:
  - `average_sentiment_score: 0.119` (`satisfaction_index_percent: 56.0%`)
  - Distribution: `POSITIVE: 367`, `NEUTRAL: 184`, `NEGATIVE: 351`
  - Topics: `COMFORT_AC: 546`, `PUNCTUALITY: 528`, `OVERCROWDING: 185`, `DRIVING_SAFETY: 171`
  - **`flagged_for_admin_review`: `350`** feedback items escalated for staff review.

---

## 5. Completed vs. Remaining IDS Work

| Requirement | Status | Gap / Note |
|---|---|---|
| IDS-A: RF demand forecast vs baseline | **Completed** | Verified on regenerated UET cohort (`MAE 1.449` vs baseline `1.82`, `R² 0.854`). |
| IDS-A: Logistic Regression risk | **Partial (Scope Note)** | Models morning-trip boarding absence (`ROC AUC 0.628`, `18,000` validation rows); seat-reservation no-show requires seeded/real `Booking` rows (`0` currently). |
| IDS-B: GPS cleaning + DBSCAN + anomalies | **Paused (Awaiting Coordinates)** | Cleaning, DBSCAN, and anomaly code verified in unit tests; runtime telemetry paused at `0` rows until UET stop coordinates are approved. |
| IDS-C: VADER + keyword topics | **Completed** | Verified across `902` reviews (`350` flagged). Old LDA topic code cleanly removed. |
| UET Lahore real-world validation | **Pending** | Proposal Section 5 states UET real-data validation happens once real campus telemetry/attendance logs are collected. |

