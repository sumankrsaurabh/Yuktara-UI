"""Paint arranged Yuktara UI layout trees through the RenderBackend interface."""
from __future__ import annotations

from math import isfinite

from core.typography import FontConfig
from themes._generated_design_tokens import TOKEN_COLOR_LIGHT_FOREGROUND, TOKEN_COLOR_LIGHT_MUTED
from .backend import RenderBackend


def parse_color(value: int | str | None) -> int | None:
    """Accept packed ARGB integers or #RGB/#RRGGBB/#AARRGGBB strings."""
    if value is None:
        return None
    if isinstance(value, bool):
        raise TypeError("Color must be an ARGB integer or hex string")
    if isinstance(value, int):
        if not 0 <= value <= 0xFFFFFFFF:
            raise ValueError(f"ARGB color integer out of range: {value!r}")
        return value if value > 0xFFFFFF else (0xFF000000 | value)
    if not isinstance(value, str):
        raise TypeError("Color must be an ARGB integer or hex string")
    raw = value.strip().lstrip("#")
    if len(raw) == 3:
        raw = "".join(ch * 2 for ch in raw)
    if len(raw) == 6:
        raw = "FF" + raw
    if len(raw) != 8:
        raise ValueError("Hex colors must be #RGB, #RRGGBB or #AARRGGBB")
    try:
        return int(raw, 16)
    except ValueError as exc:
        raise ValueError(f"Invalid hex color: {value!r}") from exc


def apply_opacity(color: int | str | None, opacity: float) -> int | None:
    """Multiply an ARGB color's alpha channel by an inherited opacity."""
    if color is None:
        return None
    if isinstance(opacity, bool) or not isinstance(opacity, (int, float)) or not isfinite(opacity):
        raise ValueError("opacity must be a finite number")
    value = parse_color(color)
    if value is None:
        return None
    alpha = (value >> 24) & 0xFF
    alpha = max(0, min(255, round(alpha * max(0.0, min(1.0, float(opacity))))))
    return (value & 0x00FFFFFF) | (alpha << 24)


class LayoutTreePainter:
    """Paint backgrounds and text in tree order; children appear above parents."""

    def __init__(
        self,
        renderer: RenderBackend,
        *,
        default_text_color: int | str = TOKEN_COLOR_LIGHT_FOREGROUND,
    ) -> None:
        self.renderer = renderer
        self.default_text_color = default_text_color

    def paint(self, root, *, clear_color: int | str | None = None) -> None:
        if clear_color is not None:
            parsed = parse_color(clear_color)
            if parsed is not None:
                self.renderer.clear(parsed)
        size = getattr(self.renderer, "size", None)
        viewport = (
            (0.0, 0.0, float(size.width), float(size.height))
            if size is not None and getattr(size, "width", 0) > 0 and getattr(size, "height", 0) > 0
            else None
        )
        self._paint_node(root, 1.0, viewport)

    def _paint_node(self, node, parent_opacity: float = 1.0, viewport=None) -> None:
        transform = getattr(node, "paint_transform", None)
        if transform is None or transform == (0, 0, 1, 0):
            return self._paint_content(node, parent_opacity, viewport)
        canvas = getattr(self.renderer, "_canvas", None)
        if canvas is None:
            canvas = getattr(self.renderer, "canvas", None)
        if canvas is None or not all(
            callable(getattr(canvas, name, None))
            for name in ("translate", "scale", "rotate", "save", "restore")
        ):
            return self._paint_content(node, parent_opacity, viewport)
        dx, dy, scale, angle = transform
        b = node.bounds
        x, y = b.x + b.width / 2.0, b.y + b.height / 2.0
        canvas.save()
        try:
            canvas.translate(x + dx, y + dy)
            canvas.scale(scale, scale)
            if angle:
                canvas.rotate(angle, 0, 0)
            canvas.translate(-x, -y)
            self._paint_content(node, parent_opacity, None)
        finally:
            canvas.restore()

    def _paint_content(self, node, parent_opacity: float, viewport) -> None:
        if node.opacity <= 0.0 or parent_opacity <= 0.0:
            return
        r = node.bounds
        if viewport is not None and node.position != "absolute" and r.width > 0 and r.height > 0:
            vx0, vy0, vx1, vy1 = viewport
            margin = 16.0
            if (
                r.right < vx0 - margin
                or r.x > vx1 + margin
                or r.bottom < vy0 - margin
                or r.y > vy1 + margin
            ):
                return
        save_layer = getattr(self.renderer, "save_layer", None)
        layered = callable(save_layer) and node.opacity < 1.0
        if layered:
            save_layer(node.opacity)
            opacity = parent_opacity
            child_opacity = 1.0
        else:
            opacity = parent_opacity * node.opacity
            child_opacity = opacity

        try:
            background_bounds = (
                node.background_bounds
                if node.fit_background_to_content and node.background_bounds.height > 0
                else r
            )
            corner_radii = node.corner_radii or node.radius
            if (node.backdrop_blur > 0 or node.backdrop_refraction) and r.width > 0 and r.height > 0:
                blur_backdrop = getattr(self.renderer, "draw_backdrop_blur", None)
                if callable(blur_backdrop):
                    blur_backdrop(
                        background_bounds.x,
                        background_bounds.y,
                        background_bounds.width,
                        background_bounds.height,
                        sigma=node.backdrop_blur,
                        radius=node.radius,
                        refraction=node.backdrop_refraction,
                    )
            if node.shadow_elevation > 0 and r.width > 0 and r.height > 0:
                draw_shadow = getattr(self.renderer, "draw_shadow_rect", None)
                if callable(draw_shadow):
                    draw_shadow(
                        background_bounds.x,
                        background_bounds.y,
                        background_bounds.width,
                        background_bounds.height,
                        level=node.shadow_elevation,
                        radius=node.radius,
                        shadow_color=apply_opacity(node.shadow_color, opacity),
                    )
            if node.background is not None and r.width > 0 and r.height > 0:
                bg_color = apply_opacity(node.background, opacity)
                self.renderer.draw_rect(
                    background_bounds.x,
                    background_bounds.y,
                    background_bounds.width,
                    background_bounds.height,
                    bg_color,
                    radius=corner_radii,
                )
                if node.backdrop_blur > 0 or node.backdrop_refraction:
                    draw_glass = getattr(self.renderer, "draw_liquid_glass_overlay", None)
                    if callable(draw_glass) and bg_color is not None:
                        lum = (
                            0.2126 * ((bg_color >> 16) & 0xFF)
                            + 0.7152 * ((bg_color >> 8) & 0xFF)
                            + 0.0722 * (bg_color & 0xFF)
                        )
                        draw_glass(
                            background_bounds.x,
                            background_bounds.y,
                            background_bounds.width,
                            background_bounds.height,
                            radius=node.radius,
                            dark=lum < 128.0,
                        )
            if node.paint_callback is not None:
                node.paint_callback(self.renderer, node)

            if node.text is not None:
                self._paint_node_text(node, opacity)

            clip_rounded_rect = getattr(self.renderer, "clip_rounded_rect", None)
            clip_children = (
                (node.background is not None or node.clip_children)
                and node.radius > 0
                and bool(node.children)
                and callable(clip_rounded_rect)
                and callable(getattr(self.renderer, "save", None))
                and callable(getattr(self.renderer, "restore", None))
            )
            if clip_children:
                clip_bounds = background_bounds
                self.renderer.save()
                try:
                    clip_rounded_rect(
                        clip_bounds.x,
                        clip_bounds.y,
                        clip_bounds.width,
                        clip_bounds.height,
                        corner_radii,
                    )
                    self._paint_children(node, child_opacity, viewport)
                finally:
                    self.renderer.restore()
            else:
                self._paint_children(node, child_opacity, viewport)
            self._paint_node_border(node, background_bounds, opacity)
            self._paint_focus_ring(node, background_bounds, opacity)
        finally:
            if layered:
                self.renderer.restore()

    def _paint_node_border(self, node, bounds, opacity: float) -> None:
        """Paint outlines above descendants so child surfaces cannot obscure them."""
        draw_stroke = getattr(self.renderer, "draw_stroke_rect", None)
        if (
            node.border_color is None
            or node.border_width <= 0
            or bounds.width <= 0
            or bounds.height <= 0
            or not callable(draw_stroke)
        ):
            return
        inset = node.border_width / 2.0
        draw_stroke(
            bounds.x + inset,
            bounds.y + inset,
            max(0.0, bounds.width - node.border_width),
            max(0.0, bounds.height - node.border_width),
            apply_opacity(node.border_color, opacity),
            stroke_width=node.border_width,
            radius=(
                tuple(max(0.0, radius - inset) for radius in node.corner_radii)
                if node.corner_radii is not None
                else max(0.0, node.radius - inset)
            ),
        )

    def _paint_node_text(self, node, opacity: float) -> None:
        font = FontConfig(family=node.font_family, size=node.font_size, weight=node.font_weight)
        layout = node.text_layout
        area = node.content_bounds
        on_text_layout = getattr(node, "on_text_layout", None)
        if callable(on_text_layout):
            on_text_layout(node)

        clip = bool(
            node.text_clip
            and callable(getattr(self.renderer, "save", None))
            and callable(getattr(self.renderer, "clip_rect", None))
            and callable(getattr(self.renderer, "restore", None))
        )
        if clip:
            self.renderer.save()
            self.renderer.clip_rect(area.x, area.y, area.width, area.height)

        try:
            origin_x = area.x - node.text_scroll_x
            vertical_offset = 0.0
            if layout is not None and node.text_vertical_align != "start":
                remaining_height = max(0.0, area.height - layout.height)
                if node.text_vertical_align == "center":
                    vertical_offset = remaining_height / 2.0
                else:
                    vertical_offset = remaining_height
            origin_y = area.y + vertical_offset - node.text_scroll_y
            self._paint_text_selection(node, opacity, layout, origin_x, origin_y)

            if layout is not None:
                markers_by_line = {
                    p.first_line: p for p in layout.paragraphs if p.style.marker
                }
                default_color = apply_opacity(node.text_color or self.default_text_color, opacity)
                draw_glyph_run = getattr(self.renderer, "draw_glyph_run", None)

                for line_index, line in enumerate(layout.lines):
                    if line.alignment == "inherit":
                        if node.text_align == "center":
                            base_x = area.x + (area.width - line.width) / 2.0
                        elif node.text_align == "end":
                            base_x = area.right - line.width
                        else:
                            base_x = area.x
                    else:
                        base_x = area.x
                    x = base_x + line.x_offset - node.text_scroll_x

                    clusters = getattr(line, "clusters", ())
                    if node.text_letter_spacing and clusters:
                        for cluster in clusters:
                            start = cluster.start - line.start
                            end = cluster.end - line.start
                            text = line.text[start:end]
                            if text:
                                self.renderer.draw_text(
                                    text,
                                    x + cluster.x,
                                    origin_y + line.baseline,
                                    color=default_color,
                                    font=font,
                                )
                    elif line.paint_runs:
                        self._paint_text_runs(line, x, origin_y, default_color, opacity)
                    elif line.glyph_runs:
                        if not callable(draw_glyph_run):
                            raise RuntimeError(
                                "The active renderer cannot draw shaped glyph runs. "
                                "Use RenderBackend or a renderer implementing draw_glyph_run()."
                            )
                        for glyph_run in line.glyph_runs:
                            draw_glyph_run(
                                glyph_run.glyph_ids,
                                glyph_run.positions,
                                x,
                                origin_y + line.baseline,
                                color=default_color,
                                typeface=glyph_run.typeface,
                                size=glyph_run.font_size,
                            )
                    else:
                        self.renderer.draw_text(
                            line.text,
                            x,
                            origin_y + line.baseline,
                            color=default_color,
                            font=font,
                        )

                    paragraph = markers_by_line.get(line_index)
                    if paragraph is not None:
                        marker_x = (
                            area.x
                            + max(
                                0.0,
                                paragraph.style.effective_left_indent
                                - paragraph.style.marker_indent,
                            )
                            - node.text_scroll_x
                        )
                        marker_color = apply_opacity(
                            paragraph.style.marker_color
                            if paragraph.style.marker_color is not None
                            else node.text_color or self.default_text_color,
                            opacity,
                        )
                        self.renderer.draw_text(
                            paragraph.style.marker,
                            marker_x,
                            origin_y + line.baseline,
                            color=marker_color,
                            font=font,
                        )
            elif node.text:
                baseline = (
                    area.y + (area.height + node.font_size * 0.72) / 2.0 - node.text_scroll_y
                )
                text_x = origin_x
                if node.text_align in ("center", "end"):
                    approx_width = len(node.text) * node.font_size * 0.52
                    if node.text_align == "center":
                        text_x = (
                            area.x
                            + max(0.0, (area.width - approx_width) / 2.0)
                            - node.text_scroll_x
                        )
                    else:
                        text_x = area.right - approx_width - node.text_scroll_x
                self.renderer.draw_text(
                    node.text,
                    text_x,
                    baseline,
                    color=apply_opacity(node.text_color or self.default_text_color, opacity),
                    font=font,
                )

            self._paint_text_composition(node, opacity, layout, origin_x, origin_y)
            self._paint_text_caret(node, opacity, layout, origin_x, origin_y)
        finally:
            if clip:
                self.renderer.restore()

    def _paint_children(self, node, child_opacity: float, viewport=None) -> None:
        save = getattr(self.renderer, "save", None)
        clip_rect = getattr(self.renderer, "clip_rect", None)
        restore = getattr(self.renderer, "restore", None)
        can_clip = callable(save) and callable(clip_rect) and callable(restore)

        def _intersect_vp(area):
            if viewport is None:
                return (area.x, area.y, area.right, area.bottom)
            return (
                max(viewport[0], area.x),
                max(viewport[1], area.y),
                min(viewport[2], area.right),
                min(viewport[3], area.bottom),
            )

        if node.kind == "scroll" and can_clip:
            area = node.content_bounds
            child_vp = _intersect_vp(area)
            save()
            try:
                clip_rect(area.x, area.y, area.width, area.height)
                for child in node.children:
                    self._paint_node(child, child_opacity, child_vp)
            finally:
                restore()
            self._paint_scrollbar(node, child_opacity)
        elif node.clip_children and can_clip:
            area = node.content_bounds
            child_vp = _intersect_vp(area)
            save()
            try:
                clip_rect(area.x, area.y, area.width, area.height)
                for child in node.children:
                    self._paint_node(child, child_opacity, child_vp)
            finally:
                restore()
        else:
            for child in node.children:
                self._paint_node(child, child_opacity, viewport)

    def _paint_text_runs(self, line, line_x: float, origin_y: float, default_color, opacity: float) -> None:
        """Render per-span typography while retaining shared line geometry."""
        draw_glyph_run = getattr(self.renderer, "draw_glyph_run", None)
        draw_rect = getattr(self.renderer, "draw_rect", None)
        baseline = origin_y + line.baseline
        for run in line.paint_runs:
            run_x = line_x + run.x
            color = apply_opacity(run.color, opacity) if run.color is not None else default_color
            if run.background is not None and callable(draw_rect):
                draw_rect(
                    run_x,
                    origin_y + line.top,
                    run.width,
                    line.height or 1.0,
                    apply_opacity(run.background, opacity),
                )
            if run.glyph_runs:
                if not callable(draw_glyph_run):
                    raise RuntimeError(
                        "The active renderer cannot draw shaped glyph runs. "
                        "Use RenderBackend or a renderer implementing draw_glyph_run()."
                    )
                for glyph_run in run.glyph_runs:
                    draw_glyph_run(
                        glyph_run.glyph_ids,
                        glyph_run.positions,
                        line_x,
                        baseline,
                        color=color,
                        typeface=glyph_run.typeface,
                        size=glyph_run.font_size,
                    )
            else:
                self.renderer.draw_text(
                    run.text, run_x, baseline, color=color, font=run.font_config
                )
            if run.underline and callable(draw_rect):
                underline_y = baseline + max(1.0, run.font_config.size * 0.08)
                draw_rect(
                    run_x,
                    underline_y,
                    run.width,
                    max(1.0, run.font_config.size / 16.0),
                    color,
                )

    def _paint_text_selection(self, node, opacity: float, layout, origin_x: float, origin_y: float) -> None:
        """Paint measured selection backgrounds below the glyphs."""
        draw_rect = getattr(self.renderer, "draw_rect", None)
        selection = node.text_selection
        if not callable(draw_rect) or opacity <= 0 or selection is None or selection[0] == selection[1]:
            return
        if layout is not None and callable(getattr(layout, "selection_rects", None)):
            for x, y, width, height in layout.selection_rects(*selection):
                if width > 0 and height > 0:
                    draw_rect(
                        origin_x + x,
                        origin_y + y,
                        width,
                        height,
                        apply_opacity(node.text_selection_color, opacity),
                    )
        else:
            start, end = sorted(selection)
            char_width = node.font_size * 0.55
            draw_rect(
                origin_x + start * char_width,
                origin_y,
                max(0.0, (end - start) * char_width),
                max(node.font_size * 1.35, 1.0),
                apply_opacity(node.text_selection_color, opacity),
            )

    def _paint_text_composition(self, node, opacity: float, layout, origin_x: float, origin_y: float) -> None:
        """Underline the active IME pre-edit range without changing committed text."""
        draw_rect = getattr(self.renderer, "draw_rect", None)
        composition = node.text_composition
        if (
            not callable(draw_rect)
            or opacity <= 0
            or composition is None
            or composition[0] == composition[1]
        ):
            return
        color = apply_opacity(node.text_composition_color, opacity)
        if layout is not None and callable(getattr(layout, "selection_rects", None)):
            for x, y, width, height in layout.selection_rects(*composition):
                if width > 0 and height > 0:
                    underline_y = origin_y + y + max(0.0, height - 1.5)
                    draw_rect(origin_x + x, underline_y, width, 1.5, color)
            return
        start, end = sorted(composition)
        char_width = node.font_size * 0.55
        line_height = max(node.font_size * 1.35, 1.0)
        draw_rect(
            origin_x + start * char_width,
            origin_y + line_height - 1.5,
            max(0.0, (end - start) * char_width),
            1.5,
            color,
        )

    def _paint_text_caret(self, node, opacity: float, layout, origin_x: float, origin_y: float) -> None:
        """Paint the insertion caret after glyphs so it remains visible."""
        draw_rect = getattr(self.renderer, "draw_rect", None)
        if (
            not callable(draw_rect)
            or opacity <= 0
            or not node.accessibility_focused
            or node.text_cursor is None
        ):
            return
        if layout is not None and callable(getattr(layout, "caret_position", None)):
            x, y, line_index = layout.caret_position(node.text_cursor)
            height = layout.lines[line_index].height or layout.line_height
            height = min(height, max(1.0, node.bounds.height - (y - node.text_scroll_y)))
        else:
            text = node.text or ""
            cursor = min(len(text), max(0, node.text_cursor))
            before = text[:cursor]
            line_index = before.count("\n")
            line_text = before.rsplit("\n", 1)[-1]
            x = len(line_text) * node.font_size * 0.55
            y = line_index * node.font_size * 1.35
            height = node.font_size * 1.35
        draw_rect(
            origin_x + x,
            origin_y + y,
            node.text_caret_width,
            max(1.0, height),
            apply_opacity(node.text_caret_color, opacity),
        )

    def _paint_focus_ring(self, node, bounds, opacity: float) -> None:
        """Paint a crisp keyboard ring with a soft, separated halo."""
        draw_stroke = getattr(self.renderer, "draw_stroke_rect", None)
        visibility_node = getattr(node, "_focus_visibility_node", None)
        is_keyboard_focused = (
            visibility_node.focus_visible if visibility_node is not None else node.focus_visible
        )
        if not is_keyboard_focused or node.focus_ring_width <= 0:
            return
        r = bounds if bounds.width > 0 and bounds.height > 0 else node.bounds
        if r.width <= 0 or r.height <= 0 or opacity <= 0:
            return
        ring_color = node.focus_ring_color or 0xFF0088FF
        ring_w = min(3.0, max(1.5, float(node.focus_ring_width)))
        halo_offset = 3.5
        halo_radius = (node.radius + halo_offset) if node.radius > 0 else 4.0

        if not callable(draw_stroke):
            return
        draw_stroke(
            r.x - halo_offset,
            r.y - halo_offset,
            r.width + halo_offset * 2.0,
            r.height + halo_offset * 2.0,
            apply_opacity(ring_color, opacity * 0.14),
            stroke_width=ring_w + 3.0,
            radius=halo_radius,
        )
        draw_stroke(
            r.x - 1.5,
            r.y - 1.5,
            r.width + 3.0,
            r.height + 3.0,
            apply_opacity(ring_color, opacity * 0.92),
            stroke_width=ring_w,
            radius=max(2.0, node.radius + 1.5),
        )

    def _paint_scrollbar(self, node, opacity: float = 1.0) -> None:
        """Paint a subtle vertical/horizontal thumb when content overflows."""
        if not callable(getattr(self.renderer, "draw_rect", None)):
            return
        thumb = apply_opacity(TOKEN_COLOR_LIGHT_MUTED, 0.5)
        v = node.content_bounds
        if node.max_scroll_y > 0 and v.height > 0 and node.content_size.height > 0:
            thickness = 4.0
            thumb_h = max(18.0, v.height * v.height / node.content_size.height)
            travel = max(0.0, v.height - thumb_h)
            y = v.y + (node.scroll_y / node.max_scroll_y) * travel
            self.renderer.draw_rect(
                v.right - thickness,
                y,
                thickness,
                thumb_h,
                apply_opacity(thumb, opacity),
                radius=2,
            )
        if node.max_scroll_x > 0 and v.width > 0 and node.content_size.width > 0:
            thickness = 4.0
            thumb_w = max(18.0, v.width * v.width / node.content_size.width)
            travel = max(0.0, v.width - thumb_w)
            x = v.x + (node.scroll_x / node.max_scroll_x) * travel
            self.renderer.draw_rect(
                x,
                v.bottom - thickness,
                thumb_w,
                thickness,
                apply_opacity(thumb, opacity),
                radius=2,
            )


__all__ = ["LayoutTreePainter", "apply_opacity", "parse_color"]