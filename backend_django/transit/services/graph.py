"""Read-only graph snapshots from ordered, persisted route stops."""
import math
from transit.models import Route


def haversine(a: dict, b: dict) -> float:
    lat1, lat2 = math.radians(a["latitude"]), math.radians(b["latitude"])
    delta = math.radians(b["longitude"] - a["longitude"])
    value = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(delta / 2) ** 2
    return 6371 * 2 * math.asin(min(1, math.sqrt(value)))


def graph_snapshot() -> tuple[list, list]:
    nodes, edges = {}, {}
    for route in Route.objects.filter(is_active=True).prefetch_related("route_stops__stop"):
        stops = [rs for rs in route.route_stops.all() if rs.stop.is_active]
        for rs in stops:
            nodes[rs.stop_id] = {"id": rs.stop_id, "name": rs.stop.name, "latitude": rs.stop.latitude, "longitude": rs.stop.longitude}
        for first, second in zip(stops, stops[1:]):
            distance = max(haversine(nodes[first.stop_id], nodes[second.stop_id]), second.distance_from_start_km - first.distance_from_start_km)
            for source, destination in [(first.stop_id, second.stop_id), (second.stop_id, first.stop_id)]:
                edges[(source, destination)] = {"from": source, "to": destination, "distanceKm": distance, "congestionFactor": 1.0}
    return list(nodes.values()), list(edges.values())

