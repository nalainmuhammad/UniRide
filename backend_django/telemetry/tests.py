"""Network framing and upstream failure regressions."""
from unittest.mock import AsyncMock, patch
from asgiref.sync import async_to_sync
from django.test import SimpleTestCase, override_settings
from dsa_client.client import DSAClient, CircuitBreaker
from telemetry.protocol_dissector import WebSocketFrameDissector

class NetworkRegressionTests(SimpleTestCase):
    def test_truncated_frame_does_not_claim_a_complete_payload(self):
        result=WebSocketFrameDissector.dissect_frame(bytes([0x81,20,65]))
        self.assertIn("error",result)

    def test_synthetic_frame_roundtrip(self):
        frame=WebSocketFrameDissector.generate_synthetic_gps_frame(1,33.6,73.0,25)
        result=WebSocketFrameDissector.dissect_frame(frame)
        self.assertNotIn("error",result)

    def test_circuit_breaker_open_half_open_closed(self):
        breaker=CircuitBreaker(failure_threshold=2,recovery_time_sec=30)
        breaker.record_failure();self.assertTrue(breaker.allow_request())
        breaker.record_failure();self.assertFalse(breaker.allow_request())
        breaker.last_state_change-=31
        self.assertTrue(breaker.allow_request())
        self.assertFalse(breaker.allow_request())
        breaker.record_success();self.assertTrue(breaker.allow_request())

    @override_settings(DSA_SERVICE_URL="",DSA_INTERNAL_API_KEY="")
    def test_graph_fallback_computes_connected_path_and_no_path(self):
        client=DSAClient()
        nodes=[{"id":i,"latitude":33,"longitude":73} for i in range(1,5)]
        edges=[{"from":1,"to":2,"distanceKm":2},{"from":2,"to":3,"distanceKm":3}]
        result=async_to_sync(client.optimize_route)(1,3,nodes=nodes,edges=edges)
        self.assertEqual(result["path"],[1,2,3]);self.assertEqual(result["totalDistanceKm"],5)
        self.assertTrue(result["fallbackUsed"])
        missing=async_to_sync(client.optimize_route)(1,4,nodes=nodes,edges=edges)
        self.assertFalse(missing["found"])

    @override_settings(DSA_SERVICE_URL="",DSA_INTERNAL_API_KEY="")
    def test_allocation_fallback_is_capacity_safe_and_does_not_mutate_inputs(self):
        buses=[{"busId":1,"capacity":1},{"busId":2,"capacity":2}]
        students=[{"studentId":i} for i in range(4)]
        result=async_to_sync(DSAClient().allocate_seats)(buses,students)
        self.assertEqual(len(result["assignments"]),3)
        self.assertEqual(len(result["unallocatedStudents"]),1)
        self.assertEqual(buses[0]["capacity"],1)

