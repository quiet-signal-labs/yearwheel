"""Shared pytest fixtures for Yearwheel."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from yearwheel.api.app import create_app
from yearwheel.secrets import MemorySecretBackend, SecretStore
from yearwheel.services.demo_service import seed_demo_data
from yearwheel.storage.db import Database
from yearwheel.storage.migrations import run_migrations


@pytest.fixture
def db(tmp_path: Path) -> Database:
    database = Database(tmp_path / "yearwheel-test.db")
    run_migrations(database)
    return database


@pytest.fixture
def secret_store() -> SecretStore:
    return SecretStore(backend=MemorySecretBackend(), env={})


@pytest.fixture
def demo_client(tmp_path: Path, secret_store: SecretStore) -> TestClient:
    database = Database(tmp_path / "yearwheel-demo.db")
    run_migrations(database)
    with database.session() as conn:
        seed_demo_data(conn)
    app = create_app(database, demo_mode=True, require_auth=False, secret_store=secret_store)
    return TestClient(app)
