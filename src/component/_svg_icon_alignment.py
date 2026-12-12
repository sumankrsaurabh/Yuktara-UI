"""Measure SVG visible artwork and snap it to the device-pixel grid."""
from __future__ import annotations

from functools import lru_cache
import re
from math import isfinite
from typing import NamedTuple


class Rect(NamedTuple):
    x: float
    y: float
    width: float
    height: float


_VIEWBOX = re.compile(r"\bviewBox\s*=\s*[\"']([^\"']+)[\"']")
_ROOT = re.compile(r"<svg\b[^>]*>", re.I | re.S)
_SIZE = re.compile(r"\s(?:width|height)\s*=\s*(?:\"[^\"]*\"|'[^']*')", re.I)


def view_box(svg: str) -> Rect:
    match = _VIEWBOX.search(svg)
    if not match:
        return Rect(0, 0, 24, 24)
    values = tuple(map(float, re.split(r"[\s,]+", match.group(1).strip())))
    if len(values) != 4 or not all(map(isfinite, values)) or values[2] <= 0 or values[3] <= 0:
        raise ValueError("SVG viewBox must contain finite x, y, width, height values")
    return Rect(*values)


@lru_cache(maxsize=512)
def ink_bounds(svg: str) -> Rect:
    view = view_box(svg)
    root = _ROOT.search(svg)
    if root is None:
        return view
    tag = _SIZE.sub("", root.group())
    source = (svg[:root.start()] + tag + svg[root.end():]).replace("currentColor", "#000000")
    try:
        import skia
        dom = skia.SVGDOM.MakeFromStream(skia.MemoryStream.MakeCopy(source.encode("utf-8")))
        if dom is None:
            return view
        scale = 8
        width, height = max(1, round(view.width * scale)), max(1, round(view.height * scale))
        surface = skia.Surface.MakeRasterN32Premul(width, height)
        if surface is None:
            return view
        dom.setContainerSize(skia.Size.Make(view.width, view.height))
        canvas = surface.getCanvas()
        canvas.scale(scale, scale)
        dom.render(canvas)
        pixels = bytearray(width * height)
        info = skia.ImageInfo.Make(width, height, skia.ColorType.kAlpha_8_ColorType,
                                   skia.AlphaType.kPremul_AlphaType)
        if not surface.makeImageSnapshot().readPixels(info, pixels, width, 0, 0):
            return view
    except Exception:
        return view
    left, top, right, bottom = width, height, -1, -1
    for index, alpha in enumerate(pixels):
        if alpha < 32:
            continue
        x, y = index % width, index // width
        left, top = min(left, x), min(top, y)
        right, bottom = max(right, x), max(bottom, y)
    if right < left:
        return view
    unit = 1 / scale
    return Rect(view.x + left * unit, view.y + top * unit,
                (right - left + 1) * unit, (bottom - top + 1) * unit)


def icon_rect(svg: str, box, size: float, *, pixel_scale: float = 1.0) -> Rect:
    view = view_box(svg)
    ink = ink_bounds(svg)
    scale = size / view.width
    draw_width, draw_height = size, view.height * scale
    center_x = (ink.x + ink.width / 2 - view.x) * scale
    center_y = (ink.y + ink.height / 2 - view.y) * scale
    pixel_scale = pixel_scale if isfinite(pixel_scale) and pixel_scale > 0 else 1.0
    snap = lambda value: round(value * pixel_scale * 2) / (pixel_scale * 2)
    return Rect(snap(box.x + box.width / 2 - center_x),
                snap(box.y + box.height / 2 - center_y),
                draw_width, draw_height)


__all__ = ["Rect", "view_box", "ink_bounds", "icon_rect"]
