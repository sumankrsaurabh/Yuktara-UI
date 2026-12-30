"""Optional native layout acceleration for simple retained trees."""
from __future__ import annotations

from core.units import sp
from importlib import import_module
from math import isfinite

from .geometry import Alignment, MainAxisAlignment, Rect, Size
from .node import LayoutNode

try:
    _native_layout_module = import_module(f"{__package__}._layout_accel")
except ModuleNotFoundError as exc:
    if exc.name != f"{__package__}._layout_accel":
        raise
    _native_layout_module = None

_native_layout_tree = (
    getattr(_native_layout_module, "NativeLayoutTree", None)
    if _native_layout_module is not None
    else None
)
_native_lazy_range = (
    getattr(_native_layout_module, "lazy_range", None)
    if _native_layout_module is not None
    else None
)
_native_lazy_boxes_type = (
    getattr(_native_layout_module, "NativeLazyBoxes", None)
    if _native_layout_module is not None
    else None
)


def lazy_visible_range(count, extent, spacing, viewport, offset, overscan):
    """Return the native lazy-scroll window, or None when unsupported."""
    if not callable(_native_lazy_range):
        return None
    return _native_lazy_range(count, extent, spacing, viewport, offset, overscan)


def create_native_lazy_boxes(colors):
    """Create a Rust-owned fixed-color lazy item source, or return None."""
    if _native_lazy_boxes_type is None:
        return None
    return _native_lazy_boxes_type(colors)


_KIND_CODES = {
    "box": 0,
    "row": 1,
    "column": 2,
    "text": 3,
    "stack": 4,
    "scroll": 5,
    "grid": 6,
    "responsive": 7,
    "adaptive": 8,
}
_SCROLL_AXIS_CODES = {"vertical": 0, "horizontal": 1, "both": 2}
_ALIGNMENT_CODES = {
    Alignment.START: 0,
    Alignment.CENTER: 1,
    Alignment.END: 2,
    Alignment.STRETCH: 3,
    Alignment.BASELINE: 4,
}
_ALIGN_CONTENT_CODES = {
    **_ALIGNMENT_CODES,
}
_MAIN_ALIGNMENT_CODES = {
    MainAxisAlignment.START: 0,
    MainAxisAlignment.CENTER: 1,
    MainAxisAlignment.END: 2,
    MainAxisAlignment.SPACE_BETWEEN: 3,
    MainAxisAlignment.SPACE_AROUND: 4,
    MainAxisAlignment.SPACE_EVENLY: 5,
}
_MAX_GRID_EXTENT = 1_000_000


def _native_children(fields):
    kind = fields.kind
    if kind == "responsive":
        variants = getattr(fields, "responsive_variants", None)
        if not isinstance(variants, (tuple, list)) or not variants:
            return None
        children = []
        thresholds = []
        for variant in variants:
            if (
                not isinstance(variant, (tuple, list))
                or len(variant) != 2
                or type(variant[1]) is not LayoutNode
                or isinstance(variant[0], bool)
                or not isinstance(variant[0], (int, float))
                or not isfinite(float(variant[0]))
                or variant[0] < 0
                or thresholds and variant[0] <= thresholds[-1]
            ):
                return None
            children.append(variant[1])
            thresholds.append(float(variant[0]))
        return children, thresholds
    if kind == "adaptive":
        variants = getattr(fields, "adaptive_variants", None)
        if not isinstance(variants, (tuple, list)) or not variants:
            return None
        children = []
        thresholds = []
        seen = set()
        for variant in variants:
            if (
                not isinstance(variant, (tuple, list))
                or len(variant) != 3
                or type(variant[2]) is not LayoutNode
                or any(
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not isfinite(float(value))
                    or value < 0
                    for value in variant[:2]
                )
            ):
                return None
            threshold = (float(variant[0]), float(variant[1]))
            if threshold in seen:
                return None
            seen.add(threshold)
            children.append(variant[2])
            thresholds.extend(threshold)
        return children, thresholds
    return fields.children, []


def _dimension(value) -> float | None:
    if value is None:
        return -1.0
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not isfinite(number) or number < 0:
        return None
    return number


def _length(value) -> float | None:
    if isinstance(value, str):
        text = value.strip()
        if not text.endswith("%"):
            return None
        try:
            percentage = float(text[:-1].strip())
        except ValueError:
            return None
        if not isfinite(percentage) or percentage < 0:
            return None
        return -2.0 - percentage
    return _dimension(value)


def _offset(value) -> tuple[int, float] | None:
    if value is None:
        return (0, 0.0)
    if isinstance(value, str):
        text = value.strip()
        if not text.endswith("%"):
            return None
        try:
            percentage = float(text[:-1].strip())
        except ValueError:
            return None
        return (2, percentage) if isfinite(percentage) else None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return (1, number) if isfinite(number) else None


def _size_from_validated(width: float, height: float, previous=None) -> Size:
    if type(previous) is Size and previous.width == width and previous.height == height:
        return previous
    value = object.__new__(Size)
    object.__setattr__(value, "width", width)
    object.__setattr__(value, "height", height)
    return value


def _rect_from_validated(x: float, y: float, width: float, height: float, previous=None) -> Rect:
    if (
        type(previous) is Rect
        and previous.x == x
        and previous.y == y
        and previous.width == width
        and previous.height == height
    ):
        return previous
    value = object.__new__(Rect)
    object.__setattr__(value, "x", x)
    object.__setattr__(value, "y", y)
    object.__setattr__(value, "width", width)
    object.__setattr__(value, "height", height)
    return value


def _native_text_metrics(engine, node: LayoutNode, fields):
    measurer = engine.text_measurer
    measure = getattr(measurer, "measure", None)
    if (
        not callable(measure)
        or node.text_wrap
        or node.text_max_lines is not None
        or node.text_line_height is not None
        or node.text_paragraph_styles
        or node.text_clip
        or node.text_cursor is not None
        or node.text_layout_provider is not None
    ):
        return None

    from core.typography import FontConfig

    config_for = getattr(measurer, "config_for", None)
    config = (
        config_for(fields.font_family, fields.font_size, fields.font_weight)
        if callable(config_for)
        else FontConfig(
            family=fields.font_family,
            size=sp(fields.font_size),
            weight=fields.font_weight,
        )
    )
    options = {
        "max_width": None,
        "wrap": False,
        "line_height": None,
        "max_lines": None,
        "style_spans": fields.text_style_spans,
        "paragraph_styles": (),
    }
    if fields.text_letter_spacing:
        options["letter_spacing"] = fields.text_letter_spacing
    text_layout = measure(fields.text or "", config, **options)
    width = float(text_layout.width)
    height = float(text_layout.height)
    if not isfinite(width) or width < 0 or not isfinite(height) or height < 0:
        return None
    node.text_layout = text_layout
    baseline = fields.baseline
    if baseline is None and text_layout.lines:
        baseline = text_layout.lines[0].baseline + fields.padding.top
    return width, height, baseline


def _text_measurement_signature(engine, nodes):
    if engine.text_measurer is None:
        return None
    return (
        id(engine.text_measurer),
        tuple(
            (
                _node.text,
                _node.font_family,
                _node.font_size,
                _node.font_weight,
                _node.text_wrap,
                _node.text_line_height,
                _node.text_max_lines,
                _node.text_style_spans,
                _node.text_paragraph_styles,
                _node.text_letter_spacing,
                _node.text_clip,
                _node.text_cursor,
                id(_node.text_layout_provider),
                _node.baseline,
                _node.padding,
            )
            for _node, fields, _parent in nodes
            if fields.kind == "text"
        ),
    )


def _build_tree_cache(root: LayoutNode, engine):
    nodes = []
    indices = {}
    pending = [(root, None)]
    while pending:
        node, parent_index = pending.pop()
        if type(node) is not LayoutNode:
            return None
        fields = node
        identity = id(node)
        if identity in indices:
            return None
        index = len(nodes)
        indices[identity] = index
        nodes.append((node, fields, parent_index))
        native_children = _native_children(fields)
        if native_children is None:
            return None
        for child in reversed(native_children[0]):
            pending.append((child, index))

    specs = []
    text_metrics = {}
    if engine.text_measurer is not None:
        if any(fields.kind in ("responsive", "adaptive") for _node, fields, _parent in nodes):
            return None
        for index, (node, fields, _parent_index) in enumerate(nodes):
            if fields.kind == "text":
                metrics = _native_text_metrics(engine, node, fields)
                if metrics is None:
                    return None
                text_metrics[index] = metrics

    for node_index, (_node, fields, _parent_index) in enumerate(nodes):
        kind_name = fields.kind
        native_text = text_metrics.get(node_index)
        node_rev = getattr(fields, "_layout_revision", 0)
        if native_text is None and kind_name not in ("responsive", "adaptive", "custom", "grid"):
            cached_spec = getattr(fields, "_cached_node_spec", None)
            if cached_spec is not None and cached_spec[0] == node_rev:
                base = cached_spec[1]
                children = fields.children
                specs.append((
                    base[0],
                    base[1],
                    base[2],
                    base[3],
                    base[4],
                    base[5],
                    base[6],
                    base[7],
                    base[8],
                    base[9],
                    base[10],
                    [indices[id(child)] for child in children] if children else [],
                ))
                continue
        native_offset = getattr(fields, "_native_offset", None)
        native_zoom = getattr(fields, "_native_zoom", None)
        if kind_name == "custom":
            if getattr(fields, "custom_layout", None) is None:
                return None
            if native_offset is not None:
                if (
                    not isinstance(native_offset, tuple)
                    or len(native_offset) != 2
                    or any(
                        isinstance(value, bool) or not isinstance(value, (int, float))
                        for value in native_offset
                    )
                ):
                    return None
                try:
                    native_offset = tuple(float(value) for value in native_offset)
                    policy_offset = (
                        float(fields.custom_layout.x),
                        float(fields.custom_layout.y),
                    )
                except OverflowError:
                    return None
                except (AttributeError, TypeError, ValueError):
                    return None
                if policy_offset != native_offset or not all(map(isfinite, native_offset)):
                    return None
                kind = 9
            elif native_zoom is not None:
                if (
                    not isinstance(native_zoom, tuple)
                    or len(native_zoom) != 3
                    or any(
                        isinstance(value, bool) or not isinstance(value, (int, float))
                        for value in native_zoom
                    )
                ):
                    return None
                try:
                    native_zoom = tuple(float(value) for value in native_zoom)
                except OverflowError:
                    return None
                if (
                    not all(map(isfinite, native_zoom))
                    or native_zoom[0] < 1.0
                ):
                    return None
                kind = 10
            else:
                return None
        else:
            kind = _KIND_CODES.get(kind_name)
        width = _length(getattr(fields, "width", None))
        height = _length(getattr(fields, "height", None))
        min_width = _length(getattr(fields, "min_width", None))
        max_width = _length(getattr(fields, "max_width", None))
        min_height = _length(getattr(fields, "min_height", None))
        max_height = _length(getattr(fields, "max_height", None))
        native_text = text_metrics.get(node_index)
        baseline = _dimension(
            native_text[2] if native_text is not None else getattr(fields, "baseline", None)
        )
        grid_min_column_width = _dimension(fields.grid_min_column_width)
        grid_column_gap = _dimension(fields.grid_column_gap)
        grid_row_gap = _dimension(fields.grid_row_gap)
        grid_row = fields.grid_row
        grid_column = fields.grid_column
        grid_row_span = fields.grid_row_span
        grid_column_span = fields.grid_column_span
        native_children = _native_children(fields)
        if native_children is None:
            return None
        children, variant_values = native_children
        if kind == 9:
            variant_values = list(native_offset)
        elif kind == 10:
            variant_values = list(native_zoom)
        position = {"flow": 0, "absolute": 1}.get(fields.position)
        offsets = tuple(_offset(getattr(fields, field)) for field in ("left", "right", "top", "bottom"))
        valid_grid_item = (
            all(
                coordinate is None
                or (
                    isinstance(coordinate, int)
                    and not isinstance(coordinate, bool)
                    and 0 <= coordinate <= _MAX_GRID_EXTENT
                )
                for coordinate in (grid_row, grid_column)
            )
            and all(
                isinstance(span, int)
                and not isinstance(span, bool)
                and 1 <= span <= _MAX_GRID_EXTENT
                for span in (grid_row_span, grid_column_span)
            )
            and (grid_row or 0) + grid_row_span <= _MAX_GRID_EXTENT
            and (grid_column or 0) + grid_column_span <= _MAX_GRID_EXTENT
            and grid_row_span * grid_column_span <= _MAX_GRID_EXTENT
        )
        if (
            kind is None
            or width is None
            or height is None
            or min_width is None
            or max_width is None
            or min_height is None
            or max_height is None
            or baseline is None
            or grid_min_column_width is None
            or grid_column_gap is None
            or grid_row_gap is None
            or isinstance(fields.grid_columns, bool)
            or not isinstance(fields.grid_columns, int)
            or fields.grid_columns < 1
            or not valid_grid_item
            or position is None
            or any(offset is None for offset in offsets)
            or getattr(fields, "custom_layout", None) is not None and kind not in (9, 10)
            or getattr(fields, "_lazy_collection", None) is not None
        ):
            return None
        for minimum, maximum in ((min_width, max_width), (min_height, max_height)):
            if minimum == -1.0 or maximum == -1.0:
                continue
            if minimum <= -2.0 and maximum <= -2.0:
                if minimum < maximum:
                    return None
            elif minimum >= 0.0 and maximum >= 0.0:
                if minimum > maximum:
                    return None
        if kind_name == "text" and children:
            return None
        if kind_name not in (
            "row", "column", "stack", "scroll", "grid", "responsive", "adaptive"
        ) and children and kind_name != "box" and kind not in (9, 10):
            return None
        if kind in (9, 10) and len(children) != 1:
            return None
        align = _ALIGNMENT_CODES.get(fields.align)
        cross = _ALIGNMENT_CODES.get(fields.cross_align)
        align_self = (
            255 if fields.align_self is None
            else _ALIGNMENT_CODES.get(fields.align_self)
        )
        main = _MAIN_ALIGNMENT_CODES.get(fields.main_align)
        align_content = _ALIGN_CONTENT_CODES.get(fields.align_content)
        scroll_axis = _SCROLL_AXIS_CODES.get(fields.scroll_axis)
        if (
            align is None
            or cross is None
            or main is None
            or align_self is None
            or align_content is None
            or scroll_axis is None
        ):
            return None
        if fields.grid_columns > 1_000_000:
            return None
        if kind_name == "grid":
            occupied = set()
            occupied_count = 0
            for child in children:
                if child.position == "absolute" or (
                    child.grid_row is None and child.grid_column is None
                ):
                    continue
                row = child.grid_row or 0
                column = child.grid_column or 0
                cells = child.grid_row_span * child.grid_column_span
                occupied_count += cells
                if occupied_count > _MAX_GRID_EXTENT:
                    return None
                for grid_row in range(row, row + child.grid_row_span):
                    for grid_column in range(column, column + child.grid_column_span):
                        cell = (grid_row, grid_column)
                        if cell in occupied:
                            return None
                        occupied.add(cell)
        text_line_height = getattr(fields, "text_line_height", None)
        line_height = _dimension(text_line_height)
        if text_line_height is not None and line_height is None:
            return None
        padding = fields.padding
        spacing = _dimension(fields.spacing)
        wrap_spacing = _dimension(fields.wrap_spacing)
        weight = _dimension(fields.weight)
        flex_basis = _length(fields.flex_basis)
        if (
            spacing is None
            or wrap_spacing is None
            or weight is None
            or flex_basis is None
        ):
            return None
        offset_mask = sum(offset[0] << (index * 2) for index, offset in enumerate(offsets))
        floats = [
            width,
            height,
            native_text[0] if native_text is not None else fields.intrinsic_size.width,
            native_text[1] if native_text is not None else fields.intrinsic_size.height,
            padding.top,
            padding.right,
            padding.bottom,
            padding.left,
            spacing,
            line_height if line_height not in (None, 0.0) else -1.0,
            wrap_spacing,
            weight,
            flex_basis,
            min_width,
            max_width,
            min_height,
            max_height,
            baseline,
            *(offset[1] for offset in offsets),
            float(fields.grid_columns),
            grid_min_column_width,
            grid_column_gap,
            grid_row_gap,
            -1.0 if grid_row is None else float(grid_row),
            -1.0 if grid_column is None else float(grid_column),
            float(grid_row_span),
            float(grid_column_span),
            *variant_values,
        ]
        if native_text is None and kind_name not in ("responsive", "adaptive", "custom", "grid"):
            object.__setattr__(fields, "_cached_node_spec", (
                node_rev,
                (
                    kind,
                    floats,
                    align,
                    main,
                    cross,
                    align_self,
                    scroll_axis,
                    bool(fields.flex_wrap),
                    align_content,
                    position,
                    offset_mask,
                ),
            ))
        specs.append((
            kind,
            floats,
            align,
            main,
            cross,
            align_self,
            scroll_axis,
            bool(fields.flex_wrap),
            align_content,
            position,
            offset_mask,
            [indices[id(child)] for child in children] if children else [],
        ))

    revisions = tuple(getattr(fields, "_layout_revision", 0) for _node, fields, _parent in nodes)
    child_snapshots = tuple(
        tuple(map(id, fields.children)) for _node, fields, _parent in nodes
    )
    scroll_indices = tuple(
        index for index, (_node, fields, _parent) in enumerate(nodes)
        if fields.kind == "scroll"
    )
    wrap_indices = tuple(
        index for index, (_node, fields, _parent) in enumerate(nodes)
        if fields.kind in ("row", "column") and fields.flex_wrap
    )
    background_indices = tuple(
        index for index, (_node, fields, _parent) in enumerate(nodes)
        if fields.fit_background_to_content
    )
    node_indices = {id(node): index for index, (node, _fields, _parent) in enumerate(nodes)}
    has_variants = any(
        fields.kind in ("responsive", "adaptive")
        for _node, fields, _parent in nodes
    )
    has_inactive_children = any(
        (fields.kind == "scroll" and len(fields.children) > 1)
        or (
            fields.kind == "box"
            and sum(1 for c in fields.children if c.position != "absolute") > 1
        )
        for _node, fields, _parent in nodes
    )
    return (
        nodes,
        specs,
        revisions,
        child_snapshots,
        scroll_indices,
        wrap_indices,
        background_indices,
        node_indices,
        has_variants or has_inactive_children,
    )


def _cache_matches(root: LayoutNode, cache, engine) -> bool:
    if cache is None:
        return False
    (
        nodes,
        revisions,
        child_snapshots,
        _child_indices,
        _scroll_indices,
        _wrap_indices,
        _wrap_index_set,
        _background_indices,
        _node_indices,
        _has_variants,
        _last_layout_key,
        _native_tree,
        text_signature,
    ) = cache
    if nodes[0][0] is not root:
        return False
    if text_signature != _text_measurement_signature(engine, nodes):
        return False
    for (_node, fields, _parent), revision, original_children in zip(
        nodes, revisions, child_snapshots
    ):
        if getattr(fields, "_layout_revision", 0) != revision:
            return False
        children = fields.children
        if not children:
            if original_children:
                return False
        elif len(children) != len(original_children) or tuple(map(id, children)) != original_children:
            return False
        native_offset = getattr(fields, "_native_offset", None)
        if native_offset is not None:
            policy = getattr(fields, "custom_layout", None)
            if (
                policy is None
                or getattr(policy, "x", None) != native_offset[0]
                or getattr(policy, "y", None) != native_offset[1]
            ):
                return False
    return True


def layout_simple_tree(engine, root: LayoutNode, bounds: Rect) -> bool:
    """Run the native batch layout for the deliberately small compatible subset."""
    if _native_layout_tree is None:
        return False

    cache = engine.__dict__.get("_rust_layout_cache")
    cache_hit = _cache_matches(root, cache, engine)
    if not cache_hit:
        built = _build_tree_cache(root, engine)
        if built is None:
            cache = None
        else:
            (
                nodes,
                specs,
                revisions,
                child_snapshots,
                scroll_indices,
                wrap_indices,
                background_indices,
                node_indices,
                has_variants,
            ) = built
            child_indices = tuple(
                tuple(
                    child for child in spec[11]
                    if nodes[child][1].position != "absolute"
                )
                for spec in specs
            )
            wrap_index_set = frozenset(wrap_indices)
            text_sig = _text_measurement_signature(engine, nodes)
            native_tree = None
            if (
                cache is not None
                and len(nodes) >= 32
                and len(nodes) == len(cache[0])
                and hasattr(cache[11], "patch")
                and text_sig == cache[12]
            ):
                prev_nodes = cache[0]
                prev_revs = cache[1]
                prev_children = cache[2]
                changed = [
                    i
                    for i in range(len(nodes))
                    if (
                        nodes[i][0] is not prev_nodes[i][0]
                        or revisions[i] != prev_revs[i]
                        or child_snapshots[i] != prev_children[i]
                    )
                ]
                if 0 < len(changed) <= len(nodes) // 4:
                    try:
                        cache[11].patch([(i, specs[i]) for i in changed])
                        native_tree = cache[11]
                    except ValueError:
                        native_tree = None
            if native_tree is None:
                native_tree = _native_layout_tree(specs)
            cache = [
                nodes,
                revisions,
                child_snapshots,
                child_indices,
                scroll_indices,
                wrap_indices,
                wrap_index_set,
                background_indices,
                node_indices,
                has_variants,
                None,
                native_tree,
                text_sig,
            ]
        engine.__dict__["_rust_layout_cache"] = cache
    if cache is None:
        return False
    (
        nodes,
        _revisions,
        _child_snapshots,
        child_indices,
        scroll_indices,
        wrap_indices,
        wrap_index_set,
        background_indices,
        node_indices,
        has_variants,
        last_layout_key,
        native_tree,
        _text_signature,
    ) = cache

    scroll_offsets = []
    for index in scroll_indices:
        node = nodes[index][0]
        scroll_x = _dimension(node.scroll_x)
        scroll_y = _dimension(node.scroll_y)
        if scroll_x is None or scroll_x < 0.0 or scroll_y is None or scroll_y < 0.0:
            return False
        scroll_offsets.append((scroll_x, scroll_y))

    layout_key = (
        bounds.x,
        bounds.y,
        bounds.width,
        bounds.height,
        tuple(scroll_offsets) if scroll_offsets else (),
    )
    if (
        cache_hit
        and last_layout_key == layout_key
        and not hasattr(native_tree, "layout_deltas")
    ):
        native_tree.layout(
            (bounds.x, bounds.y, bounds.width, bounds.height), scroll_offsets
        )
        engine.measure_calls += len(nodes)
        engine.arrange_calls += len(nodes)
        return True
    if (
        cache_hit
        and last_layout_key is not None
        and not scroll_indices
        and not wrap_indices
        and not has_variants
        and not background_indices
        and hasattr(native_tree, "layout_deltas")
    ):
        if last_layout_key == layout_key:
            engine.measure_calls += len(nodes)
            engine.arrange_calls += len(nodes)
            return True
        deltas = native_tree.layout_deltas(
            (bounds.x, bounds.y, bounds.width, bounds.height), scroll_offsets
        )
        if deltas is not None:
            any_ms_changed = False
            for (
                index,
                measured_width,
                measured_height,
                x,
                y,
                width,
                height,
                cx,
                cy,
                cwidth,
                cheight,
            ) in deltas:
                _node, fields, _parent_index = nodes[index]
                layout = fields.layout
                prev_ms = layout.measured_size
                measured_size = _size_from_validated(
                    measured_width, measured_height, prev_ms
                )
                if measured_size is not prev_ms:
                    any_ms_changed = True
                node_bounds = _rect_from_validated(x, y, width, height, layout.bounds)
                layout.measured_size = measured_size
                layout.bounds = node_bounds
                layout.content_bounds = _rect_from_validated(
                    cx, cy, cwidth, cheight, layout.content_bounds
                )
                layout.background_bounds = node_bounds
                baseline = fields.baseline
                if (
                    baseline is None
                    and fields.kind == "text"
                    and engine.text_measurer is not None
                    and _node.text_layout is not None
                    and _node.text_layout.lines
                ):
                    baseline = _node.text_layout.lines[0].baseline + fields.padding.top
                layout.first_baseline = (
                    min(measured_height, baseline)
                    if baseline is not None
                    else None if fields.kind == "text" else measured_height
                )
            if any_ms_changed:
                for index, (_node, fields, _parent_index) in enumerate(nodes):
                    if fields.kind in ("row", "column"):
                        child_indexes = child_indices[index]
                        if not child_indexes:
                            fields.layout.flex_lines = []
                            continue
                        horizontal = fields.kind == "row"
                        flow_children = [nodes[ci][0] for ci in child_indexes]
                        sizes = [nodes[ci][1].layout.measured_size for ci in child_indexes]
                        items_main = 0.0
                        cross = 0.0
                        if horizontal:
                            for size in sizes:
                                items_main += size.width
                                if size.height > cross:
                                    cross = size.height
                        else:
                            for size in sizes:
                                items_main += size.height
                                if size.width > cross:
                                    cross = size.width
                        fields.layout.flex_lines = [{
                            "children": flow_children,
                            "sizes": sizes,
                            "items_main": items_main,
                            "main": items_main + fields.spacing * (len(sizes) - 1),
                            "cross": cross,
                        }]
            cache[10] = layout_key
            engine.measure_calls += len(nodes)
            engine.arrange_calls += len(nodes)
            return True
    result = native_tree.layout(
        (bounds.x, bounds.y, bounds.width, bounds.height), scroll_offsets
    )
    if cache_hit and last_layout_key == layout_key:
        engine.measure_calls += len(nodes)
        engine.arrange_calls += len(nodes)
        return True
    status_offset = len(result) - len(nodes) * 3
    if len(result) < (
        len(nodes) * 10 + len(scroll_indices) * 6 + len(wrap_indices)
        + len(nodes) * 3
    ):
        return False
    active_variants = []
    for index in range(len(nodes)):
        width_error = result[status_offset + index * 3]
        height_error = result[status_offset + index * 3 + 1]
        active_value = result[status_offset + index * 3 + 2]
        active_variant = int(active_value)
        if (
            width_error not in (0.0, 1.0)
            or height_error not in (0.0, 1.0)
            or active_value != active_variant
            or active_variant < -1
        ):
            return False
        if width_error:
            raise ValueError("Resolved min_width cannot exceed max_width")
        if height_error:
            raise ValueError("Resolved min_height cannot exceed max_height")
        if has_variants:
            kind_name = nodes[index][1].kind
            if kind_name in ("responsive", "adaptive"):
                variants = getattr(
                    nodes[index][1],
                    "responsive_variants" if kind_name == "responsive" else "adaptive_variants",
                )
                if active_variant >= len(variants):
                    return False
            elif active_variant != -1:
                return False
        elif active_variant != -1:
            return False
        active_variants.append(active_variant)

    if has_variants:
        active_node_indices = set()
        pending = [0]
        while pending:
            index = pending.pop()
            if index in active_node_indices:
                continue
            active_node_indices.add(index)
            node, fields, _parent = nodes[index]
            kind_name = fields.kind
            if kind_name in ("responsive", "adaptive"):
                active_variant = active_variants[index]
                if active_variant < 0:
                    return False
                variant_name = (
                    "responsive_variants" if kind_name == "responsive" else "adaptive_variants"
                )
                variant = getattr(fields, variant_name)[active_variant]
                child = variant[1] if kind_name == "responsive" else variant[2]
                if (
                    node.responsive_active_index != active_variant
                    or len(fields.children) != 1
                    or fields.children[0] is not child
                ):
                    node.children = [child]
                    node.responsive_active_index = active_variant
                child_index = node_indices.get(id(child))
                if child_index is None:
                    return False
                pending.append(child_index)
            else:
                children = fields.children
                if kind_name == "scroll":
                    children = children[:1]
                elif kind_name == "box":
                    flow = [child for child in children if child.position != "absolute"]
                    children = [
                        child for child in children if child.position == "absolute"
                    ] + flow[:1]
                for child in children:
                    child_index = node_indices.get(id(child))
                    if child_index is None:
                        return False
                    pending.append(child_index)
    else:
        active_node_indices = None

    measured_sizes = []
    any_measured_changed = False
    wrapped_line_lengths = {}
    result_offset = 0
    for index, (_node, fields, _parent_index) in enumerate(nodes):
        is_active = active_node_indices is None or index in active_node_indices
        offset = result_offset
        measured_width = result[offset]
        measured_height = result[offset + 1]
        x = result[offset + 2]
        y = result[offset + 3]
        width = result[offset + 4]
        height = result[offset + 5]
        cx = result[offset + 6]
        cy = result[offset + 7]
        cwidth = result[offset + 8]
        cheight = result[offset + 9]
        layout = fields.layout
        if is_active:
            prev_ms = layout.measured_size
            measured_size = _size_from_validated(
                measured_width, measured_height, prev_ms
            )
            if measured_size is not prev_ms:
                any_measured_changed = True
            node_bounds = _rect_from_validated(x, y, width, height, layout.bounds)
            layout.measured_size = measured_size
            layout.bounds = node_bounds
            layout.content_bounds = _rect_from_validated(
                cx, cy, cwidth, cheight, layout.content_bounds
            )
            layout.background_bounds = node_bounds
            baseline = fields.baseline
            if (
                baseline is None
                and fields.kind == "text"
                and engine.text_measurer is not None
                and _node.text_layout is not None
                and _node.text_layout.lines
            ):
                baseline = _node.text_layout.lines[0].baseline + fields.padding.top
            layout.first_baseline = (
                min(measured_height, baseline)
                if baseline is not None
                else None if fields.kind == "text" else measured_height
            )
        else:
            measured_size = layout.measured_size
        measured_sizes.append(measured_size)
        if fields.kind == "scroll":
            if is_active:
                layout.content_size = _size_from_validated(
                    result[offset + 10],
                    result[offset + 11],
                    layout.content_size,
                )
                layout.max_scroll_x = result[offset + 12]
                layout.max_scroll_y = result[offset + 13]
                _node.scroll_x = result[offset + 14]
                _node.scroll_y = result[offset + 15]
            result_offset += 16
        else:
            result_offset += 10
        if index in wrap_index_set:
            line_count = int(result[result_offset])
            if line_count < 0 or result[result_offset] != line_count:
                return False
            result_offset += 1
            line_lengths = []
            for _ in range(line_count):
                line_length = int(result[result_offset])
                if line_length < 1 or result[result_offset] != line_length:
                    return False
                line_lengths.append(line_length)
                result_offset += 1
            if is_active and sum(line_lengths) != len(child_indices[index]):
                return False
            if is_active:
                wrapped_line_lengths[index] = line_lengths
        if fields.kind == "grid":
            columns = int(result[result_offset])
            rows = int(result[result_offset + 1])
            if (
                columns < (1 if is_active else 0)
                or rows < 0
                or result[result_offset] != columns
                or result[result_offset + 1] != rows
            ):
                return False
            result_offset += 2
            column_widths = result[result_offset:result_offset + columns]
            result_offset += columns
            row_heights = result[result_offset:result_offset + rows]
            result_offset += rows
            if len(column_widths) != columns or len(row_heights) != rows:
                return False
            flow_children = [
                child for child in fields.children
                if child.position != "absolute"
            ]
            placement_count_value = result[result_offset]
            placement_count = int(placement_count_value)
            if (
                placement_count < 0
                or placement_count_value != placement_count
                or is_active and placement_count != len(flow_children)
                or not is_active and placement_count != 0
            ):
                return False
            result_offset += 1
            placements = []
            if result_offset + placement_count * 4 > len(result):
                return False
            for child in (flow_children if is_active else ()):
                row_value, column_value, row_span_value, column_span_value = (
                    result[result_offset:result_offset + 4]
                )
                result_offset += 4
                row = int(row_value)
                column = int(column_value)
                row_span = int(row_span_value)
                column_span = int(column_span_value)
                if (
                    row < 0
                    or column < 0
                    or row_span < 1
                    or column_span < 1
                    or row_value != row
                    or column_value != column
                    or row_span_value != row_span
                    or column_span_value != column_span
                    or row + row_span > rows
                    or column + column_span > columns
                ):
                    return False
                placements.append((child, row, column, row_span, column_span))
            if is_active:
                layout.grid_actual_columns = columns
                layout.grid_actual_rows = rows
                layout.grid_column_widths = list(column_widths)
                layout.grid_row_heights = list(row_heights)
                layout.grid_placements = placements
    if result_offset != status_offset:
        return False

    if not (cache_hit and not any_measured_changed and not wrapped_line_lengths and not has_variants):
        for index, (_node, fields, _parent_index) in enumerate(nodes):
            if active_node_indices is not None and index not in active_node_indices:
                continue
            layout = fields.layout
            kind_name = fields.kind
            if kind_name in ("row", "column"):
                child_indexes = child_indices[index]
                if not child_indexes:
                    layout.flex_lines = []
                    continue
                horizontal = kind_name == "row"
                flow_children = [nodes[child_index][0] for child_index in child_indexes]
                if index not in wrapped_line_lengths:
                    sizes = [measured_sizes[child_index] for child_index in child_indexes]
                    items_main = 0.0
                    cross = 0.0
                    if horizontal:
                        for size in sizes:
                            items_main += size.width
                            if size.height > cross:
                                cross = size.height
                        cross_align = fields.cross_align
                        if cross_align == Alignment.BASELINE or any(
                            child.align_self == Alignment.BASELINE for child in flow_children
                        ):
                            max_above = 0.0
                            max_below = 0.0
                            for child, size in zip(flow_children, sizes):
                                if (child.align_self or cross_align) == Alignment.BASELINE:
                                    baseline = (
                                        child.first_baseline
                                        if child.first_baseline is not None
                                        else size.height
                                    )
                                    if baseline > max_above:
                                        max_above = baseline
                                    descent = size.height - baseline
                                    if descent > max_below:
                                        max_below = descent
                            if max_above + max_below > cross:
                                cross = max_above + max_below
                    else:
                        for size in sizes:
                            items_main += size.height
                            if size.width > cross:
                                cross = size.width
                    layout.flex_lines = [{
                        "children": flow_children,
                        "sizes": sizes,
                        "items_main": items_main,
                        "main": items_main + fields.spacing * (len(sizes) - 1),
                        "cross": cross,
                    }]
                    continue
                line_lengths = wrapped_line_lengths[index]
                lines = []
                child_offset = 0
                for line_length in line_lengths:
                    line_children = flow_children[child_offset:child_offset + line_length]
                    sizes = [
                        measured_sizes[child_index]
                        for child_index in child_indexes[child_offset:child_offset + line_length]
                    ]
                    items_main = sum(size.width if horizontal else size.height for size in sizes)
                    cross = max(
                        (size.height if horizontal else size.width for size in sizes),
                        default=0.0,
                    )
                    if horizontal and any(
                        (child.align_self or fields.cross_align) == Alignment.BASELINE
                        for child in line_children
                    ):
                        baselines = [
                            child.first_baseline
                            if child.first_baseline is not None
                            else size.height
                            for child, size in zip(line_children, sizes)
                            if (child.align_self or fields.cross_align) == Alignment.BASELINE
                        ]
                        descents = [
                            max(0.0, size.height - baseline)
                            for child, size in zip(line_children, sizes)
                            if (child.align_self or fields.cross_align) == Alignment.BASELINE
                            for baseline in [
                                child.first_baseline
                                if child.first_baseline is not None
                                else size.height
                            ]
                        ]
                        cross = max(cross, max(baselines, default=0.0) + max(descents, default=0.0))
                    main = items_main + fields.spacing * max(0, len(sizes) - 1)
                    lines.append({
                        "children": line_children,
                        "sizes": sizes,
                        "items_main": items_main,
                        "main": main,
                        "cross": cross,
                    })
                    child_offset += line_length
                layout.flex_lines = lines

    for index in background_indices:
        if active_node_indices is not None and index not in active_node_indices:
            continue
        _node, fields, _parent_index = nodes[index]
        layout = fields.layout
        node_bounds = layout.bounds
        if fields.kind == "text":
            text_layout = _node.text_layout
            text_height = (
                text_layout.height
                if text_layout is not None
                else fields.intrinsic_size.height
                if fields.intrinsic_size.height > 0
                else measured_sizes[index].height - fields.padding.vertical
            )
            content_height = (
                min(text_height, fields.text_line_height)
                if fields.text_line_height is not None
                else text_height
            )
        else:
            content_height = max(
                (
                    measured_sizes[child_index].height
                    for child_index in child_indices[index]
                ),
                default=0.0,
            )
        surface_height = min(
            node_bounds.height,
            max(
                0.0,
                content_height + fields.padding.vertical,
                _node.background_min_height,
            ),
        )
        top = node_bounds.y + (node_bounds.height - surface_height) / 2
        layout.background_bounds = _rect_from_validated(
            node_bounds.x,
            top,
            node_bounds.width,
            surface_height,
            layout.background_bounds,
        )

    cache[10] = layout_key
    engine.measure_calls += len(nodes)
    engine.arrange_calls += len(nodes)
    return True


__all__ = ["layout_simple_tree"]
