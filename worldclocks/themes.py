"""Colors and stylesheets for the overlay frames."""

from __future__ import annotations

from worldclocks.config import theme_is_light


def alpha(base_alpha: int, opacity: float) -> int:
    if base_alpha <= 0:
        return 0
    return max(1, min(255, round(base_alpha * opacity)))


def parse_hex(value: str, fallback: tuple[int, int, int]) -> tuple[int, int, int]:
    text = value.strip()
    if len(text) == 7 and text.startswith("#"):
        try:
            number = int(text[1:], 16)
        except ValueError:
            return fallback
        return (number >> 16) & 255, (number >> 8) & 255, number & 255
    return fallback


def root_frame_stylesheet(display_cfg: dict, opacity: float) -> str:
    theme_name = str(display_cfg.get("theme", "black"))
    if theme_name == "custom":
        red, green, blue = parse_hex(str(display_cfg.get("custom_background", "#141414")), (20, 20, 20))
        border = alpha(80, opacity)
        return f"""
            QFrame#rootFrame {{
                background-color: rgba({red}, {green}, {blue}, {alpha(120, opacity)});
                border: 1px solid rgba(255, 255, 255, {border});
                border-radius: 16px;
            }}
        """
    if theme_is_light(theme_name):
        return f"""
            QFrame#rootFrame {{
                background-color: rgba(255, 255, 255, {alpha(105, opacity)});
                border: 1px solid rgba(0, 0, 0, {alpha(35, opacity)});
                border-radius: 16px;
            }}
        """
    return f"""
        QFrame#rootFrame {{
            background-color: rgba(20, 20, 20, {alpha(55, opacity)});
            border: 1px solid rgba(255, 255, 255, {alpha(28, opacity)});
            border-radius: 16px;
        }}
    """


def card_stylesheet(display_cfg: dict, opacity: float) -> str:
    theme_name = str(display_cfg.get("theme", "black"))
    if theme_name == "custom":
        background = parse_hex(str(display_cfg.get("custom_background", "#141414")), (20, 20, 20))
        text = parse_hex(str(display_cfg.get("custom_text", "#FFFFFF")), (255, 255, 255))
        return _card_css(background, text, opacity, translucent=False)
    if theme_is_light(theme_name):
        return _card_css((255, 255, 255), (20, 20, 20), opacity, translucent=True, light=True)
    return _card_css((15, 15, 15), (255, 255, 255), opacity, translucent=True, light=False)


def _card_css(
    background: tuple[int, int, int],
    text: tuple[int, int, int],
    opacity: float,
    translucent: bool,
    light: bool = False,
) -> str:
    if translucent and light:
        bg_alpha = alpha(155, opacity)
        border_alpha = alpha(35, opacity)
        text_alpha = alpha(230, opacity)
        border = (0, 0, 0)
    elif translucent:
        bg_alpha = alpha(95, opacity)
        border_alpha = alpha(35, opacity)
        text_alpha = alpha(255, opacity)
        border = (255, 255, 255)
    else:
        bg_alpha = alpha(180, opacity)
        border_alpha = alpha(90, opacity)
        text_alpha = alpha(255, opacity)
        border = text
    red, green, blue = background
    tr, tg, tb = text
    br, bg, bb = border
    return f"""
        QFrame#timeCard {{
            background-color: rgba({red}, {green}, {blue}, {bg_alpha});
            border: 1px solid rgba({br}, {bg}, {bb}, {border_alpha});
            border-radius: 12px;
        }}
        QLabel {{
            color: rgba({tr}, {tg}, {tb}, {text_alpha});
            background: transparent;
        }}
    """
