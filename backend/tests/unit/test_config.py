"""
Unit tests for app/config.py.

Tests cover default values, environment variable overrides, type coercion,
edge cases (empty strings, whitespace, invalid integers), and the
get_data_subdir helper.
"""

import importlib
import os
from pathlib import Path

import pytest


def _reload_config() -> object:
    """Reload app.config to pick up monkeypatched env vars.

    Returns:
        The freshly-imported app.config module.
    """
    import app.config as cfg_module
    importlib.reload(cfg_module)
    return cfg_module


class TestDefaultValues:
    """Config defaults when no environment variables are set."""

    def test_server_host_default(self, monkeypatch: pytest.MonkeyPatch) -> None:
        cfg = _reload_config()
        assert cfg.SERVER_HOST == "0.0.0.0"

    def test_server_port_default(self) -> None:
        cfg = _reload_config()
        assert cfg.SERVER_PORT == 8000

    def test_app_version_default(self) -> None:
        cfg = _reload_config()
        assert cfg.APP_VERSION == "0.1.0"

    def test_log_level_default(self) -> None:
        cfg = _reload_config()
        assert cfg.LOG_LEVEL == "INFO"

    def test_debug_mode_default(self) -> None:
        cfg = _reload_config()
        assert cfg.DEBUG_MODE == "off"

    def test_job_worker_count_default(self) -> None:
        cfg = _reload_config()
        assert cfg.JOB_WORKER_COUNT == 2

    def test_app_name_constant(self) -> None:
        cfg = _reload_config()
        assert cfg.APP_NAME == "AI Video OS"

    def test_db_url_is_sqlite(self) -> None:
        cfg = _reload_config()
        assert "sqlite" in cfg.DB_URL

    def test_data_root_is_path(self) -> None:
        cfg = _reload_config()
        assert isinstance(cfg.DATA_ROOT, Path)


class TestEnvOverrides:
    """Config values can be overridden via environment variables."""

    def test_server_host_override(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("SERVER_HOST", "127.0.0.1")
        cfg = _reload_config()
        assert cfg.SERVER_HOST == "127.0.0.1"

    def test_server_port_override(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("SERVER_PORT", "9000")
        cfg = _reload_config()
        assert cfg.SERVER_PORT == 9000

    def test_log_level_uppercased(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("LOG_LEVEL", "debug")
        cfg = _reload_config()
        assert cfg.LOG_LEVEL == "DEBUG"

    def test_debug_mode_override(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("DEBUG_MODE", "ALL")
        cfg = _reload_config()
        assert cfg.DEBUG_MODE == "all"

    def test_job_worker_count_override(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("JOB_WORKER_COUNT", "4")
        cfg = _reload_config()
        assert cfg.JOB_WORKER_COUNT == 4

    def test_db_url_override(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("DB_URL", "sqlite+aiosqlite:///./test.db")
        cfg = _reload_config()
        assert cfg.DB_URL == "sqlite+aiosqlite:///./test.db"

    def test_data_root_override(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        monkeypatch.setenv("DATA_ROOT", str(tmp_path))
        cfg = _reload_config()
        assert cfg.DATA_ROOT == tmp_path.resolve()


class TestEdgeCases:
    """Edge cases: empty strings, whitespace, invalid integers."""

    def test_empty_server_host_falls_back_to_default(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("SERVER_HOST", "   ")
        cfg = _reload_config()
        assert cfg.SERVER_HOST == "0.0.0.0"

    def test_invalid_server_port_falls_back_to_default(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("SERVER_PORT", "not_a_number")
        cfg = _reload_config()
        assert cfg.SERVER_PORT == 8000

    def test_whitespace_app_version_falls_back_to_default(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("APP_VERSION", "  ")
        cfg = _reload_config()
        assert cfg.APP_VERSION == "0.1.0"

    def test_invalid_worker_count_falls_back_to_default(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("JOB_WORKER_COUNT", "abc")
        cfg = _reload_config()
        assert cfg.JOB_WORKER_COUNT == 2

    def test_zero_worker_count_accepted(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("JOB_WORKER_COUNT", "0")
        cfg = _reload_config()
        assert cfg.JOB_WORKER_COUNT == 0


class TestValidSets:
    """VALID_* frozensets contain the expected values."""

    def test_valid_log_levels(self) -> None:
        cfg = _reload_config()
        assert "INFO" in cfg.VALID_LOG_LEVELS
        assert "DEBUG" in cfg.VALID_LOG_LEVELS
        assert "WARNING" in cfg.VALID_LOG_LEVELS
        assert "ERROR" in cfg.VALID_LOG_LEVELS
        assert "CRITICAL" in cfg.VALID_LOG_LEVELS

    def test_valid_debug_modes(self) -> None:
        cfg = _reload_config()
        assert cfg.VALID_DEBUG_MODES == {"off", "errors", "all"}


class TestGetDataSubdir:
    """get_data_subdir creates and returns the correct path."""

    def test_returns_path_under_data_root(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        monkeypatch.setenv("DATA_ROOT", str(tmp_path))
        cfg = _reload_config()
        result = cfg.get_data_subdir("uploads")
        assert result == (tmp_path / "uploads").resolve()

    def test_creates_directory_if_missing(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        monkeypatch.setenv("DATA_ROOT", str(tmp_path))
        cfg = _reload_config()
        subdir = cfg.get_data_subdir("renders")
        assert subdir.exists()
        assert subdir.is_dir()

    def test_idempotent_on_existing_directory(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        monkeypatch.setenv("DATA_ROOT", str(tmp_path))
        cfg = _reload_config()
        cfg.get_data_subdir("analysis")
        # Second call must not raise
        result = cfg.get_data_subdir("analysis")
        assert result.exists()

    def test_nested_subdir_created(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        monkeypatch.setenv("DATA_ROOT", str(tmp_path))
        cfg = _reload_config()
        result = cfg.get_data_subdir("creator_dna/profiles")
        assert result.exists()
