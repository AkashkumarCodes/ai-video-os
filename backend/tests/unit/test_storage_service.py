"""Unit tests for StorageService."""

import pytest

from app.services.storage_service import StorageService


class TestSaveFile:
    def test_saves_bytes_and_returns_relative_path(self, storage: StorageService) -> None:
        rel = storage.save_file("proj-1", "video.mp4", b"fake video bytes")
        assert rel.endswith("video.mp4")
        assert "proj-1" in rel

    def test_written_bytes_match_input(self, storage: StorageService, storage_root) -> None:
        data = b"hello world"
        rel = storage.save_file("proj-1", "note.txt", data)
        assert (storage_root / rel).read_bytes() == data

    def test_creates_project_directory(self, storage: StorageService, storage_root) -> None:
        storage.save_file("new-project", "file.bin", b"x")
        assert (storage_root / "uploads" / "new-project").is_dir()

    def test_strips_directory_component_from_filename(self, storage: StorageService) -> None:
        rel = storage.save_file("p", "../../evil.txt", b"bad")
        assert "evil.txt" in rel
        assert ".." not in rel

    def test_rejects_empty_filename(self, storage: StorageService) -> None:
        with pytest.raises(ValueError, match="Invalid filename"):
            storage.save_file("p", "", b"x")

    def test_rejects_hidden_filename(self, storage: StorageService) -> None:
        with pytest.raises(ValueError, match="Invalid filename"):
            storage.save_file("p", ".hidden", b"x")

    def test_overwrite_same_filename(self, storage: StorageService) -> None:
        storage.save_file("p", "a.txt", b"first")
        storage.save_file("p", "a.txt", b"second")
        assert storage.read_file(storage.save_file("p", "a.txt", b"third")) == b"third"


class TestReadFile:
    def test_reads_saved_file(self, storage: StorageService) -> None:
        data = b"content bytes"
        rel = storage.save_file("p", "r.bin", data)
        assert storage.read_file(rel) == data

    def test_raises_for_missing_file(self, storage: StorageService) -> None:
        with pytest.raises(FileNotFoundError):
            storage.read_file("uploads/nobody/missing.txt")

    def test_raises_for_path_traversal(self, storage: StorageService) -> None:
        with pytest.raises(ValueError, match="traversal"):
            storage.read_file("../../etc/passwd")


class TestDeleteFile:
    def test_deletes_existing_file_returns_true(self, storage: StorageService) -> None:
        rel = storage.save_file("p", "del.txt", b"bye")
        assert storage.delete_file(rel) is True
        assert not storage.file_exists(rel)

    def test_returns_false_for_nonexistent_file(self, storage: StorageService) -> None:
        assert storage.delete_file("uploads/ghost/nope.txt") is False

    def test_raises_for_path_traversal(self, storage: StorageService) -> None:
        with pytest.raises(ValueError, match="traversal"):
            storage.delete_file("../../etc/shadow")


class TestFileExists:
    def test_true_after_save(self, storage: StorageService) -> None:
        rel = storage.save_file("p", "exists.txt", b"y")
        assert storage.file_exists(rel) is True

    def test_false_before_save(self, storage: StorageService) -> None:
        assert storage.file_exists("uploads/p/nope.bin") is False

    def test_false_after_delete(self, storage: StorageService) -> None:
        rel = storage.save_file("p", "gone.bin", b"z")
        storage.delete_file(rel)
        assert storage.file_exists(rel) is False


class TestListFiles:
    def test_empty_list_for_new_project(self, storage: StorageService) -> None:
        assert storage.list_files("brand-new") == []

    def test_lists_saved_files(self, storage: StorageService) -> None:
        storage.save_file("p", "a.txt", b"1")
        storage.save_file("p", "b.txt", b"2")
        files = storage.list_files("p")
        assert len(files) == 2
        assert all("p" in f for f in files)

    def test_results_are_sorted(self, storage: StorageService) -> None:
        storage.save_file("p", "z.txt", b"z")
        storage.save_file("p", "a.txt", b"a")
        storage.save_file("p", "m.txt", b"m")
        files = storage.list_files("p")
        assert files == sorted(files)

    def test_does_not_include_other_projects(self, storage: StorageService) -> None:
        storage.save_file("proj-a", "shared-name.txt", b"a")
        storage.save_file("proj-b", "shared-name.txt", b"b")
        assert len(storage.list_files("proj-a")) == 1
        assert len(storage.list_files("proj-b")) == 1


class TestGetProjectPath:
    def test_returns_path_under_uploads(self, storage: StorageService, storage_root) -> None:
        path = storage.get_project_path("my-project")
        assert path == storage_root / "uploads" / "my-project"
