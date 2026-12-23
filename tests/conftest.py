"""共享 fixtures：临时数据库、应用、TestClient、Storage。"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from zk_auth import config
from zk_auth.api import create_app


@pytest.fixture
def settings(tmp_path) -> config.Settings:
    return config.Settings(
        db_path=str(tmp_path / "test.db"),
        session_ttl_seconds=120,
    )


@pytest.fixture
def app(settings):
    return create_app(settings)


@pytest.fixture
def store(app):
    return app.state.store


@pytest.fixture
def client(app):
    with TestClient(app) as test_client:
        yield test_client
