"""YOUR self-tests for the toy-service instrumentation.

Per the drill guide, write at least 4 substantive test functions, each with at
least one `assert`. The autograder enforces the structure via AST
(`test_learner_self_test_exists_and_passes`).

Required coverage:
  1. After 3 calls to POST /echo and 2 calls to GET /sum, GET /metrics returns 200.
  2. The /metrics body contains the three metric names.
  3. The /metrics body contains a line for requests_total{path="/echo",status="200"} with value >= 3.
  4. Every non-/metrics response has an X-Request-ID response header that is non-empty.
"""

import os
import re
import sys

from fastapi.testclient import TestClient


sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app import app  # noqa: E402


def _client():
    return TestClient(app)


def _drive_traffic(client):
    for _ in range(3):
        client.post("/echo", json={"message": "hi"})

    for _ in range(2):
        client.get("/sum", params={"a": 1, "b": 2})


def test_metrics_endpoint_returns_200_after_traffic():
    """GET /metrics returns 200 after 3 calls to /echo and 2 calls to /sum."""
    client = _client()
    _drive_traffic(client)

    resp = client.get("/metrics")

    assert resp.status_code == 200


def test_metrics_body_contains_three_metric_families():
    """The /metrics body contains requests_total, request_latency_seconds, inflight_requests."""
    client = _client()

    resp = client.get("/metrics")

    assert "requests_total" in resp.text
    assert "request_latency_seconds" in resp.text
    assert "inflight_requests" in resp.text


def test_echo_counter_has_expected_value():
    """After 3 calls to /echo, requests_total{path="/echo",status="200"} >= 3."""
    client = _client()

    for _ in range(3):
        client.post("/echo", json={"message": "hi"})

    resp = client.get("/metrics")

    pattern = re.compile(
        r'^requests_total\{(?=[^}]*path="/echo")(?=[^}]*status="200")[^}]*\}\s+([0-9.eE+-]+)',
        re.MULTILINE,
    )
    match = pattern.search(resp.text)

    assert match is not None
    assert float(match.group(1)) >= 3


def test_x_request_id_header_set_on_every_non_metrics_response():
    """Every non-/metrics response carries a non-empty X-Request-ID header."""
    client = _client()

    responses = [
        client.post("/echo", json={"message": "hi"}),
        client.get("/sum", params={"a": 1, "b": 2}),
    ]

    for response in responses:
        assert response.headers.get("X-Request-ID")