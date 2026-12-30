use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::types::PyBytes;
use rustybuzz::{shape, BufferClusterLevel, Direction, Face, UnicodeBuffer};
use unicode_segmentation::UnicodeSegmentation;
use yuktara_layout_core::{
    lazy_visible_range, wrap_text_lines_with_spacing, Alignment, Kind, LayoutTree, Length,
    MainAlignment, Node, Rect, ScrollAxis, Size,
};
mod rust_renderer;
mod sdl3_events;
mod sdl3_presenter;
mod sdl3_window;
type NodeSpec = (
    u8,
    Vec<f64>,
    u8,
    u8,
    u8,
    u8,
    u8,
    bool,
    u8,
    u8,
    u8,
    Vec<usize>,
);
fn optional_dimension(value: f64, name: &str) -> PyResult<Option<f64>> {
    if value == -1.0 {
        Ok(None)
    } else if value.is_finite() && value >= 0.0 {
        Ok(Some(value))
    } else {
        Err(PyValueError::new_err(format!(
            "{name} must be -1 or a finite non-negative number"
        )))
    }
}

fn optional_index(value: f64, name: &str) -> PyResult<Option<usize>> {
    if value == -1.0 {
        Ok(None)
    } else if value.is_finite() && value >= 0.0 && value.fract() == 0.0 {
        Ok(Some(value as usize))
    } else {
        Err(PyValueError::new_err(format!(
            "{name} must be -1 or a non-negative integer"
        )))
    }
}

fn positive_index(value: f64, name: &str) -> PyResult<usize> {
    if value.is_finite() && value >= 1.0 && value.fract() == 0.0 {
        Ok(value as usize)
    } else {
        Err(PyValueError::new_err(format!(
            "{name} must be a positive integer"
        )))
    }
}

fn optional_offset(code: u8, value: f64, name: &str) -> PyResult<Option<Length>> {
    if code == 0 {
        return Ok(None);
    }
    if !value.is_finite() {
        return Err(PyValueError::new_err(format!("{name} must be finite")));
    }
    match code {
        1 => Ok(Some(Length::Pixels(value))),
        2 => Ok(Some(Length::Percent(value))),
        _ => Err(PyValueError::new_err(format!("unsupported {name} unit"))),
    }
}

fn optional_length(value: f64, name: &str) -> PyResult<Option<Length>> {
    if value == -1.0 {
        Ok(None)
    } else if value.is_finite() && value >= 0.0 {
        Ok(Some(Length::Pixels(value)))
    } else if value.is_finite() && value <= -2.0 {
        Ok(Some(Length::Percent(-value - 2.0)))
    } else {
        Err(PyValueError::new_err(format!(
            "{name} must be a non-negative pixel or percentage length"
        )))
    }
}

fn alignment(value: u8, name: &str) -> PyResult<Alignment> {
    match value {
        0 => Ok(Alignment::Start),
        1 => Ok(Alignment::Center),
        2 => Ok(Alignment::End),
        3 => Ok(Alignment::Stretch),
        4 => Ok(Alignment::Baseline),
        _ => Err(PyValueError::new_err(format!("unsupported {name}"))),
    }
}

fn optional_alignment(value: u8) -> PyResult<Option<Alignment>> {
    if value == u8::MAX {
        Ok(None)
    } else {
        alignment(value, "self alignment").map(Some)
    }
}

fn main_alignment(value: u8) -> PyResult<MainAlignment> {
    match value {
        0 => Ok(MainAlignment::Start),
        1 => Ok(MainAlignment::Center),
        2 => Ok(MainAlignment::End),
        3 => Ok(MainAlignment::SpaceBetween),
        4 => Ok(MainAlignment::SpaceAround),
        5 => Ok(MainAlignment::SpaceEvenly),
        _ => Err(PyValueError::new_err("unsupported main-axis alignment")),
    }
}

fn decode_spec(spec: NodeSpec) -> PyResult<Node> {
    let mut nodes = Vec::with_capacity(1);
    decode_spec_into(spec, &mut nodes)?;
    Ok(nodes.pop().unwrap())
}

fn decode_specs(specs: Vec<NodeSpec>) -> PyResult<Vec<Node>> {
    let mut nodes = Vec::with_capacity(specs.len());
    for spec in specs {
        decode_spec_into(spec, &mut nodes)?;
    }
    Ok(nodes)
}

fn decode_spec_into(spec: NodeSpec, nodes: &mut Vec<Node>) -> PyResult<()> {
    let (
        kind,
        values,
        align,
        main_align,
        cross_align,
        align_self,
        scroll_axis,
        flex_wrap,
        align_content,
        position,
        offset_mask,
        children,
    ) = spec;
    if values.len() < 30 {
        return Err(PyValueError::new_err(
            "layout node must provide at least 30 numeric values",
        ));
    }
    let kind = match kind {
        0 => Kind::Box,
        1 => Kind::Row,
        2 => Kind::Column,
        3 => Kind::Text,
        4 => Kind::Stack,
        5 => Kind::Scroll,
        6 => Kind::Grid,
        7 => Kind::Responsive,
        8 => Kind::Adaptive,
        9 => Kind::Offset,
        10 => Kind::Zoom,
        _ => return Err(PyValueError::new_err("unsupported layout node kind")),
    };
    let scroll_axis = match scroll_axis {
        0 => ScrollAxis::Vertical,
        1 => ScrollAxis::Horizontal,
        2 => ScrollAxis::Both,
        _ => return Err(PyValueError::new_err("unsupported scroll axis")),
    };
    let position_absolute = match position {
        0 => false,
        1 => true,
        _ => return Err(PyValueError::new_err("unsupported layout position")),
    };
    let [
            node_width,
            node_height,
            intrinsic_width,
            intrinsic_height,
            top,
            right,
            bottom,
            left,
            spacing,
            text_line_height,
            wrap_spacing,
            weight,
            flex_basis,
            min_width,
            max_width,
            min_height,
            max_height,
            baseline,
            offset_left,
            offset_right,
            offset_top,
            offset_bottom,
            grid_columns,
            grid_min_column_width,
            grid_column_gap,
            grid_row_gap,
            grid_row,
            grid_column,
            grid_row_span,
            grid_column_span,
        ]: [f64; 30] = values[..30]
            .try_into()
            .map_err(|_| PyValueError::new_err("invalid layout node values"))?;
    let variant_values = &values[30..];
    let (responsive_thresholds, adaptive_thresholds, offset_x, offset_y, zoom, pan_x, pan_y) =
        match kind {
            Kind::Responsive if variant_values.len() == children.len() => {
                (variant_values.to_vec(), Vec::new(), 0.0, 0.0, 1.0, 0.0, 0.0)
            }
            Kind::Adaptive if variant_values.len() == children.len() * 2 => (
                Vec::new(),
                variant_values
                    .chunks_exact(2)
                    .map(|pair| (pair[0], pair[1]))
                    .collect(),
                0.0,
                0.0,
                1.0,
                0.0,
                0.0,
            ),
            Kind::Responsive | Kind::Adaptive => {
                return Err(PyValueError::new_err(
                    "responsive variants must match their child count",
                ));
            }
            Kind::Offset if variant_values.len() == 2 => {
                if !variant_values[0].is_finite() || !variant_values[1].is_finite() {
                    return Err(PyValueError::new_err("offset values must be finite"));
                }
                (
                    Vec::new(),
                    Vec::new(),
                    variant_values[0],
                    variant_values[1],
                    1.0,
                    0.0,
                    0.0,
                )
            }
            Kind::Zoom if variant_values.len() == 3 => {
                if variant_values.iter().any(|value| !value.is_finite()) || variant_values[0] < 1.0
                {
                    return Err(PyValueError::new_err(
                        "zoom values must be finite and at least 1",
                    ));
                }
                (
                    Vec::new(),
                    Vec::new(),
                    0.0,
                    0.0,
                    variant_values[0],
                    variant_values[1],
                    variant_values[2],
                )
            }
            _ if variant_values.is_empty() => (Vec::new(), Vec::new(), 0.0, 0.0, 1.0, 0.0, 0.0),
            _ => return Err(PyValueError::new_err("unexpected layout node values")),
        };
    if !grid_columns.is_finite()
        || grid_columns < 1.0
        || grid_columns.fract() != 0.0
        || grid_columns > usize::MAX as f64
    {
        return Err(PyValueError::new_err(
            "grid column count must be a positive integer",
        ));
    }
    if [
        intrinsic_width,
        intrinsic_height,
        top,
        right,
        bottom,
        left,
        spacing,
        wrap_spacing,
        weight,
    ]
    .iter()
    .any(|value| !value.is_finite() || *value < 0.0)
    {
        return Err(PyValueError::new_err(
            "layout node values must be finite and non-negative",
        ));
    }
    nodes.push(Node {
        kind,
        scroll_axis,
        flex_wrap,
        width: optional_length(node_width, "width")?,
        height: optional_length(node_height, "height")?,
        min_width: optional_length(min_width, "min width")?,
        max_width: optional_length(max_width, "max width")?,
        min_height: optional_length(min_height, "min height")?,
        max_height: optional_length(max_height, "max height")?,
        flex_basis: optional_length(flex_basis, "flex basis")?,
        weight,
        intrinsic: Size {
            width: intrinsic_width,
            height: intrinsic_height,
        },
        padding: [top, right, bottom, left],
        spacing,
        wrap_spacing,
        align: alignment(align, "alignment")?,
        align_content: alignment(align_content, "align-content")?,
        main_align: main_alignment(main_align)?,
        cross_align: alignment(cross_align, "cross-axis alignment")?,
        align_self: optional_alignment(align_self)?,
        baseline: optional_dimension(baseline, "baseline")?,
        position_absolute,
        left: optional_offset(offset_mask & 0b11, offset_left, "left offset")?,
        right: optional_offset((offset_mask >> 2) & 0b11, offset_right, "right offset")?,
        top: optional_offset((offset_mask >> 4) & 0b11, offset_top, "top offset")?,
        bottom: optional_offset((offset_mask >> 6) & 0b11, offset_bottom, "bottom offset")?,
        grid_columns: grid_columns as usize,
        grid_min_column_width: optional_dimension(
            grid_min_column_width,
            "grid minimum column width",
        )?,
        grid_column_gap,
        grid_row_gap,
        grid_row: optional_index(grid_row, "grid row")?,
        grid_column: optional_index(grid_column, "grid column")?,
        grid_row_span: positive_index(grid_row_span, "grid row span")?,
        grid_column_span: positive_index(grid_column_span, "grid column span")?,
        responsive_thresholds,
        adaptive_thresholds,
        offset_x,
        offset_y,
        zoom,
        pan_x,
        pan_y,
        text_line_height: optional_dimension(text_line_height, "text line height")?,
        children,
    });
    Ok(())
}

#[pyfunction]
#[pyo3(signature = (widths, starts, ends, whitespace, break_after, nonbreaking, max_width, first_line_indent, letter_spacing=0.0))]
fn wrap_text(
    widths: Vec<f64>,
    starts: Vec<usize>,
    ends: Vec<usize>,
    whitespace: Vec<bool>,
    break_after: Vec<bool>,
    nonbreaking: Vec<bool>,
    max_width: f64,
    first_line_indent: f64,
    letter_spacing: f64,
) -> PyResult<Vec<(usize, usize)>> {
    wrap_text_lines_with_spacing(
        &widths,
        &starts,
        &ends,
        &whitespace,
        &break_after,
        &nonbreaking,
        max_width,
        first_line_indent,
        letter_spacing,
    )
    .ok_or_else(|| PyValueError::new_err("invalid native text wrapping input"))
}

#[pyfunction]
fn grapheme_spans(text: &str) -> Vec<(usize, usize)> {
    if text.is_ascii() {
        return text
            .grapheme_indices(true)
            .map(|(start, cluster)| (start, start + cluster.len()))
            .collect();
    }

    let mut codepoint_at_byte = vec![0; text.len() + 1];
    let mut codepoint_index = 0;
    for (byte_index, character) in text.char_indices() {
        codepoint_at_byte[byte_index] = codepoint_index;
        codepoint_index += 1;
        codepoint_at_byte[byte_index + character.len_utf8()] = codepoint_index;
    }

    text.grapheme_indices(true)
        .map(|(byte_start, cluster)| {
            let byte_end = byte_start + cluster.len();
            (codepoint_at_byte[byte_start], codepoint_at_byte[byte_end])
        })
        .collect()
}

#[pyfunction]
fn lazy_range(
    count: usize,
    extent: f64,
    spacing: f64,
    viewport: f64,
    offset: f64,
    overscan: usize,
) -> PyResult<(usize, usize, f64, f64, f64)> {
    lazy_visible_range(count, extent, spacing, viewport, offset, overscan)
        .ok_or_else(|| PyValueError::new_err("invalid native lazy-scroll input"))
}

#[pyclass(module = "layout._layout_accel")]
struct NativeLazyBoxes {
    colors: Vec<u32>,
}

#[pymethods]
impl NativeLazyBoxes {
    #[new]
    fn new(colors: Vec<u32>) -> Self {
        Self { colors }
    }

    fn visible(
        &self,
        extent: f64,
        spacing: f64,
        viewport: f64,
        offset: f64,
        overscan: usize,
    ) -> PyResult<(usize, usize, f64, f64, f64, Vec<u32>)> {
        let (first, last, offset, max_offset, total_extent) = lazy_visible_range(
            self.colors.len(),
            extent,
            spacing,
            viewport,
            offset,
            overscan,
        )
        .ok_or_else(|| PyValueError::new_err("invalid native lazy-scroll input"))?;
        Ok((
            first,
            last,
            offset,
            max_offset,
            total_extent,
            self.colors[first..last].to_vec(),
        ))
    }
}

#[pyfunction]
fn shape_font(
    font_data: &Bound<'_, PyBytes>,
    text: &str,
    direction: &str,
) -> PyResult<(Vec<u32>, Vec<usize>, Vec<(i32, i32, i32)>, u32)> {
    let direction = match direction {
        "ltr" => Direction::LeftToRight,
        "rtl" => Direction::RightToLeft,
        _ => return Err(PyValueError::new_err("direction must be 'ltr' or 'rtl'")),
    };
    let face = Face::from_slice(font_data.as_bytes(), 0)
        .ok_or_else(|| PyValueError::new_err("invalid or unsupported shaping font"))?;
    let units_per_em = face.units_per_em();
    if units_per_em <= 0 {
        return Err(PyValueError::new_err(
            "shaping font has an invalid units-per-em value",
        ));
    }
    let upem = units_per_em as u32;

    let byte_to_codepoint: std::collections::HashMap<usize, usize> = text
        .char_indices()
        .enumerate()
        .map(|(index, (byte_offset, _))| (byte_offset, index))
        .collect();
    let mut buffer = UnicodeBuffer::new();
    buffer.push_str(&text);
    buffer.set_direction(direction);
    buffer.set_cluster_level(BufferClusterLevel::MonotoneGraphemes);
    buffer.guess_segment_properties();
    let shaped = shape(&face, &[], buffer);
    let infos = shaped.glyph_infos();
    let positions = shaped.glyph_positions();
    if infos.len() != positions.len() {
        return Err(PyValueError::new_err(
            "Rustybuzz returned mismatched glyph and position arrays",
        ));
    }

    let mut glyph_ids = Vec::with_capacity(infos.len());
    let mut clusters = Vec::with_capacity(infos.len());
    let mut advances = Vec::with_capacity(infos.len());
    for (info, position) in infos.iter().zip(positions) {
        let cluster = byte_to_codepoint
            .get(&(info.cluster as usize))
            .copied()
            .ok_or_else(|| {
                PyValueError::new_err("Rustybuzz returned a non-boundary cluster offset")
            })?;
        glyph_ids.push(info.glyph_id);
        clusters.push(cluster);
        advances.push((position.x_advance, position.x_offset, position.y_offset));
    }
    Ok((glyph_ids, clusters, advances, upem))
}

#[pyfunction]
fn font_supports_text(font_data: &Bound<'_, PyBytes>, text: &str) -> PyResult<bool> {
    let face = Face::from_slice(font_data.as_bytes(), 0)
        .ok_or_else(|| PyValueError::new_err("invalid or unsupported font"))?;
    for ch in text.chars() {
        let codepoint = ch as u32;
        if codepoint < 0x20 || codepoint == 0x7F {
            continue;
        }
        if codepoint == 0x200C || codepoint == 0x200D || (0xFE00..=0xFE0F).contains(&codepoint) {
            continue;
        }
        if (0xE0100..=0xE01EF).contains(&codepoint) {
            continue;
        }
        match face.glyph_index(ch) {
            Some(glyph) if glyph.0 != 0 && glyph.0 != u16::MAX => {}
            _ => return Ok(false),
        }
    }
    Ok(true)
}

#[pyclass(module = "layout._layout_accel")]
struct NativeLayoutTree {
    tree: LayoutTree,
    scroll_nodes: Vec<bool>,
    wrap_nodes: Vec<bool>,
    grid_nodes: Vec<bool>,
    last_geometry: Vec<[f64; 10]>,
}

#[pymethods]
impl NativeLayoutTree {
    #[new]
    fn new(specs: Vec<NodeSpec>) -> PyResult<Self> {
        let nodes = decode_specs(specs)?;
        let scroll_nodes = nodes.iter().map(|node| node.kind == Kind::Scroll).collect();
        let wrap_nodes = nodes
            .iter()
            .map(|node| node.flex_wrap && matches!(node.kind, Kind::Row | Kind::Column))
            .collect();
        let grid_nodes = nodes.iter().map(|node| node.kind == Kind::Grid).collect();
        Ok(Self {
            tree: LayoutTree::new(nodes, 0).ok_or_else(|| {
                PyValueError::new_err("invalid or unsupported native layout tree")
            })?,
            scroll_nodes,
            wrap_nodes,
            grid_nodes,
            last_geometry: Vec::new(),
        })
    }

    fn patch(&mut self, patches: Vec<(usize, NodeSpec)>) -> PyResult<()> {
        let mut decoded = Vec::with_capacity(patches.len());
        let mut flags = Vec::with_capacity(patches.len());
        for (index, spec) in patches {
            if index >= self.scroll_nodes.len() {
                return Err(PyValueError::new_err("patch node index out of range"));
            }
            let node = decode_spec(spec)?;
            flags.push((
                index,
                node.kind == Kind::Scroll,
                node.flex_wrap && matches!(node.kind, Kind::Row | Kind::Column),
                node.kind == Kind::Grid,
            ));
            decoded.push((index, node));
        }
        self.tree
            .patch_nodes(decoded)
            .ok_or_else(|| PyValueError::new_err("invalid or unsupported native layout tree"))?;
        for (index, is_scroll, is_wrap, is_grid) in flags {
            self.scroll_nodes[index] = is_scroll;
            self.wrap_nodes[index] = is_wrap;
            self.grid_nodes[index] = is_grid;
        }
        self.last_geometry.clear();
        Ok(())
    }

    fn layout_deltas(
        &mut self,
        py: Python<'_>,
        bounds: (f64, f64, f64, f64),
        scroll_offsets: Vec<(f64, f64)>,
    ) -> PyResult<Option<Vec<(usize, f64, f64, f64, f64, f64, f64, f64, f64, f64, f64)>>> {
        if !scroll_offsets.is_empty()
            || self.scroll_nodes.iter().any(|&v| v)
            || self.wrap_nodes.iter().any(|&v| v)
            || self.grid_nodes.iter().any(|&v| v)
        {
            return Ok(None);
        }
        let (x, y, width, height) = bounds;
        if ![x, y, width, height].iter().all(|value| value.is_finite())
            || width < 0.0
            || height < 0.0
        {
            return Err(PyValueError::new_err(
                "layout bounds must be finite and non-negative",
            ));
        }
        let rect = Rect {
            x,
            y,
            width,
            height,
        };
        let geometries = py
            .detach(|| self.tree.layout_incremental(rect, &scroll_offsets))
            .ok_or_else(|| PyValueError::new_err("invalid or unsupported native layout tree"))?;
        if geometries
            .iter()
            .any(|g| g.invalid_min_width || g.invalid_min_height || g.active_variant.is_some())
        {
            return Ok(None);
        }
        let full_rebuild = self.last_geometry.len() != geometries.len();
        if full_rebuild {
            self.last_geometry.resize(geometries.len(), [f64::NAN; 10]);
        }
        let mut deltas = Vec::new();
        for (index, geometry) in geometries.iter().enumerate() {
            let next = [
                geometry.measured.width,
                geometry.measured.height,
                geometry.bounds.x,
                geometry.bounds.y,
                geometry.bounds.width,
                geometry.bounds.height,
                geometry.content_bounds.x,
                geometry.content_bounds.y,
                geometry.content_bounds.width,
                geometry.content_bounds.height,
            ];
            if full_rebuild || self.last_geometry[index] != next {
                self.last_geometry[index] = next;
                deltas.push((
                    index, next[0], next[1], next[2], next[3], next[4], next[5], next[6], next[7],
                    next[8], next[9],
                ));
            }
        }
        Ok(Some(deltas))
    }

    fn layout(
        &self,
        py: Python<'_>,
        bounds: (f64, f64, f64, f64),
        scroll_offsets: Vec<(f64, f64)>,
    ) -> PyResult<Vec<f64>> {
        let (x, y, width, height) = bounds;
        if ![x, y, width, height].iter().all(|value| value.is_finite())
            || width < 0.0
            || height < 0.0
        {
            return Err(PyValueError::new_err(
                "layout bounds must be finite and non-negative",
            ));
        }

        let rect = Rect {
            x,
            y,
            width,
            height,
        };
        let geometries = py
            .detach(|| self.tree.layout_with_scroll_offsets(rect, &scroll_offsets))
            .ok_or_else(|| PyValueError::new_err("invalid or unsupported native layout tree"))?;
        let mut values = Vec::with_capacity(geometries.len() * 10 + scroll_offsets.len() * 6);
        let mut node_status = Vec::with_capacity(geometries.len() * 3);
        for (index, (geometry, is_scroll)) in
            geometries.into_iter().zip(&self.scroll_nodes).enumerate()
        {
            values.extend([
                geometry.measured.width,
                geometry.measured.height,
                geometry.bounds.x,
                geometry.bounds.y,
                geometry.bounds.width,
                geometry.bounds.height,
                geometry.content_bounds.x,
                geometry.content_bounds.y,
                geometry.content_bounds.width,
                geometry.content_bounds.height,
            ]);
            node_status.extend([
                if geometry.invalid_min_width { 1.0 } else { 0.0 },
                if geometry.invalid_min_height {
                    1.0
                } else {
                    0.0
                },
                geometry.active_variant.map_or(-1.0, |active| active as f64),
            ]);
            if *is_scroll {
                values.extend([
                    geometry.content_size.width,
                    geometry.content_size.height,
                    geometry.max_scroll_x,
                    geometry.max_scroll_y,
                    geometry.scroll_x,
                    geometry.scroll_y,
                ]);
            }
            if self.wrap_nodes[index] {
                let line_lengths = geometry.flex_line_lengths.as_deref().unwrap_or_default();
                values.push(line_lengths.len() as f64);
                values.extend(line_lengths.iter().map(|count| *count as f64));
            }
            if self.grid_nodes[index] {
                values.extend([
                    geometry.grid_actual_columns as f64,
                    geometry.grid_actual_rows as f64,
                ]);
                values.extend(geometry.grid_column_widths.iter().copied());
                values.extend(geometry.grid_row_heights.iter().copied());
                values.push(geometry.grid_placements.len() as f64);
                for placement in geometry.grid_placements {
                    values.extend([
                        placement.row as f64,
                        placement.column as f64,
                        placement.row_span as f64,
                        placement.column_span as f64,
                    ]);
                }
            }
        }
        values.extend(node_status);
        Ok(values)
    }
}

#[pymodule]
fn _layout_accel(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_class::<NativeLayoutTree>()?;
    module.add_class::<NativeLazyBoxes>()?;
    module.add_class::<sdl3_events::NativeSDL3EventPump>()?;
    module.add_class::<sdl3_presenter::NativeSDL3Presenter>()?;
    module.add_class::<sdl3_window::NativeSDL3Window>()?;
    module.add_class::<rust_renderer::NativeSkiaSurface>()?;
    module.add_function(wrap_pyfunction!(wrap_text, module)?)?;
    module.add_function(wrap_pyfunction!(grapheme_spans, module)?)?;
    module.add_function(wrap_pyfunction!(lazy_range, module)?)?;
    module.add_function(wrap_pyfunction!(shape_font, module)?)?;
    module.add_function(wrap_pyfunction!(font_supports_text, module)?)?;
    module.add_function(wrap_pyfunction!(sdl3_events::decode_sdl3_event, module)?)?;
    Ok(())
}
