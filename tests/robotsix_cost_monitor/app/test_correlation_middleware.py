"""Correlation middleware behavioral tests (robotsix_http fastapi factory)."""

# mypy: disable-error-code="arg-type"

from __future__ import annotations

import re

import structlog
from fastapi import FastAPI
from fastapi.testclient import TestClient
from robotsix_http.fastapi import create_correlation_id_middleware

from robotsix_cost_monitor.app import create_app
from robotsix_cost_monitor.config import Config

_HEX_RE = re.compile(r"^[0-9a-f]+$")


def _empty_app() -> TestClient:
    return TestClient(create_app(Config()))


def test_correlation_id_echoes_inbound_header() -> None:
    """Inbound ``X-Correlation-ID`` is echoed back on the response header."""
    r = _empty_app().get("/health", headers={"X-Correlation-ID": "abc-123"})
    assert r.status_code == 200
    assert r.headers["x-correlation-id"] == "abc-123"


def test_correlation_id_falls_back_to_x_request_id() -> None:
    """``X-Correlation-ID`` absent -> ``X-Request-ID`` is echoed on ``X-Correlation-ID``."""
    r = _empty_app().get("/health", headers={"X-Request-ID": "req-456"})
    assert r.status_code == 200
    assert r.headers["x-correlation-id"] == "req-456"


def test_correlation_id_generated_when_absent() -> None:
    """Neither header present -> a generated hex id is echoed."""
    r = _empty_app().get("/health")
    assert r.status_code == 200
    cid = r.headers["x-correlation-id"]
    assert len(cid) == 32
    assert _HEX_RE.fullmatch(cid), f"expected hex id, got {cid!r}"


def _contextvars_app() -> TestClient:
    """Minimal app wrapping the middleware with a contextvars-reporting endpoint."""

    app = FastAPI()

    @app.get("/ctx")
    async def _ctx() -> dict:
        cv = structlog.contextvars.get_contextvars()
        return {
            "correlation_id": cv.get("correlation_id"),
            "request_id": cv.get("request_id"),
        }

    create_correlation_id_middleware(
        app,
        header_name=("X-Correlation-ID", "X-Request-ID"),
        context_field=("correlation_id", "request_id"),
    )
    return TestClient(app)


def test_both_contextvars_bound_during_request() -> None:
    """During request handling both context fields are bound in structlog contextvars."""
    client = _contextvars_app()
    r = client.get("/ctx", headers={"X-Correlation-ID": "ctx-777"})
    assert r.status_code == 200
    body = r.json()
    assert body["correlation_id"] == "ctx-777"
    assert body["request_id"] == "ctx-777"
    assert r.headers["x-correlation-id"] == "ctx-777"
