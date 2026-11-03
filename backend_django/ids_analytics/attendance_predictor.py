"""Models trained on persisted attendance, with chronological holdout evaluation."""
from datetime import date
import math
import numpy as np
import pandas as pd
from django.core.cache import cache
from django.db.models import Count, Q, Max
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import mean_absolute_error, r2_score, roc_auc_score, brier_score_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from transit.models import Attendance, Route, ServiceDay

FEATURES = ["weekday", "route_id", "stop_id", "weather_code", "exam", "lag_mean"]
WEATHER = {"CLEAR": 0, "RAIN": 1, "FOG": 2, "STORM": 3}


def training_bundle() -> dict:
    latest = Attendance.objects.aggregate(last=Max("date"))["last"]
    key = f"ids-models-v2-{latest}-{Attendance.objects.count()}"
    cached = cache.get(key)
    if cached is not None:
        return cached
    raw = list(Attendance.objects.filter(schedule__shift_type="MORNING", status__in=["PRESENT", "LATE", "ABSENT"]).values(
        "date", "schedule__route_id", "stop_id", "weather", "is_exam_day").annotate(
        present=Count("id", filter=Q(status__in=["PRESENT", "LATE"])), enrolled=Count("id")).order_by("date", "schedule__route_id", "stop_id"))
    frame = pd.DataFrame(raw)
    if frame.empty or frame["date"].nunique() < 10:
        return {"status": "INSUFFICIENT_DATA", "detail": "At least 10 service dates with explicit present/absent records are needed."}
    frame = frame.rename(columns={"schedule__route_id": "route_id"})
    frame["date"] = pd.to_datetime(frame["date"])
    frame["weekday"] = frame["date"].dt.weekday
    frame["weather_code"] = frame["weather"].map(WEATHER).fillna(0)
    frame["exam"] = frame["is_exam_day"].astype(int)
    frame = frame.sort_values(["route_id", "stop_id", "date"])
    frame["lag_mean"] = frame.groupby(["route_id", "stop_id"])["present"].transform(lambda s: s.shift(1).rolling(7, min_periods=1).mean())
    frame = frame.dropna(subset=["lag_mean"])
    dates = sorted(frame["date"].unique())
    cutoff = dates[max(1, int(len(dates) * .75)) - 1]
    train, holdout = frame[frame["date"] <= cutoff], frame[frame["date"] > cutoff]
    model = RandomForestRegressor(n_estimators=80, max_depth=8, min_samples_leaf=3, random_state=42, n_jobs=1)
    model.fit(train[FEATURES], train["present"])
    predicted = model.predict(holdout[FEATURES])
    metrics = {"algorithm": "RandomForestRegressor", "mean_absolute_error": round(float(mean_absolute_error(holdout["present"], predicted)), 3),
        "r2_score": round(float(r2_score(holdout["present"], predicted)), 3),
        "baseline_mae": round(float(mean_absolute_error(holdout["present"], holdout["lag_mean"])), 3),
        "training_end": str(pd.Timestamp(cutoff).date()), "validation_start": str(holdout["date"].min().date()),
        "validation_end": str(holdout["date"].max().date()), "training_rows": len(train), "validation_rows": len(holdout),
        "validation": "Chronological holdout; rolling features use earlier dates only.",
        "limitations": "One month of synthetic records. Metrics measure this generator, not real campus forecasting accuracy."}
    model.fit(frame[FEATURES], frame["present"])
    bundle = {"status": "TRAINED", "model": model, "frame": frame, "metrics": metrics}
    cache.set(key, bundle, 900)
    return bundle


class AttendancePredictor:
    def predict_route_demand(self, route_id: int, target_date: date) -> dict:
        bundle = training_bundle()
        if bundle["status"] != "TRAINED":
            return bundle
        frame = bundle["frame"]
        rows = frame[frame["route_id"] == route_id]
        if rows.empty:
            return {"status": "INSUFFICIENT_DATA", "detail": "No historical records exist for this route."}
        calendar = ServiceDay.objects.filter(date=target_date).first()
        operating = calendar.is_operating_day if calendar else target_date.weekday() < 5
        weather = calendar.weather if calendar else "CLEAR"
        exam = int(calendar.is_exam_day) if calendar else 0
        route = Route.objects.get(pk=route_id)
        names = {rs.stop_id: rs.stop.name for rs in route.route_stops.select_related("stop")}
        breakdown = []
        for stop_id, group in rows.groupby("stop_id"):
            feature = pd.DataFrame([{"weekday": target_date.weekday(), "route_id": route_id, "stop_id": stop_id,
                "weather_code": WEATHER.get(weather, 0), "exam": exam, "lag_mean": float(group.tail(7)["present"].mean())}])
            value = int(round(max(0, bundle["model"].predict(feature)[0]))) if operating else 0
            value = min(value, int(group["enrolled"].max()))
            breakdown.append({"stop_id": int(stop_id), "stop_name": names.get(stop_id, f"Stop {stop_id}"), "predicted_boardings": value})
        total = sum(s["predicted_boardings"] for s in breakdown)
        capacities = list(route.schedules.filter(is_active=True, shift_type="MORNING").values_list("bus__capacity", flat=True))
        capacity = float(np.mean(capacities)) if capacities else 50
        return {"status": "TRAINED", "route_id": route_id, "target_date": target_date.isoformat(), "day_of_week": target_date.strftime("%A"),
            "total_predicted_passengers": total, "recommended_bus_count": math.ceil(total / capacity),
            "capacity_status": "HIGH_DEMAND" if total > sum(capacities) else "WITHIN_CAPACITY", "stops_breakdown": breakdown,
            "model_metadata": bundle["metrics"], "assumptions": {"weather": weather, "is_exam_day": bool(exam), "operating": operating, "shift": "MORNING"}}

    def student_risks(self) -> dict:
        key = f"student-risks-v2-{Attendance.objects.count()}"
        cached = cache.get(key)
        if cached is not None:
            return cached
        records = list(Attendance.objects.filter(schedule__shift_type="MORNING", status__in=["PRESENT", "LATE", "ABSENT"]).values("student_id", "date", "status").order_by("student_id", "date"))
        df = pd.DataFrame(records)
        if df.empty or df["date"].nunique() < 10:
            return {"status": "INSUFFICIENT_DATA", "students": []}
        df["date"] = pd.to_datetime(df["date"])
        df["present"] = (df["status"] != "ABSENT").astype(int)
        df["weekday"] = df["date"].dt.weekday
        df["prior_rate"] = df.groupby("student_id")["present"].transform(lambda s: s.shift(1).rolling(7, min_periods=1).mean())
        df["prior_absent"] = df.groupby("student_id")["present"].shift(1).map({0: 1, 1: 0})
        trainable = df.dropna()
        dates = sorted(trainable["date"].unique())
        cutoff = dates[int(len(dates) * .75) - 1]
        train, test = trainable[trainable["date"] <= cutoff], trainable[trainable["date"] > cutoff]
        features = ["weekday", "prior_rate", "prior_absent"]
        if train["present"].nunique() < 2 or test["present"].nunique() < 2:
            return {"status": "INSUFFICIENT_VARIATION", "students": []}
        model = make_pipeline(StandardScaler(), LogisticRegression(random_state=42, max_iter=300))
        model.fit(train[features], 1 - train["present"])
        probabilities = model.predict_proba(test[features])[:, 1]
        metadata = {"algorithm": "LogisticRegression", "roc_auc": round(float(roc_auc_score(1 - test["present"], probabilities)), 3),
            "brier_score": round(float(brier_score_loss(1 - test["present"], probabilities)), 3),
            "training_end": str(pd.Timestamp(cutoff).date()), "validation_rows": len(test),
            "interpretation": "Probability of missing the next transport trip, not university dropout or a student diagnosis."}
        model.fit(trainable[features], 1 - trainable["present"])
        latest = df.groupby("student_id").tail(1).copy()
        rates = df.groupby("student_id")["present"].apply(lambda s: s.tail(7).mean())
        latest["prior_rate"] = latest["student_id"].map(rates)
        latest["prior_absent"] = 1 - latest["present"]
        latest["weekday"] = (latest["weekday"] + 1) % 7
        latest["risk"] = model.predict_proba(latest[features])[:, 1]
        from core.models import StudentProfile
        names = {p.user_id: (p.user.get_full_name(), p.roll_number) for p in StudentProfile.objects.select_related("user")}
        students = [{"student_id": int(r.student_id), "name": names.get(r.student_id, ("", ""))[0], "roll_number": names.get(r.student_id, ("", ""))[1],
            "absence_probability": round(float(r.risk), 3), "recent_attendance_rate": round(float(r.prior_rate), 3)} for r in latest.sort_values("risk", ascending=False).head(25).itertuples()]
        result = {"status": "TRAINED", "model_metadata": metadata, "students": students}
        cache.set(key, result, 900)
        return result


predictor = AttendancePredictor()

