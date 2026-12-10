"""City identity, search, and the default clock."""

from __future__ import annotations

import unicodedata
from datetime import datetime

# Names that do not appear in the English label or the IANA id.
_ALIASES: dict[str, tuple[str, ...]] = {
    "Asia/Tokyo": ("東京", "Tokio"),
    "Asia/Seoul": ("서울", "Seul"),
    "Asia/Shanghai": ("上海", "Pekin"),
    "Asia/Hong_Kong": ("香港",),
    "Asia/Taipei": ("台北", "Tajpej"),
    "Asia/Manila": ("Maynila",),
    "Asia/Singapore": ("Singapur",),
    "Asia/Bangkok": ("กรุงเทพ",),
    "Asia/Jakarta": ("Dżakarta",),
    "Asia/Kolkata": ("दिल्ली",),
    "Asia/Kathmandu": ("काठमाडौं",),
    "Asia/Tehran": ("تهران", "Teheran"),
    "Asia/Dubai": ("دبي",),
    "Asia/Jerusalem": ("ירושלים", "Jerozolima"),
    "Europe/Istanbul": ("İstanbul", "Stambuł"),
    "Africa/Cairo": ("القاهرة", "Kair"),
    "Atlantic/Reykjavik": ("Reykjavík",),
    "Europe/Dublin": ("Baile Átha Cliath",),
    "Europe/London": ("Londyn",),
    "Europe/Lisbon": ("Lisboa", "Lizbona"),
    "Europe/Madrid": ("Madryt",),
    "Europe/Paris": ("Paryż",),
    "Europe/Brussels": ("Bruxelles", "Bruksela"),
    "Europe/Berlin": ("Berlino",),
    "Europe/Copenhagen": ("København", "Kopenhaga"),
    "Europe/Stockholm": ("Sztokholm",),
    "Europe/Rome": ("Roma", "Rzym"),
    "Europe/Prague": ("Praha", "Praga"),
    "Europe/Vienna": ("Wien", "Wiedeń"),
    "Europe/Warsaw": ("Warszawa",),
    "Europe/Budapest": ("Budapeszt",),
    "Europe/Athens": ("Αθήνα", "Ateny"),
    "Europe/Bucharest": ("București", "Bukareszt"),
    "Europe/Kyiv": ("Київ", "Kijów", "Kiev"),
    "Europe/Moscow": ("Москва", "Moskwa"),
    "America/New_York": ("Nowy Jork", "NYC"),
    "America/Mexico_City": ("Ciudad de México", "Meksyk"),
    "America/Sao_Paulo": ("São Paulo", "Sao Paulo"),
    "America/Argentina/Buenos_Aires": ("Baires",),
    "America/Bogota": ("Bogotá",),
    "Pacific/Auckland": ("Aotearoa",),
    "Pacific/Fiji": ("Fidżi",),
    "Pacific/Chatham": ("Wyspy Chatham",),
}

_EXTRA_FOLDS = str.maketrans(
    {
        "ł": "l",
        "Ł": "L",
        "ø": "o",
        "Ø": "O",
        "đ": "d",
        "Đ": "D",
        "æ": "ae",
        "Æ": "AE",
        "œ": "oe",
        "Œ": "OE",
        "þ": "th",
        "Þ": "TH",
        "ß": "ss",
    }
)


def fold_text(value: str) -> str:
    """Case-fold and strip diacritics so ``sao`` matches ``São``."""
    translated = value.translate(_EXTRA_FOLDS)
    decomposed = unicodedata.normalize("NFKD", translated)
    stripped = "".join(character for character in decomposed if not unicodedata.combining(character))
    return stripped.casefold()


def city_key(city: dict) -> str:
    return f"{city.get('label', '')}|{city.get('timezone', '')}"


def display_label(city: dict) -> str:
    custom = city.get("custom_label")
    if isinstance(custom, str) and custom.strip():
        return custom.strip()
    label = city.get("label")
    if isinstance(label, str) and label.strip():
        return label.strip()
    return "Clock"


def city_matches_query(city: dict, query: str) -> bool:
    text = fold_text(query.strip())
    if not text:
        return True
    timezone_name = str(city.get("timezone", ""))
    parts = [
        str(city.get("label", "")),
        str(city.get("custom_label", "")),
        timezone_name,
        timezone_name.replace("_", " "),
        " ".join(_ALIASES.get(timezone_name, ())),
    ]
    haystack = fold_text(" ".join(part for part in parts if part))
    return text in haystack


def local_timezone_key() -> str | None:
    try:
        return getattr(datetime.now().astimezone().tzinfo, "key", None)
    except (OSError, ValueError, OverflowError):
        return None


def choose_default_city(cities: list[dict]) -> dict | None:
    if not cities:
        return None
    local_tz = local_timezone_key()
    if local_tz:
        for city in cities:
            if city.get("timezone") == local_tz:
                return city
    for fallback_tz in ("Europe/Warsaw", "Europe/London", "America/New_York", "Asia/Tokyo"):
        for city in cities:
            if city.get("timezone") == fallback_tz:
                return city
    return cities[0]


def sort_cities(cities: list[dict]) -> list[dict]:
    return sorted(enumerate(cities), key=lambda item: (int(item[1].get("order", item[0])), item[0]))


def ordered_cities(cities: list[dict]) -> list[dict]:
    return [city for _index, city in sort_cities(cities)]


def shifted_keys(keys: list[str], key: str, steps: int) -> list[str]:
    if key not in keys or steps == 0:
        return list(keys)
    updated = list(keys)
    index = updated.index(key)
    target = max(0, min(len(updated) - 1, index + steps))
    if target == index:
        return updated
    moved = updated.pop(index)
    updated.insert(target, moved)
    return updated


def apply_line_sequence(cities: list[dict], keys_in_order: list[str]) -> None:
    """Keep non-line clocks where they are and rewrite ``order`` for the strip."""
    ranked = ordered_cities(cities)
    wanted = set(keys_in_order)
    by_key = {city_key(city): city for city in ranked}
    replacement = [by_key[key] for key in keys_in_order if key in by_key]
    positions = [index for index, city in enumerate(ranked) if city_key(city) in wanted]
    for position, city in zip(positions, replacement, strict=False):
        ranked[position] = city
    for index, city in enumerate(ranked):
        city["order"] = index
