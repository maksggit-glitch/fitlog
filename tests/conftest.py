"""Общие фикстуры: отдельная временная база для каждого прогона тестов."""
import os
import tempfile

import pytest

_DB = os.path.join(tempfile.mkdtemp(prefix="fitlog-tests-"), "test.db")
os.environ["FITLOG_DB"] = _DB  # до импорта app.main, чтобы не трогать рабочую базу

from app.storage import Storage  # noqa: E402


@pytest.fixture(scope="session")
def catalog():
    """Справочник упражнений из начальных данных хранилища."""
    return Storage(_DB).exercises()


@pytest.fixture(scope="session")
def client():
    from fastapi.testclient import TestClient

    from app.main import app
    return TestClient(app)
