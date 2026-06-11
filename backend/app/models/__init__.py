"""
ORM models package.

Import all models here so Alembic's autogenerate can discover them via
Base.metadata when env.py does `from app.models import Base`.
"""

from app.models.base import Base, TimestampedBase
from app.models.project import Project
from app.models.asset import Asset
from app.models.job import Job
from app.models.job_log import JobLog
from app.models.setting import Setting
from app.models.system_event import SystemEvent
from app.models.channel import Channel
from app.models.channel_video import ChannelVideo
from app.models.channel_analysis import ChannelAnalysis
from app.models.video_transcript import VideoTranscript
from app.models.video_scene import VideoScene
from app.models.video_event import VideoEvent

__all__ = [
    "Base",
    "TimestampedBase",
    "Project",
    "Asset",
    "Job",
    "JobLog",
    "Setting",
    "SystemEvent",
    "Channel",
    "ChannelVideo",
    "ChannelAnalysis",
    "VideoTranscript",
    "VideoScene",
    "VideoEvent",
]
