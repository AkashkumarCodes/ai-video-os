"""
Repository layer package.

All repositories are exported here so services can import from a single location:

    from app.repositories import ProjectRepository, JobRepository
"""

from app.repositories.base_repository import BaseRepository
from app.repositories.project_repository import ProjectRepository
from app.repositories.asset_repository import AssetRepository
from app.repositories.job_repository import JobRepository
from app.repositories.job_log_repository import JobLogRepository
from app.repositories.setting_repository import SettingRepository
from app.repositories.system_event_repository import SystemEventRepository

__all__ = [
    "BaseRepository",
    "ProjectRepository",
    "AssetRepository",
    "JobRepository",
    "JobLogRepository",
    "SettingRepository",
    "SystemEventRepository",
]
