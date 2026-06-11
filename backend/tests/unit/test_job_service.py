"""Unit tests for JobService."""

import pytest

from app.constants import EventType, JobLogLevel, JobStatus, JobType
from app.services.job_service import JobService
from app.services.project_service import ProjectService
from app.repositories import SystemEventRepository


class TestJobServiceCreateJob:
    @pytest.mark.asyncio
    async def test_create_job_returns_pending_job(self, job_service: JobService) -> None:
        job = await job_service.create_job(JobType.ANALYZE_CHANNEL)
        assert job.id is not None
        assert job.status == JobStatus.PENDING

    @pytest.mark.asyncio
    async def test_create_job_stores_type(self, job_service: JobService) -> None:
        job = await job_service.create_job(JobType.GENERATE_BLUEPRINT)
        assert job.type == JobType.GENERATE_BLUEPRINT

    @pytest.mark.asyncio
    async def test_create_job_stores_project_id(
        self, job_service: JobService, project_service: ProjectService
    ) -> None:
        p = await project_service.create("P")
        job = await job_service.create_job(JobType.ANALYZE_CHANNEL, project_id=p.id)
        assert job.project_id == p.id

    @pytest.mark.asyncio
    async def test_create_job_stores_payload(self, job_service: JobService) -> None:
        job = await job_service.create_job(
            JobType.ANALYZE_CHANNEL, payload={"url": "https://yt.com/c/test"}
        )
        assert job.payload == {"url": "https://yt.com/c/test"}

    @pytest.mark.asyncio
    async def test_create_job_default_priority(self, job_service: JobService) -> None:
        job = await job_service.create_job(JobType.ANALYZE_CHANNEL)
        assert job.priority == 0

    @pytest.mark.asyncio
    async def test_create_job_custom_priority(self, job_service: JobService) -> None:
        job = await job_service.create_job(JobType.ANALYZE_CHANNEL, priority=10)
        assert job.priority == 10

    @pytest.mark.asyncio
    async def test_create_job_default_max_retries(self, job_service: JobService) -> None:
        job = await job_service.create_job(JobType.ANALYZE_CHANNEL)
        assert job.max_retries == 3

    @pytest.mark.asyncio
    async def test_create_job_emits_event(
        self, job_service: JobService, event_repo: SystemEventRepository
    ) -> None:
        job = await job_service.create_job(JobType.ANALYZE_CHANNEL)
        events = await event_repo.list_by_entity("job", job.id)
        assert any(e.event_type == EventType.JOB_CREATED for e in events)


class TestJobServiceGet:
    @pytest.mark.asyncio
    async def test_get_returns_existing_job(self, job_service: JobService) -> None:
        created = await job_service.create_job(JobType.ANALYZE_CHANNEL)
        fetched = await job_service.get(created.id)
        assert fetched is not None
        assert fetched.id == created.id

    @pytest.mark.asyncio
    async def test_get_returns_none_for_missing(self, job_service: JobService) -> None:
        assert await job_service.get("00000000-0000-0000-0000-000000000000") is None


class TestJobServiceListByStatus:
    @pytest.mark.asyncio
    async def test_list_by_status_filters_correctly(self, job_service: JobService) -> None:
        j1 = await job_service.create_job(JobType.ANALYZE_CHANNEL)
        await job_service.mark_running(j1.id)
        await job_service.create_job(JobType.GENERATE_IDEAS)  # stays pending
        running = await job_service.list_by_status(JobStatus.RUNNING)
        assert len(running) == 1
        assert running[0].id == j1.id


class TestJobServiceListByProject:
    @pytest.mark.asyncio
    async def test_list_by_project_returns_correct_jobs(
        self, job_service: JobService, project_service: ProjectService
    ) -> None:
        p = await project_service.create("P")
        j = await job_service.create_job(JobType.ANALYZE_CHANNEL, project_id=p.id)
        await job_service.create_job(JobType.GENERATE_IDEAS)  # no project
        results = await job_service.list_by_project(p.id)
        assert len(results) == 1
        assert results[0].id == j.id


class TestJobServiceMarkRunning:
    @pytest.mark.asyncio
    async def test_mark_running_transitions_status(self, job_service: JobService) -> None:
        job = await job_service.create_job(JobType.ANALYZE_CHANNEL)
        updated = await job_service.mark_running(job.id)
        assert updated.status == JobStatus.RUNNING

    @pytest.mark.asyncio
    async def test_mark_running_emits_event(
        self, job_service: JobService, event_repo: SystemEventRepository
    ) -> None:
        job = await job_service.create_job(JobType.ANALYZE_CHANNEL)
        await job_service.mark_running(job.id)
        events = await event_repo.list_by_entity("job", job.id)
        types = [e.event_type for e in events]
        assert EventType.JOB_STARTED in types

    @pytest.mark.asyncio
    async def test_mark_running_raises_for_missing(self, job_service: JobService) -> None:
        with pytest.raises(ValueError, match="not found"):
            await job_service.mark_running("00000000-0000-0000-0000-000000000000")


class TestJobServiceMarkCompleted:
    @pytest.mark.asyncio
    async def test_mark_completed_transitions_status(self, job_service: JobService) -> None:
        job = await job_service.create_job(JobType.ANALYZE_CHANNEL)
        await job_service.mark_running(job.id)
        completed = await job_service.mark_completed(job.id)
        assert completed.status == JobStatus.COMPLETED

    @pytest.mark.asyncio
    async def test_mark_completed_stores_result(self, job_service: JobService) -> None:
        job = await job_service.create_job(JobType.ANALYZE_CHANNEL)
        result = {"subscribers": 42000}
        completed = await job_service.mark_completed(job.id, result=result)
        assert completed.result == result

    @pytest.mark.asyncio
    async def test_mark_completed_emits_event(
        self, job_service: JobService, event_repo: SystemEventRepository
    ) -> None:
        job = await job_service.create_job(JobType.ANALYZE_CHANNEL)
        await job_service.mark_completed(job.id)
        events = await event_repo.list_by_entity("job", job.id)
        types = [e.event_type for e in events]
        assert EventType.JOB_COMPLETED in types

    @pytest.mark.asyncio
    async def test_mark_completed_raises_for_missing(self, job_service: JobService) -> None:
        with pytest.raises(ValueError, match="not found"):
            await job_service.mark_completed("00000000-0000-0000-0000-000000000000")


class TestJobServiceMarkFailed:
    @pytest.mark.asyncio
    async def test_mark_failed_transitions_status(self, job_service: JobService) -> None:
        job = await job_service.create_job(JobType.ANALYZE_CHANNEL)
        failed = await job_service.mark_failed(job.id, "timeout")
        assert failed.status == JobStatus.FAILED

    @pytest.mark.asyncio
    async def test_mark_failed_stores_error_message(self, job_service: JobService) -> None:
        job = await job_service.create_job(JobType.ANALYZE_CHANNEL)
        failed = await job_service.mark_failed(job.id, "network error")
        assert failed.error == "network error"

    @pytest.mark.asyncio
    async def test_mark_failed_emits_event(
        self, job_service: JobService, event_repo: SystemEventRepository
    ) -> None:
        job = await job_service.create_job(JobType.ANALYZE_CHANNEL)
        await job_service.mark_failed(job.id, "err")
        events = await event_repo.list_by_entity("job", job.id)
        types = [e.event_type for e in events]
        assert EventType.JOB_FAILED in types

    @pytest.mark.asyncio
    async def test_mark_failed_raises_for_missing(self, job_service: JobService) -> None:
        with pytest.raises(ValueError, match="not found"):
            await job_service.mark_failed("00000000-0000-0000-0000-000000000000", "err")


class TestJobServiceRetry:
    @pytest.mark.asyncio
    async def test_retry_resets_to_pending(self, job_service: JobService) -> None:
        job = await job_service.create_job(JobType.ANALYZE_CHANNEL)
        await job_service.mark_failed(job.id, "err")
        retried = await job_service.retry_job(job.id)
        assert retried.status == JobStatus.PENDING

    @pytest.mark.asyncio
    async def test_retry_increments_retry_count(self, job_service: JobService) -> None:
        job = await job_service.create_job(JobType.ANALYZE_CHANNEL)
        await job_service.mark_failed(job.id, "err")
        retried = await job_service.retry_job(job.id)
        assert retried.retry_count == 1

    @pytest.mark.asyncio
    async def test_retry_clears_error_field(self, job_service: JobService) -> None:
        job = await job_service.create_job(JobType.ANALYZE_CHANNEL)
        await job_service.mark_failed(job.id, "previous error")
        retried = await job_service.retry_job(job.id)
        assert retried.error is None

    @pytest.mark.asyncio
    async def test_retry_emits_event(
        self, job_service: JobService, event_repo: SystemEventRepository
    ) -> None:
        job = await job_service.create_job(JobType.ANALYZE_CHANNEL)
        await job_service.mark_failed(job.id, "err")
        await job_service.retry_job(job.id)
        events = await event_repo.list_by_entity("job", job.id)
        types = [e.event_type for e in events]
        assert EventType.JOB_RETRIED in types

    @pytest.mark.asyncio
    async def test_retry_raises_for_missing_job(self, job_service: JobService) -> None:
        with pytest.raises(ValueError, match="not found"):
            await job_service.retry_job("00000000-0000-0000-0000-000000000000")

    @pytest.mark.asyncio
    async def test_retry_raises_when_retries_exhausted(self, job_service: JobService) -> None:
        job = await job_service.create_job(JobType.ANALYZE_CHANNEL, max_retries=1)
        await job_service.mark_failed(job.id, "err")
        await job_service.retry_job(job.id)         # retry_count becomes 1 == max_retries
        await job_service.mark_failed(job.id, "err again")
        with pytest.raises(ValueError, match="cannot be retried"):
            await job_service.retry_job(job.id)

    @pytest.mark.asyncio
    async def test_retry_raises_when_job_is_not_failed(self, job_service: JobService) -> None:
        job = await job_service.create_job(JobType.ANALYZE_CHANNEL)
        with pytest.raises(ValueError, match="cannot be retried"):
            await job_service.retry_job(job.id)


class TestJobServiceCanRetry:
    @pytest.mark.asyncio
    async def test_can_retry_true_for_failed_under_limit(self, job_service: JobService) -> None:
        job = await job_service.create_job(JobType.ANALYZE_CHANNEL)
        failed = await job_service.mark_failed(job.id, "err")
        assert job_service.can_retry(failed) is True

    @pytest.mark.asyncio
    async def test_can_retry_false_for_pending(self, job_service: JobService) -> None:
        job = await job_service.create_job(JobType.ANALYZE_CHANNEL)
        assert job_service.can_retry(job) is False

    @pytest.mark.asyncio
    async def test_can_retry_false_for_completed(self, job_service: JobService) -> None:
        job = await job_service.create_job(JobType.ANALYZE_CHANNEL)
        completed = await job_service.mark_completed(job.id)
        assert job_service.can_retry(completed) is False

    @pytest.mark.asyncio
    async def test_can_retry_false_when_count_equals_max(self, job_service: JobService) -> None:
        job = await job_service.create_job(JobType.ANALYZE_CHANNEL, max_retries=1)
        await job_service.mark_failed(job.id, "err")
        await job_service.retry_job(job.id)
        failed_again = await job_service.mark_failed(job.id, "err")
        assert job_service.can_retry(failed_again) is False


class TestJobServiceLog:
    @pytest.mark.asyncio
    async def test_log_creates_job_log_entry(self, job_service: JobService) -> None:
        job = await job_service.create_job(JobType.ANALYZE_CHANNEL)
        entry = await job_service.log(job.id, JobLogLevel.INFO, "started processing")
        assert entry.id is not None
        assert entry.job_id == job.id
        assert entry.level == JobLogLevel.INFO
        assert entry.message == "started processing"

    @pytest.mark.asyncio
    async def test_log_stores_structured_data(self, job_service: JobService) -> None:
        job = await job_service.create_job(JobType.ANALYZE_CHANNEL)
        entry = await job_service.log(
            job.id, JobLogLevel.ERROR, "failed", data={"code": 500}
        )
        assert entry.data == {"code": 500}

    @pytest.mark.asyncio
    async def test_multiple_log_entries_for_same_job(self, job_service: JobService) -> None:
        job = await job_service.create_job(JobType.ANALYZE_CHANNEL)
        await job_service.log(job.id, JobLogLevel.INFO, "step 1")
        await job_service.log(job.id, JobLogLevel.INFO, "step 2")
        await job_service.log(job.id, JobLogLevel.WARNING, "slow")
        from app.repositories import JobLogRepository
        from sqlalchemy.ext.asyncio import AsyncSession
        # verify via job_service internals — count via job_log_repo
        count = await job_service._job_logs.count_by_job(job.id)
        assert count == 3
