"""Display primitives: Label, Image and Divider."""
from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite

from ..design_rules import LayoutRules, PHI, snap_to_grid
from ... import _generated_design_tokens as tokens
from ..layout import Alignment, Insets, LayoutNode, Size
from ..theme import NativeTheme
from ..composition_local import LocalTheme
from ._base import _node, _text_node
from ._lucide import canonical_icon_name, lucide_icon_node


def _rules(theme: NativeTheme) -> LayoutRules:
    return getattr(theme, "rules", LayoutRules())


@dataclass
class Icon:
    """Tintable vector icon; provide a label when the icon conveys meaning."""
    name: str
    size: float = tokens.TOKEN_ICON_LG
    color: int | None = None
    label: str | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        canonical_icon_name(self.name)
        if isinstance(self.size, bool) or not isinstance(self.size, (int, float)):
            raise TypeError("Icon size must be a finite positive number")
        if not isfinite(float(self.size)) or self.size <= 0:
            raise ValueError("Icon size must be a finite positive number")
        if self.color is not None and (
            isinstance(self.color, bool) or not isinstance(self.color, int)
        ):
            raise TypeError("Icon color must be an ARGB integer or None")
        if self.label is not None and (
            not isinstance(self.label, str) or not self.label.strip()
        ):
            raise ValueError("Icon label must be a non-empty string or None")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("Icon theme must be a NativeTheme instance")

    def build(self) -> LayoutNode:
        node = lucide_icon_node(
            self.name,
            float(self.size),
            self.theme.on_surface if self.color is None else self.color,
        )
        node.key = self.key
        if self.label is None:
            node.accessibility_hidden = True
        else:
            node.accessibility_role = "image"
            node.accessibility_label = self.label
        return node


@dataclass
class Label:
    """Tokenized typography label with semantic scale roles and prose measure guard."""
    text: str
    role: str = "body"  # display, headline, title, h3, h4, body, label, caption
    color: int | None = None
    size: float | None = None
    weight: str | None = None
    align: str = "start"
    wrap: bool = True
    max_lines: int | None = None
    constrain_measure: bool = False
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    ROLES = frozenset({
        "display", "headline", "title", "h3", "h4", "body", "label", "caption",
    })

    def __post_init__(self):
        if not isinstance(self.text, str):
            raise TypeError("Label text must be a string")
        if self.role not in self.ROLES:
            raise ValueError(f"Unsupported Label role: {self.role}")
        if self.align not in {"start", "center", "end"}:
            raise ValueError("Label align must be start, center or end")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")

    def build(self) -> LayoutNode:
        t = self.theme
        r = _rules(t)
        scale_sizes = {
            "display": t.type_display_large,
            "headline": t.type_headline_large,
            "title": t.type_headline_medium,
            "h3": t.type_title_large,
            "h4": t.type_title_medium,
            "body": t.type_body_medium,
            "label": t.type_label_large,
            "caption": t.type_label_medium,
        }
        scale_line_heights = {
            "display": t.type_display_line_height,
            "headline": t.type_h1_line_height,
            "title": t.type_h2_line_height,
            "h3": t.type_h3_line_height,
            "h4": t.type_h4_line_height,
            "body": t.type_body_line_height,
            "label": t.type_body_small_line_height,
            "caption": t.type_caption_line_height,
        }
        scale_weights = {
            "display": "bold",
            "headline": "semibold",
            "title": "semibold",
            "h3": "semibold",
            "h4": "semibold",
            "body": "normal",
            "label": "medium",
            "caption": "normal",
        }
        default_colors = {
            "caption": t.muted,
        }
        is_heading = self.role in {"display", "headline", "title", "h3", "h4"}
        node = _text_node(
            self.text,
            color=self.color if self.color is not None else default_colors.get(self.role, t.on_surface),
            size=self.size if self.size is not None else scale_sizes[self.role],
            weight=self.weight if self.weight is not None else scale_weights[self.role],
            font=t.font,
            align=self.align,
            wrap=self.wrap,
            max_lines=self.max_lines,
            role="heading" if is_heading else "text",
            label=self.text,
            key=self.key,
        )
        node.text_line_height = scale_line_heights[self.role]
        if self.constrain_measure:
            node.max_width = r.max_prose_width
        return node


def Text(
    text: str,
    *,
    role: str = "body",
    color: int | None = None,
    size: float | None = None,
    weight: str | None = None,
    align: str = "start",
    wrap: bool = True,
    key: str | None = None,
) -> LayoutNode:
    """Create a text node using the current composition theme."""
    return Label(
        text=text,
        role=role,
        color=color,
        size=size,
        weight=weight,
        align=align,
        wrap=wrap,
        theme=LocalTheme.current,
        key=key,
    ).build()


def Box(
    content: object,
    *,
    content_alignment: Alignment = Alignment.START,
    fill_max_size: bool = True,
    background: int | None = None,
    key: str | None = None,
) -> LayoutNode:
    """Place content in a box, optionally filling and aligning its parent space."""
    child = _node(content)
    if not isinstance(content_alignment, Alignment):
        raise TypeError("Box content_alignment must be an Alignment")
    if not isinstance(fill_max_size, bool):
        raise TypeError("Box fill_max_size must be a boolean")
    return LayoutNode.box(
        child,
        width="100%" if fill_max_size else None,
        height="100%" if fill_max_size else None,
        align=content_alignment,
        background=background,
        key=key,
    )


def Center(content: LayoutNode, *, key: str | None = None) -> LayoutNode:
    """Center a child in the available window or parent space."""
    return Box(content, content_alignment=Alignment.CENTER, key=key)


@dataclass
class RichText:
    """Text content with inline style spans and paragraph formatting."""
    text: str
    spans: tuple = ()
    size: float = 14.0
    paragraph_styles: tuple = ()
    color: int | None = None
    weight: str = "normal"
    align: str = "start"
    wrap: bool = True
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if not isinstance(self.text, str):
            raise TypeError("RichText text must be a string")
        if isinstance(self.size, bool) or not isinstance(self.size, (int, float)):
            raise TypeError("RichText size must be a finite positive number")
        if not isfinite(float(self.size)) or self.size <= 0:
            raise ValueError("RichText size must be finite and positive")
        if not isinstance(self.wrap, bool):
            raise TypeError("RichText wrap must be a boolean")
        if isinstance(self.spans, (str, bytes)) or isinstance(self.paragraph_styles, (str, bytes)):
            raise TypeError("RichText spans and paragraph_styles must be sequences")
        self.spans = tuple(self.spans)
        self.paragraph_styles = tuple(self.paragraph_styles)
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("RichText theme must be a NativeTheme instance")

    def build(self) -> LayoutNode:
        node = _text_node(
            self.text,
            color=self.color if self.color is not None else self.theme.on_surface,
            size=self.size,
            weight=self.weight,
            font=self.theme.font,
            align=self.align,
            wrap=self.wrap,
            role="text",
            label=self.text,
            key=self.key,
        )
        node.text_style_spans = tuple(self.spans)
        node.text_paragraph_styles = tuple(self.paragraph_styles)
        return node


@dataclass
class Avatar:
    """Circular initials avatar with a stable accessible name and size."""
    name: str
    initials: str | None = None
    size: str = "medium"
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    SIZES = {"small": 32, "medium": 40, "large": 56}

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Avatar requires a non-empty accessible label")
        if self.size not in self.SIZES:
            raise ValueError(f"Unsupported Avatar size: {self.size}")
        if self.initials is not None and not isinstance(self.initials, str):
            raise TypeError("Avatar initials must be a string or None")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("Avatar theme must be a NativeTheme instance")

    def build(self) -> LayoutNode:
        dimension = self.SIZES[self.size]
        initials = self.initials
        if initials is None:
            initials = "".join(part[0] for part in self.name.split()[:2]).upper()
        font_sizes = {
            "small": self.theme.type_label_medium,
            "medium": self.theme.type_label_large,
            "large": self.theme.type_body_large,
        }
        return LayoutNode(
            "text",
            text=initials,
            text_color=self.theme.primary,
            font_size=font_sizes[self.size],
            font_weight="medium",
            text_align="center",
            text_vertical_align="center",
            text_wrap=False,
            width=dimension,
            height=dimension,
            intrinsic_size=Size(dimension, dimension),
            background=self.theme.primary_soft,
            radius=self.theme.radius_pill,
            key=self.key,
            accessibility_role="image",
            accessibility_label=self.name,
        )


@dataclass
class Image:
    """Image surface with optional golden-ratio aspect sizing."""
    source: object
    alt: str = ""
    width: float | None = None
    height: float | None = None
    golden_aspect: bool = False
    radius: float | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None
    fit: str = "contain"

    FIT_MODES = frozenset({"contain", "cover", "fill"})

    def __post_init__(self):
        if self.source is None:
            raise ValueError("Image source cannot be None")
        if not isinstance(self.alt, str):
            raise TypeError("Image alt must be a string")
        if self.fit not in self.FIT_MODES:
            raise ValueError(f"Unsupported image fit: {self.fit}")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")
        for name in ("width", "height"):
            value = getattr(self, name)
            if value is not None and (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(float(value))
                or value <= 0
            ):
                raise ValueError(f"Image {name} must be finite and positive")
        if self.radius is not None and (
            isinstance(self.radius, bool)
            or not isinstance(self.radius, (int, float))
            or not isfinite(float(self.radius))
            or self.radius < 0
        ):
            raise ValueError("Image radius must be finite and non-negative")
        if self.golden_aspect:
            r = _rules(self.theme)
            if self.width is not None and self.height is None:
                object.__setattr__(self, "height", snap_to_grid(self.width / PHI, r.grid_unit))
            elif self.height is not None and self.width is None:
                object.__setattr__(self, "width", snap_to_grid(self.height * PHI, r.grid_unit))

    def build(self) -> LayoutNode:
        t = self.theme
        w = self.width if self.width is not None else 160.0
        h = self.height if self.height is not None else 100.0
        node = LayoutNode.box(
            width=self.width,
            height=self.height,
            intrinsic_size=Size(w, h),
            radius=self.radius if self.radius is not None else t.radius_medium,
            key=self.key,
            accessibility_role="image",
            accessibility_label=self.alt or "Image",
        )
        node.image_source = self.source
        node.image_fit = self.fit
        node.paint_callback = self._paint
        return node

    def _paint(self, renderer, node: LayoutNode) -> None:
        draw_image = getattr(renderer, "draw_image", None)
        if callable(draw_image):
            draw_image(
                self.source,
                node.bounds.x,
                node.bounds.y,
                node.bounds.width,
                node.bounds.height,
                fit=self.fit,
                radius=node.radius,
                opacity=node.opacity,
            )


@dataclass
class Divider:
    """Horizontal or vertical hairline rule aligned to the spatial grid."""
    vertical: bool = False
    thickness: float = 1.0
    margin: float | None = None
    color: int | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None
    extent: float | None = None

    def __post_init__(self):
        if not isinstance(self.vertical, bool):
            raise TypeError("Divider vertical must be a boolean")
        if isinstance(self.thickness, bool) or not isinstance(self.thickness, (int, float)):
            raise TypeError("Divider thickness must be a number")
        if not isfinite(float(self.thickness)) or self.thickness <= 0:
            raise ValueError("Divider thickness must be finite and positive")
        if self.margin is not None and (
            isinstance(self.margin, bool)
            or not isinstance(self.margin, (int, float))
            or not isfinite(float(self.margin))
            or self.margin < 0
        ):
            raise ValueError("Divider margin must be finite and non-negative")
        if self.extent is not None and (
            isinstance(self.extent, bool)
            or not isinstance(self.extent, (int, float))
            or not isfinite(float(self.extent))
            or self.extent <= 0
        ):
            raise ValueError("Divider extent must be finite and positive")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("Divider theme must be a NativeTheme instance")

    def build(self) -> LayoutNode:
        stroke = self.color if self.color is not None else self.theme.outline_variant
        line = LayoutNode.box(
            width=self.thickness if self.vertical else self.extent,
            height=(
                self.extent if self.vertical and self.extent is not None
                else None if self.vertical else self.thickness
            ),
            background=stroke,
        )
        # A vertical separator stays visible in a default centered row, while
        # its minimum length still permits cross-axis stretching in taller rows.
        if self.vertical and self.extent is None:
            line.min_height = 24.0
        inset = float(self.margin or 0.0)
        if inset == 0.0:
            line.key = self.key
            line.accessibility_role = "separator"
            line.accessibility_orientation = "vertical" if self.vertical else "horizontal"
            return line
        padding = (
            Insets.symmetric(vertical=inset)
            if self.vertical else Insets.symmetric(horizontal=inset)
        )
        return LayoutNode.box(
            line,
            padding=padding,
            align=Alignment.STRETCH,
            key=self.key,
            accessibility_role="separator",
            accessibility_orientation="vertical" if self.vertical else "horizontal",
        )