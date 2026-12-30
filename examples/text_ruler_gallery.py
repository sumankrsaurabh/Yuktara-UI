"""Open a typography lab with pixel rulers and text measurement guides.

Run after installing the app dependencies:
    python examples/text_ruler_gallery.py

Use the mouse wheel to browse. Blue outlines show text bounds; green lines
mark each measured baseline. The top and left rulers use logical pixels.
"""
from __future__ import annotations

from yuktara.theme import sp
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from components import Text, TextField
from components.containers import column
from components.display import Label, RichText
from compose.runtime import NativeRuntime
from core.typography import FontConfig
from integrations import SDL3Window, renderer_frame
from layout import Alignment, Insets, LayoutNode, Rect
from rendering import RenderSize, SkiaRenderer
from text.measure import ParagraphStyle, TextStyleSpan

WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 900
RULER_WIDTH = 64
RULER_STEP = 50

CANVAS = 0xFFF7F8FA
PANEL = 0xFFFFFFFF
INK = 0xFF17212B
MUTED = 0xFF667085
GRID = 0x22717D8C
RULER_BACKGROUND = 0xFFE9EDF2
TEXT_BOUNDS = 0xAA2878B8
BASELINE = 0xAA23936A


def _paint_text_guides(renderer, node: LayoutNode) -> None:
    bounds = node.content_bounds
    if bounds.width <= 0 or bounds.height <= 0:
        return
    renderer.draw_stroke_rect(
        bounds.x,
        bounds.y,
        bounds.width,
        bounds.height,
        TEXT_BOUNDS,
        stroke_width=1,
    )
    renderer.draw_text(
        f"x={bounds.x:.0f} y={bounds.y:.0f} "
        f"w={bounds.width:.0f} h={bounds.height:.0f}",
        node.bounds.x + 4,
        node.bounds.y + 13,
        color=MUTED,
        font=FontConfig(size=sp(10)),
    )

    text_layout = node.text_layout
    if text_layout is None:
        return
    for line in text_layout.lines:
        baseline_y = bounds.y + line.baseline - node.text_scroll_y
        renderer.draw_line(
            bounds.x,
            baseline_y,
            bounds.right,
            baseline_y,
            BASELINE,
            stroke_width=1,
        )


def _measured(node: LayoutNode) -> LayoutNode:
    node.padding = Insets(top=20, right=4, bottom=4, left=4)
    node.paint_callback = _paint_text_guides
    return node


def _label(
    text: str,
    *,
    role: str = "body",
    size: float | None = None,
    weight: str | None = None,
    align: str = "start",
    wrap: bool = True,
    max_lines: int | None = None,
    key: str | None = None,
) -> LayoutNode:
    options = {
        "role": role,
        "align": align,
        "wrap": wrap,
        "max_lines": max_lines,
        "key": key,
    }
    if size is not None:
        options["size"] = size
    if weight is not None:
        options["weight"] = weight
    return _measured(
        Label(
            text,
            **options,
        ).build()
    )


def _panel(title: str, sample: LayoutNode, *, key: str | None = None) -> LayoutNode:
    return LayoutNode.column(
        Text(title, role="label", color=MUTED).build(),
        sample,
        spacing=6,
        padding=Insets.all(10),
        background=PANEL,
        border_color=0xFFD8DEE6,
        border_width=1,
        radius=6,
        key=key,
    )


def _section(title: str, *samples: LayoutNode) -> LayoutNode:
    return LayoutNode.column(
        Text(title, role="h4", color=INK).build(),
        *samples,
        spacing=10,
        accessibility_role="region",
        accessibility_label=title,
    )


def _horizontal_ruler() -> LayoutNode:
    ruler = LayoutNode.box(
        width=None,
        height=30,
        background=RULER_BACKGROUND,
        key="text-gallery-x-ruler",
    )

    def paint(renderer, node: LayoutNode) -> None:
        start = node.bounds.x + RULER_WIDTH
        end = node.bounds.right
        renderer.draw_line(start, node.bounds.y, start, node.bounds.bottom, MUTED)
        position = 0
        while start + position <= end:
            x = start + position
            major = position % 100 == 0
            tick_height = 13 if major else 7
            renderer.draw_line(
                x,
                node.bounds.bottom - tick_height,
                x,
                node.bounds.bottom,
                MUTED,
            )
            if major:
                renderer.draw_text(
                    str(position),
                    x + 3,
                    node.bounds.y + 12,
                    color=INK,
                    font=FontConfig(size=sp(10)),
                )
            position += RULER_STEP

    ruler.paint_callback = paint
    return ruler


def _vertical_ruler(scroll_node: LayoutNode) -> LayoutNode:
    ruler = LayoutNode.box(
        width=RULER_WIDTH,
        background=RULER_BACKGROUND,
        key="text-gallery-y-ruler",
    )

    def paint(renderer, node: LayoutNode) -> None:
        position = 0
        while node.bounds.y + position <= node.bounds.bottom:
            y = node.bounds.y + position
            major = position % 100 == 0
            tick_width = 13 if major else 7
            renderer.draw_line(
                node.bounds.right - tick_width,
                y,
                node.bounds.right,
                y,
                MUTED,
            )
            if major:
                renderer.draw_text(
                    str(round(scroll_node.scroll_y + position)),
                    node.bounds.x + 4,
                    y + 12,
                    color=INK,
                    font=FontConfig(size=sp(10)),
                )
            position += RULER_STEP

    ruler.paint_callback = paint
    return ruler


def build_text_gallery() -> LayoutNode:
    roles = ("display", "headline", "title", "h3", "h4", "body", "label", "caption")
    role_panels = tuple(
        _panel(
            f"role={role}",
            _label(
                "The quick brown fox jumps over the lazy dog.",
                role=role,
                key=f"text-role-{role}",
            ),
            key=f"text-role-panel-{role}",
        )
        for role in roles
    )

    weight_panels = tuple(
        _panel(
            f"weight={weight}",
            _label(
                "Sphinx of black quartz, judge my vow.",
                size=22,
                weight=weight,
                key=f"text-weight-{weight}",
            ),
        )
        for weight in ("normal", "medium", "semibold", "bold")
    )

    size_panels = tuple(
        _panel(
            f"size={size}px",
            _label(
                "Pack my box with five dozen liquor jugs.",
                size=size,
                key=f"text-size-{size}",
            ),
        )
        for size in (10, 12, 14, 16, 20, 24, 32, 40, 48)
    )

    alignment_panels = tuple(
        _panel(
            f"align={alignment}",
            _label(
                "Text alignment sample",
                size=18,
                align=alignment,
                key=f"text-align-{alignment}",
            ),
        )
        for alignment in ("start", "center", "end")
    )

    wrapped = _label(
        "This paragraph wraps at the available width so the ruler can show "
        "where each line begins and how its baseline changes.",
        key="text-wrap-enabled",
    )
    no_wrap = _label(
        "This line does not wrap and is clipped to its text box.",
        wrap=False,
        max_lines=1,
        key="text-wrap-disabled",
    )
    no_wrap.text_clip = True

    multiline = _label(
        "First line: top aligned\nSecond line: baseline follows\n"
        "Third line: max-lines can truncate",
        max_lines=2,
        key="text-multiline",
    )
    rich_source = "Rich text: bold, colored, underlined, highlighted."
    rich = _measured(
        RichText(
            rich_source,
            size=18,
            spans=(
                TextStyleSpan(
                    rich_source.index("bold"),
                    rich_source.index("bold") + len("bold"),
                    font_weight="bold",
                ),
                TextStyleSpan(
                    rich_source.index("colored"),
                    rich_source.index("colored") + len("colored"),
                    color=0xFF1254B5,
                ),
                TextStyleSpan(
                    rich_source.index("underlined"),
                    rich_source.index("underlined") + len("underlined"),
                    underline=True,
                ),
                TextStyleSpan(
                    rich_source.index("highlighted"),
                    rich_source.index("highlighted") + len("highlighted"),
                    background=0xFFFFE08A,
                ),
            ),
        ).build()
    )
    rich.key = "text-rich"
    paragraph_source = (
        "First paragraph uses a measured line height and paragraph spacing.\n"
        "Second paragraph demonstrates independent paragraph layout."
    )
    paragraphs = _measured(
        RichText(paragraph_source, size=17).build()
    )
    paragraphs.text_paragraph_styles = (
        ParagraphStyle(line_height=28, space_after=8),
        ParagraphStyle(line_height=24, alignment="start"),
    )

    scroll_content = column(
        _section("Semantic typography roles", *role_panels),
        _section("Font weights", *weight_panels),
        _section("Font sizes", *size_panels),
        _section("Alignment", *alignment_panels),
        _section(
            "Wrapping, clipping, and line limits",
            _panel("wrap=True", wrapped),
            _panel("wrap=False, max_lines=1, text_clip=True", no_wrap),
            _panel("explicit newlines, max_lines=2", multiline),
        ),
        _section(
            "Rich text and paragraph styles",
            _panel("TextStyleSpan styles", rich),
            _panel("ParagraphStyle line heights and spacing", paragraphs),
        ),
        _section(
            "Unicode and fallback",
            _panel(
                "Combining marks, emoji, CJK, and RTL",
                _label(
                    "Cafe\u0301 / café • 👩🏽‍💻 • 漢字かな • "
                    "العَرَبِيَّة",
                    role="body",
                    key="text-unicode",
                ),
            ),
        ),
        _section(
            "Editable text",
            _panel(
                "TextField: focus, caret, selection, and typing",
                TextField(
                    "Editable sample",
                    placeholder="Click, select, and type",
                    key="text-field-sample",
                ).build(),
            ),
        ),
        spacing=18,
        padding=Insets.all(18),
    )
    scroll_node = LayoutNode.scroll(
        scroll_content,
        scroll_axis="vertical",
        accessibility_role="region",
        accessibility_label="Typography samples",
    )
    scroll_node.weight = 1
    body = LayoutNode.row(
        _vertical_ruler(scroll_node),
        scroll_node,
        cross_align=Alignment.STRETCH,
    )
    body.weight = 1
    header = LayoutNode.column(
        Text("Text rendering lab", role="title", color=INK).build(),
        Text(
            "Wheel to scroll • blue outlines = text bounds • green lines = baselines • rulers are logical pixels",
            role="caption",
            color=MUTED,
        ).build(),
        spacing=4,
        padding=Insets.symmetric(horizontal=20, vertical=8),
        height=78,
        background=0xFFFFFFFF,
    )
    return LayoutNode.column(
        header,
        _horizontal_ruler(),
        body,
        background=CANVAS,
        accessibility_role="main",
        accessibility_label="Text rendering lab",
    )


def main() -> None:
    renderer = SkiaRenderer(RenderSize(WINDOW_WIDTH, WINDOW_HEIGHT))
    window = SDL3Window(
        "Yuktara UI — Text Ruler Gallery",
        WINDOW_WIDTH,
        WINDOW_HEIGHT,
        resizable=True,
    )
    root = build_text_gallery()
    runtime = NativeRuntime(
        lambda: root,
        renderer,
        WINDOW_WIDTH,
        WINDOW_HEIGHT,
    )
    skia = renderer._module()
    window.run_runtime(
        runtime,
        lambda _app: renderer_frame(renderer, skia_module=skia),
    )


if __name__ == "__main__":
    main()
