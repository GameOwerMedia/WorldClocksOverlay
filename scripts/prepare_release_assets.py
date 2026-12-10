"""Build the checksum and release notes for a tagged Windows executable.

The notes are the matching Keep a Changelog section. Version 0.2.0 also gets
a short Polish summary. The checksum line matches the usual ``sha256sum``
layout: lowercase hash, two spaces, file name.
"""

from __future__ import annotations

import argparse
import hashlib
import re
from pathlib import Path

_POLISH_020 = """\
## Po polsku

Wersja 0.2.0 utwardza program. Zła lub ucięta konfiguracja nie zatrzymuje startu,
okna zostają na podłączonym monitorze, a zegary nie zasłaniają własnego menu.
Doszły ustawienia wyglądu, blokada pozycji i skrót Windows, domyślnie wyłączony.
Testy idą na Ubuntu, Windows i macOS.
Sieć jest używana tylko po włączeniu sprawdzenia wydania.
"""


def version_number(tag: str) -> str:
    text = tag.strip()
    if text.startswith("v"):
        text = text[1:]
    if not re.fullmatch(r"\d+\.\d+\.\d+", text):
        raise ValueError(f"expected a version tag such as v0.2.0, got {tag!r}")
    return text


def changelog_section(changelog: str, version: str) -> str:
    marker = f"## [{version}]"
    start = changelog.find(marker)
    if start < 0:
        raise ValueError(f"CHANGELOG.md has no section {marker}")
    rest = changelog[start:]
    next_heading = rest.find("\n## [", len(marker))
    body = rest if next_heading < 0 else rest[:next_heading]
    return body.strip() + "\n"


def release_notes(changelog: str, version: str) -> str:
    notes = changelog_section(changelog, version)
    if version == "0.2.0":
        notes = notes.rstrip() + "\n\n" + _POLISH_020
    return notes if notes.endswith("\n") else notes + "\n"


def sha256_line(executable: Path) -> str:
    digest = hashlib.sha256(executable.read_bytes()).hexdigest()
    return f"{digest}  {executable.name}\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True, help="Tag or version, for example v0.2.0")
    parser.add_argument("--exe", required=True, type=Path)
    parser.add_argument("--checksum", required=True, type=Path)
    parser.add_argument("--notes", required=True, type=Path)
    parser.add_argument("--changelog", type=Path, default=Path("CHANGELOG.md"))
    args = parser.parse_args(argv)
    version = version_number(args.version)
    if not args.exe.is_file():
        raise SystemExit(f"missing executable: {args.exe}")
    args.checksum.write_text(sha256_line(args.exe), encoding="utf-8", newline="\n")
    notes = release_notes(args.changelog.read_text(encoding="utf-8"), version)
    args.notes.write_text(notes, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
