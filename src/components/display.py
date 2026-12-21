"""Typography and small visual primitives in the Yuktara Clarity system."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Any

from layout import Alignment, Insets, LayoutNode, Size
from rendering.design_math import tracking_em
from ._base import WidgetComponent, _text_node
from ._lucide import canonical_icon_name, paint_lucide_icon


@dataclass
class Text(WidgetComponent):
    text: str
    role: str = "body"
    color: int | None = None
    size: float | None = None
    weight: str = "normal"
    align: str = "start"
    wrap: bool = True
    letter_spacing: float | None = None
    line_height: float | None = None
    max_lines: int | None = None
    font_family: str | None = None
    truncate: bool = False
    selectable: bool = False

    def __post_init__(self):
        super().__post_init__()
        if not isinstance(self.text, str):
            raise TypeError("Text content must be a string")
        if not isinstance(self.role, str) or not self.role.strip():
            raise ValueError("Text role must be a non-empty string")
        if self.align not in {"start", "center", "end"}:
            raise ValueError("align must be start, center or end")
        if self.weight not in {"normal", "medium", "semibold", "bold"}:
            raise ValueError("weight must be normal, medium, semibold or bold")
        if not isinstance(self.wrap, bool):
            raise TypeError("wrap must be a bool")
        if self.size is not None and (
            isinstance(self.size, bool) or not isfinite(float(self.size)) or self.size <= 0
        ):
            raise ValueError("size must be finite and positive")
        if self.letter_spacing is not None and (isinstance(self.letter_spacing, bool) or not isfinite(float(self.letter_spacing))):
            raise ValueError("letter_spacing must be finite")
        if self.line_height is not None and (
            not isfinite(float(self.line_height)) or self.line_height <= 0
        ):
            raise ValueError("line_height must be finite and positive")
        if self.max_lines is not None and (
            isinstance(self.max_lines, bool) or not isinstance(self.max_lines, int)
            or self.max_lines < 1
        ):
            raise ValueError("max_lines must be a positive integer or None")
        if self.font_family is not None and (
            not isinstance(self.font_family, str) or not self.font_family.strip()
        ):
            raise ValueError("font_family must be a non-empty string")

    def build(self):
        t = self.theme
        roles = {
            "display": t.type_display_large,
            "display-large": t.type_display_large,
            "display-medium": t.type_display_medium,
            "display-small": t.type_headline_large,
            "h1": t.type_headline_large,
            "headline": t.type_headline_large,
            "headline-large": t.type_headline_large,
            "headline-medium": t.type_headline_medium,
            "headline-small": t.type_title_large,
            "h2": t.type_headline_medium,
            "h3": t.type_title_large,
            "h4": t.type_title_medium,
            "title": t.type_title_large,
            "title-large": t.type_title_large,
            "title-medium": t.type_title_medium,
            "title-small": t.type_body_medium,
            "body": t.type_body_medium,
            "body-large": t.type_body_large,
            "body-medium": t.type_body_medium,
            "body-small": t.type_body_small,
            "caption": t.type_label_medium,
            "label": t.type_label_large,
            "label-large": t.type_label_large,
            "label-medium": t.type_label_medium,
            "label-small": t.type_label_small,
            "overline": t.type_label_small,
        }
        size = self.size or roles.get(self.role, t.type_body_medium)
        line_heights = {
            "display": t.type_display_line_height,
            "display-large": t.type_display_line_height,
            "display-medium": t.type_h1_line_height,
            "display-small": t.type_h1_line_height,
            "h1": t.type_h1_line_height,
            "headline": t.type_h1_line_height,
            "headline-large": t.type_h1_line_height,
            "headline-medium": t.type_h2_line_height,
            "headline-small": t.type_h3_line_height,
            "h2": t.type_h2_line_height,
            "h3": t.type_h3_line_height,
            "title": t.type_h3_line_height,
            "h4": t.type_h4_line_height,
            "title-large": t.type_h3_line_height,
            "title-medium": t.type_h4_line_height,
            "title-small": t.type_body_line_height,
            "body": t.type_body_line_height,
            "body-large": t.type_body_large_line_height,
            "body-medium": t.type_body_line_height,
            "body-small": t.type_body_small_line_height,
            "caption": t.type_caption_line_height,
            "label": t.type_caption_line_height,
            "label-large": t.type_caption_line_height,
            "label-medium": t.type_caption_line_height,
            "label-small": t.type_caption_line_height,
            "overline": t.type_caption_line_height,
        }
        line_height = max(
            size,
            self.line_height or line_heights.get(self.role, round(size * 1.45)),
        )
        spacing = (
            self.letter_spacing
            if self.letter_spacing is not None
            else (round(size * 0.08, 2) if self.role == "overline" else round(size * tracking_em(size), 3))
        )
        node = _text_node(
            self.text,
            color=t.foreground if self.color is None else self.color,
            size=size,
            weight=self.weight,
            font=t.text_font(size, weight=self.weight) if hasattr(t, "text_font") else t.font,
            align=self.align,
            vertical_align="center",
            letter_spacing=spacing,
            wrap=False if self.truncate else self.wrap,
            role="text",
            label=self.text,
            key=self.key,
        )
        node.font_family = self.font_family or node.font_family
        node.text_line_height = line_height
        node.text_max_lines = 1 if self.truncate else self.max_lines
        if self.truncate:
            node.text_clip = True
        if self.role in {
            "display", "display-large", "display-medium", "display-small",
            "headline", "headline-large", "headline-medium", "headline-small",
            "h1", "h2", "h3", "h4", "title", "title-large", "title-medium",
        }:
            node.accessibility_role = "heading"
        return self.apply_modifier(node)


@dataclass
class Label(Text):
    role: str = "label"
    weight: str = "medium"


@dataclass
class RichText(Text):
    spans: tuple[Any, ...] = ()

    def build(self):
        node = super().build()
        node.text_style_spans = tuple(self.spans)
        return node


@dataclass
class DisplayText(Text):
    role: str = "display"
    weight: str = "normal"


@dataclass
class HeadlineText(Text):
    role: str = "headline"
    weight: str = "semibold"


@dataclass
class TitleText(Text):
    role: str = "title"
    weight: str = "semibold"


@dataclass
class BodyText(Text):
    role: str = "body"


@dataclass
class CaptionText(Text):
    role: str = "caption"
    weight: str = "medium"


@dataclass
class OverlineText(Text):
    role: str = "overline"
    weight: str = "semibold"


@dataclass
class Icon(WidgetComponent):
    name: str
    size: float = 22
    color: int | None = None
    label: str | None = None

    def build(self):
        canonical = canonical_icon_name(self.name)
        node = LayoutNode.box(
            width=self.size,
            height=self.size,
            intrinsic_size=Size(self.size, self.size),
            key=self.key,
            accessibility_role="image" if self.label else None,
            accessibility_label=self.label,
            accessibility_hidden=self.label is None,
        )
        node.text_color = self.theme.foreground if self.color is None else self.color
        node.paint_callback = lambda renderer, target: paint_lucide_icon(
            renderer, canonical, target.bounds, target.text_color, self.size
        )
        return node


@dataclass
class Divider(WidgetComponent):
    orientation: str = "horizontal"
    inset: float = 0
    color: int | None = None
    vertical: bool = False
    thickness: float | None = None

    def __post_init__(self):
        super().__post_init__()
        if self.vertical:
            self.orientation = "vertical"
        if self.thickness is not None:
            if isinstance(self.thickness, bool) or not isinstance(self.thickness, (int, float)) or self.thickness <= 0:
                raise ValueError("thickness must be a positive number")

    def build(self):
        if self.orientation not in {"horizontal", "vertical"}:
            raise ValueError("orientation must be horizontal or vertical")
        horizontal = self.orientation == "horizontal"
        return LayoutNode.box(
            width="100%" if horizontal else (self.thickness or 1),
            height=(self.thickness or 1) if horizontal else "100%",
            padding=Insets.symmetric(horizontal=self.inset) if horizontal else Insets.symmetric(vertical=self.inset),
            background=self.theme.outline_variant if self.color is None else self.color,
            key=self.key,
            accessibility_role="separator",
            accessibility_orientation=self.orientation,
        )


@dataclass
class Box(WidgetComponent):
    child: Any = None
    width: float | str | None = None
    height: float | str | None = None
    padding: Insets = Insets()
    background: int | None = None
    radius: float | None = None
    align: Alignment = Alignment.CENTER

    def build(self):
        child = _as_node(self.child)
        return LayoutNode.box(
            child,
            width=self.width,
            height=self.height,
            padding=self.padding,
            background=self.background,
            radius=self.theme.radius_medium if self.radius is None else self.radius,
            align=self.align,
            key=self.key,
        )


@dataclass
class Center(WidgetComponent):
    child: Any = None

    def build(self):
        return LayoutNode.box(_as_node(self.child), align=Alignment.CENTER, key=self.key)


@dataclass
class Avatar(WidgetComponent):
    name: str = ""
    image: Any = None
    size: float = 40
    status: str | None = None

    def build(self):
        t = self.theme
        initials = "".join(part[:1] for part in self.name.split()[:2]).upper() or "?"
        node = _text_node(
            initials,
            color=t.primary,
            size=self.size * 0.34,
            weight="semibold",
            font=t.font,
            align="center",
            vertical_align="center",
            wrap=False,
            background=t.primary_soft,
            border_color=t.outline_variant,
            border_width=1,
            radius=self.size / 2,
            width=self.size,
            height=self.size,
            role="image",
            label=self.name or "Avatar",
            key=self.key,
        )
        if self.status in {"online", "busy", "away", "offline"}:
            status_color = {
                "online": t.success,
                "busy": t.danger,
                "away": t.warning,
                "offline": t.muted,
            }[self.status]
            dot_size = max(8.0, round(self.size * 0.28))
            dot = LayoutNode.box(
                width=dot_size,
                height=dot_size,
                right=0,
                bottom=0,
                position="absolute",
                background=status_color,
                border_color=t.surface,
                border_width=2,
                radius=dot_size / 2,
                accessibility_hidden=True,
            )
            wrapper = LayoutNode.stack(
                node, dot,
                width=self.size,
                height=self.size,
                key=self.key,
                accessibility_role="image",
                accessibility_label=f"{self.name or 'Avatar'} ({self.status})",
            )
            return self.apply_modifier(wrapper)
        return self.apply_modifier(node)


@dataclass
class AvatarGroup(WidgetComponent):
    names: tuple[str, ...] = ()
    size: float = 36
    max_visible: int = 4

    def build(self):
        t = self.theme
        visible = self.names[:self.max_visible]
        overflow = max(0, len(self.names) - self.max_visible)
        items = [Avatar(name=n, size=self.size, theme=t).build() for n in visible]
        if overflow > 0:
            items.append(
                _text_node(
                    f"+{overflow}",
                    color=t.foreground,
                    size=self.size * 0.34,
                    weight="semibold",
                    font=t.font,
                    align="center",
                    vertical_align="center",
                    background=t.surface_container,
                    border_color=t.surface,
                    border_width=2,
                    radius=self.size / 2,
                    width=self.size,
                    height=self.size,
                    wrap=False,
                )
            )
        step = max(16.0, self.size - 10.0)
        positioned = []
        for idx, item in enumerate(items):
            item.position = "absolute"
            item.left = idx * step
            item.top = 0.0
            positioned.append(item)
        total_w = self.size + max(0, len(items) - 1) * step if items else self.size
        return self.apply_modifier(
            LayoutNode.stack(*positioned, width=total_w, height=self.size, key=self.key,
                             accessibility_role="group", accessibility_label="Avatars")
        )


@dataclass
class Image(WidgetComponent):
    source: Any = None
    width: float = 120
    height: float = 80
    alt: str = ""
    radius: float | None = None
    fit: str = "contain"
    border: bool = False
    elevation: int = 0

    def __post_init__(self):
        super().__post_init__()
        if self.fit not in {"contain","cover","fill","center","none"}:
            raise ValueError("fit must be contain, cover, fill, center or none")
        if isinstance(self.width,bool) or not isinstance(self.width,(int,float)) or self.width<=0:
            raise ValueError("width must be positive")
        if isinstance(self.height,bool) or not isinstance(self.height,(int,float)) or self.height<=0:
            raise ValueError("height must be positive")

    def build(self):
        t = self.theme
        rad = t.radius_medium if self.radius is None else self.radius
        node = LayoutNode.box(
            width=self.width,
            height=self.height,
            background=t.surface_container_high if self.source is None else None,
            border_color=t.outline_variant if (self.border or self.source is None) else None,
            border_width=1 if (self.border or self.source is None) else 0,
            radius=rad,
            accessibility_role="image",
            accessibility_label=self.alt,
            key=self.key,
        )
        node.shadow_elevation = self.elevation
        node.image_source = self.source
        node.image_fit = self.fit
        if self.source is not None:
            node.paint_callback = lambda renderer,target: renderer.draw_image(
                self.source, target.bounds.x, target.bounds.y,
                target.bounds.width, target.bounds.height,
                fit=self.fit, radius=target.radius,
            )
        else:
            node.paint_callback = lambda renderer, target: paint_lucide_icon(
                renderer, "layout-grid", target.bounds, t.muted, min(28.0, min(target.bounds.width, target.bounds.height) * 0.35)
            )
        return self.apply_modifier(node)


@dataclass
class AsyncImage(Image):
    loading: bool = False
    error: str | None = None
    placeholder: Any = None

    def build(self):
        if self.loading:
            from ._catalog import component_type
            return component_type("ImagePlaceholder", "surface")(
                title="Loading image", width=self.width, height=self.height,
                theme=self.theme, key=self.key,
            ).build()
        return super().build()


@dataclass
class AspectRatio(WidgetComponent):
    child: Any = None
    ratio: float = 1.0

    def build(self):
        if self.ratio <= 0:
            raise ValueError("ratio must be positive")
        node = LayoutNode.box(_as_node(self.child), width=100, height=100 / self.ratio, key=self.key)
        return node


def _as_node(value):
    if value is None:
        return None
    if isinstance(value, LayoutNode):
        return value
    if isinstance(value, str):
        return Text(value).build()
    build = getattr(value, "build", None)
    if callable(build):
        node = build()
        if node is None or isinstance(node, LayoutNode):
            return node
        raise TypeError(
            f"build() for {type(value).__name__} must return a LayoutNode or None"
        )
    raise TypeError(
        "component content must be a LayoutNode, a buildable component, "
        f"a string, or None; got {type(value).__name__}"
    )


VerticalDivider = type("VerticalDivider", (Divider,), {"orientation": "vertical"})

__all__ = ["AspectRatio", "AsyncImage", "Avatar", "AvatarGroup", "BodyText", "Box", "CaptionText", "Center", "DisplayText", "Divider", "HeadlineText", "Icon", "Image", "Label", "OverlineText", "RichText", "Text", "TitleText", "VerticalDivider"]
