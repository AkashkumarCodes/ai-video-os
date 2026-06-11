"""Unit tests for ConfigService."""

import pytest

from app.services.config_service import ConfigService


class TestConfigServiceGet:
    @pytest.mark.asyncio
    async def test_get_returns_none_for_unknown_key(
        self, config_service: ConfigService
    ) -> None:
        assert await config_service.get("nonexistent") is None

    @pytest.mark.asyncio
    async def test_get_returns_value_after_set(
        self, config_service: ConfigService
    ) -> None:
        await config_service.set("my_flag", True)
        assert await config_service.get("my_flag") is True

    @pytest.mark.asyncio
    async def test_get_returns_string_value(self, config_service: ConfigService) -> None:
        await config_service.set("api_version", "v2")
        assert await config_service.get("api_version") == "v2"

    @pytest.mark.asyncio
    async def test_get_returns_dict_value(self, config_service: ConfigService) -> None:
        await config_service.set("thresholds", {"min": 10, "max": 100})
        assert await config_service.get("thresholds") == {"min": 10, "max": 100}

    @pytest.mark.asyncio
    async def test_get_returns_int_value(self, config_service: ConfigService) -> None:
        await config_service.set("max_jobs", 50)
        assert await config_service.get("max_jobs") == 50


class TestConfigServiceRequire:
    @pytest.mark.asyncio
    async def test_require_returns_value_when_set(
        self, config_service: ConfigService
    ) -> None:
        await config_service.set("required_key", "expected")
        assert await config_service.require("required_key") == "expected"

    @pytest.mark.asyncio
    async def test_require_raises_key_error_when_missing(
        self, config_service: ConfigService
    ) -> None:
        with pytest.raises(KeyError, match="not configured"):
            await config_service.require("missing_required_key")


class TestConfigServiceSet:
    @pytest.mark.asyncio
    async def test_set_creates_new_setting(self, config_service: ConfigService) -> None:
        await config_service.set("new_setting", 42)
        assert await config_service.get("new_setting") == 42

    @pytest.mark.asyncio
    async def test_set_updates_existing_setting(
        self, config_service: ConfigService
    ) -> None:
        await config_service.set("counter", 1)
        await config_service.set("counter", 99)
        assert await config_service.get("counter") == 99

    @pytest.mark.asyncio
    async def test_set_idempotent_same_value(self, config_service: ConfigService) -> None:
        await config_service.set("flag", False)
        await config_service.set("flag", False)
        assert await config_service.get("flag") is False

    @pytest.mark.asyncio
    async def test_set_with_description_does_not_raise(
        self, config_service: ConfigService
    ) -> None:
        await config_service.set("documented", "value", description="Human readable note")
        assert await config_service.get("documented") == "value"


class TestConfigServiceGetAll:
    @pytest.mark.asyncio
    async def test_get_all_returns_empty_dict_initially(
        self, config_service: ConfigService
    ) -> None:
        result = await config_service.get_all()
        assert result == {}

    @pytest.mark.asyncio
    async def test_get_all_returns_all_keys(self, config_service: ConfigService) -> None:
        await config_service.set("a", 1)
        await config_service.set("b", 2)
        await config_service.set("c", 3)
        result = await config_service.get_all()
        assert result == {"a": 1, "b": 2, "c": 3}

    @pytest.mark.asyncio
    async def test_get_all_reflects_updates(self, config_service: ConfigService) -> None:
        await config_service.set("x", "original")
        await config_service.set("x", "updated")
        result = await config_service.get_all()
        assert result["x"] == "updated"
