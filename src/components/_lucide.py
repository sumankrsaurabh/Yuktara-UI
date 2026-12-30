"""Crisp, cached vector icon nodes with optically centered artwork."""
from __future__ import annotations

from enum import Enum
from functools import lru_cache
from importlib.resources import files

from layout import LayoutNode, Size

_SUPPORTED = frozenset({
    "activity", "arrow-left", "bell", "calendar-days", "check", "chevron-down", "cloud",
    "cloud-rain", "cloud-sun",
    "chevron-left", "chevron-right", "chevron-up", "circle", "circle-check",
    "circle-x", "ellipsis", "file-text", "folder", "house", "info", "layout-grid",
    "eye", "eye-off", "menu", "minus", "plus", "refresh-cw", "save", "search",
    "settings", "sun", "trash", "triangle-alert", "x", "play",
})


class IconName(str, Enum):
    ACTIVITY = "activity"
    ARROW_LEFT = "arrow-left"
    BELL = "bell"
    CALENDAR_DAYS = "calendar-days"
    CHECK = "check"
    CHEVRON_DOWN = "chevron-down"
    CLOUD = "cloud"
    CLOUD_RAIN = "cloud-rain"
    CLOUD_SUN = "cloud-sun"
    CHEVRON_LEFT = "chevron-left"
    CHEVRON_RIGHT = "chevron-right"
    CHEVRON_UP = "chevron-up"
    CIRCLE = "circle"
    CIRCLE_CHECK = "circle-check"
    CIRCLE_X = "circle-x"
    ELLIPSIS = "ellipsis"
    FILE_TEXT = "file-text"
    FOLDER = "folder"
    HOUSE = "house"
    INFO = "info"
    LAYOUT_GRID = "layout-grid"
    EYE = "eye"
    EYE_OFF = "eye-off"
    MENU = "menu"
    MINUS = "minus"
    PLUS = "plus"
    REFRESH_CW = "refresh-cw"
    SAVE = "save"
    SEARCH = "search"
    SETTINGS = "settings"
    SUN = "sun"
    TRASH = "trash"
    TRIANGLE_ALERT = "triangle-alert"
    X = "x"
    PLAY = "play"


class _DefaultIcons:
    Activity = IconName.ACTIVITY
    ArrowLeft = IconName.ARROW_LEFT
    Bell = IconName.BELL
    CalendarDays = IconName.CALENDAR_DAYS
    Check = IconName.CHECK
    ChevronDown = IconName.CHEVRON_DOWN
    ChevronLeft = IconName.CHEVRON_LEFT
    ChevronRight = IconName.CHEVRON_RIGHT
    ChevronUp = IconName.CHEVRON_UP
    Circle = IconName.CIRCLE
    CircleCheck = IconName.CIRCLE_CHECK
    CircleX = IconName.CIRCLE_X
    Cloud = IconName.CLOUD
    CloudRain = IconName.CLOUD_RAIN
    CloudSun = IconName.CLOUD_SUN
    Ellipsis = IconName.ELLIPSIS
    Eye = IconName.EYE
    EyeOff = IconName.EYE_OFF
    FileText = IconName.FILE_TEXT
    Folder = IconName.FOLDER
    Home = IconName.HOUSE
    Info = IconName.INFO
    LayoutGrid = IconName.LAYOUT_GRID
    Menu = IconName.MENU
    Minus = IconName.MINUS
    More = IconName.ELLIPSIS
    Play = IconName.PLAY
    Plus = IconName.PLUS
    Refresh = IconName.REFRESH_CW
    Save = IconName.SAVE
    Search = IconName.SEARCH
    Settings = IconName.SETTINGS
    Sun = IconName.SUN
    Trash = IconName.TRASH
    Warning = IconName.TRIANGLE_ALERT
    Close = IconName.X


class Icons:
    """Typed handles for the bundled vector icon catalog."""

    Default = _DefaultIcons()


def canonical_icon_name(name: str) -> str:
    if isinstance(name, IconName):
        return name.value
    if not isinstance(name, str) or not name.strip():
        raise ValueError("icon name must be a non-empty string")
    canonical = name.strip().lower()
    if canonical not in _SUPPORTED:
        raise ValueError(f"unsupported icon name: {name!r}")
    return canonical


@lru_cache(maxsize=64)
def lucide_svg(name: str) -> str:
    canonical = canonical_icon_name(name)
    return files("assets").joinpath("icons", "lucide", f"{canonical}.svg").read_text(encoding="utf-8")


def paint_lucide_icon(renderer, name: str, bounds, color: int, size: float | None = None) -> None:
    svg = lucide_svg(name)
    requested = min(bounds.width, bounds.height) if size is None else size
    # Lucide assets use a 24-unit viewBox. Centering the coordinate frame keeps
    # consistent optical sizing while the painter preserves vector resolution.
    rect_size = min(requested, bounds.width, bounds.height)
    x = bounds.x + (bounds.width - rect_size) / 2
    y = bounds.y + (bounds.height - rect_size) / 2
    scale = getattr(getattr(renderer, "size", None), "content_scale", 1.0)
    try:
        scale = max(1.0, float(scale))
    except (TypeError, ValueError):
        scale = 1.0
    x = round(x * scale * 2) / (scale * 2)
    y = round(y * scale * 2) / (scale * 2)
    renderer.draw_svg(svg, x, y, rect_size, rect_size, color=color)


def lucide_icon_node(name: str, size: float, color: int) -> LayoutNode:
    canonical = canonical_icon_name(name)
    node = LayoutNode.box(width=size, height=size, intrinsic_size=Size(size, size))
    node.paint_callback = lambda renderer, target: paint_lucide_icon(
        renderer, canonical, target.bounds, target.text_color, size
    )
    node.text_color = color
    return node


__all__ = [
    "IconName",
    "Icons",
    "canonical_icon_name",
    "lucide_icon_node",
    "lucide_svg",
    "paint_lucide_icon",
]
