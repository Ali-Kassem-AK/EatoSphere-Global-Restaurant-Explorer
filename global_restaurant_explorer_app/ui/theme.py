"""EatoSphere Field Guide design tokens (Python constants matching ui/tokens.css).

No hex values may appear in any other Python module.
"""

from pathlib import Path

COLORS = {
    "paper": "#F5EFE3",
    "sheet": "#FFFCF5",
    "sand": "#EBE2D0",
    "rule": "#D9CEB9",
    "control_border": "#8C8172",
    "ink": "#221C17",
    "ink_2": "#5E554B",
    "pomegranate": "#A8351F",
    "pomegranate_dark": "#8A2A18",
    "olive": "#2E5240",
    "sea": "#1D5A70",
    "saffron": "#E5A11C",
    "ochre": "#7A5200",
    "fig": "#6B2D50",
}

FONTS = {
    "serif": "'Young Serif', Georgia, serif",
    "sans": "'IBM Plex Sans', system-ui, sans-serif",
}

SPACE = {
    "1": 4,
    "2": 8,
    "3": 12,
    "4": 16,
    "6": 24,
    "8": 32,
    "12": 48,
    "16": 64,
}

RADIUS = {
    "control": 4,
    "card": 8,
}

LIMITS = {
    "favorites": 30,
    "compare_list": 4,
    "journey_stops": 8,
    "map_markers": 1500,
}

MAP_STYLE = "carto-positron"
MAP_HEIGHT_DESKTOP = 640
MAP_HEIGHT_MOBILE = 420

TOKENS_CSS_PATH = Path(__file__).parent / "tokens.css"


def rating_band_color(rating: float | None) -> str:
    """Return the token hex colour for a rating value."""
    if rating is None or rating <= 0:
        return COLORS["control_border"]
    if rating >= 4.0:
        return COLORS["olive"]
    if rating >= 3.0:
        return COLORS["ochre"]
    return COLORS["ink_2"]


def rating_band_css_class(rating: float | None) -> str:
    """Return the CSS modifier class for a rating numeral."""
    if rating is None or rating <= 0:
        return "fg-rating--unrated"
    if rating >= 4.0:
        return "fg-rating--high"
    if rating >= 3.0:
        return "fg-rating--mid"
    return "fg-rating--low"


def load_tokens_css() -> str:
    """Read ui/tokens.css as a string for injection."""
    return TOKENS_CSS_PATH.read_text(encoding="utf-8")
