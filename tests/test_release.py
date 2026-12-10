"""Claims the README and citation file make, checked against the tree."""

from pathlib import Path

from worldclocks import __version__

ROOT = Path(__file__).resolve().parents[1]

_README_SECTIONS = (
    "## Abstract",
    "## Method",
    "## Usage",
    "## Evaluation",
    "## Reproducibility",
    "## Limitations and threat model",
    "## Related work",
    "## Roadmap",
    "## Citation",
    "## License",
)


def test_readme_has_the_release_sections_and_reproducible_numbers():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    for heading in _README_SECTIONS:
        assert heading in text
    assert "python -m pytest" in text
    assert "scripts/render_screenshots.py" in text
    cities = (ROOT / "config.json").read_text(encoding="utf-8").count('"timezone"')
    assert "105" in text
    assert cities == 105


def test_citation_matches_the_package_version():
    text = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    assert "cff-version: 1.2.0" in text
    assert "title: World Clock Overlay" in text
    assert f"version: {__version__}" in text
    assert "family-names: OverJK" in text
    assert "license: MIT" in text
    assert "repository-code: https://github.com/GameOwerMedia/WorldClocksOverlay" in text


def test_runtime_dependencies_are_pinned():
    for name in ("requirements.txt", "requirements-dev.txt"):
        for line in (ROOT / name).read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or stripped.startswith("-r "):
                continue
            assert "==" in stripped, stripped
            assert ">=" not in stripped


def test_changelog_uses_keep_a_changelog_headings():
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "Keep a Changelog" in text
    assert "## [Unreleased]" in text
    assert f"## [{__version__}]" in text


def test_gitignore_covers_recovered_configs_and_env_files():
    text = (ROOT / ".gitignore").read_text(encoding="utf-8")
    assert "config.json.bad-*" in text
    assert ".env" in text
