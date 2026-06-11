"""
Shared pytest fixtures for AI Video OS test suite.

Phase 1+2 scope: environment isolation and temporary filesystem only.
Database and service fixtures will be added in Phase 3+.
"""

import os
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def isolate_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Clear AI Video OS env vars before every test to prevent leakage.

    Any test that needs specific values should set them explicitly via
    monkeypatch.setenv() after this fixture runs.
    """
    vars_to_clear = [
        "SERVER_HOST",
        "SERVER_PORT",
        "APP_VERSION",
        "LOG_LEVEL",
        "DEBUG_MODE",
        "DB_URL",
        "DATA_ROOT",
        "JOB_WORKER_COUNT",
    ]
    for var in vars_to_clear:
        monkeypatch.delenv(var, raising=False)


@pytest.fixture()
def tmp_data_root(tmp_path: Path) -> Path:
    """Return a temporary DATA_ROOT directory for storage tests.

    Args:
        tmp_path: Pytest-provided temporary directory (unique per test).

    Returns:
        Path to a fresh temporary data root directory.
    """
    data_root = tmp_path / "data"
    data_root.mkdir()
    return data_root
