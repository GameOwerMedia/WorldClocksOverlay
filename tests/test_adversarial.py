"""Inputs the normal suite does not construct."""

import json
from pathlib import Path

import pytest

from worldclocks import config
from worldclocks.cities import city_matches_query


def _use(monkeypatch, path: Path) -> None:
    monkeypatch.setattr(config, "config_path", lambda: str(path))


def test_crlf_file_loads(tmp_path, monkeypatch):
    path = tmp_path / "config.json"
    path.write_bytes(b'{\r\n  "cities": [{"label": "Oslo", "timezone": "Europe/Oslo", "placement": "line"}]\r\n}\r\n')
    _use(monkeypatch, path)
    loaded = config.load_config()
    assert loaded["cities"][0]["label"] == "Oslo"
    assert loaded["cities"][0]["placement"] == "line"


def test_empty_file_is_backed_up(tmp_path, monkeypatch):
    path = tmp_path / "config.json"
    path.write_bytes(b"")
    _use(monkeypatch, path)
    loaded = config.load_user_config()
    assert loaded.backup_path is not None
    assert Path(loaded.backup_path).read_bytes() == b""
    assert loaded.config["cities"]


def test_non_finite_numbers_fall_back_to_defaults():
    loaded = config.normalize_config({"window": {"opacity": float("nan"), "scale": float("inf"), "width": True}})
    assert loaded["window"]["opacity"] == 0.82
    assert loaded["window"]["scale"] == 1.0
    assert loaded["window"]["width"] == config.DEFAULT_WINDOW_WIDTH


def test_negative_scale_and_coordinates_are_clamped():
    loaded = config.normalize_config({"window": {"scale": -4, "x": -10**9, "y": 10**9}})
    assert loaded["window"]["scale"] == config.MIN_WINDOW_SCALE
    assert loaded["window"]["x"] == -100_000
    assert loaded["window"]["y"] == 100_000


def test_city_list_is_capped_and_non_objects_are_dropped():
    mixed = config.normalize_config(
        {
            "cities": [None, "nope", {"label": "UTC", "timezone": "UTC", "placement": "off"}],
            "window": "nope",
            "display": [],
        }
    )
    assert len(mixed["cities"]) == 1
    assert mixed["window"]["opacity"] == 0.82
    assert mixed["display"]["theme"] == "black"

    many = [{"label": str(index), "timezone": "UTC", "placement": "off"} for index in range(1005)]
    capped = config.normalize_config({"cities": many})
    assert len(capped["cities"]) == config._MAX_CITIES


def test_unicode_label_round_trips_and_matches(tmp_path, monkeypatch):
    path = tmp_path / "strefa-żółć" / "config.json"
    path.parent.mkdir()
    payload = {
        "cities": [
            {
                "label": "São Paulo",
                "custom_label": "Sampa",
                "timezone": "America/Sao_Paulo",
                "placement": "off",
            }
        ]
    }
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    _use(monkeypatch, path)
    loaded = config.load_config()
    city = loaded["cities"][0]
    assert city["label"] == "São Paulo"
    assert city["custom_label"] == "Sampa"
    assert city["enabled"] is False
    assert city_matches_query(city, "sao")
    assert city_matches_query(city, "sampa")


def test_symlink_to_a_valid_file_is_read(tmp_path, monkeypatch):
    real = tmp_path / "real.json"
    real.write_text(
        json.dumps({"cities": [{"label": "UTC", "timezone": "UTC", "placement": "off"}]}),
        encoding="utf-8",
    )
    link = tmp_path / "config.json"
    try:
        link.symlink_to(real)
    except OSError:
        pytest.skip("this filesystem does not create symlinks")
    _use(monkeypatch, link)
    assert config.load_config()["cities"][0]["timezone"] == "UTC"


def test_directory_where_the_config_should_be_does_not_raise_out(tmp_path, monkeypatch):
    path = tmp_path / "config.json"
    path.mkdir()
    _use(monkeypatch, path)
    loaded = config.load_user_config()
    assert loaded.message
    assert loaded.config["cities"]
