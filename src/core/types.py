"""Drawing values in logical units. Colors use packed ARGB."""
from dataclasses import dataclass, field
from layout.geometry import Rect as Rect
from .typography import FontConfig

Color = int


@dataclass(frozen=True, slots=True)
class Stroke:
    color: Color
    width: float = 1.0


@dataclass(frozen=True, slots=True)
class TextStyle:
    color: Color = 0xff000000
    font: FontConfig = field(default_factory=FontConfig)


@dataclass(frozen=True, slots=True)
class SafeArea:
    left: float = 0
    top: float = 0
    right: float = 0
    bottom: float = 0
