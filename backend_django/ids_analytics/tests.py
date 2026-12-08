"""
UniRide — IDS Analytics Unit Tests
Validates ML attendance predictor, GPS cleaning & DBSCAN trajectory analyzer,
and VADER sentiment & keyword topic engine.
"""

from datetime import date
from django.test import TestCase
from core.rtm import requirement

from .attendance_predictor import predictor
from .trajectory_analyzer import analyzer
from .sentiment_engine import nlp_engine


class AttendancePredictorTests(TestCase):
    """An empty database must never produce invented model results."""

    @requirement("IDS-A", "Demand forecasting explicitly reports insufficient data when empty")
    def test_empty_training_data_is_explicit(self):
        result = predictor.predict_route_demand(1, date(2026, 10, 5))
        self.assertEqual(result["status"], "INSUFFICIENT_DATA")
        self.assertNotIn("total_predicted_passengers", result)

    @requirement("IDS-A", "Logistic regression risk estimation requires sufficient history")
    def test_empty_risk_data_is_explicit(self):
        result = predictor.student_risks()
        self.assertEqual(result["status"], "INSUFFICIENT_DATA")


class TrajectoryAnalyzerTests(TestCase):
    """Tests GPS data cleaning, DBSCAN bottleneck discovery, and unusual pattern detection."""

    @requirement("IDS-B", "GPS cleaning removes invalid coordinates, duplicates, and teleport jumps")
    def test_clean_trajectory_drops_invalid_duplicates_and_jumps(self):
        points = [
            {"bus_id": 1, "latitude": 31.5799, "longitude": 74.3563, "speed": 22.0, "recorded_at": "2026-10-05T08:00:00"},
            {"bus_id": 1, "latitude": 31.5799, "longitude": 74.3563, "speed": 22.0, "recorded_at": "2026-10-05T08:00:00"},  # duplicate
            {"bus_id": 1, "latitude": 0.0, "longitude": 0.0, "speed": 10.0, "recorded_at": "2026-10-05T08:00:10"},  # null island
            {"bus_id": 1, "latitude": 31.5802, "longitude": 74.3565, "speed": 250.0, "recorded_at": "2026-10-05T08:00:20"},  # invalid speed
            {"bus_id": 1, "latitude": 33.6555, "longitude": 73.0153, "speed": 30.0, "recorded_at": "2026-10-05T08:00:30"},  # impossible jump
        ]
        cleaned, stats = analyzer.clean_trajectory_points(points)
        self.assertEqual(stats["raw_points"], 5)
        self.assertEqual(stats["cleaned_points"], 1)
        self.assertEqual(stats["dropped_duplicates"], 1)
        self.assertEqual(stats["dropped_invalid"], 2)
        self.assertEqual(stats["dropped_jumps"], 1)

    @requirement("IDS-B", "DBSCAN returns empty list for sparse slow GPS points")
    def test_bottleneck_fallback_sparse_data(self):
        points = [{"latitude": 33.66, "longitude": 73.08, "speed": 8.0}]
        clusters = analyzer.discover_bottlenecks(points)
        self.assertEqual(clusters, [])

    @requirement("IDS-B", "DBSCAN clusters repeated slow-moving points into bottlenecks")
    def test_bottleneck_with_sufficient_data(self):
        points = [
            {"latitude": 33.663 + i * 0.0001, "longitude": 73.084 + i * 0.0001, "speed": 5.0 + i * 0.3}
            for i in range(10)
        ]
        clusters = analyzer.discover_bottlenecks(points)
        self.assertIsInstance(clusters, list)
        self.assertEqual(len(clusters), 1)

    @requirement("IDS-B", "Trajectory analyzer detects speeding and harsh braking anomalies")
    def test_speeding_anomaly_detection(self):
        trajectory = [
            {"latitude": 33.60, "longitude": 73.00, "speed": 40.0, "timestamp": "2026-10-05T08:00:00"},
            {"latitude": 33.61, "longitude": 73.01, "speed": 80.0, "timestamp": "2026-10-05T08:05:00"},
        ]
        anomalies = analyzer.detect_trajectory_anomalies(trajectory)
        self.assertEqual(len(anomalies), 1)
        self.assertEqual(anomalies[0]["type"], "SPEEDING_VIOLATION")
        self.assertEqual(anomalies[0]["severity"], "CRITICAL")

    def test_harsh_braking_detection(self):
        trajectory = [
            {"latitude": 33.60, "longitude": 73.00, "speed": 55.0, "timestamp": "2026-10-05T08:00:00+00:00"},
            {"latitude": 33.61, "longitude": 73.01, "speed": 10.0, "timestamp": "2026-10-05T08:00:02+00:00"},
        ]
        anomalies = analyzer.detect_trajectory_anomalies(trajectory)
        harsh = [a for a in anomalies if a["type"] == "HARSH_BRAKING"]
        self.assertEqual(len(harsh), 1)

    def test_no_anomalies_normal_driving(self):
        trajectory = [
            {"latitude": 33.60, "longitude": 73.00, "speed": 35.0},
            {"latitude": 33.61, "longitude": 73.01, "speed": 40.0},
        ]
        anomalies = analyzer.detect_trajectory_anomalies(trajectory)
        self.assertEqual(len(anomalies), 0)


class SentimentEngineTests(TestCase):
    """Tests VADER sentiment scoring and keyword topic tagging."""

    @requirement("IDS-C", "VADER classifies positive feedback accurately")
    def test_positive_feedback(self):
        result = nlp_engine.analyze_feedback("Excellent safe on time drive!", 5)
        self.assertEqual(result["sentiment_label"], "POSITIVE")
        self.assertGreater(result["sentiment_score"], 0)

    @requirement("IDS-C", "VADER flags negative feedback for administrator review")
    def test_negative_feedback(self):
        result = nlp_engine.analyze_feedback("Terrible reckless driving, very late and dirty bus", 1)
        self.assertEqual(result["sentiment_label"], "NEGATIVE")
        self.assertLess(result["sentiment_score"], 0)
        self.assertTrue(result["requires_admin_review"])

    def test_neutral_feedback(self):
        result = nlp_engine.analyze_feedback("Average ride today", 3)
        self.assertEqual(result["sentiment_label"], "NEUTRAL")

    @requirement("IDS-C", "Keyword rules tag driving safety and punctuality topics")
    def test_topic_detection_driving(self):
        result = nlp_engine.analyze_feedback("The driver was rash and reckless on GT road", 2)
        self.assertIn("DRIVING_SAFETY", result["detected_topics"])

    def test_topic_detection_punctuality(self):
        result = nlp_engine.analyze_feedback("Always late and delayed, missed my exam", 1)
        self.assertIn("PUNCTUALITY", result["detected_topics"])

    def test_fleet_sentiment_summary_with_data(self):
        feedbacks = [
            {"sentiment_score": 0.8, "sentiment_label": "POSITIVE", "comment": "Great on time bus", "rating": 5},
            {"sentiment_score": -0.3, "sentiment_label": "NEGATIVE", "comment": "Bus was late and crowded", "rating": 2},
            {"sentiment_score": 0.1, "sentiment_label": "NEUTRAL", "comment": "Normal trip", "rating": 3},
        ]
        result = nlp_engine.generate_fleet_sentiment_summary(feedbacks)
        self.assertEqual(result["total_reviews"], 3)
        self.assertEqual(result["flagged_for_admin_review"], 1)
        self.assertIn("PUNCTUALITY", result["topic_counts"])

    def test_bottlenecks_endpoint_reports_paused_when_gps_empty(self):
        from core.models import User
        from rest_framework.test import APIClient
        admin = User.objects.create_user(username="ids_admin_pause", role="ADMIN")
        client = APIClient()
        client.force_authenticate(admin)
        response = client.get("/api/v1/analytics/bottlenecks/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "PAUSED_AWAITING_COORDINATES")
        self.assertEqual(response.data["bottlenecks"], [])
