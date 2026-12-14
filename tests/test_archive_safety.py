"""Sécurité de l'extraction des archives audio (pas de réseau : lecteur HTTP et rarfile simulés)."""

import os

import pytest

from wawacity.utils import archive
from wawacity.utils.archive import extract_rar_audio_to_path, is_safe_member_name


@pytest.mark.parametrize(
    "name",
    ["01 - Chapitre.mp3", "Livre/CD1/01.mp3", "Livre\\CD1\\01.mp3", "..chapitre..mp3"],
)
def test_safe_member_names(name):
    assert is_safe_member_name(name)


@pytest.mark.parametrize(
    "name",
    [
        "",
        "../evil.mp3",
        "Livre/../../evil.mp3",
        "..\\..\\evil.mp3",
        "/app/data/wawacity-addon.db",
        "\\windows\\evil.mp3",
        "C:/evil.mp3",
        "c:evil.mp3",
        "a\x00.mp3",
    ],
)
def test_unsafe_member_names(name):
    assert not is_safe_member_name(name)


class FakeReader:
    def __init__(self, url):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass


def fake_rar(extract):
    class FakeRarFile:
        def __init__(self, reader):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def extract(self, member, path):
            extract(member, path)

    return FakeRarFile


@pytest.fixture
def patched(monkeypatch):
    monkeypatch.setattr(archive, "HttpRangeReader", FakeReader)

    def install(extract):
        monkeypatch.setattr(archive.rarfile, "RarFile", fake_rar(extract))

    return install


def write_member(member, path):
    target = os.path.join(path, member)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "wb") as f:
        f.write(b"ID3audio")


def test_rar_member_is_moved_to_destination(tmp_path, patched):
    patched(write_member)
    destination = tmp_path / "cache" / "abc.mp3"

    extract_rar_audio_to_path("http://x", "Livre/CD1/01.mp3", str(destination))

    assert destination.read_bytes() == b"ID3audio"
    assert os.listdir(destination.parent) == ["abc.mp3"]  # dossier temporaire supprimé


def test_rar_absolute_member_never_moves_an_existing_file(tmp_path, patched):
    victim = tmp_path / "wawacity-addon.db"
    victim.write_bytes(b"database")
    patched(write_member)

    with pytest.raises(ValueError):
        extract_rar_audio_to_path("http://x", str(victim), str(tmp_path / "cache" / "abc.mp3"))

    assert victim.read_bytes() == b"database"


def test_rar_parent_traversal_is_refused(tmp_path, patched):
    patched(write_member)
    with pytest.raises(ValueError):
        extract_rar_audio_to_path("http://x", "../evil.mp3", str(tmp_path / "cache" / "abc.mp3"))
    assert not (tmp_path / "evil.mp3").exists()


def test_rar_symlink_escaping_the_work_dir_is_refused(tmp_path, patched):
    outside = tmp_path / "secret.txt"
    outside.write_bytes(b"secret")

    def extract_symlink(member, path):
        try:
            os.symlink(outside, os.path.join(path, member))
        except (OSError, NotImplementedError):
            pytest.skip("liens symboliques non disponibles (Windows sans mode développeur)")

    patched(extract_symlink)
    destination = tmp_path / "cache" / "abc.mp3"

    with pytest.raises(ValueError):
        extract_rar_audio_to_path("http://x", "01.mp3", str(destination))

    assert outside.read_bytes() == b"secret"
    assert not destination.exists()
    assert os.listdir(destination.parent) == []
