"""
Application configuration.

Loads settings from environment variables (or a .env file) using python-dotenv.
All values are typed constants exported at module level so callers import them
directly rather than constructing a settings object.

Usage:
    from app.config import SERVER_HOST, SERVER_PORT, DB_URL
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env from backend/ directory (where main.py lives)
_ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=_ENV_FILE, override=False)


def _get(key: str, default: str) -> str:
    """Return env var value or default, stripping surrounding whitespace.

    Args:
        key: Environment variable name.
        default: Fallback value when the variable is absent or empty.

    Returns:
        Resolved string value.
    """
    value = os.environ.get(key, "").strip()
    return value if value else default


def _get_int(key: str, default: int) -> int:
    """Return env var parsed as int, falling back to default on failure.

    Args:
        key: Environment variable name.
        default: Fallback integer value.

    Returns:
        Resolved integer value.
    """
    raw = _get(key, str(default))
    try:
        return int(raw)
    except ValueError:
        return default


# ─── Server ───────────────────────────────────────────────────────────────────

SERVER_HOST: str = _get("SERVER_HOST", "0.0.0.0")
SERVER_PORT: int = _get_int("SERVER_PORT", 8000)

# ─── Application ──────────────────────────────────────────────────────────────

APP_VERSION: str = _get("APP_VERSION", "0.1.0")
APP_NAME: str = "AI Video OS"
LOG_LEVEL: str = _get("LOG_LEVEL", "INFO").upper()
DEBUG_MODE: str = _get("DEBUG_MODE", "off").lower()  # off | errors | all

# ─── Database ─────────────────────────────────────────────────────────────────

DB_URL: str = _get(
    "DB_URL",
    "sqlite+aiosqlite:///../data/database/ai_video_os.db",
)

# ─── Storage ──────────────────────────────────────────────────────────────────

# Root of the structured data directory.  Subdirectories:
#   uploads/, transcripts/, analysis/, creator_dna/, blueprints/, renders/
DATA_ROOT: Path = Path(_get("DATA_ROOT", "../data")).resolve()

# ─── Queue ────────────────────────────────────────────────────────────────────

JOB_WORKER_COUNT: int = _get_int("JOB_WORKER_COUNT", 2)

# ─── Derived helpers ──────────────────────────────────────────────────────────

VALID_LOG_LEVELS: frozenset[str] = frozenset(
    {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
)

VALID_DEBUG_MODES: frozenset[str] = frozenset({"off", "errors", "all"})


def get_data_subdir(subdir: str) -> Path:
    """Return an absolute path to a named subdirectory under DATA_ROOT.

    The directory is created if it does not already exist.

    Args:
        subdir: Subdirectory name (e.g. "uploads", "renders").

    Returns:
        Absolute Path to the subdirectory.
    """
    path = DATA_ROOT / subdir
    path.mkdir(parents=True, exist_ok=True)
    return path
