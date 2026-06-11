"""
Application constants.

All enums use StrEnum (Python 3.11+) so values serialize directly as strings
in JSON, database columns, and log messages without extra conversion.
"""

from enum import StrEnum


class JobType(StrEnum):
    """Supported background job types."""

    ANALYZE_CHANNEL = "analyze_channel"
    TRANSCRIBE_VIDEO = "transcribe_video"
    DETECT_SCENES = "detect_scenes"
    EXTRACT_EVENTS = "extract_events"
    ANALYZE_GAMEPLAY = "analyze_gameplay"
    BUILD_CREATOR_DNA = "build_creator_dna"
    GENERATE_IDEAS = "generate_ideas"
    GENERATE_BLUEPRINT = "generate_blueprint"
    RENDER_VIDEO = "render_video"


class JobStatus(StrEnum):
    """Lifecycle states for a background job."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"


class AssetType(StrEnum):
    """Supported asset types stored in the asset table."""

    VIDEO = "video"
    AUDIO = "audio"
    IMAGE = "image"
    JSON = "json"
    TRANSCRIPT = "transcript"
    CHANNEL = "channel"
    CREATOR_PROFILE = "creator_profile"
    ANALYSIS_RESULT = "analysis_result"
    EDIT_BLUEPRINT = "edit_blueprint"
    RENDER_OUTPUT = "render_output"


class ProjectStatus(StrEnum):
    """Lifecycle states for a project."""

    DRAFT = "draft"
    ACTIVE = "active"
    ARCHIVED = "archived"


class EventType(StrEnum):
    """System event types emitted to the audit trail."""

    PROJECT_CREATED = "PROJECT_CREATED"
    PROJECT_UPDATED = "PROJECT_UPDATED"
    PROJECT_DELETED = "PROJECT_DELETED"
    ASSET_UPLOADED = "ASSET_UPLOADED"
    ASSET_DELETED = "ASSET_DELETED"
    JOB_CREATED = "JOB_CREATED"
    JOB_STARTED = "JOB_STARTED"
    JOB_COMPLETED = "JOB_COMPLETED"
    JOB_FAILED = "JOB_FAILED"
    JOB_RETRIED = "JOB_RETRIED"
    CHANNEL_ANALYSIS_STARTED = "CHANNEL_ANALYSIS_STARTED"


class JobLogLevel(StrEnum):
    """Log levels for job_logs entries."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


class SystemComponent(StrEnum):
    """Named system components used in health checks and system events."""

    DATABASE = "database"
    STORAGE = "storage"
    QUEUE = "queue"
    API = "api"


class AnalysisType(StrEnum):
    """Types of analysis produced by the Creator Intelligence pipeline."""

    CHANNEL = "channel"
    TRANSCRIPT = "transcript"
    CREATOR_DNA = "creator_dna"
    TREND = "trend"
    GAMEPLAY = "gameplay"
    BLUEPRINT = "blueprint"


class VideoEventType(StrEnum):
    """Rule-based video event types detected during analysis."""

    HOOK = "HOOK"
    PAYOFF = "PAYOFF"
    CUT = "CUT"
    CTA = "CTA"
    TRANSITION = "TRANSITION"
    JOKE = "JOKE"
    SURPRISE = "SURPRISE"
    EMOTIONAL_PEAK = "EMOTIONAL_PEAK"
