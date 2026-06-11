"""
Unit tests for app/constants.py.

Verifies that all StrEnum classes are correctly defined, that values serialize
as plain strings, and that no accidental duplicates exist within an enum.
"""

import pytest

from app.constants import (
    AnalysisType,
    AssetType,
    EventType,
    JobLogLevel,
    JobStatus,
    JobType,
    ProjectStatus,
    SystemComponent,
)


class TestJobType:
    """JobType enum correctness."""

    def test_all_values_are_strings(self) -> None:
        for member in JobType:
            assert isinstance(member.value, str)

    def test_serialize_as_plain_string(self) -> None:
        assert str(JobType.ANALYZE_CHANNEL) == "analyze_channel"
        assert str(JobType.RENDER_VIDEO) == "render_video"

    def test_no_duplicate_values(self) -> None:
        values = [m.value for m in JobType]
        assert len(values) == len(set(values))

    def test_required_members_present(self) -> None:
        expected = {
            "analyze_channel",
            "transcribe_video",
            "detect_scenes",
            "extract_events",
            "analyze_gameplay",
            "build_creator_dna",
            "generate_ideas",
            "generate_blueprint",
            "render_video",
        }
        assert {m.value for m in JobType} == expected

    def test_lookup_by_value(self) -> None:
        assert JobType("render_video") is JobType.RENDER_VIDEO

    def test_invalid_value_raises(self) -> None:
        with pytest.raises(ValueError):
            JobType("nonexistent_job")


class TestJobStatus:
    """JobStatus enum correctness."""

    def test_all_values_are_strings(self) -> None:
        for member in JobStatus:
            assert isinstance(member.value, str)

    def test_no_duplicate_values(self) -> None:
        values = [m.value for m in JobStatus]
        assert len(values) == len(set(values))

    def test_required_members_present(self) -> None:
        expected = {"pending", "running", "completed", "failed", "retrying"}
        assert {m.value for m in JobStatus} == expected

    def test_terminal_states(self) -> None:
        """completed and failed are terminal; others are transient."""
        terminal = {JobStatus.COMPLETED, JobStatus.FAILED}
        transient = {JobStatus.PENDING, JobStatus.RUNNING, JobStatus.RETRYING}
        assert terminal | transient == set(JobStatus)


class TestAssetType:
    """AssetType enum correctness."""

    def test_no_duplicate_values(self) -> None:
        values = [m.value for m in AssetType]
        assert len(values) == len(set(values))

    def test_future_proof_types_present(self) -> None:
        """Ensure v0.2+ types are already declared to avoid early migrations."""
        required = {
            AssetType.CHANNEL,
            AssetType.CREATOR_PROFILE,
            AssetType.ANALYSIS_RESULT,
            AssetType.EDIT_BLUEPRINT,
            AssetType.RENDER_OUTPUT,
        }
        for asset_type in required:
            assert asset_type in AssetType

    def test_base_types_present(self) -> None:
        base = {AssetType.VIDEO, AssetType.AUDIO, AssetType.IMAGE,
                AssetType.JSON, AssetType.TRANSCRIPT}
        for asset_type in base:
            assert asset_type in AssetType


class TestProjectStatus:
    """ProjectStatus enum correctness."""

    def test_required_members(self) -> None:
        assert {m.value for m in ProjectStatus} == {"draft", "active", "archived"}

    def test_draft_is_default_intent(self) -> None:
        assert ProjectStatus.DRAFT == "draft"


class TestEventType:
    """EventType enum correctness."""

    def test_all_values_are_uppercase(self) -> None:
        for member in EventType:
            assert member.value == member.value.upper()

    def test_no_duplicate_values(self) -> None:
        values = [m.value for m in EventType]
        assert len(values) == len(set(values))

    def test_crud_events_present(self) -> None:
        expected_prefixes = {"PROJECT_", "ASSET_", "JOB_"}
        for prefix in expected_prefixes:
            assert any(m.value.startswith(prefix) for m in EventType)

    def test_channel_analysis_event_present(self) -> None:
        assert EventType.CHANNEL_ANALYSIS_STARTED in EventType


class TestJobLogLevel:
    """JobLogLevel enum correctness."""

    def test_required_levels(self) -> None:
        assert {m.value for m in JobLogLevel} == {"info", "warning", "error"}


class TestSystemComponent:
    """SystemComponent enum correctness."""

    def test_required_members(self) -> None:
        assert {m.value for m in SystemComponent} == {
            "database", "storage", "queue", "api"
        }

    def test_all_values_are_strings(self) -> None:
        for member in SystemComponent:
            assert isinstance(member.value, str)

    def test_no_duplicate_values(self) -> None:
        values = [m.value for m in SystemComponent]
        assert len(values) == len(set(values))

    def test_lookup_by_value(self) -> None:
        assert SystemComponent("database") is SystemComponent.DATABASE
        assert SystemComponent("queue") is SystemComponent.QUEUE

    def test_invalid_value_raises(self) -> None:
        with pytest.raises(ValueError):
            SystemComponent("redis")


class TestAnalysisType:
    """AnalysisType enum correctness."""

    def test_required_members(self) -> None:
        assert {m.value for m in AnalysisType} == {
            "channel", "transcript", "creator_dna", "trend", "gameplay", "blueprint"
        }

    def test_all_values_are_strings(self) -> None:
        for member in AnalysisType:
            assert isinstance(member.value, str)

    def test_no_duplicate_values(self) -> None:
        values = [m.value for m in AnalysisType]
        assert len(values) == len(set(values))

    def test_pipeline_order_members_present(self) -> None:
        """Ensure all Creator Intelligence pipeline stages are represented."""
        pipeline_stages = {
            AnalysisType.CHANNEL,
            AnalysisType.TRANSCRIPT,
            AnalysisType.CREATOR_DNA,
            AnalysisType.TREND,
            AnalysisType.GAMEPLAY,
            AnalysisType.BLUEPRINT,
        }
        assert pipeline_stages == set(AnalysisType)

    def test_lookup_by_value(self) -> None:
        assert AnalysisType("creator_dna") is AnalysisType.CREATOR_DNA

    def test_invalid_value_raises(self) -> None:
        with pytest.raises(ValueError):
            AnalysisType("nonexistent")
