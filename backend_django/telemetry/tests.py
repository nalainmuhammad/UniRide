"""Failure, recovery, circuit breaker, and DSA fallback regressions."""
from unittest.mock import patch
import httpx
from asgiref.sync import async_to_sync
from django.test import SimpleTestCase, TestCase, override_settings
from core.rtm import requirement
from dsa_client.client import DSAClient, CircuitBreaker


class FailureRecoveryTests(SimpleTestCase):
    @requirement("SE-REC", "Circuit breaker opens after repeated failures and recovers via half-open")
    def test_circuit_breaker_open_half_open_closed(self):
        breaker = CircuitBreaker(failure_threshold=2, recovery_time_sec=30)
        breaker.record_failure()
        self.assertTrue(breaker.allow_request())
        breaker.record_failure()
        self.assertFalse(breaker.allow_request())
        breaker.last_state_change -= 31
        self.assertTrue(breaker.allow_request())
        self.assertFalse(breaker.allow_request())
        breaker.record_success()
        self.assertTrue(breaker.allow_request())

    @requirement("SE-REC", "Simulated C# DSA outage triggers circuit breaker and deterministic Python fallback")
    @override_settings(DSA_SERVICE_URL="http://127.0.0.1:59999", DSA_INTERNAL_API_KEY="x" * 32)
    def test_dsa_service_outage_falls_back_gracefully(self):
        client = DSAClient()
        client.circuit_breaker = CircuitBreaker(failure_threshold=2, recovery_time_sec=30)
        nodes = [{"id": i, "latitude": 31.57 + i * 0.01, "longitude": 74.35} for i in range(1, 5)]
        edges = [{"from": 1, "to": 2, "distanceKm": 2}, {"from": 2, "to": 3, "distanceKm": 3}]
        with patch("httpx.AsyncClient.post", side_effect=httpx.ConnectError("Simulated C# service down")):
            first = async_to_sync(client.optimize_route)(1, 3, nodes=nodes, edges=edges)
            second = async_to_sync(client.optimize_route)(1, 3, nodes=nodes, edges=edges)
        self.assertTrue(first["fallbackUsed"])
        self.assertEqual(first["path"], [1, 2, 3])
        self.assertEqual(second["totalDistanceKm"], 5)
        self.assertEqual(client.circuit_breaker.state, CircuitBreaker.OPEN)

    @override_settings(DSA_SERVICE_URL="", DSA_INTERNAL_API_KEY="")
    def test_graph_fallback_computes_connected_path_and_no_path(self):
        client = DSAClient()
        nodes = [{"id": i, "latitude": 33, "longitude": 73} for i in range(1, 5)]
        edges = [{"from": 1, "to": 2, "distanceKm": 2}, {"from": 2, "to": 3, "distanceKm": 3}]
        result = async_to_sync(client.optimize_route)(1, 3, nodes=nodes, edges=edges)
        self.assertEqual(result["path"], [1, 2, 3])
        self.assertEqual(result["totalDistanceKm"], 5)
        self.assertIn("comparison", result)
        self.assertTrue(result["fallbackUsed"])
        missing = async_to_sync(client.optimize_route)(1, 4, nodes=nodes, edges=edges)
        self.assertFalse(missing["found"])


class HealthRecoveryTests(TestCase):
    @requirement("SE-REC", "Database outage returns HTTP 503 unavailable from /health/")
    def test_health_endpoint_healthy_and_db_failure(self):
        ok_resp = self.client.get("/health/")
        self.assertEqual(ok_resp.status_code, 200)
        self.assertEqual(ok_resp.json()["status"], "healthy")

        with patch("core.health.connection.cursor", side_effect=RuntimeError("Simulated DB down")):
            down_resp = self.client.get("/health/")
        self.assertEqual(down_resp.status_code, 503)
        self.assertEqual(down_resp.json()["status"], "unavailable")
