"""Tests for app.middleware.auth — API key authentication middleware."""
from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.middleware.auth import APIKeyMiddleware


def _make_app(api_key: str | None = None) -> FastAPI:
    app = FastAPI()

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/test")
    def protected():
        return {"data": "secret"}

    app.add_middleware(APIKeyMiddleware, api_key=api_key)
    return app


class TestAPIKeyMiddleware:
    def test_no_key_configured_allows_all(self) -> None:
        """When no API key is configured, all requests pass through."""
        client = TestClient(_make_app(api_key=None))
        resp = client.get("/api/test")
        assert resp.status_code == 200

    def test_health_always_public(self) -> None:
        """Health endpoint is always accessible even with auth enabled."""
        client = TestClient(_make_app(api_key="secret-key"))
        resp = client.get("/health")
        assert resp.status_code == 200

    def test_missing_key_returns_401(self) -> None:
        """Requests without X-API-Key header are rejected."""
        client = TestClient(_make_app(api_key="secret-key"))
        resp = client.get("/api/test")
        assert resp.status_code == 401

    def test_wrong_key_returns_401(self) -> None:
        """Requests with incorrect API key are rejected."""
        client = TestClient(_make_app(api_key="secret-key"))
        resp = client.get("/api/test", headers={"X-API-Key": "wrong-key"})
        assert resp.status_code == 401

    def test_correct_key_allows_access(self) -> None:
        """Requests with correct API key pass through."""
        client = TestClient(_make_app(api_key="secret-key"))
        resp = client.get("/api/test", headers={"X-API-Key": "secret-key"})
        assert resp.status_code == 200
        assert resp.json() == {"data": "secret"}
