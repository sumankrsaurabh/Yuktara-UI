"""Image, avatar, and media presentation components."""
from __future__ import annotations
from core.units import dp
from . import button as _buttons
from ._component_base import LayoutDimension
from compose.modifier import Modifier

from dataclasses import KW_ONLY, dataclass
from typing import Any, Callable, Sequence

from core.design_rules import inner_radius
from layout import Alignment, Insets, LayoutNode, MainAxisAlignment
from ._base import WidgetComponent, _row
from ._catalog import CatalogComponent, component_type
from .display import AsyncImage, Avatar, AvatarGroup, Image, Text, _as_node


@dataclass
class Thumbnail(WidgetComponent):
    source: Any = None
    size: float = 56
    alt: str = "Thumbnail"
    title: str | None = None

    def build(self):
        return Image(
            source=self.source,
            modifier=Modifier().size(dp(self.size), dp(self.size)),
            alt=self.title or self.alt,
            radius=self.theme.radius_medium,
            border=True,
            theme=self.theme,
            key=self.key,
        ).build()


@dataclass
class CoverImage(WidgetComponent):
    source: Any = None
    width = LayoutDimension(280)
    height = LayoutDimension(132)
    alt: str = "Cover"
    title: str | None = None

    def build(self):
        return Image(
            source=self.source,
            modifier=Modifier().size(dp(self.width), dp(self.height)),
            alt=self.title or self.alt,
            radius=self.theme.radius_large,
            elevation=1,
            theme=self.theme,
            key=self.key,
        ).build()


@dataclass
class ImageViewer(WidgetComponent):
    source: Any = None
    title: str | None = "Preview"
    width = LayoutDimension(260)
    height = LayoutDimension(150)

    def build(self):
        t = self.theme
        pad = t.space_2
        outer_r = t.radius_large
        img_r = inner_radius(outer_r, pad, minimum=t.radius_xs if hasattr(t, "radius_xs") else 4.0)
        img = Image(
            source=self.source,
            modifier=Modifier().size(dp(self.width), dp(self.height)),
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
        return node


@dataclass
class AudioPlayer(WidgetComponent):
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
        from .selection import Slider

        def _fmt(sec: float) -> str:
            s = max(0, int(round(sec)))
            return f"{s // 60}:{s % 60:02d}"

        cur_sec = (self.progress / 100.0) * self.duration_seconds
        time_lbl = Text(f"{_fmt(cur_sec)} / {_fmt(self.duration_seconds)}", role="caption", color=t.muted, wrap=False, theme=t).build()
        art_r = inner_radius(t.radius_large, t.space_3, minimum=t.radius_small)
        cover = Image(modifier=Modifier().size(dp(48), dp(48)), alt=self.title, radius=art_r, theme=t).build()

        btn_node = _buttons.IconButton(
            lambda: _toggle(),
            'circle' if self.playing else 'activity',
            content_description='Pause' if self.playing else 'Play',
            colors=_buttons.IconButtonColors(t.primary, t.on_primary),
            theme=t,
        )

        def _toggle(_e=None):
            self.playing = not self.playing
            from ._lucide import lucide_icon_node
            icon = "circle" if self.playing else "activity"
            btn_node.paint_callback = lucide_icon_node(icon, 24, t.on_primary).paint_callback
            btn_node.accessibility_label = "Pause" if self.playing else "Play"
            if self.on_toggle:
                self.on_toggle(self.playing)

        def _seek(val: float):
            self.progress = val
            new_sec = (val / 100.0) * self.duration_seconds
            time_lbl.text = f"{_fmt(new_sec)} / {_fmt(self.duration_seconds)}"
            if self.on_seek:
                self.on_seek(val)

        scrubber = Slider(value=self.progress, minimum=0, maximum=100, modifier=Modifier().width(dp(220)), on_change=_seek, theme=t).build()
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
            card.backdrop_refraction = True
        card.shadow_elevation = 2
        return card


@dataclass
class Carousel(WidgetComponent):
    items: Sequence[tuple[str, str]] = (
        ("Liquid Glass", "Two-pass blur + Fresnel rim"),
        ("60% Squircle", "Continuous corner geometry"),
        ("Spring Motion", "Critically damped physics"),
    )
    _: KW_ONLY
    active_index: int = 0
    width = LayoutDimension(320)
    on_change: Callable[[int], None] | None = None

    def build(self):
        t = self.theme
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
            index = (self.active_index + delta) % len(slides)
            if self._request_change(index):
                return
            self.active_index = index
            title_node.text, sub_node.text = slides[self.active_index]
            for i, d in enumerate(dots):
                active = i == self.active_index
                d.width = 16 if active else 6
                d.background = t.primary if active else t.outline_variant
            if self.on_change:
                self.on_change(self.active_index)

        prev_btn = _buttons.IconButton(
            lambda: _go(-1),
            'chevron-left',
            content_description='Previous slide',
            colors=_buttons.IconButtonColors(t.primary_soft, t.primary),
            theme=t,
        )
        next_btn = _buttons.IconButton(
            lambda: _go(1),
            'chevron-right',
            content_description='Next slide',
            colors=_buttons.IconButtonColors(t.primary_soft, t.primary),
            theme=t,
        )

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
        return card


class ImageGallery(CatalogComponent):
    """Responsive image grid accepting paths, (path, alt) pairs, or nodes."""

    role = "image"

    def build(self):
        from .containers import Grid

        items = getattr(self, "items", None)
        if items is None:
            items = getattr(self, "images", None)
        if items is None:
            items = getattr(self, "children", ())
        item_width = getattr(self, "item_width", 128)
        item_height = getattr(self, "item_height", 96)
        fit = getattr(self, "fit", "cover")
        nodes = []
        for index, item in enumerate(items or ()):
            if isinstance(item, LayoutNode) or callable(getattr(item, "build", None)):
                nodes.append(_as_node(item))
                continue
            if isinstance(item, (tuple, list)):
                source = item[0] if item else None
                alt = str(item[1]) if len(item) > 1 else f"Image {index + 1}"
            else:
                source, alt = item, f"Image {index + 1}"
            nodes.append(Image(source=source, modifier=Modifier().size(dp(item_width), dp(item_height)),
                               fit=fit, alt=alt, theme=self.theme).build())
        title = getattr(self, "title", None)
        grid = Grid(
            children=tuple(nodes), columns=getattr(self, "columns", 3),
            gap=getattr(self, "gap", self.theme.space_2),
            min_column_width=getattr(self, "min_column_width", item_width),
            theme=self.theme,
        ).build()
        if title:
            grid = LayoutNode.column(
                Text(str(title), role="title-small", theme=self.theme).build(),
                grid, spacing=self.theme.space_2,
                accessibility_role="group", accessibility_label=str(title),
            )
        grid.key = self.key
        grid.accessibility_role = "list"
        grid.accessibility_label = str(title or "Image gallery")
        return grid


class ImageCarousel(ImageGallery):
    """Single-image carousel with previous/next controls and position text."""

    def build(self):

        items = getattr(self, "items", None)
        if items is None:
            items = getattr(self, "images", None)
        items = tuple(items or ())
        if not items:
            return super().build()
        active = getattr(self, "active_index", 0)
        if isinstance(active, bool) or not isinstance(active, int):
            raise TypeError("active_index must be an integer")
        active = active % len(items)
        item = items[active]
        if isinstance(item, (tuple, list)):
            source = item[0] if item else None
            alt = str(item[1]) if len(item) > 1 else f"Image {active + 1}"
        else:
            source, alt = item, f"Image {active + 1}"
        image = Image(
            source=source,
            modifier=Modifier().size(dp(getattr(self, "item_width", 320)), dp(getattr(self, "item_height", 200))),
            fit=getattr(self, "fit", "cover"), alt=alt, theme=self.theme,
        ).build()
        position = Text(
            f"{active + 1} / {len(items)}", role="label-small",
            color=self.theme.muted, align="center", theme=self.theme,
        ).build()

        def move(delta):
            self.active_index = (getattr(self, "active_index", active) + delta) % len(items)
            next_item = items[self.active_index]
            if isinstance(next_item, (tuple, list)):
                next_source = next_item[0] if next_item else None
                next_alt = str(next_item[1]) if len(next_item) > 1 else f"Image {self.active_index + 1}"
            else:
                next_source, next_alt = next_item, f"Image {self.active_index + 1}"
            image.image_source = next_source
            image.accessibility_label = next_alt
            image.paint_callback = lambda renderer, target, source=next_source: (
                renderer.draw_image(
                    source, target.bounds.x, target.bounds.y,
                    target.bounds.width, target.bounds.height,
                    fit=getattr(self, "fit", "cover"), radius=target.radius,
                ) if source is not None else None
            )
            position.text = f"{self.active_index + 1} / {len(items)}"
            node.accessibility_value = f"{self.active_index + 1} of {len(items)}"
            callback = getattr(self, "on_change", None)
            if callable(callback):
                callback(self.active_index)

        previous = _buttons.IconButton(
            lambda: move(-1),
            'chevron-left',
            content_description='Previous image',
            colors=_buttons.IconButtonColors(self.theme.primary_soft, self.theme.primary),
            theme=self.theme,
        )
        following = _buttons.IconButton(
            lambda: move(1),
            'chevron-right',
            content_description='Next image',
            colors=_buttons.IconButtonColors(self.theme.primary_soft, self.theme.primary),
            theme=self.theme,
        )
        node = LayoutNode.column(
            _row(previous, image, following, spacing=self.theme.space_2,
                 cross_align=Alignment.CENTER),
            position,
            spacing=self.theme.space_2, key=self.key,
            accessibility_role="group", accessibility_label="Image carousel",
            accessibility_value=f"{active + 1} of {len(items)}",
        )
        return node


class AvatarBadge(CatalogComponent):
    def build(self):
        from .data_display import Badge
        badge = Badge(str(getattr(self, "title", "")), variant=getattr(self, "variant", "primary"),
                      theme=self.theme).build()
        if not hasattr(self, "child"):
            return badge
        badge.position, badge.right, badge.bottom = "absolute", 0, 0
        return LayoutNode.stack(_as_node(self.child), badge, key=self.key)


class MediaControls(CatalogComponent):
    def build(self):
        player = self.player
        def action(label, fn):
            return _buttons.Button(
                lambda: fn(),
                label,
                content_padding=_buttons.PaddingValues.symmetric(horizontal=dp(12), vertical=dp(6)),
                theme=self.theme,
            )
        return _row(action("Play", player.play), action("Pause", player.pause),
                    action("Stop", player.stop), spacing=self.theme.space_1,
                    accessibility_role="toolbar", key=self.key)


class VideoPlayer(CatalogComponent):
    def build(self):
        from compose.media import MediaPlayer
        if getattr(self, "player", None) is None:
            self.player = MediaPlayer(self.source, inline=True)
            self._owned = True
        canvas = LayoutNode.box(width=getattr(self, "width", 480), height=getattr(self, "height", 270),
            paint_callback=lambda renderer, node: self.player.draw(renderer, node.bounds),
            accessibility_label=getattr(self, "title", "Video"))
        return LayoutNode.column(canvas, MediaControls(player=self.player, theme=self.theme).build(), key=self.key)

    def close(self):
        if getattr(self, "_owned", False):
            self.player.close()
            self.player = None
            self._owned = False


class QRCode(CatalogComponent):
    def matrix(self, value):
        try:
            import qrcode
        except ImportError as exc:
            raise RuntimeError("Install yuktara-ui[codes] to encode QR codes") from exc
        code = qrcode.QRCode(border=4)
        code.add_data(value)
        code.make(fit=True)
        return code.get_matrix()

    def build(self):
        value = str(getattr(self, "value", getattr(self, "title", "")))
        if not value:
            raise ValueError("Code requires a value")
        rows = self.matrix(value)
        def paint(renderer, node):
            b = node.bounds
            width, height = b.width/len(rows[0]), b.height/len(rows)
            renderer.draw_rect(b.x, b.y, b.width, b.height, 0xFFFFFFFF)
            for y, row in enumerate(rows):
                start = None
                for x, dark in enumerate([*row, False]):
                    if dark and start is None:
                        start = x
                    elif not dark and start is not None:
                        renderer.draw_rect(b.x+start*width, b.y+y*height, (x-start)*width, height, 0xFF000000)
                        start = None
        size = getattr(self, "size", 200)
        return LayoutNode.box(width=getattr(self, "width", size), height=getattr(self, "height", size),
                              paint_callback=paint, accessibility_role="image", accessibility_label=value, key=self.key)


class Barcode(QRCode):
    width, height = 320, 96

    def matrix(self, value):
        try:
            from barcode import Code128
        except ImportError as exc:
            raise RuntimeError("Install yuktara-ui[codes] to encode barcodes") from exc
        bits = Code128(value).build()[0]
        return [[False]*10 + [bit == "1" for bit in bits] + [False]*10]


class MapView(CatalogComponent):
    def build(self):
        latitude, longitude = self.center
        if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
            raise ValueError("Invalid map center")
        return _as_node(self.service.map_view(self.center, getattr(self, "zoom", 12),
                                              getattr(self, "markers", ())))

__all__ = ["AsyncImage", "AudioPlayer", "Avatar", "AvatarBadge", "AvatarGroup", "Barcode", "Carousel", "CoverImage", "Image", "ImageCarousel", "ImageGallery", "ImageViewer", "MapView", "MediaControls", "QRCode", "Thumbnail", "VideoPlayer"]
