use std::borrow::Cow;
use std::collections::HashSet;

#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Size {
    pub width: f64,
    pub height: f64,
}

#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Rect {
    pub x: f64,
    pub y: f64,
    pub width: f64,
    pub height: f64,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Kind {
    Box,
    Row,
    Column,
    Scroll,
    Stack,
    Text,
    Grid,
    Responsive,
    Adaptive,
    Offset,
    Zoom,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum ScrollAxis {
    Vertical,
    Horizontal,
    Both,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Alignment {
    Start,
    Center,
    End,
    Stretch,
    Baseline,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum MainAlignment {
    Start,
    Center,
    End,
    SpaceBetween,
    SpaceAround,
    SpaceEvenly,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Length {
    Pixels(f64),
    Percent(f64),
}

impl Length {
    fn resolve(self, available: f64) -> Option<f64> {
        match self {
            Self::Pixels(value) => Some(value),
            Self::Percent(value) if available.is_finite() => Some(value * available / 100.0),
            Self::Percent(_) => None,
        }
    }

    fn pixel_value(self) -> Option<f64> {
        match self {
            Self::Pixels(value) => Some(value),
            Self::Percent(_) => None,
        }
    }
}

#[derive(Clone, Debug)]
pub struct Node {
    pub kind: Kind,
    pub scroll_axis: ScrollAxis,
    pub width: Option<Length>,
    pub height: Option<Length>,
    pub min_width: Option<Length>,
    pub max_width: Option<Length>,
    pub min_height: Option<Length>,
    pub max_height: Option<Length>,
    pub weight: f64,
    pub flex_basis: Option<Length>,
    pub intrinsic: Size,
    pub padding: [f64; 4],
    pub spacing: f64,
    pub wrap_spacing: f64,
    pub flex_wrap: bool,
    pub align: Alignment,
    pub align_content: Alignment,
    pub main_align: MainAlignment,
    pub cross_align: Alignment,
    pub align_self: Option<Alignment>,
    pub baseline: Option<f64>,
    pub position_absolute: bool,
    pub left: Option<Length>,
    pub right: Option<Length>,
    pub top: Option<Length>,
    pub bottom: Option<Length>,
    pub grid_columns: usize,
    pub grid_min_column_width: Option<f64>,
    pub grid_column_gap: f64,
    pub grid_row_gap: f64,
    pub grid_row: Option<usize>,
    pub grid_column: Option<usize>,
    pub grid_row_span: usize,
    pub grid_column_span: usize,
    pub responsive_thresholds: Vec<f64>,
    pub adaptive_thresholds: Vec<(f64, f64)>,
    pub offset_x: f64,
    pub offset_y: f64,
    pub zoom: f64,
    pub pan_x: f64,
    pub pan_y: f64,
    pub text_line_height: Option<f64>,
    pub children: Vec<usize>,
}

#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct GridPlacement {
    pub child: usize,
    pub row: usize,
    pub column: usize,
    pub row_span: usize,
    pub column_span: usize,
}

#[derive(Clone, Debug, Default, PartialEq)]
pub struct Geometry {
    pub measured: Size,
    pub bounds: Rect,
    pub content_bounds: Rect,
    pub content_size: Size,
    pub max_scroll_x: f64,
    pub max_scroll_y: f64,
    pub scroll_x: f64,
    pub scroll_y: f64,
    pub flex_line_lengths: Option<Box<[usize]>>,
    pub grid_actual_columns: usize,
    pub grid_actual_rows: usize,
    pub grid_column_widths: Vec<f64>,
    pub grid_row_heights: Vec<f64>,
    pub grid_placements: Vec<GridPlacement>,
    pub invalid_min_width: bool,
    pub invalid_min_height: bool,
    pub active_variant: Option<usize>,
}

#[derive(Clone, Copy, PartialEq)]
struct Limits {
    min_width: f64,
    max_width: f64,
    min_height: f64,
    max_height: f64,
}

fn resolve_axis(value: Option<Length>, maximum: f64) -> f64 {
    value
        .and_then(|dimension| dimension.resolve(maximum))
        .map_or(maximum, |dimension| maximum.min(dimension))
}

fn resolve_constraint(value: Option<Length>, available: f64, fallback: f64) -> f64 {
    value
        .and_then(|dimension| dimension.resolve(available))
        .unwrap_or(fallback)
}

fn valid_length(value: Option<Length>) -> bool {
    match value {
        None => true,
        Some(Length::Pixels(value) | Length::Percent(value)) => value.is_finite() && value >= 0.0,
    }
}

fn valid_offset(value: Option<Length>) -> bool {
    match value {
        None => true,
        Some(Length::Pixels(value) | Length::Percent(value)) => value.is_finite(),
    }
}

fn valid_constraint_pair(minimum: Option<Length>, maximum: Option<Length>) -> bool {
    match (minimum, maximum) {
        (Some(Length::Pixels(minimum)), Some(Length::Pixels(maximum)))
        | (Some(Length::Percent(minimum)), Some(Length::Percent(maximum))) => minimum <= maximum,
        _ => true,
    }
}

const MAX_GRID_EXTENT: usize = 1_000_000;

fn explicit_grid_cells_valid(parent: &Node, nodes: &[Node]) -> bool {
    let mut occupied = HashSet::new();
    for &child in &parent.children {
        let item = &nodes[child];
        if item.position_absolute || item.grid_row.is_none() && item.grid_column.is_none() {
            continue;
        }
        let row = item.grid_row.unwrap_or(0);
        let column = item.grid_column.unwrap_or(0);
        for r in row..row + item.grid_row_span {
            for c in column..column + item.grid_column_span {
                if !occupied.insert((r, c)) {
                    return false;
                }
            }
        }
    }
    true
}

fn constrain(value: f64, minimum: f64, maximum: f64) -> f64 {
    value.max(minimum).min(maximum)
}

fn baseline_for(child: usize, size: Size, nodes: &[Node]) -> f64 {
    nodes[child]
        .baseline
        .map_or(size.height, |baseline| baseline.min(size.height))
}

fn flow_children<'a>(node: &'a Node, nodes: &[Node]) -> Cow<'a, [usize]> {
    if node
        .children
        .iter()
        .all(|&child| !nodes[child].position_absolute)
    {
        Cow::Borrowed(&node.children)
    } else {
        Cow::Owned(
            node.children
                .iter()
                .copied()
                .filter(|&child| !nodes[child].position_absolute)
                .collect(),
        )
    }
}

fn linear_limits(horizontal: bool, main_min: f64, main_max: f64, cross_max: f64) -> Limits {
    if horizontal {
        Limits {
            min_width: main_min,
            max_width: main_max,
            min_height: 0.0,
            max_height: cross_max,
        }
    } else {
        Limits {
            min_width: 0.0,
            max_width: cross_max,
            min_height: main_min,
            max_height: main_max,
        }
    }
}

fn measure_absolute_child(
    child: usize,
    parent_limits: Limits,
    nodes: &[Node],
    geometry: &mut [Geometry],
) {
    let node = &nodes[child];
    let left = node
        .left
        .and_then(|offset| offset.resolve(parent_limits.max_width));
    let right = node
        .right
        .and_then(|offset| offset.resolve(parent_limits.max_width));
    let top = node
        .top
        .and_then(|offset| offset.resolve(parent_limits.max_height));
    let bottom = node
        .bottom
        .and_then(|offset| offset.resolve(parent_limits.max_height));
    let mut limits = Limits {
        min_width: 0.0,
        max_width: parent_limits.max_width,
        min_height: 0.0,
        max_height: parent_limits.max_height,
    };
    if node.width.is_none() && left.is_some() && right.is_some() && limits.max_width.is_finite() {
        let width = (limits.max_width - left.unwrap() - right.unwrap()).max(0.0);
        limits.min_width = width;
        limits.max_width = width;
    }
    if node.height.is_none() && top.is_some() && bottom.is_some() && limits.max_height.is_finite() {
        let height = (limits.max_height - top.unwrap() - bottom.unwrap()).max(0.0);
        limits.min_height = height;
        limits.max_height = height;
    }
    measure(child, nodes, geometry, limits);
}

fn measure_linear_base(
    child: usize,
    nodes: &[Node],
    geometry: &mut [Geometry],
    horizontal: bool,
    main_max: f64,
    cross_max: f64,
) -> Size {
    let node = &nodes[child];
    if node.weight <= 0.0 {
        return measure(
            child,
            nodes,
            geometry,
            linear_limits(horizontal, 0.0, main_max, cross_max),
        );
    }
    let basis = if let Some(basis) = node.flex_basis {
        basis.resolve(main_max)
    } else {
        (if horizontal { node.width } else { node.height }).and_then(Length::pixel_value)
    };
    if basis.is_none() && !main_max.is_finite() {
        return measure(
            child,
            nodes,
            geometry,
            linear_limits(horizontal, 0.0, main_max, cross_max),
        );
    }
    let basis = basis.unwrap_or(0.0);
    measure(
        child,
        nodes,
        geometry,
        linear_limits(horizontal, basis, basis, cross_max),
    )
}

fn measure_linear(
    index: usize,
    node: &Node,
    nodes: &[Node],
    geometry: &mut [Geometry],
    child_limits: Limits,
) -> Size {
    let horizontal = node.kind == Kind::Row;
    let main_max = if horizontal {
        child_limits.max_width
    } else {
        child_limits.max_height
    };
    let cross_max = if horizontal {
        child_limits.max_height
    } else {
        child_limits.max_width
    };
    let children = flow_children(node, nodes);
    for &child in node
        .children
        .iter()
        .filter(|&&child| nodes[child].position_absolute)
    {
        measure_absolute_child(child, child_limits, nodes, geometry);
    }
    if children.is_empty() {
        return node.intrinsic;
    }
    let has_weighted_children = children.iter().any(|&child| nodes[child].weight > 0.0);
    let has_baseline_children = horizontal
        && children.iter().any(|&child| {
            nodes[child].align_self.unwrap_or(node.cross_align) == Alignment::Baseline
        });

    if !node.flex_wrap && !has_weighted_children && !has_baseline_children {
        let mut main = 0.0;
        let mut cross: f64 = 0.0;
        for (position, &child) in children.iter().enumerate() {
            let size = measure(
                child,
                nodes,
                geometry,
                linear_limits(horizontal, 0.0, main_max, cross_max),
            );
            let item_main = if horizontal { size.width } else { size.height };
            let item_cross = if horizontal { size.height } else { size.width };
            if position > 0 {
                main += node.spacing;
            }
            main += item_main;
            cross = cross.max(item_cross);
        }
        return if horizontal {
            Size {
                width: main,
                height: cross,
            }
        } else {
            Size {
                width: cross,
                height: main,
            }
        };
    }

    let mut sizes: Vec<Size> = children
        .iter()
        .map(|&child| measure_linear_base(child, nodes, geometry, horizontal, main_max, cross_max))
        .collect();
    let mut line_lengths = Vec::new();
    if node.flex_wrap {
        let mut current_count = 0;
        let mut current_main = 0.0;
        for size in &sizes {
            let item_main = if horizontal { size.width } else { size.height };
            let proposed = if current_count == 0 {
                item_main
            } else {
                current_main + node.spacing + item_main
            };
            if main_max.is_finite() && current_count > 0 && proposed > main_max {
                line_lengths.push(current_count);
                current_count = 1;
                current_main = item_main;
            } else {
                if current_count > 0 {
                    current_main += node.spacing;
                }
                current_count += 1;
                current_main += item_main;
            }
        }
        if current_count > 0 {
            line_lengths.push(current_count);
        }
    } else {
        line_lengths.push(children.len());
    }

    let mut start = 0;
    for &line_length in &line_lengths {
        let line_sizes = &sizes[start..start + line_length];
        let items_main: f64 = line_sizes
            .iter()
            .map(|size| if horizontal { size.width } else { size.height })
            .sum();
        let used = items_main + node.spacing * line_length.saturating_sub(1) as f64;
        let weight_sum: f64 = children[start..start + line_length]
            .iter()
            .map(|&child| nodes[child].weight)
            .sum();
        let remaining = if main_max.is_finite() {
            (main_max - used).max(0.0)
        } else {
            0.0
        };
        if weight_sum > 0.0 && remaining > 0.0 {
            for position in start..start + line_length {
                let child = children[position];
                let weight = nodes[child].weight;
                if weight > 0.0 {
                    let base_main = if horizontal {
                        sizes[position].width
                    } else {
                        sizes[position].height
                    };
                    let allocation = base_main + remaining * weight / weight_sum;
                    sizes[position] = measure(
                        child,
                        nodes,
                        geometry,
                        linear_limits(horizontal, allocation, allocation, cross_max),
                    );
                }
            }
        }
        start += line_length;
    }

    let mut max_line_main: f64 = 0.0;
    let mut total_cross = 0.0;
    start = 0;
    for &line_length in &line_lengths {
        let line_sizes = &sizes[start..start + line_length];
        let items_main: f64 = line_sizes
            .iter()
            .map(|size| if horizontal { size.width } else { size.height })
            .sum();
        let main = items_main + node.spacing * line_length.saturating_sub(1) as f64;
        let cross = line_sizes
            .iter()
            .map(|size| if horizontal { size.height } else { size.width })
            .fold(0.0, f64::max);
        let cross = if horizontal
            && children[start..start + line_length].iter().any(|&child| {
                nodes[child].align_self.unwrap_or(node.cross_align) == Alignment::Baseline
            }) {
            let baseline = children[start..start + line_length]
                .iter()
                .zip(line_sizes)
                .filter(|(child, _)| {
                    nodes[**child].align_self.unwrap_or(node.cross_align) == Alignment::Baseline
                })
                .map(|(&child, size)| baseline_for(child, *size, nodes))
                .fold(0.0, f64::max);
            let descent = children[start..start + line_length]
                .iter()
                .zip(line_sizes)
                .filter(|(child, _)| {
                    nodes[**child].align_self.unwrap_or(node.cross_align) == Alignment::Baseline
                })
                .map(|(&child, size)| size.height - baseline_for(child, *size, nodes))
                .fold(0.0, f64::max);
            cross.max(baseline + descent)
        } else {
            cross
        };
        max_line_main = max_line_main.max(main);
        total_cross += cross;
        start += line_length;
    }

    if node.flex_wrap {
        let line_count = line_lengths.len();
        geometry[index].flex_line_lengths = Some(line_lengths.into_boxed_slice());
        total_cross += node.wrap_spacing * line_count.saturating_sub(1) as f64;
    }
    if horizontal {
        Size {
            width: max_line_main,
            height: total_cross,
        }
    } else {
        Size {
            width: total_cross,
            height: max_line_main,
        }
    }
}

fn inset(bounds: Rect, padding: [f64; 4]) -> Rect {
    let [top, right, bottom, left] = padding;
    Rect {
        x: bounds.x + left.min(bounds.width),
        y: bounds.y + top.min(bounds.height),
        width: (bounds.width - left - right).max(0.0),
        height: (bounds.height - top - bottom).max(0.0),
    }
}

fn place_grid_children(
    children: &[usize],
    nodes: &[Node],
    mut columns: usize,
) -> Option<(usize, Vec<GridPlacement>)> {
    if children.iter().all(|&child| {
        let item = &nodes[child];
        item.grid_row.is_none()
            && item.grid_column.is_none()
            && item.grid_row_span == 1
            && item.grid_column_span == 1
    }) {
        let placements = children
            .iter()
            .enumerate()
            .map(|(position, &child)| GridPlacement {
                child,
                row: position / columns,
                column: position % columns,
                row_span: 1,
                column_span: 1,
            })
            .collect();
        return Some((columns, placements));
    }

    let mut occupied = HashSet::new();
    let mut coordinates = vec![None; children.len()];
    for (index, &child) in children.iter().enumerate() {
        let item = &nodes[child];
        columns = columns.max(item.grid_column_span);
        if item.grid_row.is_none() && item.grid_column.is_none() {
            continue;
        }
        let row = item.grid_row.unwrap_or(0);
        let column = item.grid_column.unwrap_or(0);
        columns = columns.max(column.saturating_add(item.grid_column_span));
        for r in row..row + item.grid_row_span {
            for c in column..column + item.grid_column_span {
                if !occupied.insert((r, c)) {
                    return None;
                }
            }
        }
        coordinates[index] = Some((row, column));
    }

    let mut cursor = 0_usize;
    for (index, &child) in children.iter().enumerate() {
        if coordinates[index].is_some() {
            continue;
        }
        let item = &nodes[child];
        loop {
            let row = cursor / columns;
            let column = cursor % columns;
            if column.saturating_add(item.grid_column_span) > columns {
                cursor = row.saturating_add(1).saturating_mul(columns);
                continue;
            }
            let fits = (row..row + item.grid_row_span).all(|r| {
                (column..column + item.grid_column_span).all(|c| !occupied.contains(&(r, c)))
            });
            if fits {
                for r in row..row + item.grid_row_span {
                    for c in column..column + item.grid_column_span {
                        occupied.insert((r, c));
                    }
                }
                coordinates[index] = Some((row, column));
                cursor = row
                    .saturating_mul(columns)
                    .saturating_add(column)
                    .saturating_add(1);
                break;
            }
            cursor = cursor.saturating_add(1);
        }
    }

    let placements = children
        .iter()
        .enumerate()
        .map(|(index, &child)| {
            let (row, column) = coordinates[index]?;
            Some(GridPlacement {
                child,
                row,
                column,
                row_span: nodes[child].grid_row_span,
                column_span: nodes[child].grid_column_span,
            })
        })
        .collect::<Option<Vec<_>>>()?;
    Some((columns, placements))
}

fn measure_grid(
    index: usize,
    node: &Node,
    nodes: &[Node],
    geometry: &mut [Geometry],
    child_limits: Limits,
) -> Size {
    let children = flow_children(node, nodes);
    for &child in node
        .children
        .iter()
        .filter(|&&child| nodes[child].position_absolute)
    {
        measure_absolute_child(child, child_limits, nodes, geometry);
    }
    if children.is_empty() {
        geometry[index].grid_actual_columns = node.grid_columns;
        geometry[index].grid_actual_rows = 0;
        geometry[index].grid_column_widths = vec![0.0; node.grid_columns];
        geometry[index].grid_row_heights.clear();
        return node.intrinsic;
    }

    let available_width = child_limits.max_width;
    let finite_width = available_width.is_finite();
    let mut columns = node.grid_columns;
    if let Some(min_width) = node.grid_min_column_width {
        if finite_width {
            let fit = ((available_width + node.grid_column_gap)
                / (min_width + node.grid_column_gap))
                .floor()
                .max(1.0) as usize;
            columns = columns.min(fit);
        }
    }
    let has_explicit_placement = children.iter().any(|&child| {
        let item = &nodes[child];
        item.grid_row.is_some()
            || item.grid_column.is_some()
            || item.grid_row_span > 1
            || item.grid_column_span > 1
    });
    if has_explicit_placement {
        let required_columns = children
            .iter()
            .filter_map(|&child| {
                nodes[child]
                    .grid_column
                    .map(|column| column.saturating_add(nodes[child].grid_column_span))
            })
            .max()
            .unwrap_or(1);
        let required_span = children
            .iter()
            .map(|&child| nodes[child].grid_column_span)
            .max()
            .unwrap_or(1);
        columns = columns.max(required_columns).max(required_span);
    } else {
        columns = columns.max(1).min(children.len().max(1));
    }
    let (columns, placements) = place_grid_children(&children, nodes, columns)
        .expect("validated grid child placement must remain valid");
    let rows = placements
        .iter()
        .map(|placement| placement.row + placement.row_span)
        .max()
        .unwrap_or(0);
    let mut column_widths = if finite_width {
        vec![
            ((available_width - node.grid_column_gap * columns.saturating_sub(1) as f64)
                / columns as f64)
                .max(0.0);
            columns
        ]
    } else {
        vec![0.0; columns]
    };
    let mut row_heights = vec![0.0_f64; rows];
    let mut measured_children = Vec::with_capacity(placements.len());
    for placement in &placements {
        let child = placement.child;
        let span_width = if finite_width {
            column_widths[placement.column..placement.column + placement.column_span]
                .iter()
                .sum::<f64>()
                + node.grid_column_gap * placement.column_span.saturating_sub(1) as f64
        } else {
            f64::INFINITY
        };
        let size = measure(
            child,
            nodes,
            geometry,
            Limits {
                min_width: 0.0,
                max_width: span_width,
                min_height: 0.0,
                max_height: child_limits.max_height,
            },
        );
        if !finite_width {
            let share = (size.width
                - node.grid_column_gap * placement.column_span.saturating_sub(1) as f64)
                .max(0.0)
                / placement.column_span as f64;
            for column in placement.column..placement.column + placement.column_span {
                column_widths[column] = column_widths[column].max(share);
            }
        }
        measured_children.push((*placement, size));
    }
    for (placement, size) in &measured_children {
        if placement.row_span == 1 {
            row_heights[placement.row] = row_heights[placement.row].max(size.height);
        }
    }
    for (placement, size) in &measured_children {
        if placement.row_span > 1 {
            let current = row_heights[placement.row..placement.row + placement.row_span]
                .iter()
                .sum::<f64>()
                + node.grid_row_gap * placement.row_span.saturating_sub(1) as f64;
            let deficit = (size.height - current).max(0.0) / placement.row_span as f64;
            for row in placement.row..placement.row + placement.row_span {
                row_heights[row] += deficit;
            }
        }
    }
    let total_width = if finite_width {
        available_width
    } else {
        column_widths.iter().sum::<f64>() + node.grid_column_gap * columns.saturating_sub(1) as f64
    };
    let total_height =
        row_heights.iter().sum::<f64>() + node.grid_row_gap * rows.saturating_sub(1) as f64;
    geometry[index].grid_actual_columns = columns;
    geometry[index].grid_actual_rows = rows;
    geometry[index].grid_column_widths = column_widths;
    geometry[index].grid_row_heights = row_heights;
    geometry[index].grid_placements = placements;
    Size {
        width: total_width,
        height: total_height,
    }
}

fn measure(index: usize, nodes: &[Node], geometry: &mut [Geometry], limits: Limits) -> Size {
    let node = &nodes[index];
    let max_width = resolve_axis(node.width, limits.max_width);
    let max_height = resolve_axis(node.height, limits.max_height);
    let [top, right, bottom, left] = node.padding;
    let child_limits = Limits {
        min_width: 0.0,
        max_width: (max_width - left - right).max(0.0),
        min_height: 0.0,
        max_height: (max_height - top - bottom).max(0.0),
    };

    let content = match node.kind {
        Kind::Text => Size {
            width: node.intrinsic.width,
            height: node.text_line_height.unwrap_or(node.intrinsic.height),
        },
        Kind::Box => {
            for &child in node
                .children
                .iter()
                .filter(|&&child| nodes[child].position_absolute)
            {
                measure_absolute_child(child, child_limits, nodes, geometry);
            }
            if let Some(&child) = node
                .children
                .iter()
                .find(|&&child| !nodes[child].position_absolute)
            {
                let size = measure(child, nodes, geometry, child_limits);
                Size {
                    width: node.intrinsic.width.max(size.width),
                    height: node.intrinsic.height.max(size.height),
                }
            } else {
                node.intrinsic
            }
        }
        Kind::Responsive | Kind::Adaptive => {
            let active = if node.kind == Kind::Responsive {
                node.responsive_thresholds
                    .iter()
                    .enumerate()
                    .take_while(|(_, minimum_width)| child_limits.max_width >= **minimum_width)
                    .map(|(index, _)| index)
                    .last()
                    .unwrap_or(0)
            } else {
                node.adaptive_thresholds
                    .iter()
                    .enumerate()
                    .filter(|(_, (minimum_width, minimum_height))| {
                        child_limits.max_width >= *minimum_width
                            && child_limits.max_height >= *minimum_height
                    })
                    .map(|(index, _)| index)
                    .last()
                    .unwrap_or(0)
            };
            geometry[index].active_variant = Some(active);
            let child = node.children[active];
            if nodes[child].position_absolute {
                measure_absolute_child(child, child_limits, nodes, geometry);
                node.intrinsic
            } else {
                let size = measure(child, nodes, geometry, child_limits);
                Size {
                    width: node.intrinsic.width.max(size.width),
                    height: node.intrinsic.height.max(size.height),
                }
            }
        }
        Kind::Offset => {
            let child = node.children[0];
            measure(child, nodes, geometry, child_limits)
        }
        Kind::Zoom => {
            let child = node.children[0];
            measure(child, nodes, geometry, child_limits)
        }
        Kind::Row | Kind::Column => measure_linear(index, node, nodes, geometry, child_limits),
        Kind::Grid => measure_grid(index, node, nodes, geometry, child_limits),
        Kind::Stack => {
            let mut size = node.intrinsic;
            for &child in &node.children {
                if nodes[child].position_absolute {
                    measure_absolute_child(child, child_limits, nodes, geometry);
                } else {
                    let child_size = measure(child, nodes, geometry, child_limits);
                    size.width = size.width.max(child_size.width);
                    size.height = size.height.max(child_size.height);
                }
            }
            size
        }
        Kind::Scroll => {
            if let Some(&child) = node.children.first() {
                let scroll_limits = Limits {
                    max_width: if matches!(
                        node.scroll_axis,
                        ScrollAxis::Horizontal | ScrollAxis::Both
                    ) {
                        f64::INFINITY
                    } else {
                        child_limits.max_width
                    },
                    min_width: 0.0,
                    max_height: if matches!(
                        node.scroll_axis,
                        ScrollAxis::Vertical | ScrollAxis::Both
                    ) {
                        f64::INFINITY
                    } else {
                        child_limits.max_height
                    },
                    min_height: 0.0,
                };
                let content_size = measure(child, nodes, geometry, scroll_limits);
                geometry[index].content_size = content_size;
                Size {
                    width: content_size.width.min(limits.max_width),
                    height: content_size.height.min(limits.max_height),
                }
            } else {
                node.intrinsic
            }
        }
    };

    let desired = Size {
        width: node
            .width
            .and_then(|length| length.resolve(limits.max_width))
            .unwrap_or(content.width + left + right),
        height: node
            .height
            .and_then(|length| length.resolve(limits.max_height))
            .unwrap_or(content.height + top + bottom),
    };
    let min_width = resolve_constraint(node.min_width, limits.max_width, 0.0);
    let max_width = resolve_constraint(node.max_width, limits.max_width, f64::INFINITY);
    let min_height = resolve_constraint(node.min_height, limits.max_height, 0.0);
    let max_height = resolve_constraint(node.max_height, limits.max_height, f64::INFINITY);
    geometry[index].invalid_min_width |= min_width > max_width;
    geometry[index].invalid_min_height |= min_height > max_height;
    let desired = Size {
        width: constrain(desired.width, min_width, max_width),
        height: constrain(desired.height, min_height, max_height),
    };
    let measured = Size {
        width: constrain(desired.width, limits.min_width, limits.max_width),
        height: constrain(desired.height, limits.min_height, limits.max_height),
    };
    geometry[index].measured = measured;
    measured
}

fn main_alignment(
    extent: f64,
    used: f64,
    items_used: f64,
    count: usize,
    spacing: f64,
    alignment: MainAlignment,
) -> (f64, f64) {
    let extra = (extent - used).max(0.0);
    match alignment {
        MainAlignment::Center => (extra / 2.0, spacing),
        MainAlignment::End => (extra, spacing),
        MainAlignment::SpaceBetween if count > 1 => (0.0, spacing + extra / (count - 1) as f64),
        MainAlignment::SpaceAround if count > 0 => {
            let distributed = (extent - items_used).max(0.0) / count as f64;
            if distributed >= spacing {
                (distributed / 2.0, distributed)
            } else {
                (extra / (2 * count) as f64, spacing + extra / count as f64)
            }
        }
        MainAlignment::SpaceEvenly => {
            let distributed = (extent - items_used).max(0.0) / (count + 1) as f64;
            if distributed >= spacing {
                (distributed, distributed)
            } else {
                (
                    extra / (count + 1) as f64,
                    spacing + extra / (count + 1) as f64,
                )
            }
        }
        _ => (0.0, spacing),
    }
}

fn aligned_child(
    child: usize,
    area: Rect,
    alignment: Alignment,
    nodes: &[Node],
    geometry: &[Geometry],
) -> Rect {
    let measured = geometry[child].measured;
    let node = &nodes[child];
    let alignment = node.align_self.unwrap_or(alignment);
    let width = if alignment == Alignment::Stretch && node.width.is_none() {
        area.width
    } else {
        measured.width.min(area.width)
    };
    let height = if alignment == Alignment::Stretch && node.height.is_none() {
        area.height
    } else {
        measured.height.min(area.height)
    };
    let width = constrain(
        width,
        resolve_constraint(node.min_width, area.width, 0.0),
        resolve_constraint(node.max_width, area.width, f64::INFINITY),
    );
    let height = constrain(
        height,
        resolve_constraint(node.min_height, area.height, 0.0),
        resolve_constraint(node.max_height, area.height, f64::INFINITY),
    );
    let x = match alignment {
        Alignment::Center => area.x + (area.width - width) / 2.0,
        Alignment::End => area.x + area.width - width,
        _ => area.x,
    };
    let y = match alignment {
        Alignment::Center => area.y + (area.height - height) / 2.0,
        Alignment::End => area.y + area.height - height,
        _ => area.y,
    };
    Rect {
        x,
        y,
        width,
        height,
    }
}

fn absolute_child_bounds(child: usize, area: Rect, nodes: &[Node], geometry: &[Geometry]) -> Rect {
    let node = &nodes[child];
    let left = node.left.and_then(|offset| offset.resolve(area.width));
    let right = node.right.and_then(|offset| offset.resolve(area.width));
    let top = node.top.and_then(|offset| offset.resolve(area.height));
    let bottom = node.bottom.and_then(|offset| offset.resolve(area.height));
    let mut width = geometry[child].measured.width;
    let mut height = geometry[child].measured.height;
    if node.width.is_none() {
        if let (Some(left), Some(right)) = (left, right) {
            width = (area.width - left - right).max(0.0);
        }
    }
    if node.height.is_none() {
        if let (Some(top), Some(bottom)) = (top, bottom) {
            height = (area.height - top - bottom).max(0.0);
        }
    }
    let min_width = resolve_constraint(node.min_width, area.width, 0.0);
    let min_height = resolve_constraint(node.min_height, area.height, 0.0);
    let max_width = resolve_constraint(node.max_width, area.width, f64::INFINITY).max(min_width);
    let max_height =
        resolve_constraint(node.max_height, area.height, f64::INFINITY).max(min_height);
    width = constrain(width, min_width, max_width);
    height = constrain(height, min_height, max_height);
    let x = left.map_or_else(
        || right.map_or(area.x, |right| area.x + area.width - right - width),
        |left| area.x + left,
    );
    let y = top.map_or_else(
        || bottom.map_or(area.y, |bottom| area.y + area.height - bottom - height),
        |top| area.y + top,
    );
    Rect {
        x,
        y,
        width,
        height,
    }
}

fn arrange_absolute_children(
    parent: &Node,
    area: Rect,
    nodes: &[Node],
    geometry: &mut [Geometry],
    scroll_offsets: &[(f64, f64)],
) {
    for &child in &parent.children {
        if nodes[child].position_absolute {
            let bounds = absolute_child_bounds(child, area, nodes, geometry);
            arrange(child, bounds, nodes, geometry, scroll_offsets);
        }
    }
}

fn arrange_grid(
    index: usize,
    area: Rect,
    nodes: &[Node],
    geometry: &mut [Geometry],
    scroll_offsets: &[(f64, f64)],
) {
    let node = &nodes[index];
    let columns = geometry[index].grid_actual_columns.max(1);
    let mut column_positions = Vec::with_capacity(columns);
    let mut x = area.x;
    for (column, &width) in geometry[index].grid_column_widths.iter().enumerate() {
        column_positions.push(x);
        x += width
            + if column + 1 < columns {
                node.grid_column_gap
            } else {
                0.0
            };
    }
    let mut row_positions = Vec::with_capacity(geometry[index].grid_actual_rows);
    let mut y = area.y;
    for (row, &height) in geometry[index].grid_row_heights.iter().enumerate() {
        row_positions.push(y);
        y += height
            + if row + 1 < geometry[index].grid_actual_rows {
                node.grid_row_gap
            } else {
                0.0
            };
    }
    for position in 0..geometry[index].grid_placements.len() {
        let placement = geometry[index].grid_placements[position];
        let child = placement.child;
        let row = placement.row;
        let column = placement.column;
        let min_width = resolve_constraint(nodes[child].min_width, area.width, 0.0);
        let min_height = resolve_constraint(nodes[child].min_height, area.height, 0.0);
        let max_width =
            resolve_constraint(nodes[child].max_width, area.width, f64::INFINITY).max(min_width);
        let max_height =
            resolve_constraint(nodes[child].max_height, area.height, f64::INFINITY).max(min_height);
        let width = geometry[index].grid_column_widths[column..column + placement.column_span]
            .iter()
            .sum::<f64>()
            + node.grid_column_gap * placement.column_span.saturating_sub(1) as f64;
        let height = geometry[index].grid_row_heights[row..row + placement.row_span]
            .iter()
            .sum::<f64>()
            + node.grid_row_gap * placement.row_span.saturating_sub(1) as f64;
        let bounds = Rect {
            x: column_positions[column],
            y: row_positions[row],
            width: constrain(width, min_width, max_width),
            height: constrain(height, min_height, max_height),
        };
        arrange(child, bounds, nodes, geometry, scroll_offsets);
    }
    arrange_absolute_children(node, area, nodes, geometry, scroll_offsets);
}

fn arrange_wrapped_linear(
    index: usize,
    area: Rect,
    nodes: &[Node],
    geometry: &mut [Geometry],
    scroll_offsets: &[(f64, f64)],
) {
    let node = &nodes[index];
    let horizontal = node.kind == Kind::Row;
    let children = flow_children(node, nodes);
    let line_lengths = geometry[index]
        .flex_line_lengths
        .as_deref()
        .unwrap_or_default()
        .to_vec();
    if line_lengths.is_empty() {
        return;
    }

    let cross_extent = if horizontal { area.height } else { area.width };
    let cross_origin = if horizontal { area.y } else { area.x };
    let mut line_crosses = Vec::with_capacity(line_lengths.len());
    let mut start = 0;
    for &line_length in &line_lengths {
        let cross = children[start..start + line_length]
            .iter()
            .map(|&child| {
                let size = geometry[child].measured;
                if horizontal {
                    size.height
                } else {
                    size.width
                }
            })
            .fold(0.0, f64::max);
        let cross = if horizontal
            && children[start..start + line_length].iter().any(|&child| {
                nodes[child].align_self.unwrap_or(node.cross_align) == Alignment::Baseline
            }) {
            let baseline = children[start..start + line_length]
                .iter()
                .filter(|&&child| {
                    nodes[child].align_self.unwrap_or(node.cross_align) == Alignment::Baseline
                })
                .map(|&child| baseline_for(child, geometry[child].measured, nodes))
                .fold(0.0, f64::max);
            let descent = children[start..start + line_length]
                .iter()
                .filter(|&&child| {
                    nodes[child].align_self.unwrap_or(node.cross_align) == Alignment::Baseline
                })
                .map(|&child| {
                    let size = geometry[child].measured;
                    size.height - baseline_for(child, size, nodes)
                })
                .fold(0.0, f64::max);
            cross.max(baseline + descent)
        } else {
            cross
        };
        line_crosses.push(cross);
        start += line_length;
    }
    let cross_total: f64 = line_crosses.iter().sum::<f64>()
        + node.wrap_spacing * line_lengths.len().saturating_sub(1) as f64;
    let cross_extra = (cross_extent - cross_total).max(0.0);
    let mut cross_cursor = match node.align_content {
        Alignment::Center => cross_origin + cross_extra / 2.0,
        Alignment::End => cross_origin + cross_extent - cross_total,
        _ => cross_origin,
    };
    let stretch_extra = if node.align_content == Alignment::Stretch {
        cross_extra / line_lengths.len() as f64
    } else {
        0.0
    };
    let main_extent = if horizontal { area.width } else { area.height };
    let main_origin = if horizontal { area.x } else { area.y };
    start = 0;
    for (line_index, &line_length) in line_lengths.iter().enumerate() {
        let line_cross = line_crosses[line_index] + stretch_extra;
        let line_children = &children[start..start + line_length];
        let items_main: f64 = line_children
            .iter()
            .map(|&child| {
                let size = geometry[child].measured;
                if horizontal {
                    size.width
                } else {
                    size.height
                }
            })
            .sum();
        let used = items_main + node.spacing * line_length.saturating_sub(1) as f64;
        let (main_offset, gap) = main_alignment(
            main_extent,
            used,
            items_main,
            line_length,
            node.spacing,
            node.main_align,
        );
        let mut main_cursor = main_origin + main_offset;
        for &child in line_children {
            let measured = geometry[child].measured;
            let child_node = &nodes[child];
            let measured_main = if horizontal {
                measured.width
            } else {
                measured.height
            };
            let measured_cross = if horizontal {
                measured.height
            } else {
                measured.width
            };
            let explicit_cross = if horizontal {
                child_node.height.is_some()
            } else {
                child_node.width.is_some()
            };
            let align = child_node.align_self.unwrap_or(node.cross_align);
            let child_cross = if align == Alignment::Stretch && !explicit_cross {
                line_cross
            } else {
                measured_cross.min(line_cross)
            };
            let (minimum_cross, maximum_cross) = if horizontal {
                (
                    resolve_constraint(child_node.min_height, line_cross, 0.0),
                    resolve_constraint(child_node.max_height, line_cross, f64::INFINITY),
                )
            } else {
                (
                    resolve_constraint(child_node.min_width, line_cross, 0.0),
                    resolve_constraint(child_node.max_width, line_cross, f64::INFINITY),
                )
            };
            let child_cross = constrain(child_cross, minimum_cross, maximum_cross);
            let line_baseline = if horizontal
                && line_children.iter().any(|&line_child| {
                    nodes[line_child].align_self.unwrap_or(node.cross_align) == Alignment::Baseline
                }) {
                line_children
                    .iter()
                    .filter(|&&line_child| {
                        nodes[line_child].align_self.unwrap_or(node.cross_align)
                            == Alignment::Baseline
                    })
                    .map(|&line_child| {
                        baseline_for(line_child, geometry[line_child].measured, nodes)
                    })
                    .fold(0.0, f64::max)
            } else {
                0.0
            };
            let cross_position = if horizontal && align == Alignment::Baseline {
                cross_cursor + line_baseline - baseline_for(child, measured, nodes)
            } else {
                match align {
                    Alignment::Center => cross_cursor + (line_cross - child_cross) / 2.0,
                    Alignment::End => cross_cursor + line_cross - child_cross,
                    _ => cross_cursor,
                }
            };
            let child_bounds = if horizontal {
                Rect {
                    x: main_cursor,
                    y: cross_position,
                    width: measured_main,
                    height: child_cross,
                }
            } else {
                Rect {
                    x: cross_position,
                    y: main_cursor,
                    width: child_cross,
                    height: measured_main,
                }
            };
            arrange(child, child_bounds, nodes, geometry, scroll_offsets);
            main_cursor += measured_main + gap;
        }
        start += line_length;
        cross_cursor += line_cross + node.wrap_spacing;
    }
}

fn arrange(
    index: usize,
    bounds: Rect,
    nodes: &[Node],
    geometry: &mut [Geometry],
    scroll_offsets: &[(f64, f64)],
) {
    let node = &nodes[index];
    let content = inset(bounds, node.padding);
    geometry[index].bounds = bounds;
    geometry[index].content_bounds = content;

    match node.kind {
        Kind::Box => {
            if let Some(&child) = node
                .children
                .iter()
                .find(|&&child| !nodes[child].position_absolute)
            {
                let child_bounds = aligned_child(child, content, node.align, nodes, geometry);
                arrange(child, child_bounds, nodes, geometry, scroll_offsets);
            }
            arrange_absolute_children(node, content, nodes, geometry, scroll_offsets);
        }
        Kind::Responsive | Kind::Adaptive => {
            if let Some(&child) = geometry[index]
                .active_variant
                .and_then(|active| node.children.get(active))
            {
                let child_bounds = if nodes[child].position_absolute {
                    absolute_child_bounds(child, content, nodes, geometry)
                } else {
                    aligned_child(child, content, node.align, nodes, geometry)
                };
                arrange(child, child_bounds, nodes, geometry, scroll_offsets);
            }
        }
        Kind::Offset => {
            if let Some(&child) = node.children.first() {
                arrange(
                    child,
                    Rect {
                        x: content.x + node.offset_x,
                        y: content.y + node.offset_y,
                        width: content.width,
                        height: content.height,
                    },
                    nodes,
                    geometry,
                    scroll_offsets,
                );
            }
        }
        Kind::Zoom => {
            if let Some(&child) = node.children.first() {
                let extra_x = content.width * (node.zoom - 1.0);
                let extra_y = content.height * (node.zoom - 1.0);
                let x = content.x - extra_x.min((extra_x / 2.0 - node.pan_x).max(0.0));
                let y = content.y - extra_y.min((extra_y / 2.0 - node.pan_y).max(0.0));
                arrange(
                    child,
                    Rect {
                        x,
                        y,
                        width: content.width * node.zoom,
                        height: content.height * node.zoom,
                    },
                    nodes,
                    geometry,
                    scroll_offsets,
                );
            }
        }
        Kind::Scroll => {
            let content_size = geometry[index].content_size;
            geometry[index].max_scroll_x =
                if matches!(node.scroll_axis, ScrollAxis::Horizontal | ScrollAxis::Both) {
                    (content_size.width - content.width).max(0.0)
                } else {
                    0.0
                };
            geometry[index].max_scroll_y =
                if matches!(node.scroll_axis, ScrollAxis::Vertical | ScrollAxis::Both) {
                    (content_size.height - content.height).max(0.0)
                } else {
                    0.0
                };
            let (scroll_x, scroll_y) = scroll_offsets[index];
            geometry[index].scroll_x = scroll_x.min(geometry[index].max_scroll_x);
            geometry[index].scroll_y = scroll_y.min(geometry[index].max_scroll_y);
            if let Some(&child) = node.children.first() {
                let child_bounds = Rect {
                    x: content.x - geometry[index].scroll_x,
                    y: content.y - geometry[index].scroll_y,
                    width: content.width.max(content_size.width),
                    height: content.height.max(content_size.height),
                };
                arrange(child, child_bounds, nodes, geometry, scroll_offsets);
            }
        }
        Kind::Stack => {
            for &child in &node.children {
                if !nodes[child].position_absolute {
                    let child_bounds = aligned_child(child, content, node.align, nodes, geometry);
                    arrange(child, child_bounds, nodes, geometry, scroll_offsets);
                }
            }
            arrange_absolute_children(node, content, nodes, geometry, scroll_offsets);
        }
        Kind::Grid => arrange_grid(index, content, nodes, geometry, scroll_offsets),
        Kind::Text => {}
        Kind::Row | Kind::Column => {
            if node.flex_wrap {
                arrange_wrapped_linear(index, content, nodes, geometry, scroll_offsets);
                arrange_absolute_children(node, content, nodes, geometry, scroll_offsets);
                return;
            }
            let horizontal = node.kind == Kind::Row;
            let children = flow_children(node, nodes);
            let main_extent = if horizontal {
                content.width
            } else {
                content.height
            };
            let cross_extent = if horizontal {
                content.height
            } else {
                content.width
            };
            let items_used: f64 = children
                .iter()
                .map(|&child| {
                    let size = geometry[child].measured;
                    if horizontal {
                        size.width
                    } else {
                        size.height
                    }
                })
                .sum();
            let used = items_used + node.spacing * children.len().saturating_sub(1) as f64;
            let (offset, gap) = main_alignment(
                main_extent,
                used,
                items_used,
                children.len(),
                node.spacing,
                node.main_align,
            );
            let mut cursor = (if horizontal { content.x } else { content.y }) + offset;
            let line_baseline = if horizontal
                && children.iter().any(|&child| {
                    nodes[child].align_self.unwrap_or(node.cross_align) == Alignment::Baseline
                }) {
                children
                    .iter()
                    .filter(|&&child| {
                        nodes[child].align_self.unwrap_or(node.cross_align) == Alignment::Baseline
                    })
                    .map(|&child| baseline_for(child, geometry[child].measured, nodes))
                    .fold(0.0, f64::max)
            } else {
                0.0
            };
            for &child in children.iter() {
                let measured = geometry[child].measured;
                let child_node = &nodes[child];
                let align = child_node.align_self.unwrap_or(node.cross_align);
                let measured_main = if horizontal {
                    measured.width
                } else {
                    measured.height
                };
                let measured_cross = if horizontal {
                    measured.height
                } else {
                    measured.width
                };
                let explicit_cross = if horizontal {
                    child_node.height.is_some()
                } else {
                    child_node.width.is_some()
                };
                let cross = if align == Alignment::Stretch && !explicit_cross {
                    cross_extent
                } else {
                    measured_cross.min(cross_extent)
                };
                let (minimum_cross, maximum_cross) = if horizontal {
                    (
                        resolve_constraint(child_node.min_height, cross_extent, 0.0),
                        resolve_constraint(child_node.max_height, cross_extent, f64::INFINITY),
                    )
                } else {
                    (
                        resolve_constraint(child_node.min_width, cross_extent, 0.0),
                        resolve_constraint(child_node.max_width, cross_extent, f64::INFINITY),
                    )
                };
                let cross = constrain(cross, minimum_cross, maximum_cross);
                let cross_position = if horizontal && align == Alignment::Baseline {
                    content.y + line_baseline - baseline_for(child, measured, nodes)
                } else {
                    match align {
                        Alignment::Center => {
                            (if horizontal { content.y } else { content.x })
                                + (cross_extent - cross) / 2.0
                        }
                        Alignment::End => {
                            (if horizontal {
                                content.y + content.height
                            } else {
                                content.x + content.width
                            }) - cross
                        }
                        _ => {
                            if horizontal {
                                content.y
                            } else {
                                content.x
                            }
                        }
                    }
                };
                let child_bounds = if horizontal {
                    Rect {
                        x: cursor,
                        y: cross_position,
                        width: measured_main,
                        height: cross,
                    }
                } else {
                    Rect {
                        x: cross_position,
                        y: cursor,
                        width: cross,
                        height: measured_main,
                    }
                };
                arrange(child, child_bounds, nodes, geometry, scroll_offsets);
                cursor += measured_main + gap;
            }
            arrange_absolute_children(node, content, nodes, geometry, scroll_offsets);
        }
    }
}

fn validate_tree(nodes: &[Node], root: usize) -> Option<()> {
    if root >= nodes.len() {
        return None;
    }
    let mut parents = vec![0_u8; nodes.len()];
    for node in nodes {
        let variants_valid = match node.kind {
            Kind::Responsive => {
                !node.responsive_thresholds.is_empty()
                    && node.responsive_thresholds.len() == node.children.len()
                    && node
                        .responsive_thresholds
                        .iter()
                        .all(|width| width.is_finite() && *width >= 0.0)
                    && node
                        .responsive_thresholds
                        .windows(2)
                        .all(|pair| pair[0] < pair[1])
                    && node.adaptive_thresholds.is_empty()
            }
            Kind::Adaptive => {
                !node.adaptive_thresholds.is_empty()
                    && node.adaptive_thresholds.len() == node.children.len()
                    && node.adaptive_thresholds.iter().all(|(width, height)| {
                        width.is_finite() && *width >= 0.0 && height.is_finite() && *height >= 0.0
                    })
                    && node
                        .adaptive_thresholds
                        .iter()
                        .enumerate()
                        .all(|(index, threshold)| {
                            !node.adaptive_thresholds[..index].contains(threshold)
                        })
                    && node.responsive_thresholds.is_empty()
            }
            _ => node.responsive_thresholds.is_empty() && node.adaptive_thresholds.is_empty(),
        };
        if (node.kind == Kind::Text && !node.children.is_empty())
            || (matches!(node.kind, Kind::Offset | Kind::Zoom) && node.children.len() != 1)
            || !variants_valid
        {
            return None;
        }
        let values = [
            node.weight,
            node.intrinsic.width,
            node.intrinsic.height,
            node.spacing,
            node.wrap_spacing,
            node.text_line_height.unwrap_or(0.0),
            node.padding[0],
            node.padding[1],
            node.padding[2],
            node.padding[3],
            node.baseline.unwrap_or(0.0),
            node.grid_min_column_width.unwrap_or(0.0),
            node.grid_column_gap,
            node.grid_row_gap,
        ];
        if values
            .iter()
            .any(|value| !value.is_finite() || *value < 0.0)
            || node.grid_columns == 0
            || node.grid_columns > MAX_GRID_EXTENT
            || node.grid_min_column_width.is_some_and(|width| width <= 0.0)
            || node.grid_row_span == 0
            || node.grid_column_span == 0
            || node.grid_row_span > MAX_GRID_EXTENT
            || node.grid_column_span > MAX_GRID_EXTENT
            || node.grid_row.is_some_and(|row| row > MAX_GRID_EXTENT)
            || node
                .grid_column
                .is_some_and(|column| column > MAX_GRID_EXTENT)
            || node
                .grid_row
                .unwrap_or(0)
                .saturating_add(node.grid_row_span)
                > MAX_GRID_EXTENT
            || node
                .grid_column
                .unwrap_or(0)
                .saturating_add(node.grid_column_span)
                > MAX_GRID_EXTENT
            || node.grid_row_span.saturating_mul(node.grid_column_span) > MAX_GRID_EXTENT
            || !node.offset_x.is_finite()
            || !node.offset_y.is_finite()
            || !node.zoom.is_finite()
            || node.zoom < 1.0
            || !node.pan_x.is_finite()
            || !node.pan_y.is_finite()
            || !valid_length(node.width)
            || !valid_length(node.height)
            || !valid_length(node.min_width)
            || !valid_length(node.max_width)
            || !valid_length(node.min_height)
            || !valid_length(node.max_height)
            || !valid_length(node.flex_basis)
            || !valid_offset(node.left)
            || !valid_offset(node.right)
            || !valid_offset(node.top)
            || !valid_offset(node.bottom)
            || !valid_constraint_pair(node.min_width, node.max_width)
            || !valid_constraint_pair(node.min_height, node.max_height)
        {
            return None;
        }
        for &child in &node.children {
            if child >= nodes.len() {
                return None;
            }
            parents[child] = parents[child].checked_add(1)?;
        }
        if node.kind == Kind::Grid && !explicit_grid_cells_valid(node, nodes) {
            return None;
        }
    }
    if parents[root] != 0
        || parents
            .iter()
            .enumerate()
            .any(|(index, count)| index != root && *count != 1)
    {
        return None;
    }
    let mut visited = vec![false; nodes.len()];
    let mut pending = vec![(root, 0_usize)];
    while let Some((index, depth)) = pending.pop() {
        if depth > 512 || visited[index] {
            return None;
        }
        visited[index] = true;
        pending.extend(
            nodes[index]
                .children
                .iter()
                .map(|&child| (child, depth + 1)),
        );
    }
    if visited.iter().any(|value| !value) {
        return None;
    }
    Some(())
}

pub struct LayoutTree {
    nodes: Vec<Node>,
    root: usize,
    scroll_nodes: Vec<usize>,
    parents: Vec<Option<usize>>,
    dirty_measure: Vec<bool>,
    cached_geometry: Vec<Geometry>,
    cached_limits: Vec<Option<Limits>>,
    cached_bounds: Vec<Option<Rect>>,
    last_scroll_offsets: Vec<(f64, f64)>,
}

fn build_parents(nodes: &[Node]) -> Vec<Option<usize>> {
    let mut parents = vec![None; nodes.len()];
    for (parent_index, node) in nodes.iter().enumerate() {
        for &child in &node.children {
            if child < parents.len() {
                parents[child] = Some(parent_index);
            }
        }
    }
    parents
}

impl LayoutTree {
    pub fn new(nodes: Vec<Node>, root: usize) -> Option<Self> {
        validate_tree(&nodes, root)?;
        let len = nodes.len();
        let scroll_nodes = nodes
            .iter()
            .enumerate()
            .filter_map(|(index, node)| (node.kind == Kind::Scroll).then_some(index))
            .collect();
        let parents = build_parents(&nodes);
        Some(Self {
            nodes,
            root,
            scroll_nodes,
            parents,
            dirty_measure: vec![true; len],
            cached_geometry: vec![Geometry::default(); len],
            cached_limits: vec![None; len],
            cached_bounds: vec![None; len],
            last_scroll_offsets: Vec::new(),
        })
    }

    pub fn layout(&self, bounds: Rect) -> Option<Vec<Geometry>> {
        let scroll_offsets = vec![(0.0, 0.0); self.scroll_nodes.len()];
        self.layout_with_scroll_offsets(bounds, &scroll_offsets)
    }

    pub fn patch_nodes(&mut self, patches: Vec<(usize, Node)>) -> Option<()> {
        if patches.iter().any(|(index, _)| *index >= self.nodes.len()) {
            return None;
        }
        let mut candidate_nodes = self.nodes.clone();
        let mut scroll_changed = false;
        let mut children_changed = false;
        let mut dirty_indices = Vec::with_capacity(patches.len());
        for (index, node) in patches {
            if (candidate_nodes[index].kind == Kind::Scroll) != (node.kind == Kind::Scroll) {
                scroll_changed = true;
            }
            if candidate_nodes[index].children != node.children {
                children_changed = true;
            }
            candidate_nodes[index] = node;
            dirty_indices.push(index);
        }
        validate_tree(&candidate_nodes, self.root)?;
        self.nodes = candidate_nodes;
        if scroll_changed {
            self.scroll_nodes = self
                .nodes
                .iter()
                .enumerate()
                .filter_map(|(index, node)| (node.kind == Kind::Scroll).then_some(index))
                .collect();
            self.last_scroll_offsets.clear();
        }
        if children_changed {
            self.parents = build_parents(&self.nodes);
        }
        for start in dirty_indices {
            let mut cursor = Some(start);
            while let Some(idx) = cursor {
                if self.dirty_measure[idx] {
                    break;
                }
                self.dirty_measure[idx] = true;
                self.cached_limits[idx] = None;
                self.cached_bounds[idx] = None;
                cursor = self.parents[idx];
            }
        }
        Some(())
    }

    pub fn dirty_node_count(&self) -> usize {
        self.dirty_measure.iter().filter(|&&d| d).count()
    }

    pub fn layout_with_scroll_offsets(
        &self,
        bounds: Rect,
        scroll_offsets: &[(f64, f64)],
    ) -> Option<Vec<Geometry>> {
        if scroll_offsets.len() != self.scroll_nodes.len()
            || scroll_offsets
                .iter()
                .any(|(x, y)| !x.is_finite() || !y.is_finite() || *x < 0.0 || *y < 0.0)
        {
            return None;
        }
        let mut node_offsets = vec![(0.0, 0.0); self.nodes.len()];
        for (&index, &offset) in self.scroll_nodes.iter().zip(scroll_offsets) {
            node_offsets[index] = offset;
        }
        layout_validated(&self.nodes, self.root, bounds, &node_offsets)
    }

    pub fn layout_incremental(
        &mut self,
        bounds: Rect,
        scroll_offsets: &[(f64, f64)],
    ) -> Option<&[Geometry]> {
        if scroll_offsets.len() != self.scroll_nodes.len()
            || scroll_offsets
                .iter()
                .any(|(x, y)| !x.is_finite() || !y.is_finite() || *x < 0.0 || *y < 0.0)
            || ![bounds.x, bounds.y, bounds.width, bounds.height]
                .iter()
                .all(|value| value.is_finite())
            || bounds.width < 0.0
            || bounds.height < 0.0
        {
            return None;
        }
        let scroll_changed = self.last_scroll_offsets != scroll_offsets;
        let root_limits = Limits {
            min_width: 0.0,
            max_width: bounds.width,
            min_height: 0.0,
            max_height: bounds.height,
        };
        if !scroll_changed
            && !self.dirty_measure[self.root]
            && self.cached_limits[self.root] == Some(root_limits)
            && self.cached_bounds[self.root] == Some(bounds)
        {
            return Some(&self.cached_geometry);
        }
        let mut node_offsets = vec![(0.0, 0.0); self.nodes.len()];
        for (&index, &offset) in self.scroll_nodes.iter().zip(scroll_offsets) {
            node_offsets[index] = offset;
        }
        let next = layout_validated(&self.nodes, self.root, bounds, &node_offsets)?;
        self.cached_geometry = next;
        self.dirty_measure.fill(false);
        self.cached_limits[self.root] = Some(root_limits);
        self.cached_bounds[self.root] = Some(bounds);
        self.last_scroll_offsets.clear();
        self.last_scroll_offsets.extend_from_slice(scroll_offsets);
        Some(&self.cached_geometry)
    }
}

fn layout_validated(
    nodes: &[Node],
    root: usize,
    bounds: Rect,
    scroll_offsets: &[(f64, f64)],
) -> Option<Vec<Geometry>> {
    if ![bounds.x, bounds.y, bounds.width, bounds.height]
        .iter()
        .all(|value| value.is_finite())
        || bounds.width < 0.0
        || bounds.height < 0.0
    {
        return None;
    }

    let mut geometry = vec![Geometry::default(); nodes.len()];
    measure(
        root,
        nodes,
        &mut geometry,
        Limits {
            min_width: 0.0,
            max_width: bounds.width,
            min_height: 0.0,
            max_height: bounds.height,
        },
    );
    geometry[root].measured = Size {
        width: bounds.width,
        height: bounds.height,
    };
    arrange(root, bounds, nodes, &mut geometry, scroll_offsets);
    if geometry.iter().any(|item| {
        ![
            item.measured.width,
            item.measured.height,
            item.bounds.x,
            item.bounds.y,
            item.bounds.width,
            item.bounds.height,
            item.content_bounds.x,
            item.content_bounds.y,
            item.content_bounds.width,
            item.content_bounds.height,
            item.content_size.width,
            item.content_size.height,
            item.max_scroll_x,
            item.max_scroll_y,
            item.scroll_x,
            item.scroll_y,
        ]
        .iter()
        .all(|value| value.is_finite())
            || [
                item.measured.width,
                item.measured.height,
                item.bounds.width,
                item.bounds.height,
                item.content_bounds.width,
                item.content_bounds.height,
                item.content_size.width,
                item.content_size.height,
                item.max_scroll_x,
                item.max_scroll_y,
                item.scroll_x,
                item.scroll_y,
            ]
            .iter()
            .any(|value| *value < 0.0)
    }) {
        return None;
    }
    Some(geometry)
}

pub fn layout(nodes: &[Node], root: usize, bounds: Rect) -> Option<Vec<Geometry>> {
    validate_tree(nodes, root)?;
    let scroll_offsets = vec![(0.0, 0.0); nodes.len()];
    layout_validated(nodes, root, bounds, &scroll_offsets)
}

pub fn wrap_text_lines(
    widths: &[f64],
    starts: &[usize],
    ends: &[usize],
    whitespace: &[bool],
    break_after: &[bool],
    nonbreaking: &[bool],
    max_width: f64,
    first_line_indent: f64,
) -> Option<Vec<(usize, usize)>> {
    wrap_text_lines_with_spacing(
        widths,
        starts,
        ends,
        whitespace,
        break_after,
        nonbreaking,
        max_width,
        first_line_indent,
        0.0,
    )
}

pub fn wrap_text_lines_with_spacing(
    widths: &[f64],
    starts: &[usize],
    ends: &[usize],
    whitespace: &[bool],
    break_after: &[bool],
    nonbreaking: &[bool],
    max_width: f64,
    first_line_indent: f64,
    letter_spacing: f64,
) -> Option<Vec<(usize, usize)>> {
    let count = widths.len();
    if starts.len() != count
        || ends.len() != count
        || whitespace.len() != count
        || break_after.len() != count.saturating_sub(1)
        || nonbreaking.len() != count.saturating_sub(1)
        || !max_width.is_finite()
        || max_width < 0.0
        || !letter_spacing.is_finite()
        || !first_line_indent.is_finite()
        || first_line_indent < 0.0
        || widths
            .iter()
            .any(|width| !width.is_finite() || *width < 0.0)
        || starts.iter().zip(ends).any(|(start, end)| start >= end)
        || starts
            .windows(2)
            .zip(ends)
            .any(|(pair, previous_end)| pair[0] >= pair[1] || pair[1] < *previous_end)
    {
        return None;
    }
    if count == 0 {
        return Some(vec![(0, 0)]);
    }
    if max_width <= 0.0 {
        return Some(starts.iter().copied().zip(ends.iter().copied()).collect());
    }

    let mut advances = Vec::with_capacity(count + 1);
    advances.push(0.0);
    for width in widths {
        advances.push(advances.last().copied().unwrap_or_default() + width);
    }

    let mut lines = Vec::new();
    let mut line_start = 0;
    let mut cursor = 0;
    let mut last_break = None;
    let mut emitted_lines = 0;
    while cursor < count {
        let candidate_width = advances[cursor + 1] - advances[line_start]
            + letter_spacing * (cursor - line_start) as f64;
        if !candidate_width.is_finite() {
            return None;
        }
        let line_limit = (max_width
            - if emitted_lines == 0 {
                first_line_indent
            } else {
                0.0
            })
        .max(0.0);
        if cursor > line_start && candidate_width > line_limit {
            if last_break.is_none() && cursor < count && nonbreaking[cursor - 1] {
                cursor += 1;
                if cursor < count && break_after[cursor - 1] {
                    last_break = Some(cursor);
                }
                continue;
            }
            let mut split = last_break
                .filter(|break_at| *break_at > line_start)
                .unwrap_or(cursor);
            let mut emit_end = starts[split];
            while split > line_start && whitespace[split - 1] {
                emit_end = starts[split - 1];
                split -= 1;
            }
            if split == line_start {
                split = last_break
                    .filter(|break_at| *break_at > line_start)
                    .unwrap_or(cursor);
                emit_end = ends[split - 1];
            }
            lines.push((starts[line_start], emit_end));
            emitted_lines += 1;
            line_start = split;
            while line_start < count && whitespace[line_start] {
                line_start += 1;
            }
            cursor = line_start;
            last_break = None;
            continue;
        }
        cursor += 1;
        if cursor < count && break_after[cursor - 1] {
            last_break = Some(cursor);
        }
    }
    if line_start < count {
        lines.push((starts[line_start], ends[count - 1]));
    }
    if lines.is_empty() {
        lines.push((0, 0));
    }
    Some(lines)
}

pub fn lazy_visible_range(
    count: usize,
    extent: f64,
    spacing: f64,
    viewport: f64,
    offset: f64,
    overscan: usize,
) -> Option<(usize, usize, f64, f64, f64)> {
    let stride = extent + spacing;
    if !extent.is_finite()
        || extent <= 0.0
        || !spacing.is_finite()
        || spacing < 0.0
        || !viewport.is_finite()
        || viewport < 0.0
        || !offset.is_finite()
        || offset < 0.0
        || !stride.is_finite()
        || stride <= 0.0
    {
        return None;
    }
    let total_extent = (count as f64 * extent + count.saturating_sub(1) as f64 * spacing).max(0.0);
    if !total_extent.is_finite() {
        return None;
    }
    let max_offset = (total_extent - viewport).max(0.0);
    let offset = offset.min(max_offset);
    let last = (((offset + viewport) / stride).ceil() as usize)
        .saturating_add(overscan)
        .min(count);
    let first = ((offset / stride).floor() as usize)
        .saturating_sub(overscan)
        .min(last);
    Some((first, last, offset, max_offset, total_extent))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn text() -> Node {
        Node {
            kind: Kind::Text,
            intrinsic: Size::default(),
            ..Node::default_for(Kind::Text)
        }
    }

    impl Node {
        fn default_for(kind: Kind) -> Self {
            Self {
                kind,
                scroll_axis: ScrollAxis::Vertical,
                width: None,
                height: None,
                min_width: None,
                max_width: None,
                min_height: None,
                max_height: None,
                weight: 0.0,
                flex_basis: None,
                intrinsic: Size::default(),
                padding: [0.0; 4],
                spacing: 0.0,
                wrap_spacing: 0.0,
                flex_wrap: false,
                align: Alignment::Start,
                align_content: Alignment::Start,
                main_align: MainAlignment::Start,
                cross_align: Alignment::Stretch,
                align_self: None,
                baseline: None,
                position_absolute: false,
                left: None,
                right: None,
                top: None,
                bottom: None,
                grid_columns: 2,
                grid_min_column_width: None,
                grid_column_gap: 8.0,
                grid_row_gap: 8.0,
                grid_row: None,
                grid_column: None,
                grid_row_span: 1,
                grid_column_span: 1,
                responsive_thresholds: Vec::new(),
                adaptive_thresholds: Vec::new(),
                offset_x: 0.0,
                offset_y: 0.0,
                zoom: 1.0,
                pan_x: 0.0,
                pan_y: 0.0,
                text_line_height: None,
                children: Vec::new(),
            }
        }
    }

    #[test]
    fn wraps_text_with_breaks_and_trims_wrapped_spaces() {
        let result = wrap_text_lines(
            &[1.0; 5],
            &[0, 1, 2, 3, 4],
            &[1, 2, 3, 4, 5],
            &[false, false, true, false, false],
            &[false, false, true, false],
            &[false; 4],
            3.0,
            0.0,
        )
        .unwrap();
        assert_eq!(result, vec![(0, 2), (3, 5)]);
    }

    #[test]
    fn wraps_text_with_letter_spacing() {
        let result = wrap_text_lines_with_spacing(
            &[3.0; 3],
            &[0, 1, 2],
            &[1, 2, 3],
            &[false; 3],
            &[false; 2],
            &[false; 2],
            7.0,
            0.0,
            1.0,
        )
        .unwrap();

        assert_eq!(result, vec![(0, 2), (2, 3)]);
    }

    #[test]
    fn wraps_text_respecting_first_line_indent_and_zero_width() {
        let first_line = wrap_text_lines(
            &[2.0; 4],
            &[0, 1, 2, 3],
            &[1, 2, 3, 4],
            &[false; 4],
            &[false; 3],
            &[false; 3],
            5.0,
            2.0,
        )
        .unwrap();
        assert_eq!(first_line, vec![(0, 1), (1, 3), (3, 4)]);

        let zero_width = wrap_text_lines(
            &[2.0, 3.0],
            &[0, 2],
            &[2, 3],
            &[false; 2],
            &[false],
            &[false],
            0.0,
            0.0,
        )
        .unwrap();
        assert_eq!(zero_width, vec![(0, 2), (2, 3)]);
    }

    #[test]
    fn rejects_invalid_text_wrapping_inputs() {
        assert!(wrap_text_lines(&[f64::NAN], &[0], &[1], &[false], &[], &[], 1.0, 0.0,).is_none());
    }

    #[test]
    fn computes_lazy_visible_range_and_clamps_scroll_offset() {
        assert_eq!(
            lazy_visible_range(100, 10.0, 2.0, 25.0, 50.0, 1),
            Some((3, 8, 50.0, 1173.0, 1198.0))
        );
        assert_eq!(
            lazy_visible_range(2, 10.0, 2.0, 100.0, 50.0, 0),
            Some((0, 2, 0.0, 0.0, 22.0))
        );
        assert_eq!(
            lazy_visible_range(0, 10.0, 2.0, 25.0, 50.0, 1),
            Some((0, 0, 0.0, 0.0, 0.0))
        );
    }

    #[test]
    fn measures_and_places_row_children() {
        let nodes = vec![
            Node {
                kind: Kind::Row,
                spacing: 12.0,
                height: Some(Length::Pixels(32.0)),
                main_align: MainAlignment::Center,
                cross_align: Alignment::Center,
                children: vec![1, 2],
                ..Node::default_for(Kind::Row)
            },
            text(),
            Node {
                kind: Kind::Box,
                width: Some(Length::Pixels(18.0)),
                height: Some(Length::Pixels(18.0)),
                ..Node::default_for(Kind::Box)
            },
        ];
        let result = layout(
            &nodes,
            0,
            Rect {
                x: 0.0,
                y: 0.0,
                width: 100.0,
                height: 32.0,
            },
        )
        .unwrap();
        let retained = LayoutTree::new(nodes.clone(), 0).unwrap();
        assert_eq!(
            retained.layout(Rect {
                x: 0.0,
                y: 0.0,
                width: 100.0,
                height: 32.0,
            }),
            Some(result.clone())
        );
        assert_eq!(
            result[0].measured,
            Size {
                width: 100.0,
                height: 32.0
            }
        );
        assert_eq!(
            result[1].bounds,
            Rect {
                x: 35.0,
                y: 16.0,
                width: 0.0,
                height: 0.0
            }
        );
        assert_eq!(
            result[2].bounds,
            Rect {
                x: 47.0,
                y: 7.0,
                width: 18.0,
                height: 18.0
            }
        );
    }

    #[test]
    fn rejects_invalid_tree_when_constructing_retained_tree() {
        let nodes = vec![Node {
            kind: Kind::Row,
            children: vec![1],
            ..Node::default_for(Kind::Row)
        }];
        assert!(LayoutTree::new(nodes, 0).is_none());
    }

    #[test]
    fn incremental_layout_tracks_dirty_ancestors_and_matches_fresh_layout() {
        let nodes = vec![
            Node {
                kind: Kind::Column,
                children: vec![1, 2],
                ..Node::default_for(Kind::Column)
            },
            Node {
                kind: Kind::Box,
                width: Some(Length::Pixels(20.0)),
                height: Some(Length::Pixels(10.0)),
                ..Node::default_for(Kind::Box)
            },
            Node {
                kind: Kind::Box,
                width: Some(Length::Pixels(30.0)),
                height: Some(Length::Pixels(15.0)),
                ..Node::default_for(Kind::Box)
            },
        ];
        let mut tree = LayoutTree::new(nodes, 0).expect("valid tree");
        let bounds = Rect {
            x: 0.0,
            y: 0.0,
            width: 100.0,
            height: 100.0,
        };
        assert_eq!(tree.dirty_node_count(), 3);
        let first = tree.layout_incremental(bounds, &[]).expect("first layout").to_vec();
        assert_eq!(tree.dirty_node_count(), 0);
        assert_eq!(first[2].bounds.y, 10.0);

        // Repeat with unchanged bounds/scroll: stays clean
        let second = tree.layout_incremental(bounds, &[]).expect("cached layout");
        assert_eq!(second[2].bounds.y, 10.0);
        assert_eq!(tree.dirty_node_count(), 0);

        // Patch child 1 only: marks node 1 and ancestor 0 dirty, leaves sibling 2 clean
        tree.patch_nodes(vec![(
            1,
            Node {
                kind: Kind::Box,
                width: Some(Length::Pixels(20.0)),
                height: Some(Length::Pixels(24.0)),
                ..Node::default_for(Kind::Box)
            },
        )])
        .expect("valid patch");
        assert_eq!(tree.dirty_node_count(), 2);
        let fresh = tree.layout(bounds).expect("fresh layout");
        let updated = tree
            .layout_incremental(bounds, &[])
            .expect("incremental layout")
            .to_vec();
        assert_eq!(tree.dirty_node_count(), 0);
        assert_eq!(updated[2].bounds.y, 24.0);
        assert_eq!(updated[2].bounds, fresh[2].bounds);
    }

    #[test]
    fn scroll_content_and_offsets_are_clamped_to_viewport() {
        let nodes = vec![
            Node {
                kind: Kind::Scroll,
                scroll_axis: ScrollAxis::Both,
                width: Some(Length::Pixels(70.0)),
                height: Some(Length::Pixels(50.0)),
                padding: [2.0; 4],
                children: vec![1],
                ..Node::default_for(Kind::Scroll)
            },
            Node {
                kind: Kind::Box,
                width: Some(Length::Pixels(140.0)),
                height: Some(Length::Pixels(120.0)),
                ..Node::default_for(Kind::Box)
            },
        ];
        let tree = LayoutTree::new(nodes, 0).unwrap();
        let geometry = tree
            .layout_with_scroll_offsets(
                Rect {
                    x: 0.0,
                    y: 0.0,
                    width: 70.0,
                    height: 50.0,
                },
                &[(200.0, 200.0)],
            )
            .unwrap();

        assert_eq!(
            geometry[0].content_size,
            Size {
                width: 140.0,
                height: 120.0
            }
        );
        assert_eq!(geometry[0].max_scroll_x, 74.0);
        assert_eq!(geometry[0].max_scroll_y, 74.0);
        assert_eq!(geometry[0].scroll_x, 74.0);
        assert_eq!(geometry[0].scroll_y, 74.0);
        assert_eq!(geometry[1].bounds.x, -72.0);
        assert_eq!(geometry[1].bounds.y, -72.0);
    }

    #[test]
    fn wraps_linear_children_and_stretches_cross_axis_lines() {
        let nodes = vec![
            Node {
                kind: Kind::Row,
                spacing: 2.0,
                wrap_spacing: 4.0,
                flex_wrap: true,
                align_content: Alignment::Stretch,
                children: vec![1, 2, 3],
                ..Node::default_for(Kind::Row)
            },
            Node {
                kind: Kind::Box,
                width: Some(Length::Pixels(30.0)),
                height: Some(Length::Pixels(10.0)),
                ..Node::default_for(Kind::Box)
            },
            Node {
                kind: Kind::Box,
                width: Some(Length::Pixels(30.0)),
                height: Some(Length::Pixels(14.0)),
                ..Node::default_for(Kind::Box)
            },
            Node {
                kind: Kind::Box,
                width: Some(Length::Pixels(30.0)),
                height: Some(Length::Pixels(12.0)),
                ..Node::default_for(Kind::Box)
            },
        ];
        let geometry = layout(
            &nodes,
            0,
            Rect {
                x: 5.0,
                y: 6.0,
                width: 65.0,
                height: 60.0,
            },
        )
        .unwrap();

        assert_eq!(geometry[0].flex_line_lengths.as_deref(), Some(&[2, 1][..]));
        assert_eq!(geometry[3].bounds.y, 39.0);
    }
}
