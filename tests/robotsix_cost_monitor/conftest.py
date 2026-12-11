"""Shared TestClient construction helpers for the ``robotsix_cost_monitor`` suite.

Auto-discovered by pytest for every test under ``tests/robotsix_cost_monitor/``.
Keep the module level side-effect-free: importing ``create_app`` here at import
time would transitively require the optional ``robotsix-llmio`` package and
break ``test_routes.py``'s ``sys.modules`` mocking. All heavy imports happen
lazily inside the helper.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from fastapi.testclient import TestClient

    from robotsix_cost_monitor.config import Config


def empty_app(config: Config | None = None) -> TestClient:
    """A ``TestClient`` around ``create_app`` with *config* (or an empty one).

    Centralizes the ``TestClient(create_app(...))`` construction that used to
    be duplicated per test module (e.g. the identical ``_empty_app`` helpers
    in ``test_metrics.py`` and ``test_app_auth_and_endpoints.py``).
    """
    from fastapi.testclient import TestClient

    from robotsix_cost_monitor.app import create_app
    from robotsix_cost_monitor.config import Config

    return TestClient(create_app(config if config is not None else Config()))
