"""Typography and small visual primitives in the Yuktara Clarity system."""
from __future__ import annotations

from ._component_base import LayoutDimension
from dataclasses import KW_ONLY, dataclass
from math import isfinite
from typing import Any

from core.units import DpValue, SpValue, dp, require_dp, require_sp, sp
from layout import Alignment, Insets, LayoutNode, Size
from rendering.design_math import tracking_em
from ._base import WidgetComponent, _text_node
from ._lucide import canonical_icon_name, paint_lucide_icon


_TEXT_ROLE_ATTRS = {
    "display": "type_display_large",
    "display-large": "type_display_large",
    "display-medium": "type_display_medium",
    "display-small": "type_headline_large",
    "h1": "type_headline_large",
    "headline": "type_headline_large",
    "headline-large": "type_headline_large",
    "headline-medium": "type_headline_medium",
    "headline-small": "type_title_large",
    "h2": "type_headline_medium",
    "h3": "type_title_large",
    "h4": "type_title_medium",
    "title": "type_title_large",
    "title-large": "type_title_large",
    "title-medium": "type_title_medium",
    "title-small": "type_body_medium",
    "body": "type_body_medium",
    "body-large": "type_body_large",
    "body-medium": "type_body_medium",
    "body-small": "type_body_small",
    "caption": "type_label_medium",
    "label": "type_label_large",
    "label-large": "type_label_large",
    "label-medium": "type_label_medium",
    "label-small": "type_label_small",
    "overline": "type_overline",
}
_TEXT_LINE_HEIGHT_ATTRS = {
    "display": "type_display_line_height",
    "display-large": "type_display_line_height",
    "display-medium": "type_h1_line_height",
    "display-small": "type_h1_line_height",
    "h1": "type_h1_line_height",
    "headline": "type_h1_line_height",
    "headline-large": "type_h1_line_height",
    "headline-medium": "type_h2_line_height",
    "headline-small": "type_h3_line_height",
    "h2": "type_h2_line_height",
    "h3": "type_h3_line_height",
    "title": "type_h3_line_height",
    "h4": "type_h4_line_height",
    "title-large": "type_h3_line_height",
    "title-medium": "type_h4_line_height",
    "title-small": "type_body_line_height",
    "body": "type_body_line_height",
    "body-large": "type_body_large_line_height",
    "body-medium": "type_body_line_height",
    "body-small": "type_body_small_line_height",
    "caption": "type_caption_line_height",
    "label": "type_body_small_line_height",
    "label-large": "type_body_small_line_height",
    "label-medium": "type_caption_line_height",
    "label-small": "type_caption_line_height",
    "overline": "type_overline_line_height",
}
_HEADING_ROLES = frozenset({
    "display", "display-large", "display-medium", "display-small",
    "headline", "headline-large", "headline-medium", "headline-small",
    "h1", "h2", "h3", "h4", "title", "title-large", "title-medium",
})


@dataclass
class Text(WidgetComponent):
    text: str
    _: KW_ONLY
    role: str | None = None
    color: int | None = None
    size: SpValue | None = None
    weight: str | None = None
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
        if self.role is not None and (
            not isinstance(self.role, str) or not self.role.strip()
        ):
            raise ValueError("Text role must be a non-empty string or None")
        if self.align not in {"start", "center", "end"}:
            raise ValueError("align must be start, center or end")
        if self.weight is not None and self.weight not in {
            "normal", "medium", "semibold", "bold",
        }:
            raise ValueError("weight must be normal, medium, semibold, bold, or None")
        if not isinstance(self.wrap, bool):
            raise TypeError("wrap must be a bool")
        if self.size is not None:
            require_sp(self.size, "Text.size")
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
        role = self.role or "body"
        weight = self.weight or "normal"
        size_attr = _TEXT_ROLE_ATTRS.get(role)
        size = (
            require_sp(self.size, "Text.size")
            if self.size is not None
            else (getattr(t, size_attr) if size_attr is not None else t.type_body_medium)
        )
        lh_attr = _TEXT_LINE_HEIGHT_ATTRS.get(role)
        default_lh = getattr(t, lh_attr) if lh_attr is not None else round(size * 1.45)
        if self.size is not None and self.line_height is None and lh_attr:
            # Keep the role's proportions when a user overrides only its size.
            base_size = getattr(t, size_attr) if size_attr else t.type_body_medium
            default_lh = round(default_lh * size / base_size)
        line_height = max(size, self.line_height or default_lh)
        spacing = (
            self.letter_spacing
            if self.letter_spacing is not None
            else (round(size * 0.08, 2) if role == "overline" else round(size * tracking_em(size), 3))
        )
        node = _text_node(
            self.text,
            color=t.foreground if self.color is None else self.color,
            size=size,
            weight=weight,
            font=t.text_font(sp(size), weight=weight) if hasattr(t, "text_font") else t.font,
            align=self.align,
            vertical_align="center",
            letter_spacing=spacing,
            wrap=False if self.truncate else self.wrap,
            role="heading" if role in _HEADING_ROLES else "text",
            label=self.text,
            key=self.key,
        )
        if self.font_family:
            node.font_family = self.font_family
        node.text_line_height = line_height
        node.text_max_lines = 1 if self.truncate else self.max_lines
        if self.truncate:
            node.text_clip = True
        return node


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
    _: KW_ONLY
    size: DpValue = dp(22)
    color: int | None = None
    label: str | None = None

    def build(self):
        canonical = canonical_icon_name(self.name)
        size = require_dp(self.size, "Icon.size")
        if size <= 0:
            raise ValueError("Icon.size must be positive")
        node = LayoutNode.box(
            width=size,
            height=size,
            intrinsic_size=Size(size, size),
            key=self.key,
            accessibility_role="image" if self.label else None,
            accessibility_label=self.label,
            accessibility_hidden=self.label is None,
        )
        node.text_color = self.theme.foreground if self.color is None else self.color
        node.paint_callback = lambda renderer, target: paint_lucide_icon(
            renderer, canonical, target.bounds, target.text_color, size
        )
        return node


@dataclass
class Divider(WidgetComponent):
    orientation: str = "horizontal"
    _: KW_ONLY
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
    _: KW_ONLY
    align: Alignment = Alignment.CENTER

    def build(self):
        child = _as_node(self.child)
        return LayoutNode.box(
            child,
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
            return wrapper
        return node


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
        return (
            LayoutNode.stack(*positioned, width=total_w, height=self.size, key=self.key,
                             accessibility_role="group", accessibility_label="Avatars")
        )


@dataclass
class Image(WidgetComponent):
    source: Any = None
    width = LayoutDimension(120)
    height = LayoutDimension(80)
    _: KW_ONLY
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
        return node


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
