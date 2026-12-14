"""Taille et nom de fichier exposés dans behaviorHints (pas de réseau)."""

import pytest

from wawacity.utils.helpers import parse_size_to_bytes, video_filename

GO = 10 ** 9
MO = 10 ** 6


@pytest.mark.parametrize(
    "text, expected",
    [
        ("18.8 Go", int(18.8 * GO)),
        ("700 Mo", 700 * MO),
        ("6,8 Go", int(6.8 * GO)),
        ("1.2GB", int(1.2 * GO)),
        ("512 Ko", 512 * 10 ** 3),
        (" 2 To ", 2 * 10 ** 12),
        ("1 Gio", 1024 ** 3),
    ],
)
def test_parse_size_to_bytes(text, expected):
    assert parse_size_to_bytes(text) == expected


@pytest.mark.parametrize("text", [None, "", "?", "N/A", "Go", "12 parsecs", "1.2.3 Go"])
def test_parse_size_to_bytes_rejects_garbage(text):
    assert parse_size_to_bytes(text) is None


def test_video_filename():
    assert video_filename("Clayface.2026.MULTi.2160p.WEB.H265-HAROLD.mkv") == "Clayface.2026.MULTi.2160p.WEB.H265-HAROLD.mkv"
    assert video_filename("-Creepshow.II.1987.TRUEFRENCH.DVDRip.XviD.AC3.avi") == "Creepshow.II.1987.TRUEFRENCH.DVDRip.XviD.AC3.avi"
    assert video_filename("From - Saison 1 Épisode 1 - [MULTI 4K UHD]") is None
    assert video_filename("?") is None
    assert video_filename(None) is None
