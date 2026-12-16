"""
Security gate tests (no database required).

Unauthenticated requests must never reach demo login, maintenance or debug
routes, and unhandled errors must not leak tracebacks.
"""

import os

os.environ.setdefault("DATABASE_URL", "postgresql://test:test@127.0.0.1:1/test")
os.environ.setdefault("SECRET_KEY", "x" * 64)
os.environ.setdefault("GOOGLE_CLIENT_ID", "test-client")
os.environ.setdefault("GOOGLE_CLIENT_SECRET", "test-secret")
os.environ.setdefault("GOOGLE_REDIRECT_URI", "http://localhost:8000/api/auth/callback")

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import create_app


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setattr(settings, "DEV_AUTH_BYPASS", False)
    monkeypatch.setattr(settings, "DEMO_LOGIN_ENABLED", False)
    monkeypatch.setattr(settings, "ENABLE_DEBUG_ROUTES", False)
    return TestClient(create_app(), raise_server_exceptions=False)


def test_demo_login_disabled_by_default(client):
    assert client.post("/api/auth/demo-login").status_code == 404


MAINTENANCE_ROUTES = [
    ("post", "/api/reports/admin/fix-duplicate-programs"),
    ("post", "/api/reports/admin/seed-mca-odd"),
    ("post", "/api/reports/admin/fix-shift2-offerings"),
    ("post", "/api/reports/admin/fix-shift-from-program"),
    ("post", "/api/reports/admin/create-shift2-offerings"),
    ("post", "/api/reports/admin/create-secb-offerings"),
    ("get", "/api/reports/admin/db-state"),
    ("get", "/api/reports/admin/shift-state"),
    ("get", "/api/reports/admin/program-shifts"),
    ("get", "/api/reports/admin/shift2-check"),
    ("get", "/api/reports/admin/shift-deep-check"),
    ("get", "/api/reports/admin/window-status"),
    ("get", "/api/reports/admin/test-catalog-for-staff/X1"),
    ("get", "/api/reports/admin/section-check/X1"),
    ("get", "/api/reports/export/staff-debug"),
    ("get", "/api/reports/debug-offerings"),
    ("get", "/api/reports/export/debug-test"),
    ("get", "/api/reports/export/debug-pdf"),
    ("get", "/api/reports/export/debug-excel"),
    ("get", "/api/admin/staff/list-debug"),
    ("get", "/api/admin/staff/debug-role-ct"),
]


@pytest.mark.parametrize("method,path", MAINTENANCE_ROUTES)
def test_maintenance_routes_require_authentication(client, method, path):
    response = getattr(client, method)(path)
    assert response.status_code == 401, path


def test_debug_router_not_mounted_by_default(client):
    assert client.get("/api/debug/db-state").status_code == 404


def test_unhandled_errors_do_not_leak_tracebacks(monkeypatch):
    app = create_app()

    @app.get("/__boom")
    async def boom():
        raise RuntimeError("secret detail postgresql://user:pw@host/db")

    response = TestClient(app, raise_server_exceptions=False).get("/__boom")
    assert response.status_code == 500
    body = response.text
    assert "traceback" not in body.lower()
    assert "secret detail" not in body
    assert response.json() == {"detail": "Internal server error"}


def test_demo_login_refused_in_production_config():
    from app.core.config import Settings

    with pytest.raises(RuntimeError):
        Settings(ENV="production", DEMO_LOGIN_ENABLED=True,
                 GOOGLE_CLIENT_ID="real", GOOGLE_CLIENT_SECRET="real")
