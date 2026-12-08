"""Snapshot-based computation calls with measured, deterministic local fallbacks."""
import difflib
import heapq
import logging
import ssl
import threading
import time
import httpx
from django.conf import settings

logger = logging.getLogger(__name__)


class CircuitBreaker:
    CLOSED, OPEN, HALF_OPEN = "CLOSED", "OPEN", "HALF_OPEN"

    def __init__(self, failure_threshold: int = 5, recovery_time_sec: float = 30):
        self.failure_threshold, self.recovery_time_sec = failure_threshold, recovery_time_sec
        self.state, self.failure_count, self.last_state_change = self.CLOSED, 0, time.monotonic()
        self.lock = threading.Lock()

    def record_success(self) -> None:
        with self.lock:
            self.failure_count, self.state = 0, self.CLOSED

    def record_failure(self) -> None:
        with self.lock:
            self.failure_count += 1
            if self.failure_count >= self.failure_threshold or self.state == self.HALF_OPEN:
                self.state, self.last_state_change = self.OPEN, time.monotonic()

    def allow_request(self) -> bool:
        with self.lock:
            if self.state == self.CLOSED:
                return True
            if self.state == self.OPEN and time.monotonic() - self.last_state_change > self.recovery_time_sec:
                self.state = self.HALF_OPEN
                return True
            return False


class DSAClient:
    def __init__(self):
        self.circuit_breaker = CircuitBreaker()
        self.timeout = 2.0

    async def _call(self, path: str, payload: dict) -> dict | None:
        if not settings.DSA_SERVICE_URL or not settings.DSA_INTERNAL_API_KEY or not self.circuit_breaker.allow_request():
            return None
        try:
            context = ssl.create_default_context(cafile=getattr(settings, "DSA_CA_CERT", "") or None)
            if getattr(settings, "DSA_CLIENT_CERT", ""):
                context.load_cert_chain(settings.DSA_CLIENT_CERT, settings.DSA_CLIENT_KEY)
            async with httpx.AsyncClient(timeout=self.timeout, verify=context) as client:
                response = await client.post(
                    f"{settings.DSA_SERVICE_URL.rstrip('/')}/api/dsa/{path}",
                    json=payload,
                    headers={"X-Internal-Api-Key": settings.DSA_INTERNAL_API_KEY},
                )
                response.raise_for_status()
                result = response.json()
                if not isinstance(result, dict):
                    raise ValueError("DSA response must be an object")
            self.circuit_breaker.record_success()
            return {**result, "fallbackUsed": False}
        except (httpx.HTTPError, ValueError, OSError):
            self.circuit_breaker.record_failure()
            logger.warning("DSA request failed; computing local fallback", exc_info=True)
            return None

    @staticmethod
    def _python_shortest_path(start_node: int, goal_node: int, nodes: list, edges: list, use_astar: bool, weight_unit: str = "km") -> dict:
        from transit.services.graph import haversine

        start_time = time.perf_counter()
        coords = {n["id"]: n for n in nodes}
        if start_node not in coords or goal_node not in coords:
            return {"path": [], "found": False, "totalDistanceKm": 0 if weight_unit == "km" else None, "estimatedMinutes": 0, "nodesVisited": 0, "executionTimeMs": 0.0}

        has_all_coords = all(n.get("latitude") is not None and n.get("longitude") is not None for n in nodes)
        if use_astar and (not has_all_coords or weight_unit == "minutes"):
            use_astar = False

        adjacency: dict[int, list[dict]] = {}
        scale = 1.0
        for edge in edges:
            if edge.get("isClosed"):
                continue
            adjacency.setdefault(edge["from"], []).append(edge)
            if use_astar and edge["from"] in coords and edge["to"] in coords:
                straight = haversine(coords[edge["from"]], coords[edge["to"]])
                if straight > 0:
                    base = edge.get("travelMinutes") if weight_unit == "minutes" and edge.get("travelMinutes") is not None else edge.get("distanceKm", 0.0)
                    eff = base * edge.get("congestionFactor", 1.0)
                    scale = min(scale, eff / straight)

        def heuristic(a: int, b: int) -> float:
            if not use_astar or not has_all_coords:
                return 0.0
            return scale * haversine(coords[a], coords[b])

        queue: list[tuple[float, int]] = [(heuristic(start_node, goal_node), start_node)]
        g_scores: dict[int, float] = {start_node: 0.0}
        previous: dict[int, int] = {}
        settled: set[int] = set()

        while queue:
            _, node = heapq.heappop(queue)
            if node in settled:
                continue
            settled.add(node)
            if node == goal_node:
                break
            for edge in adjacency.get(node, []):
                base = edge.get("travelMinutes") if weight_unit == "minutes" and edge.get("travelMinutes") is not None else edge.get("distanceKm", 0.0)
                new_cost = g_scores[node] + base * edge.get("congestionFactor", 1.0)
                if new_cost < g_scores.get(edge["to"], float("inf")):
                    g_scores[edge["to"]] = new_cost
                    previous[edge["to"]] = node
                    heapq.heappush(queue, (new_cost + heuristic(edge["to"], goal_node), edge["to"]))

        path: list[int] = []
        if goal_node in g_scores:
            current = goal_node
            path = [current]
            while current != start_node:
                current = previous[current]
                path.insert(0, current)
        if weight_unit == "minutes":
            total_km = None
            eta_minutes = round(g_scores.get(goal_node, 0.0), 1)
        else:
            total_km = round(sum(
                min(edge.get("distanceKm", 0.0) for edge in adjacency[a] if edge["to"] == b)
                for a, b in zip(path, path[1:])
            ), 3)
            eta_minutes = round((g_scores.get(goal_node, 0.0) / 30.0) * 60.0, 1)
        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 4)
        return {
            "path": path,
            "found": bool(path),
            "totalDistanceKm": total_km,
            "estimatedMinutes": eta_minutes,
            "nodesVisited": len(settled),
            "executionTimeMs": elapsed_ms,
        }

    async def optimize_route(self, start_node: int, goal_node: int, overrides=None, nodes=None, edges=None, weight_unit: str = "km") -> dict:
        nodes, edges = nodes or [], edges or []
        has_all_coords = bool(nodes) and all(n.get("latitude") is not None and n.get("longitude") is not None for n in nodes)
        effective_unit = "minutes" if weight_unit == "minutes" or not has_all_coords else "km"
        result = await self._call(
            "route/compare",
            {"startNode": start_node, "goalNode": goal_node, "nodes": nodes, "edges": edges, "algorithm": "astar", "weightUnit": effective_unit},
        )
        if result is not None:
            return result
        dijkstra = self._python_shortest_path(start_node, goal_node, nodes, edges, use_astar=False, weight_unit=effective_unit)
        astar_available = has_all_coords and effective_unit == "km"
        if not astar_available:
            return {
                **dijkstra,
                "weightUnit": effective_unit,
                "astarAvailable": False,
                "astarUnavailableReason": "A* geographical heuristic is unavailable without approved stop coordinates; using Dijkstra local fallback.",
                "algorithmUsed": "dijkstra-python-fallback",
                "fallbackUsed": True,
                "comparison": {
                    "dijkstra": dijkstra,
                    "astar": None,
                    "nodesSaved": 0,
                },
            }
        astar = self._python_shortest_path(start_node, goal_node, nodes, edges, use_astar=True, weight_unit=effective_unit)
        return {
            **astar,
            "weightUnit": effective_unit,
            "astarAvailable": True,
            "algorithmUsed": "astar-python-fallback",
            "fallbackUsed": True,
            "comparison": {
                "dijkstra": dijkstra,
                "astar": astar,
                "nodesSaved": dijkstra["nodesVisited"] - astar["nodesVisited"],
            },
        }

    async def find_nearest_stop(self, latitude: float, longitude: float, stops: list, k: int = 3) -> dict:
        result = await self._call("stops/nearest", {"latitude": latitude, "longitude": longitude, "stops": stops, "k": k})
        if result is not None:
            return result
        from transit.services.graph import haversine

        start = time.perf_counter()
        point = {"latitude": latitude, "longitude": longitude}
        nearest = sorted(stops, key=lambda stop: haversine(point, stop))[:k]
        elapsed = round((time.perf_counter() - start) * 1000, 4)
        return {
            "nearestStops": [{**s, "distanceKm": round(haversine(point, s), 4)} for s in nearest],
            "kdtreeTimeMs": None,
            "linearScanTimeMs": elapsed,
            "stopCount": len(stops),
            "fallbackUsed": True,
        }

    async def autocomplete_stop(self, prefix: str, candidate_words: list, max_results: int = 5) -> dict:
        result = await self._call(
            "stops/autocomplete",
            {"query": prefix, "words": candidate_words, "maxResults": max_results},
        )
        if result is not None:
            return result
        matches = [word for word in candidate_words if word.lower().startswith(prefix.lower())][:max_results]
        fuzzy = not matches
        if fuzzy:
            lookup = {word.lower(): word for word in candidate_words}
            matches = [lookup[w] for w in difflib.get_close_matches(prefix.lower(), list(lookup), n=max_results, cutoff=0.45)]
        return {
            "suggestions": matches,
            "isFuzzyMatch": fuzzy,
            "algorithmUsed": "python-fallback",
            "fallbackUsed": True,
        }

    async def verify_bloom_pass(self, token: str, active_tokens: list) -> dict:
        result = await self._call("passes/verify", {"token": token, "activeTokens": active_tokens})
        if result is not None:
            return result
        present = token in set(active_tokens)
        return {
            "mightBeValid": present,
            "definitelyNotPresent": not present,
            "requiresExactVerification": True,
            "fallbackUsed": True,
        }


dsa_client = DSAClient()
