"""GPS trajectory cleaning, DBSCAN bottleneck clustering, and unusual travel pattern detection."""
import math
from datetime import datetime
import numpy as np
from sklearn.cluster import DBSCAN
from sklearn.ensemble import IsolationForest


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r_lat1, r_lat2 = math.radians(lat1), math.radians(lat2)
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = math.sin(d_lat / 2) ** 2 + math.cos(r_lat1) * math.cos(r_lat2) * math.sin(d_lon / 2) ** 2
    return 6371.0 * 2.0 * math.asin(min(1.0, math.sqrt(a)))


class TrajectoryAnalyzer:
    def clean_trajectory_points(self, gps_points: list) -> tuple[list, dict]:
        """
        Clean raw GPS points before clustering/analysis:
        - Drop invalid/missing coordinates, null island (0, 0), and out-of-range speeds
        - Deduplicate repeated (bus_id, recorded_at) entries
        - Flag/drop impossible GPS teleportation jumps (> 180 km/h implied speed)
        """
        cleaned = []
        seen = set()
        dropped_invalid = 0
        dropped_duplicates = 0
        dropped_jumps = 0
        last_by_bus: dict = {}

        for point in gps_points:
            lat = point.get("latitude")
            lng = point.get("longitude")
            speed = point.get("speed", 0.0)
            if (
                lat is None
                or lng is None
                or not (-90 <= lat <= 90 and -180 <= lng <= 180)
                or (lat == 0 and lng == 0)
                or not (0 <= speed <= 160)
            ):
                dropped_invalid += 1
                continue

            bus_id = point.get("bus_id")
            ts = point.get("recorded_at") or point.get("timestamp")
            dedup_key = (bus_id, str(ts)) if ts is not None else None
            if dedup_key and dedup_key in seen:
                dropped_duplicates += 1
                continue
            if dedup_key:
                seen.add(dedup_key)

            if bus_id is not None and ts is not None and bus_id in last_by_bus:
                prev_lat, prev_lng, prev_ts = last_by_bus[bus_id]
                try:
                    t_cur = ts if isinstance(ts, datetime) else datetime.fromisoformat(str(ts))
                    t_prev = prev_ts if isinstance(prev_ts, datetime) else datetime.fromisoformat(str(prev_ts))
                    dt_hours = abs((t_cur - t_prev).total_seconds()) / 3600.0
                    if dt_hours > 0 and _haversine_km(prev_lat, prev_lng, lat, lng) / dt_hours > 180.0:
                        dropped_jumps += 1
                        continue
                except (TypeError, ValueError):
                    pass
            if bus_id is not None and ts is not None:
                last_by_bus[bus_id] = (lat, lng, ts)

            cleaned.append(point)

        stats = {
            "raw_points": len(gps_points),
            "cleaned_points": len(cleaned),
            "dropped_invalid": dropped_invalid,
            "dropped_duplicates": dropped_duplicates,
            "dropped_jumps": dropped_jumps,
        }
        return cleaned, stats

    def discover_bottlenecks(self, gps_points: list, speed_threshold_kmh: float = 12) -> list:
        cleaned, _ = self.clean_trajectory_points(gps_points)
        slow = [p for p in cleaned if p.get("speed", 0) < speed_threshold_kmh]
        if len(slow) < 5:
            return []
        coords = np.radians([[p["latitude"], p["longitude"]] for p in slow])
        labels = DBSCAN(eps=0.25 / 6371, min_samples=5, metric="haversine", algorithm="ball_tree").fit_predict(coords)
        result = []
        for label in sorted(set(labels) - {-1}):
            points = [p for p, cluster in zip(slow, labels) if cluster == label]
            speed = float(np.mean([p["speed"] for p in points]))
            result.append({
                "cluster_id": int(label),
                "location_name": f"Observed congestion cluster {label + 1}",
                "centroid_latitude": round(float(np.mean([p["latitude"] for p in points])), 6),
                "centroid_longitude": round(float(np.mean([p["longitude"] for p in points])), 6),
                "average_speed_kmh": round(speed, 2),
                "congestion_severity": "SEVERE" if speed < 8 else "MODERATE",
                "sample_count": len(points),
                "estimated_delay_minutes": round(0.25 / max(speed, 1) * 60, 2),
            })
        return result

    def detect_trajectory_anomalies(self, trajectory: list) -> list:
        cleaned, _ = self.clean_trajectory_points(trajectory)
        result = []
        for point in cleaned:
            if point.get("speed", 0) > 60:
                result.append({**point, "type": "SPEEDING_VIOLATION", "severity": "CRITICAL" if point["speed"] > 75 else "WARNING"})
        if len(cleaned) >= 20:
            features = np.array([[p["latitude"], p["longitude"], p.get("speed", 0)] for p in cleaned])
            labels = IsolationForest(contamination=0.05, random_state=42).fit_predict(features)
            for point, label in zip(cleaned, labels):
                if label == -1:
                    result.append({**point, "type": "STATISTICAL_OUTLIER", "severity": "REVIEW"})
        for previous, point in zip(cleaned, cleaned[1:]):
            ts_cur = point.get("timestamp") or point.get("recorded_at")
            ts_prev = previous.get("timestamp") or previous.get("recorded_at")
            try:
                t_cur = ts_cur if isinstance(ts_cur, datetime) else datetime.fromisoformat(str(ts_cur))
                t_prev = ts_prev if isinstance(ts_prev, datetime) else datetime.fromisoformat(str(ts_prev))
                seconds = (t_cur - t_prev).total_seconds()
            except (KeyError, TypeError, ValueError):
                continue
            if 0 < seconds <= 10 and (previous.get("speed", 0) - point.get("speed", 0)) / 3.6 / seconds > 4:
                result.append({**point, "type": "HARSH_BRAKING", "severity": "REVIEW"})
        return result


analyzer = TrajectoryAnalyzer()
