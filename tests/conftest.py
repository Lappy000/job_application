from __future__ import annotations

import importlib
import os
import sys
import tempfile
from pathlib import Path

import pytest
from starlette.testclient import TestClient


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# Ensure env is set BEFORE test modules import app.*
_fd, _db_file = tempfile.mkstemp(suffix=".db")
os.close(_fd)
TEST_DB_PATH = Path(_db_file)
os.environ["DATABASE_URL"] = f"sqlite+pysqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["SESSION_SECRET"] = "test-secret"
os.environ["APP_ENV"] = "test"


@pytest.fixture(scope="session", autouse=True)
def _cleanup_test_db():
    yield
    try:
        TEST_DB_PATH.unlink(missing_ok=True)
    except Exception:
        pass


@pytest.fixture(scope="session")
def app():
    # Reload in case any module was imported before conftest executed.
    for module_name in [
        "app.config",
        "app.db",
        "app.models",
        "app.seed",
        "app.migrate",
        "app.main",
    ]:
        if module_name in sys.modules:
            importlib.reload(sys.modules[module_name])

    from app.main import app as fastapi_app  # noqa: WPS433

    return fastapi_app


@pytest.fixture()
def client(app):
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def db_session(app):
    # Depend on app fixture to ensure startup (migrations+seed) ran.
    from app.db import SessionLocal  # noqa: WPS433

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

