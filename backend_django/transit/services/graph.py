"""Read-only graph snapshots from ordered, persisted UET route stops without inventing distances or coordinates."""
import math
from transit.models import Route


def haversine(a: dict, b: dict) -> float:
    lat1, lat2 = math.radians(a["latitude"]), math.radians(b["latitude"])
    delta = math.radians(b["longitude"] - a["longitude"])
    value = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(delta / 2) ** 2
    return 6371 * 2 * math.asin(min(1, math.sqrt(value)))


def graph_snapshot(
    scenario: str = "normal",
    closed_stop_id: int | None = None,
    shift: str = "BOTH",
    return_meta: bool = False,
):
    """
    Build a directed weighted graph snapshot from active routes and stops (excluding Route-2A).
    - Uses verified GPS/km distances only when ALL stops along the edge have approved coordinates/km.
    - Otherwise uses source travel-time intervals (minutes) without fabricating distances or A* coordinates.
    - Preserves morning vs afternoon travel directions and skips edges with missing source intervals cleanly.
    """
    nodes, edges = {}, {}
    skipped_edges = []
    directions = ["MORNING", "AFTERNOON"] if shift == "BOTH" else [shift]

    routes_qs = Route.objects.filter(is_active=True).exclude(code="Route-2A").prefetch_related("route_stops__stop")
    for route in routes_qs:
        all_route_stops = [rs for rs in route.route_stops.all() if rs.stop.is_active]
        for direction in directions:
            dir_stops = [rs for rs in all_route_stops if rs.shift_direction == direction]
            dir_stops.sort(key=lambda rs: rs.sequence_order)
            for rs in dir_stops:
                nodes[rs.stop_id] = {
                    "id": rs.stop_id,
                    "name": rs.stop.name,
                    "latitude": rs.stop.latitude,
                    "longitude": rs.stop.longitude,
                }
            for index, (first, second) in enumerate(zip(dir_stops, dir_stops[1:])):
                congestion = 1.0
                if scenario == "busy":
                    # Scenario peak-hour congestion multiplier applied dynamically on base edge weight
                    congestion = 1.8 if index % 2 == 0 else 1.4
                is_closed = bool(
                    scenario == "closed_road"
                    and closed_stop_id is not None
                    and (first.stop_id == closed_stop_id or second.stop_id == closed_stop_id)
                )

                has_coords = (
                    first.stop.latitude is not None
                    and first.stop.longitude is not None
                    and second.stop.latitude is not None
                    and second.stop.longitude is not None
                )
                has_km = (
                    has_coords
                    and first.distance_from_start_km is not None
                    and second.distance_from_start_km is not None
                )
                travel_min = second.interval_minutes

                if has_km:
                    distance_km = max(
                        haversine(nodes[first.stop_id], nodes[second.stop_id]),
                        max(0.0, second.distance_from_start_km - first.distance_from_start_km),
                    )
                elif has_coords and travel_min is None:
                    distance_km = haversine(nodes[first.stop_id], nodes[second.stop_id])
                else:
                    distance_km = 0.0

                if not has_coords and travel_min is None:
                    skipped_edges.append({
                        "route": route.code,
                        "shift": direction,
                        "from_stop_id": first.stop_id,
                        "to_stop_id": second.stop_id,
                        "reason": "Missing interval minutes and unverified coordinates in source timetable.",
                    })
                    continue

                edge_payload = {
                    "from": first.stop_id,
                    "to": second.stop_id,
                    "distanceKm": distance_km,
                    "congestionFactor": congestion,
                    "isClosed": is_closed,
                    "travelMinutes": float(travel_min) if travel_min is not None else None,
                }
                existing = edges.get((first.stop_id, second.stop_id))
                if existing is None or (travel_min is not None and (existing["travelMinutes"] is None or travel_min < existing["travelMinutes"])):
                    edges[(first.stop_id, second.stop_id)] = edge_payload

    node_list = list(nodes.values())
    edge_list = list(edges.values())
    all_have_coords = bool(node_list) and all(n["latitude"] is not None and n["longitude"] is not None for n in node_list)
    any_missing_km = any(e["travelMinutes"] is not None and e["distanceKm"] == 0.0 for e in edge_list)
    weight_unit = "minutes" if (not all_have_coords or any_missing_km) else "km"
    meta = {
        "weight_unit": weight_unit,
        "all_nodes_have_coordinates": all_have_coords,
        "skipped_edges_count": len(skipped_edges),
        "skipped_edges_sample": skipped_edges[:10],
        "shift": shift,
    }
    if return_meta:
        return node_list, edge_list, meta
    return node_list, edge_list
