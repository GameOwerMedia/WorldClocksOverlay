import re
from pathlib import Path

import pytest

from worldclocks.autostart import AUTOSTART_RUN_KEY, AUTOSTART_RUN_VALUE

ROOT = Path(__file__).resolve().parents[1]
PYINSTALLER_LINE = (
    'python -m PyInstaller --noconfirm --onefile --windowed --name WorldClockOverlay '
    '--add-data "config.json;." --collect-all tzdata app.py'
)


def _bat(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def test_batch_scripts_start_in_their_own_directory_and_share_the_build_command():
    for name in ("install.bat", "build.bat", "run_dev.bat", "uninstall.bat"):
        assert 'cd /d "%~dp0"' in _bat(name)

    install_lines = [line.strip() for line in _bat("install.bat").splitlines() if "PyInstaller" in line]
    build_lines = [line.strip() for line in _bat("build.bat").splitlines() if "PyInstaller" in line]
    assert install_lines == [PYINSTALLER_LINE]
    assert build_lines == [PYINSTALLER_LINE]
    assert 'pip install "pyinstaller==6.22.3"' in _bat("install.bat")
    assert 'pip install "pyinstaller==6.22.3"' in _bat("build.bat")
    for name in ("install.bat", "build.bat"):
        text = _bat(name)
        assert 'if not exist "dist\\config.json"' in text
        assert "copy /Y config.json dist\\config.json" not in text


def test_uninstall_removes_the_run_value_and_keeps_config():
    text = _bat("uninstall.bat")
    assert "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run" in text
    assert AUTOSTART_RUN_KEY == r"Software\Microsoft\Windows\CurrentVersion\Run"
    assert f'/v "{AUTOSTART_RUN_VALUE}"' in text
    assert "reg delete" in text
    assert "rmdir /S /Q dist" not in text
    assert "del /F /Q config.json" not in text.lower()
    assert "config.json" in text
    assert "kept" in text.lower() or "keep" in text.lower()


def test_readme_relative_paths_exist():
    for name in ("README.md", "README.pl.md"):
        text = (ROOT / name).read_text(encoding="utf-8")
        targets = re.findall(r"\]\(([^)]+)\)", text)
        targets += re.findall(r'(?:src|href)="([^"]+)"', text)
        for target in targets:
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            path = target.split("#", 1)[0]
            if not path:
                continue
            assert (ROOT / path).exists(), f"{name} -> {target}"


def test_pyinstaller_collects_tzdata_for_a_machine_without_system_zoneinfo(tmp_path):
    pytest.importorskip("PyInstaller")
    import os
    import subprocess
    import sys

    script = tmp_path / "tiny_zone.py"
    script.write_text(
        "from zoneinfo import ZoneInfo\nprint(ZoneInfo('America/New_York').key)\n",
        encoding="utf-8",
    )
    build = subprocess.run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--onefile",
            "--name",
            "tiny_zone",
            "--collect-all",
            "tzdata",
            str(script),
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert build.returncode == 0, build.stderr[-2000:]
    # Windows onefile builds are named tiny_zone.exe. The archive reader
    # needs that file; opening the unsuffixed path fails before the tzdata check.
    binary = tmp_path / "dist" / "tiny_zone"
    if sys.platform == "win32":
        binary = binary.with_suffix(".exe")
    built = list((tmp_path / "dist").glob("*")) if (tmp_path / "dist").is_dir() else []
    assert binary.is_file(), f"missing {binary.name}; dist contains {built}"
    from PyInstaller.archive.readers import CArchiveReader

    names = CArchiveReader(str(binary)).toc
    assert any(name.replace("\\", "/").endswith("tzdata/zoneinfo/America/New_York") for name in names)
    empty = tmp_path / "empty-tz"
    empty.mkdir()
    env = os.environ.copy()
    env["PYTHONTZPATH"] = str(empty)
    run = subprocess.run([str(binary)], capture_output=True, text=True, env=env, check=False)
    assert run.returncode == 0, run.stderr
    assert "America/New_York" in run.stdout
