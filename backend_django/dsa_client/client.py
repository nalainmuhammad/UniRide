"""Snapshot-based computation calls with measured, deterministic local fallbacks."""
import heapq
import logging
import ssl
import threading
import time
import difflib
from copy import deepcopy
from typing import Any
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
                response = await client.post(f"{settings.DSA_SERVICE_URL.rstrip('/')}/api/dsa/{path}", json=payload,
                    headers={"X-Internal-Api-Key": settings.DSA_INTERNAL_API_KEY})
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

    async def optimize_route(self, start_node: int, goal_node: int, overrides=None, nodes=None, edges=None) -> dict:
        nodes, edges = nodes or [], edges or []
        result = await self._call("route/optimize", {"startNode": start_node, "goalNode": goal_node, "nodes": nodes, "edges": edges, "algorithm": "astar"})
        if result is not None:
            return result
        start = time.perf_counter()
        adjacency = {}
        for edge in edges:
            adjacency.setdefault(edge["from"], []).append(edge)
        queue, costs, previous = [(0.0, start_node)], {start_node: 0.0}, {}
        while queue:
            cost, node = heapq.heappop(queue)
            if cost != costs[node]:
                continue
            if node == goal_node:
                break
            for edge in adjacency.get(node, []):
                new_cost = cost + edge["distanceKm"] * edge.get("congestionFactor", 1)
                if new_cost < costs.get(edge["to"], float("inf")):
                    costs[edge["to"]], previous[edge["to"]] = new_cost, node
                    heapq.heappush(queue, (new_cost, edge["to"]))
        path = []
        if goal_node in costs:
            current = goal_node
            path = [current]
            while current != start_node:
                current = previous[current]
                path.insert(0, current)
        distance = sum(min(edge["distanceKm"] for edge in adjacency[a] if edge["to"] == b) for a, b in zip(path, path[1:]))
        return {"path": path, "found": bool(path), "totalDistanceKm": round(distance, 3),
            "estimatedMinutes": round(costs.get(goal_node, 0) * 2, 1), "algorithmUsed": "dijkstra-python",
            "executionTimeMs": round((time.perf_counter() - start) * 1000, 3), "fallbackUsed": True}

    async def allocate_seats(self, buses: list, students: list) -> dict:
        result = await self._call("seats/allocate", {"buses": buses, "students": students})
        if result is not None:
            return result
        copies, assignments, unallocated = deepcopy(buses), [], []
        for student in students:
            available = [b for b in copies if b["capacity"] > 0]
            if not available:
                unallocated.append(student["studentId"])
                continue
            bus = max(available, key=lambda b: (b["capacity"], -b["busId"]))
            assignments.append({"studentId": student["studentId"], "busId": bus["busId"]})
            bus["capacity"] -= 1
        return {"assignments": assignments, "unallocatedStudents": unallocated, "fallbackUsed": True}

    async def find_nearest_stop(self, latitude: float, longitude: float, stops: list, k: int = 3) -> dict:
        result = await self._call("stops/nearest", {"latitude": latitude, "longitude": longitude, "stops": stops, "k": k})
        if result is not None:
            return result
        from transit.services.graph import haversine
        point = {"latitude": latitude, "longitude": longitude}
        nearest = sorted(stops, key=lambda stop: haversine(point, stop))[:k]
        return {"nearestStops": [{**s, "distanceKm": round(haversine(point, s), 4)} for s in nearest], "fallbackUsed": True}

    async def autocomplete_stop(self, prefix: str, candidate_words: list, max_results: int = 5) -> dict:
        result = await self._call("stops/autocomplete", {"query": prefix, "words": candidate_words, "maxResults": max_results})
        if result is not None:
            return result
        matches = [word for word in candidate_words if word.lower().startswith(prefix.lower())][:max_results]
        fuzzy = not matches
        if fuzzy:
            lookup = {word.lower(): word for word in candidate_words}
            matches = [lookup[w] for w in difflib.get_close_matches(prefix.lower(), list(lookup), n=max_results, cutoff=.45)]
        return {"suggestions": matches, "isFuzzyMatch": fuzzy, "fallbackUsed": True}

    async def verify_bloom_pass(self, token: str, active_tokens: list) -> dict:
        result = await self._call("passes/verify", {"token": token, "activeTokens": active_tokens})
        if result is not None:
            return result
        return {"mightBeValid": token in set(active_tokens), "definitelyNotPresent": token not in set(active_tokens), "fallbackUsed": True}

    async def evolve(self, stops: list, generations: int = 100) -> dict:
        result = await self._call("schedule/evolve", {"stops": stops, "generations": generations, "populationSize": 40, "mutationRate": .1})
        if result is not None:
            return result
        from transit.services.graph import haversine
        remaining = stops.copy()
        sequence = [remaining.pop(0)]
        while remaining:
            nxt = min(remaining, key=lambda item: haversine(sequence[-1], item))
            sequence.append(nxt)
            remaining.remove(nxt)
        distance = sum(haversine(a, b) for a, b in zip(sequence, sequence[1:]))
        return {"optimalSequence": [s["id"] for s in sequence], "distanceKm": distance, "algorithm": "nearest-neighbor heuristic", "fallbackUsed": True}


dsa_client = DSAClient()

