"""DBSCAN on historical GPS observations; no fabricated sparse-data results."""
import numpy as np
from sklearn.cluster import DBSCAN
from sklearn.ensemble import IsolationForest


class TrajectoryAnalyzer:
    def discover_bottlenecks(self, gps_points: list, speed_threshold_kmh: float = 12) -> list:
        slow = [p for p in gps_points if p.get("speed", 0) < speed_threshold_kmh]
        if len(slow) < 5:
            return []
        coords = np.radians([[p["latitude"], p["longitude"]] for p in slow])
        labels = DBSCAN(eps=.25 / 6371, min_samples=5, metric="haversine", algorithm="ball_tree").fit_predict(coords)
        result = []
        for label in sorted(set(labels) - {-1}):
            points = [p for p, cluster in zip(slow, labels) if cluster == label]
            speed = float(np.mean([p["speed"] for p in points]))
            result.append({"cluster_id": int(label), "location_name": f"Observed congestion cluster {label + 1}",
                "centroid_latitude": round(float(np.mean([p["latitude"] for p in points])), 6),
                "centroid_longitude": round(float(np.mean([p["longitude"] for p in points])), 6),
                "average_speed_kmh": round(speed, 2), "congestion_severity": "SEVERE" if speed < 8 else "MODERATE",
                "sample_count": len(points), "estimated_delay_minutes": round(.25 / max(speed, 1) * 60, 2)})
        return result

    def detect_trajectory_anomalies(self, trajectory: list) -> list:
        result = []
        for point in trajectory:
            if point.get("speed", 0) > 60:
                result.append({**point, "type": "SPEEDING_VIOLATION", "severity": "CRITICAL" if point["speed"] > 75 else "WARNING"})
        if len(trajectory) >= 20:
            features = np.array([[p["latitude"], p["longitude"], p.get("speed", 0)] for p in trajectory])
            labels = IsolationForest(contamination=.05, random_state=42).fit_predict(features)
            for point, label in zip(trajectory, labels):
                if label == -1:
                    result.append({**point, "type": "STATISTICAL_OUTLIER", "severity": "REVIEW"})
        from datetime import datetime
        for previous, point in zip(trajectory, trajectory[1:]):
            try:
                seconds = (datetime.fromisoformat(point["timestamp"]) - datetime.fromisoformat(previous["timestamp"])).total_seconds()
            except (KeyError, TypeError, ValueError):
                continue
            if 0 < seconds <= 10 and (previous.get("speed", 0) - point.get("speed", 0)) / 3.6 / seconds > 4:
                result.append({**point, "type": "HARSH_BRAKING", "severity": "REVIEW"})
        return result


analyzer = TrajectoryAnalyzer()

