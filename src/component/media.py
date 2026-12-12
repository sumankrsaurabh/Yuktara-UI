"""Image, avatar, and media presentation components."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Sequence

from core.design_rules import inner_radius
from layout import Alignment, Insets, LayoutNode, MainAxisAlignment
from ._base import Component, _row
from ._catalog import component_type
from .display import AsyncImage, Avatar, AvatarGroup, Image, Text


@dataclass
class Thumbnail(Component):
    source: Any = None
    size: float = 56
    alt: str = "Thumbnail"
    title: str | None = None

    def build(self):
        return Image(
            source=self.source,
            width=self.size,
            height=self.size,
            alt=self.title or self.alt,
            radius=self.theme.radius_medium,
            border=True,
            theme=self.theme,
            key=self.key,
        ).build()


@dataclass
class CoverImage(Component):
    source: Any = None
    width: float = 280
    height: float = 132
    alt: str = "Cover"
    title: str | None = None

    def build(self):
        return Image(
            source=self.source,
            width=self.width,
            height=self.height,
            alt=self.title or self.alt,
            radius=self.theme.radius_large,
            elevation=1,
            theme=self.theme,
            key=self.key,
        ).build()


@dataclass
class ImageViewer(Component):
    source: Any = None
    title: str | None = "Preview"
    width: float = 260
    height: float = 150

    def build(self):
        t = self.theme
        pad = t.space_2
        outer_r = t.radius_large
        img_r = inner_radius(outer_r, pad, minimum=t.radius_xs if hasattr(t, "radius_xs") else 4.0)
        img = Image(
            source=self.source,
            width=self.width,
            height=self.height,
            alt=self.title or "Image",
            radius=img_r,
            theme=t,
        ).build()
        items = [img]
        if self.title:
            items.append(Text(self.title, role="caption", color=t.muted, theme=t).build())
        node = LayoutNode.column(
            *items, spacing=t.space_2, padding=Insets.all(pad),
            background=t.surface, border_color=t.outline_variant, border_width=1,
            radius=outer_r, key=self.key, accessibility_role="group",
            accessibility_label=self.title or "Image viewer",
        )
        node.shadow_elevation = 1
        return self.apply_modifier(node)


@dataclass
class AudioPlayer(Component):
    title: str = "Midnight City"
    artist: str = "Spatial Audio · Lossless"
    duration_seconds: int = 222
    progress: float = 42.0
    playing: bool = False
    glass: bool = True
    on_toggle: Callable[[bool], None] | None = None
    on_seek: Callable[[float], None] | None = None

    def build(self):
        t = self.theme
        from .button import IconButton
        from .selection import Slider

        def _fmt(sec: float) -> str:
            s = max(0, int(round(sec)))
            return f"{s // 60}:{s % 60:02d}"

        cur_sec = (self.progress / 100.0) * self.duration_seconds
        time_lbl = Text(f"{_fmt(cur_sec)} / {_fmt(self.duration_seconds)}", role="caption", color=t.muted, wrap=False, theme=t).build()
        art_r = inner_radius(t.radius_large, t.space_3, minimum=t.radius_small)
        cover = Image(width=48, height=48, alt=self.title, radius=art_r, theme=t).build()

        play_btn = IconButton(
            "circle" if self.playing else "activity",
            "Pause" if self.playing else "Play",
            variant="filled",
            size="small",
            shape="circular",
            theme=t,
        )
        btn_node = play_btn.build()

        def _toggle(_e=None):
            self.playing = not self.playing
            play_btn.icon = "circle" if self.playing else "activity"
            btn_node.accessibility_label = "Pause" if self.playing else "Play"
            if self.on_toggle:
                self.on_toggle(self.playing)

        btn_node.on_click = _toggle

        def _seek(val: float):
            self.progress = val
            new_sec = (val / 100.0) * self.duration_seconds
            time_lbl.text = f"{_fmt(new_sec)} / {_fmt(self.duration_seconds)}"
            if self.on_seek:
                self.on_seek(val)

        scrubber = Slider(value=self.progress, minimum=0, maximum=100, width=220, on_change=_seek, theme=t).build()
        top = _row(
            cover,
            LayoutNode.column(
                Text(self.title, role="label", weight="semibold", wrap=False, theme=t).build(),
                Text(self.artist, role="caption", color=t.muted, wrap=False, theme=t).build(),
                spacing=2, weight=1,
            ),
            btn_node,
            spacing=t.space_3,
        )
        bottom = _row(scrubber, time_lbl, spacing=t.space_2, cross_align=Alignment.CENTER)
        card = LayoutNode.column(
            top,
            bottom,
            spacing=t.space_2,
            width=320,
            padding=Insets.all(t.space_3),
            background=t.glass_surface if self.glass else t.surface,
            border_color=t.glass_border if self.glass else t.outline_variant,
            border_width=1,
            radius=t.radius_large,
            key=self.key,
            accessibility_role="group",
            accessibility_label=f"Audio player: {self.title}",
        )
        if self.glass:
            card.backdrop_blur = 18.0
        card.shadow_elevation = 2
        return self.apply_modifier(card)


@dataclass
class Carousel(Component):
    items: Sequence[tuple[str, str]] = (
        ("Liquid Glass", "Two-pass blur + Fresnel rim"),
        ("60% Squircle", "Continuous corner geometry"),
        ("Spring Motion", "Critically damped physics"),
    )
    active_index: int = 0
    width: float = 320
    on_change: Callable[[int], None] | None = None

    def build(self):
        t = self.theme
        from .button import IconButton
        slides = tuple(self.items) or (("Slide 1", "Preview"),)
        self.active_index = max(0, min(self.active_index, len(slides) - 1))
        title_node = Text(slides[self.active_index][0], role="title-medium", weight="semibold", wrap=False, theme=t).build()
        sub_node = Text(slides[self.active_index][1], role="caption", color=t.muted, wrap=False, theme=t).build()

        dots = [
            LayoutNode.box(
                width=16 if i == self.active_index else 6,
                height=6,
                radius=3,
                background=t.primary if i == self.active_index else t.outline_variant,
            )
            for i in range(len(slides))
        ]

        def _go(delta: int):
            self.active_index = (self.active_index + delta) % len(slides)
            title_node.text, sub_node.text = slides[self.active_index]
            for i, d in enumerate(dots):
                active = i == self.active_index
                d.width = 16 if active else 6
                d.background = t.primary if active else t.outline_variant
            if self.on_change:
                self.on_change(self.active_index)

        prev_btn = IconButton("chevron-left", "Previous slide", variant="tonal", size="small", shape="circular", on_click=lambda _e=None: _go(-1), theme=t).build()
        next_btn = IconButton("chevron-right", "Next slide", variant="tonal", size="small", shape="circular", on_click=lambda _e=None: _go(1), theme=t).build()

        stage = LayoutNode.column(
            title_node,
            sub_node,
            spacing=4,
            weight=1,
            padding=Insets.symmetric(horizontal=t.space_2, vertical=t.space_2),
        )
        controls = _row(prev_btn, stage, next_btn, spacing=t.space_2, cross_align=Alignment.CENTER)
        dot_row = LayoutNode.row(*dots, spacing=6, main_align=MainAxisAlignment.CENTER)
        card = LayoutNode.column(
            controls,
            dot_row,
            spacing=t.space_2,
            width=self.width,
            padding=Insets.all(t.space_3),
            background=t.surface,
            border_color=t.outline_variant,
            border_width=1,
            radius=t.radius_large,
            key=self.key,
            accessibility_role="group",
            accessibility_label="Carousel",
        )
        card.shadow_elevation = 1
        return self.apply_modifier(card)


AvatarBadge = component_type("AvatarBadge", "badge")
ImageGallery = component_type("ImageGallery", "row")
ImageCarousel = component_type("ImageCarousel", "row")
VideoPlayer = component_type("VideoPlayer", "media")
MediaControls = component_type("MediaControls", "toolbar")
QRCode = component_type("QRCode", "image")
Barcode = component_type("Barcode", "image")
MapView = component_type("MapView", "surface")

__all__ = ["AsyncImage", "AudioPlayer", "Avatar", "AvatarBadge", "AvatarGroup", "Barcode", "Carousel", "CoverImage", "Image", "ImageCarousel", "ImageGallery", "ImageViewer", "MapView", "MediaControls", "QRCode", "Thumbnail", "VideoPlayer"]
