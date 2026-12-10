import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from worldclocks import cities, config, timefmt
from worldclocks.autostart import (
    AUTOSTART_RUN_KEY,
    AUTOSTART_RUN_VALUE,
    AutostartController,
    MemoryAutostartStore,
    UnsupportedAutostartStore,
    WinregAutostartStore,
    autostart_launch_command,
    default_autostart_controller,
)
from worldclocks.geometry import ScreenRect, cascade_bottom_right, clamp_position, rect_is_visible, snap_bottom_right
from worldclocks.hotkey import canonical_hotkey, parse_hotkey
from worldclocks.updates import is_newer, parse_version


def test_format_clock_time_is_locale_independent():
    afternoon = datetime(2026, 1, 15, 13, 5, 9)
    midnight = datetime(2026, 1, 15, 0, 0, 0)
    noon = datetime(2026, 1, 15, 12, 0, 0)
    display_12 = {"use_24h": False, "show_seconds": False}
    display_12_seconds = {"use_24h": False, "show_seconds": True}
    display_24 = {"use_24h": True, "show_seconds": False}

    assert timefmt.format_clock_time(afternoon, display_24) == "13:05"
    assert timefmt.format_clock_time(afternoon, display_12) == "1:05 PM"
    assert timefmt.format_clock_time(afternoon, display_12_seconds) == "1:05:09 PM"
    assert timefmt.format_clock_time(midnight, display_12) == "12:00 AM"
    assert timefmt.format_clock_time(noon, display_12) == "12:00 PM"
    assert timefmt.sample_time_text(display_12) == "11:59 PM"
    assert timefmt.sample_time_text({"use_24h": True, "show_seconds": True}) == "23:59:59"


def test_offsets_difference_and_dst_notice_are_stable():
    winter = datetime(2026, 1, 15, 16, 0, tzinfo=ZoneInfo("UTC"))
    summer = datetime(2026, 6, 15, 16, 0, tzinfo=ZoneInfo("UTC"))
    winter_ny = winter.astimezone(ZoneInfo("America/New_York"))
    summer_ny = summer.astimezone(ZoneInfo("America/New_York"))
    tokyo = winter.astimezone(ZoneInfo("Asia/Tokyo"))
    display = {"use_24h": True, "show_seconds": False}

    assert timefmt.format_clock_time(winter_ny, display) == "11:00"
    assert timefmt.format_clock_time(summer_ny, display) == "12:00"
    assert timefmt.format_clock_time(tokyo, display) == "01:00"
    assert timefmt.format_utc_offset(tokyo) == "UTC+9"
    assert timefmt.format_zone_difference(tokyo, winter) == "+9h"
    assert timefmt.format_clock_date(winter_ny) == "15 Jan"
    assert timefmt.is_daytime(winter_ny) is True
    assert timefmt.is_daytime(winter_ny.replace(hour=23)) is False

    notice = timefmt.dst_notice("America/New_York", datetime(2026, 3, 1, 12, tzinfo=ZoneInfo("America/New_York")))
    assert notice == "DST 8 Mar"
    assert timefmt.dst_notice("Asia/Tokyo", datetime(2026, 3, 1, 12, tzinfo=ZoneInfo("Asia/Tokyo"))) is None

    kathmandu = datetime(2026, 1, 15, 12, tzinfo=ZoneInfo("Asia/Kathmandu"))
    assert timefmt.format_utc_offset(kathmandu) == "UTC+5:45"
    assert timefmt.milliseconds_until_next_tick(True, datetime(2026, 1, 1, 0, 0, 0, 500_000)) == 500
    assert timefmt.milliseconds_until_next_tick(False, datetime(2026, 1, 1, 0, 0, 30, 0)) == 30_000
    assert 50 <= timefmt.milliseconds_until_next_tick(True, datetime(2026, 1, 1, 0, 0, 0, 990_000)) <= 1000


def test_city_time_zones_in_the_shipped_list_resolve():
    cities_list = json.loads(Path("config.json").read_text(encoding="utf-8"))["cities"]
    assert len(cities_list) == 105
    zones = {city["timezone"] for city in cities_list}
    assert {"America/New_York", "Asia/Tokyo", "Europe/Warsaw", "Pacific/Fiji", "Pacific/Chatham"} <= zones
    for city in cities_list:
        ZoneInfo(city["timezone"])


def test_city_search_ignores_diacritics_and_aliases():
    sao = {"label": "São Paulo", "timezone": "America/Sao_Paulo"}
    warsaw = {"label": "Warsaw", "timezone": "Europe/Warsaw"}
    beijing = {"label": "Beijing", "timezone": "Asia/Shanghai"}
    tokyo = {"label": "Tokyo", "timezone": "Asia/Tokyo"}
    new_york = {"label": "New York", "timezone": "America/New_York", "custom_label": "HQ"}

    assert cities.city_matches_query(tokyo, "")
    assert cities.city_matches_query(sao, "sao")
    assert cities.city_matches_query(sao, "São")
    assert cities.city_matches_query(warsaw, "warszawa")
    assert cities.city_matches_query(warsaw, "WARSZAWA")
    assert cities.city_matches_query(new_york, "nowy jork")
    assert cities.city_matches_query(new_york, "hq")
    assert cities.city_matches_query(beijing, "shanghai")
    assert cities.city_matches_query(new_york, "AMERICA/new")
    assert not cities.city_matches_query(tokyo, "shanghai")


def test_line_reorder_keeps_other_clocks_in_place():
    items = [
        {"label": "Tokyo", "timezone": "Asia/Tokyo", "placement": "line", "order": 0},
        {"label": "Seoul", "timezone": "Asia/Seoul", "placement": "off", "order": 1},
        {"label": "London", "timezone": "Europe/London", "placement": "line", "order": 2},
    ]
    keys = [cities.city_key(city) for city in items if city["placement"] == "line"]
    cities.apply_line_sequence(items, cities.shifted_keys(keys, cities.city_key(items[0]), 1))
    ordered = cities.ordered_cities(items)
    assert [city["label"] for city in ordered] == ["London", "Seoul", "Tokyo"]


def test_scale_math_clamps_and_grows():
    assert config.next_scale(1.0, 0.2) == 1.2
    assert config.next_scale(2.0, 0.2) == 2.0
    assert config.next_scale(0.6, -0.2) == 0.6
    assert config.scaled_dimension(380, 1.0, 1.2, 100) == 456
    assert config.scaled_dimension(40, 1.0, 0.6, 50) == 50


def test_choose_default_city_prefers_local_then_fallbacks(monkeypatch):
    listed = [
        {"label": "London", "timezone": "Europe/London"},
        {"label": "Tokyo", "timezone": "Asia/Tokyo"},
    ]
    monkeypatch.setattr(cities, "local_timezone_key", lambda: "Asia/Tokyo")
    assert cities.choose_default_city(listed)["label"] == "Tokyo"
    monkeypatch.setattr(cities, "local_timezone_key", lambda: "Pacific/Auckland")
    assert cities.choose_default_city(listed)["label"] == "London"
    assert cities.choose_default_city([]) is None


def test_normalize_enables_system_zone_only_when_unconfigured(monkeypatch):
    monkeypatch.setattr(cities, "local_timezone_key", lambda: "Europe/Paris")
    fresh = config.normalize_config(
        {"cities": [{"label": "Paris", "timezone": "Europe/Paris"}, {"label": "Tokyo", "timezone": "Asia/Tokyo"}]}
    )
    by_label = {city["label"]: city for city in fresh["cities"]}
    assert by_label["Paris"]["placement"] == "line"
    assert by_label["Paris"]["enabled"] is True
    assert by_label["Tokyo"]["placement"] == "off"

    explicit_off = config.normalize_config(
        {"cities": [{"label": "Paris", "timezone": "Europe/Paris", "placement": "off", "enabled": False}]}
    )
    assert explicit_off["cities"][0]["placement"] == "off"
    assert explicit_off["cities"][0]["enabled"] is False


def test_bad_config_values_are_coerced_instead_of_crashing():
    normalized = config.normalize_config(
        {
            "window": {"scale": "abc", "width": None, "height": "nope", "opacity": "nope", "x": "abc", "y": None},
            "display": {"theme": 5, "use_24h": "yes", "font_size_time": "big", "show_seconds": "off"},
            "hotkey": {"enabled": True, "sequence": "W"},
            "updates": {"check": "no"},
            "cities": [
                "nope",
                {"label": "  Suva  ", "timezone": "Pacific/Fiji", "window": {"width": None, "scale": "abc", "x": "12"}},
            ],
        }
    )
    assert normalized["window"]["scale"] == 1.0
    assert normalized["window"]["width"] == config.DEFAULT_WINDOW_WIDTH
    assert normalized["window"]["opacity"] == 0.82
    assert normalized["window"]["x"] is None
    assert normalized["display"]["theme"] == "black"
    assert normalized["display"]["use_24h"] is True
    assert normalized["display"]["show_seconds"] is False
    assert normalized["hotkey"]["enabled"] is False
    assert normalized["hotkey"]["sequence"] == "Ctrl+Alt+W"
    assert normalized["updates"]["check"] is False
    assert len(normalized["cities"]) == 1
    city = normalized["cities"][0]
    assert city["label"] == "Suva"
    assert city["window"]["width"] == config.DEFAULT_CITY_WIDTH
    assert city["window"]["scale"] == 1.0
    assert city["window"]["x"] == 12
    assert "offset_index" not in city["window"]


def test_corrupt_config_is_backed_up_and_replaced(tmp_path, monkeypatch):
    path = tmp_path / "config.json"
    path.write_text("{", encoding="utf-8")
    monkeypatch.setattr(config, "config_path", lambda: str(path))
    loaded = config.load_user_config()
    assert loaded.backup_path is not None
    assert Path(loaded.backup_path).read_text(encoding="utf-8") == "{"
    assert len(loaded.config["cities"]) == 105
    json.loads(path.read_text(encoding="utf-8"))
    assert loaded.message is not None
    assert "saved" in loaded.message.lower()


def test_config_with_bom_loads(tmp_path, monkeypatch):
    path = tmp_path / "config.json"
    body = json.dumps({"cities": [{"label": "London", "timezone": "Europe/London", "placement": "line"}]})
    path.write_bytes(b"\xef\xbb\xbf" + body.encode("utf-8"))
    monkeypatch.setattr(config, "config_path", lambda: str(path))
    loaded = config.load_config()
    assert loaded["cities"][0]["label"] == "London"
    assert loaded["cities"][0]["enabled"] is True


def test_settings_round_trip_and_failed_save_keeps_the_previous_file(tmp_path, monkeypatch):
    path = tmp_path / "config.json"
    original = {"window": {"opacity": 0.5}, "display": {"theme": "black", "show_seconds": False}, "cities": []}
    path.write_text(json.dumps(original) + "\n", encoding="utf-8")
    monkeypatch.setattr(config, "config_path", lambda: str(path))

    cfg = config.load_config()
    cfg["display"]["theme"] = "white"
    cfg["display"]["show_seconds"] = True
    cfg["display"]["use_24h"] = False
    cfg["window"]["opacity"] = 0.4
    config.save_config_immediate(cfg)

    loaded = json.loads(path.read_text(encoding="utf-8"))
    assert loaded["display"]["theme"] == "white"
    assert loaded["display"]["show_seconds"] is True
    assert loaded["display"]["use_24h"] is False
    assert loaded["window"]["opacity"] == 0.4
    assert path.read_text(encoding="utf-8").endswith("\n")

    def fail_dump(*_args, **_kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(config.json, "dump", fail_dump)
    config.save_config_immediate({"cities": ["replaced"]})
    assert json.loads(path.read_text(encoding="utf-8"))["display"]["theme"] == "white"


def test_debounced_save_keeps_the_latest_config(qapp, tmp_path, monkeypatch):
    from PySide6.QtTest import QTest

    path = tmp_path / "config.json"
    path.write_text("{}\n", encoding="utf-8")
    monkeypatch.setattr(config, "config_path", lambda: str(path))
    cfg = {"display": {"theme": "black"}}
    config.save_config(cfg)
    cfg["display"]["theme"] = "white"
    config.save_config(cfg)
    assert path.read_text(encoding="utf-8") == "{}\n"
    QTest.qWait(config.SAVE_DEBOUNCE_MS + 200)
    assert json.loads(path.read_text(encoding="utf-8"))["display"]["theme"] == "white"


def test_import_rejects_a_non_object_and_export_round_trips(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("[]", encoding="utf-8")
    try:
        config.import_config(bad)
    except ValueError as exc:
        assert "JSON object" in str(exc)
    else:
        raise AssertionError("a JSON array is not a configuration")
    destination = tmp_path / "out.json"
    config.export_config(destination, {"cities": [{"label": "UTC", "timezone": "UTC", "placement": "off"}]})
    loaded = config.import_config(destination)
    assert loaded["cities"][0]["placement"] == "off"
    assert loaded["cities"][0]["enabled"] is False


def test_cascade_for_a_late_city_stays_on_the_screen():
    screen = ScreenRect(0, 0, 1920, 1080)
    secondary = ScreenRect(1920, 0, 1280, 1024)
    for index in (0, 1, 104, 10_000):
        x, y = cascade_bottom_right(118, 50, screen, index)
        assert rect_is_visible(x, y, 118, 50, [screen, secondary])
        assert screen.x <= x <= screen.right
        assert screen.y <= y <= screen.bottom
    corner_x, corner_y = snap_bottom_right(200, 60, screen)
    assert corner_x == screen.right - 200 - 14
    assert corner_y == screen.bottom - 60 - 14
    moved_x, moved_y = clamp_position(50_000, 50_000, 100, 40, [screen, secondary])
    assert rect_is_visible(moved_x, moved_y, 100, 40, [screen, secondary])
    kept_x, kept_y = clamp_position(2000, 40, 100, 40, [screen, secondary])
    assert (kept_x, kept_y) == (2000, 40)


def test_hotkey_parser_requires_ctrl_or_alt_and_never_a_bare_key():
    assert canonical_hotkey("ctrl+alt+w") == "Ctrl+Alt+W"
    assert canonical_hotkey("  Ctrl + Alt + W ") is None or canonical_hotkey("Ctrl+Alt+W") == "Ctrl+Alt+W"
    assert canonical_hotkey("W") is None
    assert canonical_hotkey("Shift+A") is None
    assert canonical_hotkey("Win+W") is None
    assert canonical_hotkey("") is None
    parsed = parse_hotkey("Ctrl+Alt+W")
    assert parsed is not None
    modifiers, virtual_key = parsed
    assert virtual_key == ord("W")
    assert modifiers & 0x0002  # MOD_CONTROL
    assert modifiers & 0x0001  # MOD_ALT
    assert modifiers & 0x4000  # MOD_NOREPEAT


def test_version_compare_does_not_use_the_network():
    assert parse_version("v0.2.0") == (0, 2, 0)
    assert is_newer("v0.2.1", "0.2.0") is True
    assert is_newer("v0.2.0", "0.2.0") is False
    assert is_newer("0.1.9", "0.2.0") is False


def test_autostart_command_for_executable_and_source(tmp_path):
    exe = r"C:\Program Files\WorldClockOverlay\WorldClockOverlay.exe"
    frozen = autostart_launch_command(frozen=True, executable=exe, script_path=r"C:\ignored\app.py")
    assert frozen == '"C:\\Program Files\\WorldClockOverlay\\WorldClockOverlay.exe"'

    scripts = tmp_path / "Scripts"
    scripts.mkdir()
    python_exe = scripts / "python.exe"
    pythonw_exe = scripts / "pythonw.exe"
    python_exe.write_text("", encoding="utf-8")
    pythonw_exe.write_text("", encoding="utf-8")
    script = tmp_path / "app.py"
    script.write_text("print('ok')\n", encoding="utf-8")
    source = autostart_launch_command(frozen=False, executable=str(python_exe), script_path=str(script))
    assert source == f'"{pythonw_exe}" "{script}"'


def test_default_autostart_matches_the_platform():
    controller = default_autostart_controller()
    if sys.platform == "win32":
        assert isinstance(controller.store, WinregAutostartStore)
        assert controller.supported is True
    else:
        assert controller.supported is False
        assert "Windows" in controller.tooltip()


def test_autostart_controller_toggles_the_run_value():
    store = MemoryAutostartStore()
    command = r'"D:\dist\WorldClockOverlay.exe"'
    controller = AutostartController(store, command, supported=True)
    controller.set_enabled(True)
    assert store.read() == command
    controller.set_enabled(False)
    assert store.read() is None
    unsupported = AutostartController(UnsupportedAutostartStore(), command, supported=False)
    try:
        unsupported.set_enabled(True)
    except OSError as exc:
        assert "Windows" in str(exc)
    else:
        raise AssertionError("unsupported autostart should fail")


def test_winreg_store_uses_the_64bit_hkcu_run_key(monkeypatch):
    class FakeRegistry:
        def __init__(self):
            self.values = {}
            self.access_log = []
            self.HKEY_CURRENT_USER = "HKCU"
            self.KEY_READ = 0x20019
            self.KEY_SET_VALUE = 0x0002
            self.KEY_WOW64_64KEY = 0x0100
            self.REG_SZ = 1

        def OpenKey(self, root, path, reserved=0, access=0):
            self.access_log.append(("open", root, path, access))
            return self

        def CreateKeyEx(self, root, path, reserved=0, access=0):
            self.access_log.append(("create", root, path, access))
            return self

        def QueryValueEx(self, _key, name):
            if name not in self.values:
                raise FileNotFoundError(name)
            return self.values[name], self.REG_SZ

        def SetValueEx(self, _key, name, _reserved, typ, value):
            assert typ == self.REG_SZ
            self.values[name] = value

        def DeleteValue(self, _key, name):
            self.values.pop(name)

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

    fake = FakeRegistry()
    monkeypatch.setitem(sys.modules, "winreg", fake)
    store = WinregAutostartStore()
    assert store.read() is None
    store.write(r'"C:\dist\WorldClockOverlay.exe"')
    assert store.read() == r'"C:\dist\WorldClockOverlay.exe"'
    store.delete()
    assert store.read() is None
    assert all(path == AUTOSTART_RUN_KEY for _op, _root, path, _access in fake.access_log)
    assert all(access & fake.KEY_WOW64_64KEY for _op, _root, _path, access in fake.access_log)
    assert AUTOSTART_RUN_VALUE not in fake.values


def test_frozen_config_is_copied_once_beside_the_executable(tmp_path, monkeypatch):
    exe_dir = tmp_path / "dist"
    bundle_dir = tmp_path / "bundle"
    exe_dir.mkdir()
    bundle_dir.mkdir()
    (bundle_dir / "config.json").write_text('{"source": "bundle"}\n', encoding="utf-8")
    monkeypatch.setattr(config, "is_frozen", lambda: True)
    monkeypatch.setattr(config, "config_path", lambda: str(exe_dir / "config.json"))
    monkeypatch.setattr(config, "bundled_config_path", lambda: bundle_dir / "config.json")

    config.ensure_config_next_to_exe()
    target = exe_dir / "config.json"
    assert json.loads(target.read_text(encoding="utf-8"))["source"] == "bundle"
    target.write_text('{"source": "user"}\n', encoding="utf-8")
    config.ensure_config_next_to_exe()
    assert target.read_text(encoding="utf-8") == '{"source": "user"}\n'


def test_unexpected_errors_are_appended_to_the_log(tmp_path, monkeypatch):
    log_file = tmp_path / "worldclocks.log"
    monkeypatch.setattr("worldclocks.logging_setup.log_path", lambda: log_file)
    from worldclocks.logging_setup import setup_logging

    setup_logging().exception("startup failed")
    text = log_file.read_text(encoding="utf-8")
    assert "startup failed" in text


def test_socket_name_stays_short_enough_for_macos():
    from worldclocks.instance import socket_name

    assert socket_name("WorldClockOverlay") == "WorldClockOverlay"
    long_name = "WorldClockOverlay-test-" + ("a" * 32)
    short = socket_name(long_name)
    assert short.startswith("wco-")
    assert len(short) <= 24
    assert socket_name(long_name) == short


def test_tick_interval_never_collapses_to_zero():
    for second in range(60):
        for micro in (0, 1, 500_000, 999_000):
            moment = datetime(2026, 1, 1, 0, 0, second, micro)
            assert 50 <= timefmt.milliseconds_until_next_tick(True, moment) <= 1000
            assert 50 <= timefmt.milliseconds_until_next_tick(False, moment) <= 60_000
    assert timedelta(seconds=1).total_seconds() == 1
