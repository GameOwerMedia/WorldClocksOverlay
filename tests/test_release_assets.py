from pathlib import Path

from scripts.prepare_release_assets import changelog_section, release_notes, sha256_line, version_number

ROOT = Path(__file__).resolve().parents[1]


def test_version_tag_strips_a_leading_v():
    assert version_number("v0.2.0") == "0.2.0"
    assert version_number("0.2.0") == "0.2.0"
    try:
        version_number("not-a-version")
    except ValueError:
        pass
    else:
        raise AssertionError("a non-version tag should be rejected")


def test_changelog_section_is_only_that_version():
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    section = changelog_section(changelog, "0.2.0")
    assert section.startswith("## [0.2.0]")
    assert "## [0.1.0]" not in section
    assert "Separate clocks" in section


def test_v0_2_0_notes_add_a_polish_summary():
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    notes = release_notes(changelog, "0.2.0")
    assert "## Po polsku" in notes
    assert "0.2.0" in notes
    older = release_notes(changelog, "0.1.0")
    assert "## Po polsku" not in older


def test_checksum_line_names_the_executable(tmp_path):
    executable = tmp_path / "WorldClockOverlay.exe"
    executable.write_bytes(b"abc")
    line = sha256_line(executable)
    digest, filename = line.split("  ")
    assert filename == "WorldClockOverlay.exe\n"
    assert len(digest) == 64
    assert digest == digest.lower()
