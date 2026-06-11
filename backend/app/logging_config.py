"""
Logging configuration.

Sets up loguru as the single logging sink for the entire application.
Standard library logging (from uvicorn, SQLAlchemy, etc.) is intercepted
and routed through loguru so all output is consistent.

Usage:
    from app.logging_config import setup_logging
    setup_logging()
"""

import logging
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from loguru import logger

from app.config import LOG_LEVEL

if TYPE_CHECKING:
    from loguru import Record

# Log file lives one level above backend/ in the project root logs/ directory.
_LOG_FILE: Path = Path(__file__).resolve().parent.parent.parent / "logs" / "application.log"

_CONSOLE_FORMAT: str = (
    "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
    "<level>{level: <8}</level> | "
    "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
    "<level>{message}</level>"
)

_FILE_FORMAT: str = (
    "{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | "
    "{name}:{function}:{line} | {message}"
)


class _InterceptHandler(logging.Handler):
    """Redirect stdlib logging records into loguru.

    Uvicorn, SQLAlchemy, and other libraries emit stdlib log records.
    This handler converts them so everything flows through loguru.
    """

    def emit(self, record: logging.LogRecord) -> None:
        """Convert a stdlib LogRecord to a loguru log call.

        Args:
            record: The stdlib logging record to convert.
        """
        try:
            level: str | int = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        # Walk up the call stack to find the true caller outside logging/.
        frame = logging.currentframe()
        depth = 2
        while frame and frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back  # type: ignore[assignment]
            depth += 1

        logger.opt(depth=depth, exception=record.exc_info).log(
            level, record.getMessage()
        )


def setup_logging(log_level: str | None = None) -> None:
    """Configure loguru handlers and intercept stdlib logging.

    Call once at application startup before any other imports that might
    emit log records.

    Args:
        log_level: Override the log level from config (useful in tests).
            Must be one of DEBUG, INFO, WARNING, ERROR, CRITICAL.
    """
    effective_level = (log_level or LOG_LEVEL).upper()

    # Remove all existing loguru handlers (including the default one).
    logger.remove()

    # ── Console handler ──────────────────────────────────────────────────────
    logger.add(
        sys.stderr,
        level=effective_level,
        colorize=True,
        format=_CONSOLE_FORMAT,
        backtrace=True,
        diagnose=True,
    )

    # ── File handler (rotation: 10 MB, retention: 30 days) ───────────────────
    _LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    logger.add(
        str(_LOG_FILE),
        level=effective_level,
        format=_FILE_FORMAT,
        rotation="10 MB",
        retention="30 days",
        compression="zip",
        backtrace=True,
        diagnose=False,  # no local variables in file for security
        encoding="utf-8",
    )

    # ── Intercept stdlib logging ─────────────────────────────────────────────
    logging.basicConfig(handlers=[_InterceptHandler()], level=0, force=True)
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access", "sqlalchemy.engine"):
        stdlib_logger = logging.getLogger(name)
        stdlib_logger.handlers = [_InterceptHandler()]
        stdlib_logger.propagate = False

    logger.debug(
        "Logging configured | level={} | file={}",
        effective_level,
        _LOG_FILE,
    )
