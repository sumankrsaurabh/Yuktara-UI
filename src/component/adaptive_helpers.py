"""Pure window-size classification shared by adaptive component layouts."""
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class WindowAdaptiveInfo:
    width: float
    height: float
    pixel_width: int
    pixel_height: int
    scale_x: float
    scale_y: float
    width_class: str
    height_class: str


def compute_window_adaptive_info(width, height, *, pixel_width=None, pixel_height=None,
                                 scale_x=1.0, scale_y=1.0):
    width = float(width)
    height = float(height)
    width_class = "compact" if width < 600 else "medium" if width < 840 else "expanded"
    height_class = "compact" if height < 480 else "medium" if height < 900 else "expanded"
    return WindowAdaptiveInfo(width, height, int(pixel_width or round(width * scale_x)),
                              int(pixel_height or round(height * scale_y)),
                              float(scale_x), float(scale_y), width_class, height_class)


__all__ = ["WindowAdaptiveInfo", "compute_window_adaptive_info"]
