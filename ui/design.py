"""Shared visual tokens for QuickTray v1.1."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Palette:
    surface: str
    foreground: str
    muted: str
    border: str
    card: str
    hover: str
    selected: str
    menu: str


LIGHT = Palette(
    surface="#f8f8f9",
    foreground="#22222b",
    muted="#686878",
    border="#c7c9cf",
    card="transparent",
    hover="#e5e7eb",
    selected="#d4dce8",
    menu="#ffffff",
)

DARK = Palette(
    surface="#232427",
    foreground="#f5f5fa",
    muted="#a5a5ad",
    border="#505156",
    card="transparent",
    hover="#37383c",
    selected="#48494d",
    menu="#292a2e",
)


def palette(dark: bool) -> Palette:
    return DARK if dark else LIGHT


class Geometry:
    TRAY_RADIUS = 14
    ORB_SIZE = 50
    ORB_RADIUS = 19.5
    CONTROL_RADIUS = 7
    CARD_RADIUS = 7
    SETTINGS_RADIUS = 8
    SWITCH_RADIUS = 10
    BADGE_RADIUS = 8.5
    COUNTER_RADIUS = 6

    TOOLBAR_HEIGHT = 38
    ACTION_SIZE = 30
    ICON_SIZE = 16
    SMALL_ICON_SIZE = 14

    TOOLBAR_LOGO = 22
    ORB_LOGO = 28

    FILE_CARD_WIDTH = 80
    THUMBNAIL_HEIGHT = 56
    CLIPBOARD_WIDTH = 116
    CLIPBOARD_HEIGHT = 108

    SCROLLBAR_SIZE = 4
    SETTINGS_SIDEBAR = 128
    SETTINGS_ROW_HEIGHT = 54


class Spacing:
    COMPACT = 2
    CONTROL = 4
    THUMBNAIL_LABEL = 6
    CONTENT = 8
    ROW = 12
    SECTION = 16
    GROUP = 20


class Typography:
    FAMILY = "Segoe UI Variable"
    FALLBACK = "Segoe UI"

    HEADING = 18
    NAVIGATION = 12
    LABEL = 12
    BODY = 11
    METADATA = 10
    TOOLTIP = 12

    REGULAR = 400
    MEDIUM = 500
    SEMIBOLD = 600


class Material:
    SURFACE_ALPHA = 204
    EXIT_HOVER = "#d85c65"
    BORDER_WIDTH = 1
    FOCUS_WIDTH = 2
    SEPARATOR_OPACITY = 0.12


class Timing:
    INSTANT = 0
    PRESS = 90
    HOVER = 120
    RELEASE = 140
    EXIT = 160
    LIFT = 180
    STANDARD = 200
    ARRIVAL = 220

    STACK = 300
    ORB_EXPAND = 400
    ORB_COLLAPSE = 300

    TOOLTIP_DELAY = 450
    SCROLLBAR_IDLE = 800
    COPY_HOLD = 1000
    BADGE_COOLDOWN = 500

    FILE_STAGGER = 35
    FILE_STAGGER_CAP = 140
    IMAGE_STAGGER = 25
    IMAGE_STAGGER_CAP = 100


class Easing:
    STANDARD = (0.2, 0.8, 0.2, 1.0)
    ENTRANCE = (0.16, 1.0, 0.3, 1.0)
    EXIT = (0.4, 0.0, 1.0, 1.0)
    SPATIAL = (0.2, 0.85, 0.25, 1.0)
    CONTRACTION = (0.3, 0.7, 0.2, 1.0)
