"""Device-independent events. Pointer positions and deltas are in dp."""
from dataclasses import dataclass
from typing import Literal, Union


@dataclass(frozen=True, slots=True)
class PointerEvent:
    kind: Literal["down", "move", "up", "cancel", "wheel"]
    pointer_id: int
    x: float
    y: float
    dx: float = 0
    dy: float = 0
    button: int = 0
    pointer_type: Literal["mouse", "touch", "pen"] = "mouse"


@dataclass(frozen=True, slots=True)
class KeyEvent:
    kind: Literal["down", "up", "text"]
    key: str
    modifiers: int


@dataclass(frozen=True, slots=True)
class ResizeEvent:
    width_dp: float
    height_dp: float
    scale: float


UIEvent = Union[PointerEvent, KeyEvent, ResizeEvent]
