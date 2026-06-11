"""
Unit tests for app/logging_config.py.

Verifies that setup_logging() configures loguru correctly, intercepts stdlib
logging, and creates the log file directory without errors.
"""

import logging
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from loguru import logger


class TestSetupLoggingBasic:
    """setup_logging() runs without errors and configures loguru."""

    def test_runs_without_exception(self) -> None:
        from app.logging_config import setup_logging
        # Should not raise under any environment
        setup_logging(log_level="WARNING")

    def test_accepts_all_valid_levels(self) -> None:
        from app.logging_config import setup_logging
        for level in ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"):
            setup_logging(log_level=level)

    def test_level_case_insensitive(self) -> None:
        from app.logging_config import setup_logging
        # lowercase should not raise
        setup_logging(log_level="debug")

    def test_can_be_called_multiple_times(self) -> None:
        from app.logging_config import setup_logging
        setup_logging(log_level="WARNING")
        setup_logging(log_level="INFO")
        setup_logging(log_level="WARNING")

    def test_log_file_parent_created(self, tmp_path: Path) -> None:
        from app import logging_config
        fake_log = tmp_path / "logs" / "application.log"
        with patch.object(logging_config, "_LOG_FILE", fake_log):
            logging_config.setup_logging(log_level="WARNING")
        assert fake_log.parent.exists()


class TestInterceptHandler:
    """_InterceptHandler routes stdlib records to loguru."""

    def test_emit_does_not_raise_for_standard_levels(self) -> None:
        from app.logging_config import _InterceptHandler
        handler = _InterceptHandler()
        for level in (logging.DEBUG, logging.INFO, logging.WARNING, logging.ERROR):
            record = logging.LogRecord(
                name="test",
                level=level,
                pathname=__file__,
                lineno=1,
                msg="test message",
                args=(),
                exc_info=None,
            )
            # Should not raise
            handler.emit(record)

    def test_emit_handles_unknown_level_name(self) -> None:
        from app.logging_config import _InterceptHandler
        handler = _InterceptHandler()
        record = logging.LogRecord(
            name="test",
            level=99,
            pathname=__file__,
            lineno=1,
            msg="unknown level",
            args=(),
            exc_info=None,
        )
        record.levelname = "UNKNOWN_LEVEL_XYZ"
        # Should fall back to numeric level without raising
        handler.emit(record)

    def test_stdlib_loggers_are_intercepted_after_setup(self) -> None:
        from app.logging_config import _InterceptHandler, setup_logging
        setup_logging(log_level="WARNING")
        for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
            std_logger = logging.getLogger(name)
            has_intercept = any(
                isinstance(h, _InterceptHandler) for h in std_logger.handlers
            )
            assert has_intercept, f"Logger '{name}' missing _InterceptHandler"

    def test_root_logger_uses_intercept_handler(self) -> None:
        from app.logging_config import _InterceptHandler, setup_logging
        setup_logging(log_level="WARNING")
        root = logging.getLogger()
        has_intercept = any(
            isinstance(h, _InterceptHandler) for h in root.handlers
        )
        assert has_intercept


class TestLogFilePath:
    """_LOG_FILE resolves to the correct location."""

    def test_log_file_is_inside_logs_directory(self) -> None:
        from app.logging_config import _LOG_FILE
        assert _LOG_FILE.parent.name == "logs"

    def test_log_file_name(self) -> None:
        from app.logging_config import _LOG_FILE
        assert _LOG_FILE.name == "application.log"

    def test_log_file_is_absolute(self) -> None:
        from app.logging_config import _LOG_FILE
        assert _LOG_FILE.is_absolute()
