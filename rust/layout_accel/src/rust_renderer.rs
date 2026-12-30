use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::types::{PyBool, PyBytes};
use skia_safe::font_style::{Slant, Weight, Width};
use skia_safe::gpu::DirectContext;
use skia_safe::runtime_effect::ChildPtr;
use skia_safe::{
    gradient_shader, image_filters, surfaces, AlphaType, BlurStyle, Color, ColorFilter, ColorType,
    FilterMode, Font, FontMgr, FontStyle, IRect, Image, ImageInfo, MaskFilter, Matrix, MipmapMode,
    Paint, PaintStyle, Point, RRect, Rect, RuntimeEffect, SamplingOptions, Shader, Surface,
    TileMode, Typeface, Vector,
};
use std::collections::HashMap;
use std::ffi::c_void;
use std::hash::{Hash, Hasher};
use std::io::Cursor;

const GLASS_REFRACTION_SHADER: &str = r#"
uniform shader backdrop;
uniform float4 bounds;
uniform float4 optical;

float roundedBoxDistance(float2 p) {
    float2 center = (bounds.xy + bounds.zw) * 0.5;
    float2 halfExtent = (bounds.zw - bounds.xy) * 0.5;
    float2 q = abs(p - center) - (halfExtent - optical.x);
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - optical.x;
}

half4 main(float2 p) {
    float distance = roundedBoxDistance(p);
    float2 gradient = float2(
        roundedBoxDistance(p + float2(1.0, 0.0)) - roundedBoxDistance(p - float2(1.0, 0.0)),
        roundedBoxDistance(p + float2(0.0, 1.0)) - roundedBoxDistance(p - float2(0.0, 1.0))
    );
    float gradientLength = length(gradient);
    float2 normal = gradientLength > 0.0001 ? gradient / gradientLength : float2(0.0);
    float edgeWeight = 1.0 - smoothstep(0.0, optical.z, max(-distance, 0.0));
    return backdrop.eval(p - normal * optical.y * edgeWeight);
}
"#;

fn finite(value: f64, name: &str) -> PyResult<f32> {
    if !value.is_finite() {
        return Err(PyValueError::new_err(format!("{name} must be finite")));
    }
    let value = value as f32;
    if !value.is_finite() {
        return Err(PyValueError::new_err(format!(
            "{name} is outside the supported range"
        )));
    }
    Ok(value)
}

fn color(value: u32) -> Color {
    Color::from_argb(
        (value >> 24) as u8,
        (value >> 16) as u8,
        (value >> 8) as u8,
        value as u8,
    )
}

fn gl_framebuffer_surface(
    context: &mut DirectContext,
    width: i32,
    height: i32,
) -> PyResult<Surface> {
    let framebuffer_info = skia_safe::gpu::gl::FramebufferInfo {
        fboid: 0,
        format: 0x8058,
        protected: skia_safe::gpu::Protected::No,
    };
    let target =
        skia_safe::gpu::backend_render_targets::make_gl((width, height), None, 8, framebuffer_info);
    skia_safe::gpu::surfaces::wrap_backend_render_target(
        context,
        &target,
        skia_safe::gpu::SurfaceOrigin::BottomLeft,
        ColorType::RGBA8888,
        None,
        None,
    )
    .ok_or_else(|| PyValueError::new_err("Skia could not wrap the SDL OpenGL framebuffer"))
}

fn rounded_rect(rect: Rect, radius: f32) -> RRect {
    let radius = radius.min(rect.width() / 2.0).min(rect.height() / 2.0);
    RRect::new_rect_radii(rect, &[Vector::new(radius, radius); 4])
}

fn gradient_colors(values: Vec<u32>) -> PyResult<Vec<Color>> {
    if values.len() < 2 {
        return Err(PyValueError::new_err(
            "gradient colors must contain at least two colors",
        ));
    }
    Ok(values.into_iter().map(color).collect())
}

fn cache_key(data: &[u8]) -> u64 {
    let mut hasher = std::collections::hash_map::DefaultHasher::new();
    data.hash(&mut hasher);
    hasher.finish()
}

fn font_typeface(
    font_data: Option<&[u8]>,
    family: &str,
    weight: u8,
    italic: bool,
) -> PyResult<Typeface> {
    let manager = FontMgr::default();
    if let Some(data) = font_data {
        return manager
            .new_from_data(data, None)
            .ok_or_else(|| PyValueError::new_err("Skia could not load font data"));
    }
    let weight = match weight {
        0 => Weight::NORMAL,
        1 => Weight::MEDIUM,
        2 => Weight::SEMI_BOLD,
        3 => Weight::BOLD,
        _ => return Err(PyValueError::new_err("unsupported font weight")),
    };
    let slant = if italic {
        Slant::Italic
    } else {
        Slant::Upright
    };
    manager
        .match_family_style(family, FontStyle::new(weight, Width::NORMAL, slant))
        .ok_or_else(|| PyValueError::new_err("Skia could not resolve the requested font"))
}

fn validate_svg_resources(markup: &str) -> PyResult<()> {
    let lower = markup.to_ascii_lowercase();
    if lower.contains("@import") {
        return Err(PyValueError::new_err(
            "external SVG resources are not allowed",
        ));
    }
    let mut offset = 0;
    while let Some(relative) = lower[offset..].find("href") {
        let start = offset + relative + 4;
        let after = lower[start..].trim_start();
        let whitespace = lower[start..].len() - after.len();
        let after_equals = match after.strip_prefix('=') {
            Some(value) => value.trim_start(),
            None => {
                offset = start + whitespace.max(1);
                continue;
            }
        };
        let value_start = markup.len() - after_equals.len();
        let first = after_equals
            .chars()
            .next()
            .ok_or_else(|| PyValueError::new_err("invalid SVG resource reference"))?;
        let (value, consumed) = if first == '"' || first == '\'' {
            let content = &after_equals[first.len_utf8()..];
            let end = content
                .find(first)
                .ok_or_else(|| PyValueError::new_err("unterminated SVG resource reference"))?;
            (&content[..end], first.len_utf8() + end + first.len_utf8())
        } else {
            let end = after_equals
                .find(|character: char| character.is_whitespace() || character == '>')
                .unwrap_or(after_equals.len());
            (&after_equals[..end], end)
        };
        if !value.starts_with('#') && !value.to_ascii_lowercase().starts_with("data:image/") {
            return Err(PyValueError::new_err(
                "external SVG resources are not allowed",
            ));
        }
        offset = value_start + consumed;
        if offset >= lower.len() {
            break;
        }
    }

    let mut offset = 0;
    while let Some(relative) = lower[offset..].find("url(") {
        let start = offset + relative + 4;
        let content = lower[start..].trim_start();
        let whitespace = lower[start..].len() - content.len();
        let quote = content.chars().next();
        let content = if matches!(quote, Some('"') | Some('\'')) {
            &content[1..]
        } else {
            content
        };
        let end = content
            .find(')')
            .ok_or_else(|| PyValueError::new_err("unterminated SVG URL reference"))?;
        let value = content[..end].trim().trim_matches(['"', '\'']);
        if !value.starts_with('#') && !value.starts_with("data:image/") {
            return Err(PyValueError::new_err(
                "external SVG resources are not allowed",
            ));
        }
        offset = start + whitespace + end + 1;
        if offset >= lower.len() {
            break;
        }
    }
    Ok(())
}

#[derive(Clone, Copy)]
struct SimplePaintRect {
    x: f64,
    y: f64,
    width: f64,
    height: f64,
    color: u32,
    radius: f64,
    corner_radii: (f64, f64, f64, f64),
}

struct SimpleGlyphRun {
    glyph_ids: Vec<u16>,
    positions: Vec<(f64, f64)>,
    typeface_data: Vec<u8>,
    x: f64,
    baseline_y: f64,
    color: u32,
    font_size: f64,
}

struct SimplePaintBorder {
    x: f64,
    y: f64,
    width: f64,
    height: f64,
    color: u32,
    stroke_width: f64,
    radius: f64,
    corner_radii: (f64, f64, f64, f64),
}

struct SimplePaintShadow {
    x: f64,
    y: f64,
    width: f64,
    height: f64,
    level: i32,
    radius: f64,
    color: u32,
}

struct SimplePaintClip {
    x: f64,
    y: f64,
    width: f64,
    height: f64,
    radius: f64,
    corner_radii: (f64, f64, f64, f64),
}

enum SimplePaintOp {
    SaveLayer(f64),
    SaveClip(SimplePaintClip),
    Restore,
    Shadow(SimplePaintShadow),
    Rect(SimplePaintRect),
    StrokeRect(SimplePaintBorder),
    Glyphs(SimpleGlyphRun),
}

fn native_color(value: &Bound<'_, PyAny>) -> Option<u32> {
    if value.is_instance_of::<PyBool>() {
        return None;
    }
    let mut value = if let Ok(value) = value.extract::<u32>() {
        value
    } else {
        let raw = value.extract::<String>().ok()?;
        let mut raw = raw.trim().trim_start_matches('#').to_owned();
        if raw.len() == 3 {
            raw = raw.chars().flat_map(|ch| [ch, ch]).collect();
        }
        if raw.len() == 6 {
            raw.insert_str(0, "FF");
        }
        if raw.len() != 8 {
            return None;
        }
        u32::from_str_radix(&raw, 16).ok()?
    };
    if value != 0 && value <= 0x00FF_FFFF {
        value |= 0xFF00_0000;
    }
    Some(value)
}

fn collect_simple_paint_ops(
    py: Python<'_>,
    node: &Bound<'_, PyAny>,
    default_text_color: u32,
    ops: &mut Vec<SimplePaintOp>,
) -> PyResult<bool> {
    if !node.getattr("paint_callback")?.is_none()
        || !node.getattr("outline")?.is_none()
        || node.getattr("backdrop_blur")?.extract::<f64>()? > 0.0
        || node.getattr("backdrop_refraction")?.extract::<bool>()?
        || node.getattr("focus_visible")?.extract::<bool>()?
        || node.getattr("accessibility_focused")?.extract::<bool>()?
    {
        return Ok(false);
    }

    let opacity: f64 = node.getattr("opacity")?.extract()?;
    if !opacity.is_finite() {
        return Ok(false);
    }
    if opacity <= 0.0 {
        return Ok(true);
    }
    let layered = opacity < 1.0;
    if layered {
        ops.push(SimplePaintOp::SaveLayer(opacity));
    }
    let clip_children: bool = node.getattr("clip_children")?.extract()?;

    let shadow_level: i32 = node.getattr("shadow_elevation")?.extract()?;
    if !(0..=5).contains(&shadow_level) {
        return Ok(false);
    }
    if shadow_level > 0 {
        let shadow_color_obj = node.getattr("shadow_color")?;
        let Some(shadow_color) = native_color(&shadow_color_obj) else {
            return Ok(false);
        };
        let bounds = node.getattr("bounds")?;
        let fit_bounds = node
            .getattr("fit_background_to_content")?
            .extract::<bool>()?;
        let background_bounds = node.getattr("background_bounds")?;
        let bounds = if fit_bounds && background_bounds.getattr("height")?.extract::<f64>()? > 0.0 {
            background_bounds
        } else {
            bounds
        };
        let sw: f64 = bounds.getattr("width")?.extract()?;
        let sh: f64 = bounds.getattr("height")?.extract()?;
        if sw > 0.0 && sh > 0.0 {
            ops.push(SimplePaintOp::Shadow(SimplePaintShadow {
                x: bounds.getattr("x")?.extract()?,
                y: bounds.getattr("y")?.extract()?,
                width: sw,
                height: sh,
                level: shadow_level,
                radius: node.getattr("radius")?.extract()?,
                color: shadow_color,
            }));
        }
    }

    let border_color_obj = node.getattr("border_color")?;
    let border_width: f64 = node.getattr("border_width")?.extract()?;
    let pending_border = if !border_color_obj.is_none() && border_width > 0.0 {
        let Some(border_color) = native_color(&border_color_obj) else {
            return Ok(false);
        };
        let bounds = node.getattr("bounds")?;
        let fit_bounds = node
            .getattr("fit_background_to_content")?
            .extract::<bool>()?;
        let background_bounds = node.getattr("background_bounds")?;
        let bounds = if fit_bounds && background_bounds.getattr("height")?.extract::<f64>()? > 0.0 {
            background_bounds
        } else {
            bounds
        };
        let bx: f64 = bounds.getattr("x")?.extract()?;
        let by: f64 = bounds.getattr("y")?.extract()?;
        let bw: f64 = bounds.getattr("width")?.extract()?;
        let bh: f64 = bounds.getattr("height")?.extract()?;
        if bw > 0.0 && bh > 0.0 {
            let inset = border_width / 2.0;
            let corner_radii_obj = node.getattr("corner_radii")?;
            let (radius, corner_radii) = if corner_radii_obj.is_none() {
                let r: f64 = node.getattr("radius")?.extract()?;
                ((r - inset).max(0.0), (0.0, 0.0, 0.0, 0.0))
            } else {
                let cr = corner_radii_obj.extract::<(f64, f64, f64, f64)>()?;
                (
                    0.0,
                    (
                        (cr.0 - inset).max(0.0),
                        (cr.1 - inset).max(0.0),
                        (cr.2 - inset).max(0.0),
                        (cr.3 - inset).max(0.0),
                    ),
                )
            };
            Some(SimplePaintBorder {
                x: bx + inset,
                y: by + inset,
                width: (bw - border_width).max(0.0),
                height: (bh - border_width).max(0.0),
                color: border_color,
                stroke_width: border_width,
                radius,
                corner_radii,
            })
        } else {
            None
        }
    } else {
        None
    };

    let transform = node.getattr("paint_transform")?;
    if !transform.is_none() && transform.extract::<(f64, f64, f64, f64)>()? != (0.0, 0.0, 1.0, 0.0)
    {
        return Ok(false);
    }

    let background = node.getattr("background")?;
    if !background.is_none() {
        let Some(color_value) = native_color(&background) else {
            return Ok(false);
        };
        let bounds = node.getattr("bounds")?;
        let fit_bounds = node
            .getattr("fit_background_to_content")?
            .extract::<bool>()?;
        let background_bounds = node.getattr("background_bounds")?;
        let bounds = if fit_bounds && background_bounds.getattr("height")?.extract::<f64>()? > 0.0 {
            background_bounds
        } else {
            bounds
        };
        let corner_radii = node.getattr("corner_radii")?;
        let (radius, corner_radii) = if corner_radii.is_none() {
            (node.getattr("radius")?.extract()?, (0.0, 0.0, 0.0, 0.0))
        } else {
            (0.0, corner_radii.extract::<(f64, f64, f64, f64)>()?)
        };
        ops.push(SimplePaintOp::Rect(SimplePaintRect {
            x: bounds.getattr("x")?.extract()?,
            y: bounds.getattr("y")?.extract()?,
            width: bounds.getattr("width")?.extract()?,
            height: bounds.getattr("height")?.extract()?,
            color: color_value,
            radius,
            corner_radii,
        }));
    }

    let text = node.getattr("text")?;
    if !text.is_none() {
        let style_spans = node.getattr("text_style_spans")?;
        if !node.getattr("on_text_layout")?.is_none()
            || node.getattr("text_clip")?.extract::<bool>()?
            || !node.getattr("text_selection")?.is_none()
            || !node.getattr("text_composition")?.is_none()
            || !node.getattr("text_cursor")?.is_none()
            || node.getattr("text_letter_spacing")?.extract::<f64>()? != 0.0
            || !style_spans.is_none() && !style_spans.try_iter()?.next().is_none()
        {
            return Ok(false);
        }
        let text_value = text.extract::<String>()?;
        if !text_value.is_empty() {
            let layout = node.getattr("text_layout")?;
            if layout.is_none() {
                return Ok(false);
            }
            let paragraphs = layout.getattr("paragraphs")?;
            for paragraph in paragraphs.try_iter()? {
                let paragraph = paragraph?;
                let marker = paragraph.getattr("style")?.getattr("marker")?;
                if !marker.is_none() && !marker.extract::<String>()?.is_empty() {
                    return Ok(false);
                }
            }

            let area = node.getattr("content_bounds")?;
            let area_x = area.getattr("x")?.extract::<f64>()?;
            let area_y = area.getattr("y")?.extract::<f64>()?;
            let area_width = area.getattr("width")?.extract::<f64>()?;
            let area_right = area.getattr("right")?.extract::<f64>()?;
            let scroll_x = node.getattr("text_scroll_x")?.extract::<f64>()?;
            let scroll_y = node.getattr("text_scroll_y")?.extract::<f64>()?;
            let layout_height = layout.getattr("height")?.extract::<f64>()?;
            let vertical_alignment = node.getattr("text_vertical_align")?.extract::<String>()?;
            let vertical_offset = match vertical_alignment.as_str() {
                "start" => 0.0,
                "center" => {
                    ((area.getattr("height")?.extract::<f64>()? - layout_height).max(0.0)) / 2.0
                }
                "end" => (area.getattr("height")?.extract::<f64>()? - layout_height).max(0.0),
                _ => return Ok(false),
            };
            let text_align = node.getattr("text_align")?.extract::<String>()?;
            let color_value = node.getattr("text_color")?;
            let text_color =
                if color_value.is_none() || color_value.extract::<u32>().ok() == Some(0) {
                    default_text_color
                } else if let Some(color_value) = native_color(&color_value) {
                    color_value
                } else {
                    return Ok(false);
                };

            for line in layout.getattr("lines")?.try_iter()? {
                let line = line?;
                let paint_runs = line.getattr("paint_runs")?;
                if !paint_runs.try_iter()?.next().is_none() {
                    return Ok(false);
                }
                let line_text = line.getattr("text")?.extract::<String>()?;
                let glyph_runs = line.getattr("glyph_runs")?;
                let mut collected_runs = Vec::new();
                for glyph_run in glyph_runs.try_iter()? {
                    let glyph_run = glyph_run?;
                    let typeface = glyph_run.getattr("typeface")?;
                    let Ok(glyph_ids) = glyph_run.getattr("glyph_ids")?.extract::<Vec<u16>>()
                    else {
                        return Ok(false);
                    };
                    let Ok(positions) =
                        glyph_run.getattr("positions")?.extract::<Vec<(f64, f64)>>()
                    else {
                        return Ok(false);
                    };
                    if typeface.is_none() || glyph_ids.len() != positions.len() {
                        return Ok(false);
                    }
                    let serialized = typeface.call_method0("serialize")?;
                    let typeface_data = py
                        .get_type::<PyBytes>()
                        .call1((serialized,))?
                        .extract::<Vec<u8>>()?;
                    let line_width = line.getattr("width")?.extract::<f64>()?;
                    let line_x_offset = line.getattr("x_offset")?.extract::<f64>()?;
                    let alignment = line.getattr("alignment")?.extract::<String>()?;
                    let base_x = if alignment == "inherit" {
                        match text_align.as_str() {
                            "center" => area_x + (area_width - line_width) / 2.0,
                            "end" => area_right - line_width,
                            _ => area_x,
                        }
                    } else {
                        area_x
                    };
                    collected_runs.push(SimpleGlyphRun {
                        glyph_ids,
                        positions,
                        typeface_data,
                        x: base_x + line_x_offset - scroll_x,
                        baseline_y: area_y + vertical_offset - scroll_y
                            + line.getattr("baseline")?.extract::<f64>()?,
                        color: text_color,
                        font_size: glyph_run.getattr("font_size")?.extract()?,
                    });
                }
                if !line_text.is_empty() && collected_runs.is_empty() {
                    return Ok(false);
                }
                ops.extend(collected_runs.into_iter().map(SimplePaintOp::Glyphs));
            }
        }
    }

    let children = node.getattr("children")?;
    if clip_children {
        let content_bounds = node.getattr("content_bounds")?;
        let radius: f64 = node.getattr("radius")?.extract()?;
        let corner_radii_obj = node.getattr("corner_radii")?;
        let (clip_bounds, clip_radius, clip_radii) = if radius > 0.0 || !corner_radii_obj.is_none()
        {
            let bounds = node.getattr("bounds")?;
            let fit_bounds = node
                .getattr("fit_background_to_content")?
                .extract::<bool>()?;
            let background_bounds = node.getattr("background_bounds")?;
            let target =
                if fit_bounds && background_bounds.getattr("height")?.extract::<f64>()? > 0.0 {
                    background_bounds
                } else {
                    bounds
                };
            let (r, cr) = if corner_radii_obj.is_none() {
                (radius, (0.0, 0.0, 0.0, 0.0))
            } else {
                (0.0, corner_radii_obj.extract::<(f64, f64, f64, f64)>()?)
            };
            (target, r, cr)
        } else {
            (content_bounds, 0.0, (0.0, 0.0, 0.0, 0.0))
        };
        ops.push(SimplePaintOp::SaveClip(SimplePaintClip {
            x: clip_bounds.getattr("x")?.extract()?,
            y: clip_bounds.getattr("y")?.extract()?,
            width: clip_bounds.getattr("width")?.extract()?,
            height: clip_bounds.getattr("height")?.extract()?,
            radius: clip_radius,
            corner_radii: clip_radii,
        }));
    }
    for child in children.try_iter()? {
        if !collect_simple_paint_ops(py, &child?, default_text_color, ops)? {
            return Ok(false);
        }
    }
    if clip_children {
        ops.push(SimplePaintOp::Restore);
    }
    if let Some(border) = pending_border {
        ops.push(SimplePaintOp::StrokeRect(border));
    }
    if layered {
        ops.push(SimplePaintOp::Restore);
    }
    Ok(true)
}

#[pyclass(module = "layout._layout_accel", unsendable)]
pub(crate) struct NativeSkiaSurface {
    surface: Surface,
    width: i32,
    height: i32,
    scale: f32,
    offset_x: f32,
    offset_y: f32,
    context: Option<DirectContext>,
    window: Option<Py<PyAny>>,
    image_cache: HashMap<u64, (Vec<u8>, Image)>,
    svg_cache: HashMap<String, skia_safe::svg::Dom>,
    typeface_cache: HashMap<(u64, String, u8, bool), (Option<Vec<u8>>, Typeface)>,
    typeface_by_ptr: HashMap<(usize, String, u8, bool), (Py<PyBytes>, Typeface)>,
    serialized_typeface_cache: HashMap<u64, (Vec<u8>, Typeface)>,
    serialized_typeface_by_ptr: HashMap<usize, (Py<PyBytes>, Typeface)>,
    glass_refraction_effect: Option<RuntimeEffect>,
    glass_vibrancy_filter: Option<ColorFilter>,
}

#[pymethods]
impl NativeSkiaSurface {
    #[new]
    fn new(width: i32, height: i32, scale: f64, offset_x: f64, offset_y: f64) -> PyResult<Self> {
        if width <= 0 || height <= 0 {
            return Err(PyValueError::new_err("surface dimensions must be positive"));
        }
        let scale = finite(scale, "scale")?;
        if scale <= 0.0 {
            return Err(PyValueError::new_err("scale must be positive"));
        }
        let offset_x = finite(offset_x, "offset_x")?;
        let offset_y = finite(offset_y, "offset_y")?;
        let mut result = Self::allocate(width, height)?;
        result.apply_transform(scale, offset_x, offset_y);
        Ok(result)
    }

    #[staticmethod]
    fn new_gpu(
        py: Python<'_>,
        window: Py<PyAny>,
        width: i32,
        height: i32,
        scale: f64,
        offset_x: f64,
        offset_y: f64,
    ) -> PyResult<Self> {
        if width <= 0 || height <= 0 {
            return Err(PyValueError::new_err("surface dimensions must be positive"));
        }
        let scale = finite(scale, "scale")?;
        if scale <= 0.0 {
            return Err(PyValueError::new_err("scale must be positive"));
        }
        let offset_x = finite(offset_x, "offset_x")?;
        let offset_y = finite(offset_y, "offset_y")?;
        window.bind(py).call_method0("make_current")?;
        let mut load_error = None;
        let interface = skia_safe::gpu::gl::Interface::new_load_with(|name| {
            match window
                .bind(py)
                .call_method1("get_proc_address", (name,))
                .and_then(|value| value.extract::<usize>())
            {
                Ok(address) => address as *const c_void,
                Err(error) => {
                    load_error = Some(error);
                    std::ptr::null()
                }
            }
        });
        if let Some(error) = load_error {
            return Err(error);
        }
        let interface = interface
            .filter(|value| value.validate())
            .ok_or_else(|| PyValueError::new_err("Skia could not load the SDL OpenGL interface"))?;
        let mut context = skia_safe::gpu::direct_contexts::make_gl(interface, None)
            .ok_or_else(|| PyValueError::new_err("Skia could not create a Ganesh GL context"))?;
        let mut surface = gl_framebuffer_surface(&mut context, width, height)?;
        let canvas = surface.canvas();
        canvas.translate((offset_x, offset_y));
        canvas.scale((scale, scale));
        Ok(Self {
            surface,
            width,
            height,
            scale,
            offset_x,
            offset_y,
            context: Some(context),
            window: Some(window),
            image_cache: HashMap::new(),
            svg_cache: HashMap::new(),
            typeface_cache: HashMap::new(),
            typeface_by_ptr: HashMap::new(),
            serialized_typeface_cache: HashMap::new(),
            serialized_typeface_by_ptr: HashMap::new(),
            glass_refraction_effect: None,
            glass_vibrancy_filter: None,
        })
    }

    fn make_current(&self, py: Python<'_>) -> PyResult<()> {
        if let Some(window) = &self.window {
            window.bind(py).call_method0("make_current")?;
        }
        Ok(())
    }

    fn clear(&mut self, py: Python<'_>, value: u32) -> PyResult<()> {
        self.make_current(py)?;
        self.surface.canvas().clear(color(value));
        Ok(())
    }

    #[pyo3(signature = (root, clear_color=None, default_text_color=None))]
    fn paint_simple_tree(
        &mut self,
        py: Python<'_>,
        root: &Bound<'_, PyAny>,
        clear_color: Option<u32>,
        default_text_color: Option<u32>,
    ) -> PyResult<bool> {
        let default_text_color = default_text_color.unwrap_or(0xFF00_0000);
        let mut ops = Vec::new();
        if !collect_simple_paint_ops(py, root, default_text_color, &mut ops)? {
            return Ok(false);
        }
        self.make_current(py)?;
        if let Some(clear_color) = clear_color {
            self.surface.canvas().clear(color(clear_color));
        }
        for op in ops {
            match op {
                SimplePaintOp::SaveLayer(opacity) => {
                    let mut paint = Paint::default();
                    paint.set_alpha_f(finite(opacity, "opacity")?.clamp(0.0, 1.0));
                    let layer_rec = skia_safe::canvas::SaveLayerRec::default().paint(&paint);
                    self.surface.canvas().save_layer(&layer_rec);
                }
                SimplePaintOp::SaveClip(clip) => {
                    let rect = Rect::from_xywh(
                        finite(clip.x, "clip x")?,
                        finite(clip.y, "clip y")?,
                        finite(clip.width, "clip width")?,
                        finite(clip.height, "clip height")?,
                    );
                    let radius = finite(clip.radius, "clip radius")?.max(0.0);
                    let radii = [
                        finite(clip.corner_radii.0, "clip corner radius")?.max(0.0),
                        finite(clip.corner_radii.1, "clip corner radius")?.max(0.0),
                        finite(clip.corner_radii.2, "clip corner radius")?.max(0.0),
                        finite(clip.corner_radii.3, "clip corner radius")?.max(0.0),
                    ];
                    self.surface.canvas().save();
                    if radius == 0.0 && radii.iter().all(|v| *v == 0.0) {
                        self.surface
                            .canvas()
                            .clip_rect(rect, skia_safe::ClipOp::Intersect, true);
                    } else {
                        let radii = radii.map(|v| {
                            let v = if v == 0.0 { radius } else { v };
                            Vector::new(v, v)
                        });
                        self.surface.canvas().clip_rrect(
                            RRect::new_rect_radii(rect, &radii),
                            skia_safe::ClipOp::Intersect,
                            true,
                        );
                    }
                }
                SimplePaintOp::Restore => {
                    self.surface.canvas().restore();
                }
                SimplePaintOp::Shadow(shadow) => {
                    let level = shadow.level as f64;
                    let root = level.sqrt();
                    let base_alpha = ((shadow.color >> 24) & 0xFF) as f64;
                    let rgb = shadow.color & 0x00FF_FFFF;
                    let radius = finite(shadow.radius, "shadow radius")?.max(0.0);
                    let x = finite(shadow.x, "shadow x")?;
                    let y = finite(shadow.y, "shadow y")?;
                    let width = finite(shadow.width, "shadow width")?;
                    let height = finite(shadow.height, "shadow height")?;
                    let layers = [
                        (2.0 * root, 0.0, (0.024 * level).min(0.12)),
                        (1.25 * root, 0.5 * level, (0.036 * level).min(0.18)),
                    ];
                    for (sigma, offset_y, layer_alpha) in layers {
                        let alpha = (base_alpha * layer_alpha).round() as u32;
                        if alpha == 0 {
                            continue;
                        }
                        let mut paint = Paint::default();
                        paint
                            .set_anti_alias(true)
                            .set_color(color((alpha << 24) | rgb));
                        let sigma = finite(sigma, "shadow sigma")?;
                        if sigma > 0.0 {
                            if let Some(mask) = MaskFilter::blur(BlurStyle::Normal, sigma, true) {
                                paint.set_mask_filter(mask);
                            }
                        }
                        let rect = Rect::from_xywh(
                            x,
                            y + finite(offset_y, "shadow offset_y")?,
                            width,
                            height,
                        );
                        self.surface
                            .canvas()
                            .draw_rrect(rounded_rect(rect, radius), &paint);
                    }
                }
                SimplePaintOp::Rect(rect) => {
                    let bounds = Rect::from_xywh(
                        finite(rect.x, "rectangle x")?,
                        finite(rect.y, "rectangle y")?,
                        finite(rect.width, "rectangle width")?,
                        finite(rect.height, "rectangle height")?,
                    );
                    let radius = finite(rect.radius, "rectangle radius")?;
                    let radii = [
                        finite(rect.corner_radii.0, "corner radius")?,
                        finite(rect.corner_radii.1, "corner radius")?,
                        finite(rect.corner_radii.2, "corner radius")?,
                        finite(rect.corner_radii.3, "corner radius")?,
                    ];
                    let mut paint = Paint::default();
                    paint.set_anti_alias(true).set_color(color(rect.color));
                    if radius == 0.0 && radii.iter().all(|value| *value == 0.0) {
                        self.surface.canvas().draw_rect(bounds, &paint);
                    } else {
                        let radii = radii.map(|value| {
                            let value = if value == 0.0 { radius } else { value };
                            Vector::new(value, value)
                        });
                        self.surface
                            .canvas()
                            .draw_rrect(RRect::new_rect_radii(bounds, &radii), &paint);
                    }
                }
                SimplePaintOp::StrokeRect(border) => {
                    let bounds = Rect::from_xywh(
                        finite(border.x, "border x")?,
                        finite(border.y, "border y")?,
                        finite(border.width, "border width")?,
                        finite(border.height, "border height")?,
                    );
                    let stroke_width = finite(border.stroke_width, "border width")?;
                    let radius = finite(border.radius, "border radius")?;
                    let radii = [
                        finite(border.corner_radii.0, "corner radius")?,
                        finite(border.corner_radii.1, "corner radius")?,
                        finite(border.corner_radii.2, "corner radius")?,
                        finite(border.corner_radii.3, "corner radius")?,
                    ];
                    let mut paint = Paint::default();
                    paint
                        .set_anti_alias(true)
                        .set_style(PaintStyle::Stroke)
                        .set_stroke_width(stroke_width)
                        .set_color(color(border.color));
                    if radius == 0.0 && radii.iter().all(|value| *value == 0.0) {
                        self.surface.canvas().draw_rect(bounds, &paint);
                    } else {
                        let radii = radii.map(|value| {
                            let value = if value == 0.0 { radius } else { value };
                            Vector::new(value, value)
                        });
                        self.surface
                            .canvas()
                            .draw_rrect(RRect::new_rect_radii(bounds, &radii), &paint);
                    }
                }
                SimplePaintOp::Glyphs(run) => {
                    if run.glyph_ids.is_empty() {
                        continue;
                    }
                    let typeface = self.cached_serialized_typeface(&run.typeface_data)?;
                    let font_size = finite(run.font_size, "font_size")?;
                    if font_size <= 0.0 {
                        return Err(PyValueError::new_err("font_size must be positive"));
                    }
                    let font = Font::from_typeface(typeface, font_size);
                    let positions = run
                        .positions
                        .into_iter()
                        .map(|(x, y)| Ok(Point::new(finite(x, "glyph x")?, finite(y, "glyph y")?)))
                        .collect::<PyResult<Vec<_>>>()?;
                    let mut paint = Paint::default();
                    paint.set_anti_alias(true).set_color(color(run.color));
                    self.surface.canvas().draw_glyphs_at(
                        &run.glyph_ids,
                        positions.as_slice(),
                        (
                            finite(run.x, "text x")?,
                            finite(run.baseline_y, "text baseline")?,
                        ),
                        &font,
                        &paint,
                    );
                }
            }
        }
        Ok(true)
    }

    fn draw_rect(
        &mut self,
        x: f64,
        y: f64,
        width: f64,
        height: f64,
        color_value: u32,
        radius: f64,
        corner_radii: (f64, f64, f64, f64),
    ) -> PyResult<()> {
        let x = finite(x, "x")?;
        let y = finite(y, "y")?;
        let width = finite(width, "width")?;
        let height = finite(height, "height")?;
        let radius = finite(radius, "radius")?;
        if width < 0.0 || height < 0.0 || radius < 0.0 {
            return Err(PyValueError::new_err(
                "rectangle size and radius must be non-negative",
            ));
        }
        let rect = Rect::from_xywh(x, y, width, height);
        let mut paint = Paint::default();
        paint.set_anti_alias(true).set_color(color(color_value));
        let radii = [
            finite(corner_radii.0, "corner radius")?,
            finite(corner_radii.1, "corner radius")?,
            finite(corner_radii.2, "corner radius")?,
            finite(corner_radii.3, "corner radius")?,
        ];
        if radii.iter().any(|value| *value < 0.0) {
            return Err(PyValueError::new_err("corner radii must be non-negative"));
        }
        if radius == 0.0 && radii.iter().all(|value| *value == 0.0) {
            self.surface.canvas().draw_rect(rect, &paint);
        } else {
            let radii = radii.map(|value| if value == 0.0 { radius } else { value });
            let radii = radii.map(|value| Vector::new(value, value));
            self.surface
                .canvas()
                .draw_rrect(RRect::new_rect_radii(rect, &radii), &paint);
        }
        Ok(())
    }

    fn draw_stroke_rect(
        &mut self,
        x: f64,
        y: f64,
        width: f64,
        height: f64,
        color_value: u32,
        stroke_width: f64,
        radius: f64,
        corner_radii: (f64, f64, f64, f64),
    ) -> PyResult<()> {
        let stroke_width = finite(stroke_width, "stroke_width")?;
        if stroke_width <= 0.0 {
            return Err(PyValueError::new_err("stroke_width must be positive"));
        }
        let mut paint = Paint::default();
        paint
            .set_anti_alias(true)
            .set_color(color(color_value))
            .set_stroke_width(stroke_width);
        paint.set_style(PaintStyle::Stroke);
        let rect = Rect::from_xywh(
            finite(x, "x")?,
            finite(y, "y")?,
            finite(width, "width")?,
            finite(height, "height")?,
        );
        let radius = finite(radius, "radius")?;
        if rect.width() < 0.0 || rect.height() < 0.0 || radius < 0.0 {
            return Err(PyValueError::new_err(
                "stroke geometry must be non-negative",
            ));
        }
        let radii = [
            finite(corner_radii.0, "corner radius")?,
            finite(corner_radii.1, "corner radius")?,
            finite(corner_radii.2, "corner radius")?,
            finite(corner_radii.3, "corner radius")?,
        ];
        if radii.iter().any(|value| *value < 0.0) {
            return Err(PyValueError::new_err("corner radii must be non-negative"));
        }
        let radii = radii.map(|value| if value == 0.0 { radius } else { value });
        let radii = radii.map(|value| Vector::new(value, value));
        self.surface
            .canvas()
            .draw_rrect(RRect::new_rect_radii(rect, &radii), &paint);
        Ok(())
    }

    fn draw_line(
        &mut self,
        x1: f64,
        y1: f64,
        x2: f64,
        y2: f64,
        color_value: u32,
        stroke_width: f64,
    ) -> PyResult<()> {
        let stroke_width = finite(stroke_width, "stroke_width")?;
        if stroke_width <= 0.0 {
            return Err(PyValueError::new_err("stroke_width must be positive"));
        }
        let mut paint = Paint::default();
        paint
            .set_anti_alias(true)
            .set_color(color(color_value))
            .set_stroke_width(stroke_width);
        self.surface.canvas().draw_line(
            (finite(x1, "x1")?, finite(y1, "y1")?),
            (finite(x2, "x2")?, finite(y2, "y2")?),
            &paint,
        );
        Ok(())
    }

    fn draw_circle(
        &mut self,
        x: f64,
        y: f64,
        radius: f64,
        color_value: u32,
        stroke_width: Option<f64>,
    ) -> PyResult<()> {
        let x = finite(x, "x")?;
        let y = finite(y, "y")?;
        let radius = finite(radius, "radius")?;
        if radius < 0.0 {
            return Err(PyValueError::new_err("radius must be non-negative"));
        }
        let mut paint = Paint::default();
        paint.set_anti_alias(true).set_color(color(color_value));
        if let Some(stroke_width) = stroke_width {
            let stroke_width = finite(stroke_width, "stroke_width")?;
            if stroke_width <= 0.0 {
                return Err(PyValueError::new_err(
                    "stroke_width must be positive when provided",
                ));
            }
            paint
                .set_style(PaintStyle::Stroke)
                .set_stroke_width(stroke_width);
        }
        self.surface.canvas().draw_circle((x, y), radius, &paint);
        Ok(())
    }

    fn draw_arc(
        &mut self,
        center_x: f64,
        center_y: f64,
        radius: f64,
        start_angle: f64,
        sweep_angle: f64,
        color_value: u32,
        stroke_width: f64,
    ) -> PyResult<()> {
        let center_x = finite(center_x, "center_x")?;
        let center_y = finite(center_y, "center_y")?;
        let radius = finite(radius, "radius")?;
        let start_angle = finite(start_angle, "start_angle")?;
        let sweep_angle = finite(sweep_angle, "sweep_angle")?;
        let stroke_width = finite(stroke_width, "stroke_width")?;
        if radius <= 0.0 || stroke_width <= 0.0 {
            return Err(PyValueError::new_err(
                "arc radius and stroke width must be positive",
            ));
        }
        if sweep_angle == 0.0 {
            return Ok(());
        }
        let rect = Rect::from_xywh(
            center_x - radius,
            center_y - radius,
            radius * 2.0,
            radius * 2.0,
        );
        let mut paint = Paint::default();
        paint
            .set_anti_alias(true)
            .set_color(color(color_value))
            .set_style(PaintStyle::Stroke)
            .set_stroke_width(stroke_width);
        self.surface
            .canvas()
            .draw_arc(rect, start_angle, sweep_angle, false, &paint);
        Ok(())
    }

    fn draw_linear_gradient_rect(
        &mut self,
        x: f64,
        y: f64,
        width: f64,
        height: f64,
        colors: Vec<u32>,
        vertical: bool,
        radius: f64,
    ) -> PyResult<()> {
        let x = finite(x, "x")?;
        let y = finite(y, "y")?;
        let width = finite(width, "width")?;
        let height = finite(height, "height")?;
        let radius = finite(radius, "radius")?;
        if width < 0.0 || height < 0.0 || radius < 0.0 {
            return Err(PyValueError::new_err(
                "gradient dimensions and radius must be non-negative",
            ));
        }
        if width == 0.0 || height == 0.0 {
            return Ok(());
        }
        let colors = gradient_colors(colors)?;
        let start = Point::new(x, y);
        let end = if vertical {
            Point::new(x, y + height)
        } else {
            Point::new(x + width, y)
        };
        let shader = Shader::linear_gradient(
            (start, end),
            colors.as_slice(),
            None,
            TileMode::Clamp,
            None,
            None,
        )
        .ok_or_else(|| PyValueError::new_err("Skia could not create a linear gradient"))?;
        let mut paint = Paint::default();
        paint.set_anti_alias(true).set_shader(shader);
        let rect = Rect::from_xywh(x, y, width, height);
        let canvas = self.surface.canvas();
        if radius > 0.0 {
            canvas.draw_rrect(rounded_rect(rect, radius), &paint);
        } else {
            canvas.draw_rect(rect, &paint);
        }
        Ok(())
    }

    fn draw_radial_gradient_rect(
        &mut self,
        x: f64,
        y: f64,
        width: f64,
        height: f64,
        center_x: f64,
        center_y: f64,
        gradient_radius: f64,
        colors: Vec<u32>,
        radius: f64,
    ) -> PyResult<()> {
        let x = finite(x, "x")?;
        let y = finite(y, "y")?;
        let width = finite(width, "width")?;
        let height = finite(height, "height")?;
        let center_x = finite(center_x, "center_x")?;
        let center_y = finite(center_y, "center_y")?;
        let gradient_radius = finite(gradient_radius, "gradient_radius")?;
        let radius = finite(radius, "radius")?;
        if width < 0.0 || height < 0.0 || gradient_radius < 0.0 || radius < 0.0 {
            return Err(PyValueError::new_err(
                "gradient dimensions and radii must be non-negative",
            ));
        }
        if width == 0.0 || height == 0.0 || gradient_radius == 0.0 {
            return Ok(());
        }
        let colors = gradient_colors(colors)?;
        let shader = Shader::radial_gradient(
            Point::new(center_x, center_y),
            gradient_radius,
            colors.as_slice(),
            None,
            TileMode::Clamp,
            None,
            None,
        )
        .ok_or_else(|| PyValueError::new_err("Skia could not create a radial gradient"))?;
        let mut paint = Paint::default();
        paint.set_anti_alias(true).set_shader(shader);
        let rect = Rect::from_xywh(x, y, width, height);
        let canvas = self.surface.canvas();
        if radius > 0.0 {
            canvas.draw_rrect(rounded_rect(rect, radius), &paint);
        } else {
            canvas.draw_rect(rect, &paint);
        }
        Ok(())
    }

    fn draw_gradient_stroke_rect(
        &mut self,
        x: f64,
        y: f64,
        width: f64,
        height: f64,
        colors: Vec<u32>,
        stroke_width: f64,
        radius: f64,
        angle_deg: f64,
    ) -> PyResult<()> {
        let x = finite(x, "x")?;
        let y = finite(y, "y")?;
        let width = finite(width, "width")?;
        let height = finite(height, "height")?;
        let stroke_width = finite(stroke_width, "stroke_width")?;
        let radius = finite(radius, "radius")?;
        let angle_deg = finite(angle_deg, "angle_deg")?;
        if width <= 0.0 || height <= 0.0 || stroke_width <= 0.0 {
            return Ok(());
        }
        let colors = gradient_colors(colors)?;
        let center_x = x + width / 2.0;
        let center_y = y + height / 2.0;
        let matrix = Matrix::rotate_deg_pivot(angle_deg, (center_x, center_y));
        let shader = gradient_shader::sweep(
            (center_x, center_y),
            colors.as_slice(),
            None,
            TileMode::Clamp,
            Some((0.0, 360.0)),
            None,
            Some(&matrix),
        )
        .ok_or_else(|| PyValueError::new_err("Skia could not create a sweep gradient"))?;
        let mut paint = Paint::default();
        paint
            .set_anti_alias(true)
            .set_style(PaintStyle::Stroke)
            .set_stroke_width(stroke_width)
            .set_shader(shader);
        let rect = Rect::from_xywh(x, y, width, height);
        let canvas = self.surface.canvas();
        if radius > 0.0 {
            canvas.draw_rrect(rounded_rect(rect, radius), &paint);
        } else {
            canvas.draw_rect(rect, &paint);
        }
        Ok(())
    }

    fn draw_shadow_layer(
        &mut self,
        x: f64,
        y: f64,
        width: f64,
        height: f64,
        sigma: f64,
        offset_y: f64,
        radius: f64,
        shadow_color: u32,
    ) -> PyResult<()> {
        let x = finite(x, "x")?;
        let y = finite(y, "y")?;
        let width = finite(width, "width")?;
        let height = finite(height, "height")?;
        let sigma = finite(sigma, "sigma")?;
        let offset_y = finite(offset_y, "offset_y")?;
        let radius = finite(radius, "radius")?;
        if width < 0.0 || height < 0.0 || sigma < 0.0 || radius < 0.0 {
            return Err(PyValueError::new_err(
                "shadow geometry must be non-negative",
            ));
        }
        if width == 0.0 || height == 0.0 {
            return Ok(());
        }
        let mut paint = Paint::default();
        paint.set_anti_alias(true).set_color(color(shadow_color));
        if sigma > 0.0 {
            let mask = MaskFilter::blur(BlurStyle::Normal, sigma, true)
                .ok_or_else(|| PyValueError::new_err("Skia could not create a shadow blur"))?;
            paint.set_mask_filter(mask);
        }
        let rect = Rect::from_xywh(x, y + offset_y, width, height);
        self.surface
            .canvas()
            .draw_rrect(rounded_rect(rect, radius), &paint);
        Ok(())
    }

    fn draw_backdrop_blur(
        &mut self,
        x: f64,
        y: f64,
        width: f64,
        height: f64,
        sigma: f64,
        radius: f64,
        refraction: bool,
    ) -> PyResult<()> {
        let x = finite(x, "x")?;
        let y = finite(y, "y")?;
        let width = finite(width, "width")?;
        let height = finite(height, "height")?;
        let sigma = finite(sigma, "sigma")?;
        let radius = finite(radius, "radius")?;
        if width < 0.0 || height < 0.0 || sigma < 0.0 || radius < 0.0 {
            return Err(PyValueError::new_err(
                "backdrop bounds, blur and radius must be non-negative",
            ));
        }
        if width == 0.0 || height == 0.0 || (sigma == 0.0 && !refraction) {
            return Ok(());
        }
        let scale = self.scale;
        if scale <= 0.0 {
            return Err(PyValueError::new_err("surface scale must be positive"));
        }
        let scale_x = x * scale + self.offset_x;
        let scale_y = y * scale + self.offset_y;
        let scale_right = (x + width) * scale + self.offset_x;
        let scale_bottom = (y + height) * scale + self.offset_y;
        let blur_pad = (sigma.min(10.0) * 2.0 * scale).ceil() as i32 + 2;
        let pad = if refraction {
            blur_pad.max((14.0 * scale).ceil() as i32 + 2)
        } else {
            blur_pad
        };
        let ix = ((scale_x as i32) - pad).max(0);
        let iy = ((scale_y as i32) - pad).max(0);
        let ir = ((scale_right as i32) + pad).min(self.width);
        let ib = ((scale_bottom as i32) + pad).min(self.height);
        if ir <= ix || ib <= iy {
            return Ok(());
        }
        let bounds = IRect::new(ix, iy, ir, ib);
        let snapshot = self
            .surface
            .image_snapshot_with_bounds(bounds)
            .ok_or_else(|| PyValueError::new_err("Skia could not snapshot the backdrop"))?;
        let mut paint = Paint::default();
        paint.set_anti_alias(true);
        let saturation = 1.45_f32;
        let red = 0.2126 * (1.0 - saturation);
        let green = 0.7152 * (1.0 - saturation);
        let blue = 0.0722 * (1.0 - saturation);
        let vibrancy = self.glass_vibrancy_filter.get_or_insert_with(|| {
            skia_safe::color_filters::matrix_row_major(&[
                red + saturation,
                green,
                blue,
                0.0,
                0.0,
                red,
                green + saturation,
                blue,
                0.0,
                0.0,
                red,
                green,
                blue + saturation,
                0.0,
                0.0,
                0.0,
                0.0,
                0.0,
                1.0,
                0.0,
            ])
        });
        paint.set_color_filter(vibrancy.clone());
        let dst_rect = Rect::from_xywh(
            (ix as f32 - self.offset_x) / scale,
            (iy as f32 - self.offset_y) / scale,
            (ir - ix) as f32 / scale,
            (ib - iy) as f32 / scale,
        );
        if refraction {
            if self.glass_refraction_effect.is_none() {
                self.glass_refraction_effect = Some(
                    RuntimeEffect::make_for_shader(GLASS_REFRACTION_SHADER, None).map_err(
                        |error| {
                            PyValueError::new_err(format!(
                                "Skia could not compile the glass shader: {error}"
                            ))
                        },
                    )?,
                );
            }
            let backdrop = snapshot
                .to_shader(
                    Some((TileMode::Clamp, TileMode::Clamp)),
                    SamplingOptions::new(FilterMode::Linear, MipmapMode::None),
                    None,
                )
                .ok_or_else(|| PyValueError::new_err("Skia could not create a backdrop shader"))?;
            let bounds = [
                scale_x - ix as f32,
                scale_y - iy as f32,
                scale_right - ix as f32,
                scale_bottom - iy as f32,
            ];
            let optical = [radius * scale, 24.0 * scale, 12.0 * scale, 0.0];
            let mut uniforms = Vec::with_capacity(32);
            for value in bounds.into_iter().chain(optical) {
                uniforms.extend_from_slice(&value.to_ne_bytes());
            }
            let shader = self
                .glass_refraction_effect
                .as_ref()
                .and_then(|effect| {
                    effect.make_shader(
                        skia_safe::Data::new_copy(&uniforms),
                        &[ChildPtr::Shader(backdrop)],
                        None,
                    )
                })
                .ok_or_else(|| PyValueError::new_err("Skia could not create the glass shader"))?;
            paint.set_shader(shader);
        } else {
            let image_filter =
                image_filters::blur((sigma, sigma), Some(TileMode::Clamp), None, None).ok_or_else(
                    || PyValueError::new_err("Skia could not create the backdrop blur"),
                )?;
            paint.set_image_filter(image_filter);
        }
        let rect = Rect::from_xywh(x, y, width, height);
        let canvas = self.surface.canvas();
        canvas.save();
        canvas.clip_rrect(rounded_rect(rect, radius), None, Some(true));
        if refraction {
            canvas.draw_rect(dst_rect, &paint);
        } else {
            canvas.draw_image_rect_with_sampling_options(
                snapshot,
                None,
                dst_rect,
                SamplingOptions::new(FilterMode::Linear, MipmapMode::None),
                &paint,
            );
        }
        canvas.restore();
        Ok(())
    }

    fn draw_liquid_glass_overlay(
        &mut self,
        x: f64,
        y: f64,
        width: f64,
        height: f64,
        radius: f64,
        dark: bool,
    ) -> PyResult<()> {
        let x = finite(x, "x")?;
        let y = finite(y, "y")?;
        let width = finite(width, "width")?;
        let height = finite(height, "height")?;
        let radius = finite(radius, "radius")?;
        if width <= 0.0 || height <= 0.0 {
            return Ok(());
        }
        if radius < 0.0 {
            return Err(PyValueError::new_err("glass radius must be non-negative"));
        }
        let sheen_colors = if dark {
            vec![0x2CFF_FFFF, 0x0CFF_FFFF, 0x00FF_FFFF, 0x0AFF_FFFF]
        } else {
            vec![0x5CFF_FFFF, 0x1EFF_FFFF, 0x00FF_FFFF, 0x1AFF_FFFF]
        };
        let sheen_colors: Vec<_> = sheen_colors.into_iter().map(color).collect();
        let sheen_stops = [0.0, 0.36, 0.68, 1.0];
        let sheen = Shader::linear_gradient(
            (Point::new(x, y), Point::new(x, y + height)),
            sheen_colors.as_slice(),
            Some(&sheen_stops[..]),
            TileMode::Clamp,
            None,
            None,
        )
        .ok_or_else(|| PyValueError::new_err("Skia could not create the glass sheen"))?;
        let outer = Rect::from_xywh(x, y, width, height);
        let mut sheen_paint = Paint::default();
        sheen_paint.set_anti_alias(true).set_shader(sheen);
        self.surface
            .canvas()
            .draw_rrect(rounded_rect(outer, radius), &sheen_paint);

        let rim_colors = if dark {
            vec![0x72FF_FFFF, 0x18FF_FFFF, 0x36FF_FFFF]
        } else {
            vec![0xD8FF_FFFF, 0x30FF_FFFF, 0x78FF_FFFF]
        };
        let rim_colors: Vec<_> = rim_colors.into_iter().map(color).collect();
        let rim_stops = [0.0, 0.48, 1.0];
        let rim_shader = Shader::linear_gradient(
            (Point::new(x, y), Point::new(x + width, y + height)),
            rim_colors.as_slice(),
            Some(&rim_stops[..]),
            TileMode::Clamp,
            None,
            None,
        )
        .ok_or_else(|| PyValueError::new_err("Skia could not create the glass rim"))?;
        let inset = 0.75;
        let inner = Rect::from_xywh(
            x + inset,
            y + inset,
            (width - 2.0 * inset).max(0.0),
            (height - 2.0 * inset).max(0.0),
        );
        let mut rim_paint = Paint::default();
        rim_paint
            .set_anti_alias(true)
            .set_style(PaintStyle::Stroke)
            .set_stroke_width(1.4)
            .set_shader(rim_shader);
        self.surface
            .canvas()
            .draw_rrect(rounded_rect(inner, (radius - inset).max(0.0)), &rim_paint);
        Ok(())
    }

    fn draw_image(
        &mut self,
        encoded: Vec<u8>,
        x: f64,
        y: f64,
        width: f64,
        height: f64,
        fit: &str,
        radius: f64,
        opacity: f64,
    ) -> PyResult<()> {
        let x = finite(x, "x")?;
        let y = finite(y, "y")?;
        let width = finite(width, "width")?;
        let height = finite(height, "height")?;
        let radius = finite(radius, "radius")?;
        let opacity = finite(opacity, "opacity")?;
        if width < 0.0 || height < 0.0 || radius < 0.0 || !(0.0..=1.0).contains(&opacity) {
            return Err(PyValueError::new_err(
                "image bounds, radius or opacity are invalid",
            ));
        }
        if !matches!(fit, "contain" | "cover" | "fill" | "none") {
            return Err(PyValueError::new_err(
                "fit must be contain, cover, fill or none",
            ));
        }
        if width == 0.0 || height == 0.0 || opacity == 0.0 {
            return Ok(());
        }
        let key = cache_key(&encoded);
        let image = match self.image_cache.get(&key) {
            Some((cached, image)) if cached == &encoded => image.clone(),
            _ => {
                let image = Image::from_encoded(skia_safe::Data::new_copy(&encoded))
                    .ok_or_else(|| PyValueError::new_err("Skia could not decode image data"))?;
                if self.image_cache.len() >= 64 {
                    if let Some(oldest) = self.image_cache.keys().next().copied() {
                        self.image_cache.remove(&oldest);
                    }
                }
                self.image_cache.insert(key, (encoded, image.clone()));
                image
            }
        };
        let image_width = image.width() as f32;
        let image_height = image.height() as f32;
        if image_width <= 0.0 || image_height <= 0.0 {
            return Ok(());
        }
        let mut src = Rect::from_xywh(0.0, 0.0, image_width, image_height);
        let mut dst = Rect::from_xywh(x, y, width, height);
        match fit {
            "contain" => {
                let scale = (width / image_width).min(height / image_height);
                let fitted_width = image_width * scale;
                let fitted_height = image_height * scale;
                dst = Rect::from_xywh(
                    x + (width - fitted_width) / 2.0,
                    y + (height - fitted_height) / 2.0,
                    fitted_width,
                    fitted_height,
                );
            }
            "none" => {
                dst = Rect::from_xywh(
                    x + (width - image_width) / 2.0,
                    y + (height - image_height) / 2.0,
                    image_width,
                    image_height,
                );
            }
            "cover" => {
                let scale = (width / image_width).max(height / image_height);
                let src_width = width / scale;
                let src_height = height / scale;
                src = Rect::from_xywh(
                    (image_width - src_width) / 2.0,
                    (image_height - src_height) / 2.0,
                    src_width,
                    src_height,
                );
            }
            _ => {}
        }
        let mut paint = Paint::default();
        paint.set_anti_alias(true);
        paint.set_alpha_f(opacity);
        let canvas = self.surface.canvas();
        canvas.save();
        canvas.clip_rrect(
            rounded_rect(Rect::from_xywh(x, y, width, height), radius),
            None,
            Some(true),
        );
        canvas.draw_image_rect_with_sampling_options(
            image,
            Some((&src, skia_safe::canvas::SrcRectConstraint::Fast)),
            dst,
            SamplingOptions::new(FilterMode::Linear, MipmapMode::Linear),
            &paint,
        );
        canvas.restore();
        Ok(())
    }

    fn draw_svg(
        &mut self,
        markup: String,
        x: f64,
        y: f64,
        width: f64,
        height: f64,
        opacity: f64,
    ) -> PyResult<()> {
        let x = finite(x, "x")?;
        let y = finite(y, "y")?;
        let width = finite(width, "width")?;
        let height = finite(height, "height")?;
        let opacity = finite(opacity, "opacity")?;
        if width <= 0.0 || height <= 0.0 {
            return Ok(());
        }
        if !(0.0..=1.0).contains(&opacity) {
            return Err(PyValueError::new_err("SVG opacity must be between 0 and 1"));
        }
        validate_svg_resources(&markup)?;
        if !self.svg_cache.contains_key(&markup) {
            let dom = skia_safe::svg::Dom::from_str(&markup, FontMgr::default())
                .map_err(|_| PyValueError::new_err("Skia could not parse SVG markup"))?;
            if self.svg_cache.len() >= 64 {
                if let Some(oldest) = self.svg_cache.keys().next().cloned() {
                    self.svg_cache.remove(&oldest);
                }
            }
            self.svg_cache.insert(markup.clone(), dom);
        }
        let dom = self.svg_cache.get_mut(&markup).unwrap();
        dom.set_container_size((width, height));
        let canvas = self.surface.canvas();
        canvas.save();
        canvas.translate((x, y));
        canvas.save_layer_alpha_f(None, opacity);
        dom.render(canvas);
        canvas.restore();
        canvas.restore();
        Ok(())
    }

    fn draw_text(
        &mut self,
        text: &str,
        x: f64,
        baseline_y: f64,
        color_value: u32,
        font_size: f64,
        font_data: Option<&Bound<'_, PyBytes>>,
        family: &str,
        weight: u8,
        italic: bool,
    ) -> PyResult<()> {
        let font_size = finite(font_size, "font_size")?;
        if font_size <= 0.0 {
            return Err(PyValueError::new_err("font_size must be positive"));
        }
        let typeface = self.cached_typeface_py(font_data, family, weight, italic)?;
        let font = Font::from_typeface(typeface, font_size);
        let mut paint = Paint::default();
        paint.set_anti_alias(true).set_color(color(color_value));
        self.surface.canvas().draw_str(
            text,
            (finite(x, "x")?, finite(baseline_y, "baseline_y")?),
            &font,
            &paint,
        );
        Ok(())
    }

    fn draw_text_clusters(
        &mut self,
        clusters: Vec<(String, f64)>,
        x: f64,
        baseline_y: f64,
        color_value: u32,
        font_size: f64,
        font_data: Option<&Bound<'_, PyBytes>>,
        family: &str,
        weight: u8,
        italic: bool,
    ) -> PyResult<()> {
        if clusters.is_empty() {
            return Ok(());
        }
        let x = finite(x, "x")?;
        let baseline_y = finite(baseline_y, "baseline_y")?;
        let font_size = finite(font_size, "font_size")?;
        if font_size <= 0.0 {
            return Err(PyValueError::new_err("font_size must be positive"));
        }
        let typeface = self.cached_typeface_py(font_data, family, weight, italic)?;
        let font = Font::from_typeface(typeface, font_size);
        let mut paint = Paint::default();
        paint.set_anti_alias(true).set_color(color(color_value));
        let canvas = self.surface.canvas();
        for (text, offset_x) in clusters {
            if text.is_empty() {
                continue;
            }
            canvas.draw_str(
                &text,
                (x + finite(offset_x, "cluster x")?, baseline_y),
                &font,
                &paint,
            );
        }
        Ok(())
    }

    fn measure_text(
        &mut self,
        text: &str,
        font_size: f64,
        font_data: Option<&Bound<'_, PyBytes>>,
        family: &str,
        weight: u8,
        italic: bool,
    ) -> PyResult<f64> {
        let font_size = finite(font_size, "font_size")?;
        if font_size <= 0.0 {
            return Err(PyValueError::new_err("font_size must be positive"));
        }
        let typeface = self.cached_typeface_py(font_data, family, weight, italic)?;
        let font = Font::from_typeface(typeface, font_size);
        Ok(font.measure_str(text, None).0 as f64)
    }

    fn draw_glyph_run(
        &mut self,
        glyph_ids: Vec<u16>,
        positions: Vec<(f64, f64)>,
        x: f64,
        baseline_y: f64,
        color_value: u32,
        typeface_data: &Bound<'_, PyBytes>,
        font_size: f64,
    ) -> PyResult<()> {
        if glyph_ids.len() != positions.len() {
            return Err(PyValueError::new_err(
                "glyph IDs and positions must have equal lengths",
            ));
        }
        if glyph_ids.is_empty() {
            return Ok(());
        }
        let x = finite(x, "x")?;
        let baseline_y = finite(baseline_y, "baseline_y")?;
        let font_size = finite(font_size, "font_size")?;
        if font_size <= 0.0 {
            return Err(PyValueError::new_err("font_size must be positive"));
        }
        let typeface = self.cached_serialized_typeface_py(typeface_data)?;
        let font = Font::from_typeface(typeface, font_size);
        let positions = positions
            .into_iter()
            .map(|(px, py)| Ok(Point::new(finite(px, "glyph x")?, finite(py, "glyph y")?)))
            .collect::<PyResult<Vec<_>>>()?;
        let mut paint = Paint::default();
        paint.set_anti_alias(true).set_color(color(color_value));
        self.surface.canvas().draw_glyphs_at(
            &glyph_ids,
            positions.as_slice(),
            (x, baseline_y),
            &font,
            &paint,
        );
        Ok(())
    }

    fn draw_glyph_run_with_font_data(
        &mut self,
        glyph_ids: Vec<u16>,
        positions: Vec<(f64, f64)>,
        x: f64,
        baseline_y: f64,
        color_value: u32,
        font_data: &Bound<'_, PyBytes>,
        font_size: f64,
    ) -> PyResult<()> {
        if glyph_ids.len() != positions.len() {
            return Err(PyValueError::new_err(
                "glyph IDs and positions must have equal lengths",
            ));
        }
        if glyph_ids.is_empty() {
            return Ok(());
        }
        let x = finite(x, "x")?;
        let baseline_y = finite(baseline_y, "baseline_y")?;
        let font_size = finite(font_size, "font_size")?;
        if font_size <= 0.0 {
            return Err(PyValueError::new_err("font_size must be positive"));
        }
        let typeface = self.cached_typeface_py(Some(font_data), "", 0, false)?;
        let font = Font::from_typeface(typeface, font_size);
        let positions = positions
            .into_iter()
            .map(|(px, py)| Ok(Point::new(finite(px, "glyph x")?, finite(py, "glyph y")?)))
            .collect::<PyResult<Vec<_>>>()?;
        let mut paint = Paint::default();
        paint.set_anti_alias(true).set_color(color(color_value));
        self.surface.canvas().draw_glyphs_at(
            &glyph_ids,
            positions.as_slice(),
            (x, baseline_y),
            &font,
            &paint,
        );
        Ok(())
    }

    fn save(&mut self) -> usize {
        self.surface.canvas().save()
    }

    fn save_layer(&mut self, opacity: f64) -> PyResult<usize> {
        let opacity = finite(opacity, "opacity")?;
        if !(0.0..=1.0).contains(&opacity) {
            return Err(PyValueError::new_err(
                "layer opacity must be between 0 and 1",
            ));
        }
        Ok(self.surface.canvas().save_layer_alpha_f(None, opacity))
    }

    fn restore(&mut self) {
        self.surface.canvas().restore();
    }

    fn clip_rect(&mut self, x: f64, y: f64, width: f64, height: f64) -> PyResult<()> {
        let rect = Rect::from_xywh(
            finite(x, "x")?,
            finite(y, "y")?,
            finite(width, "width")?,
            finite(height, "height")?,
        );
        if rect.width() < 0.0 || rect.height() < 0.0 {
            return Err(PyValueError::new_err(
                "clip dimensions must be non-negative",
            ));
        }
        self.surface.canvas().clip_rect(rect, None, false);
        Ok(())
    }

    fn clip_polygon(&mut self, points: Vec<(f64, f64)>) -> PyResult<()> {
        let path = closed_polygon(points)?;
        self.surface.canvas().clip_path(&path, None, Some(true));
        Ok(())
    }

    fn draw_polygon(
        &mut self,
        points: Vec<(f64, f64)>,
        color_value: u32,
        stroke_width: f64,
        blur: f64,
    ) -> PyResult<()> {
        let path = closed_polygon(points)?;
        let width = finite(stroke_width, "stroke_width")?;
        let sigma = finite(blur, "blur")?;
        if width < 0.0 || sigma < 0.0 {
            return Err(PyValueError::new_err("negative stroke width or blur"));
        }
        let mut paint = Paint::default();
        paint.set_anti_alias(true).set_color(color(color_value));
        if width > 0.0 {
            paint.set_style(PaintStyle::Stroke).set_stroke_width(width);
            paint.set_stroke_join(skia_safe::paint::Join::Round);
        }
        if sigma > 0.0 {
            paint.set_mask_filter(MaskFilter::blur(BlurStyle::Normal, sigma, true));
        }
        self.surface.canvas().draw_path(&path, &paint);
        Ok(())
    }

    fn clip_rounded_rect(
        &mut self,
        x: f64,
        y: f64,
        width: f64,
        height: f64,
        radius: f64,
        corner_radii: (f64, f64, f64, f64),
    ) -> PyResult<()> {
        let x = finite(x, "x")?;
        let y = finite(y, "y")?;
        let width = finite(width, "width")?;
        let height = finite(height, "height")?;
        let radius = finite(radius, "radius")?;
        if width < 0.0 || height < 0.0 || radius < 0.0 {
            return Err(PyValueError::new_err(
                "clip bounds and radius must be non-negative",
            ));
        }
        let rect = Rect::from_xywh(x, y, width, height);
        let radii = [
            finite(corner_radii.0, "corner radius")?,
            finite(corner_radii.1, "corner radius")?,
            finite(corner_radii.2, "corner radius")?,
            finite(corner_radii.3, "corner radius")?,
        ];
        if radii.iter().any(|value| *value < 0.0) {
            return Err(PyValueError::new_err("corner radii must be non-negative"));
        }
        let radii = radii.map(|value| if value == 0.0 { radius } else { value });
        let radii = radii.map(|value| Vector::new(value, value));
        self.surface
            .canvas()
            .clip_rrect(RRect::new_rect_radii(rect, &radii), None, Some(true));
        Ok(())
    }

    fn rgba_pixels(&mut self, py: Python<'_>) -> PyResult<Py<PyBytes>> {
        let (_, _, pixels) = self.rgba_pixels_vec(py)?;
        Ok(PyBytes::new(py, &pixels).unbind())
    }

    pub(crate) fn rgba_pixels_vec(&mut self, py: Python<'_>) -> PyResult<(i32, i32, Vec<u8>)> {
        self.make_current(py)?;
        let info = ImageInfo::new(
            (self.width, self.height),
            ColorType::RGBA8888,
            AlphaType::Unpremul,
            None,
        );
        let row_bytes = self.width as usize * 4;
        let mut pixels = vec![0; row_bytes * self.height as usize];
        if !self
            .surface
            .read_pixels(&info, &mut pixels, row_bytes, (0, 0))
        {
            return Err(PyValueError::new_err(
                "Skia could not convert the Rust surface to RGBA8888",
            ));
        }
        Ok((self.width, self.height, pixels))
    }

    #[allow(deprecated)]
    fn png_bytes(&mut self, py: Python<'_>) -> PyResult<Py<PyBytes>> {
        self.make_current(py)?;
        if self.context.is_some() {
            return Err(PyValueError::new_err(
                "PNG encoding is unavailable for the GPU framebuffer",
            ));
        }
        let data = self
            .surface
            .image_snapshot()
            .encode_to_data(skia_safe::EncodedImageFormat::PNG)
            .ok_or_else(|| PyValueError::new_err("Skia could not encode the frame as PNG"))?;
        Ok(PyBytes::new(py, data.as_bytes()).unbind())
    }

    fn flush_gpu(&mut self, py: Python<'_>) -> PyResult<()> {
        self.make_current(py)?;
        if let Some(context) = &mut self.context {
            context.flush_and_submit();
        }
        Ok(())
    }

    fn resize(
        &mut self,
        width: i32,
        height: i32,
        scale: f64,
        offset_x: f64,
        offset_y: f64,
    ) -> PyResult<()> {
        if self.context.is_some() {
            return Err(PyValueError::new_err(
                "CPU resize cannot be used for a GPU-backed surface",
            ));
        }
        if width <= 0 || height <= 0 {
            return Err(PyValueError::new_err("surface dimensions must be positive"));
        }
        let scale = finite(scale, "scale")?;
        if scale <= 0.0 {
            return Err(PyValueError::new_err("scale must be positive"));
        }
        let offset_x = finite(offset_x, "offset_x")?;
        let offset_y = finite(offset_y, "offset_y")?;
        let mut surface = surfaces::raster_n32_premul((width, height))
            .ok_or_else(|| PyValueError::new_err("Skia could not resize the raster surface"))?;
        let canvas = surface.canvas();
        canvas.translate((offset_x, offset_y));
        canvas.scale((scale, scale));
        let previous = std::mem::replace(&mut self.surface, surface);
        drop(previous);
        self.width = width;
        self.height = height;
        self.scale = scale;
        self.offset_x = offset_x;
        self.offset_y = offset_y;
        Ok(())
    }

    fn resize_gpu(
        &mut self,
        py: Python<'_>,
        width: i32,
        height: i32,
        scale: f64,
        offset_x: f64,
        offset_y: f64,
    ) -> PyResult<()> {
        if width <= 0 || height <= 0 {
            return Err(PyValueError::new_err("surface dimensions must be positive"));
        }
        let scale = finite(scale, "scale")?;
        if scale <= 0.0 {
            return Err(PyValueError::new_err("scale must be positive"));
        }
        let offset_x = finite(offset_x, "offset_x")?;
        let offset_y = finite(offset_y, "offset_y")?;
        self.make_current(py)?;
        let context = self
            .context
            .as_mut()
            .ok_or_else(|| PyValueError::new_err("surface is not GPU-backed"))?;
        let mut surface = gl_framebuffer_surface(context, width, height)?;
        let canvas = surface.canvas();
        canvas.translate((offset_x, offset_y));
        canvas.scale((scale, scale));
        let previous = std::mem::replace(&mut self.surface, surface);
        drop(previous);
        self.width = width;
        self.height = height;
        self.scale = scale;
        self.offset_x = offset_x;
        self.offset_y = offset_y;
        Ok(())
    }

    fn release_gpu(&mut self, py: Python<'_>) -> PyResult<()> {
        if self.context.is_none() {
            return Ok(());
        }
        self.make_current(py)?;
        if let Some(context) = &mut self.context {
            context.flush_and_submit();
        }
        let replacement = surfaces::raster_n32_premul((self.width, self.height))
            .ok_or_else(|| PyValueError::new_err("Skia could not release the GPU surface"))?;
        let gpu_surface = std::mem::replace(&mut self.surface, replacement);
        drop(gpu_surface);
        drop(self.context.take());
        self.window.take();
        self.image_cache.clear();
        self.svg_cache.clear();
        self.typeface_cache.clear();
        self.typeface_by_ptr.clear();
        self.serialized_typeface_cache.clear();
        self.serialized_typeface_by_ptr.clear();
        Ok(())
    }
}

impl NativeSkiaSurface {
    fn allocate(width: i32, height: i32) -> PyResult<Self> {
        let surface = surfaces::raster_n32_premul((width, height))
            .ok_or_else(|| PyValueError::new_err("Skia could not allocate the raster surface"))?;
        Ok(Self {
            surface,
            width,
            height,
            scale: 1.0,
            offset_x: 0.0,
            offset_y: 0.0,
            context: None,
            window: None,
            image_cache: HashMap::new(),
            svg_cache: HashMap::new(),
            typeface_cache: HashMap::new(),
            typeface_by_ptr: HashMap::new(),
            serialized_typeface_cache: HashMap::new(),
            serialized_typeface_by_ptr: HashMap::new(),
            glass_refraction_effect: None,
            glass_vibrancy_filter: None,
        })
    }

    fn cached_typeface_py(
        &mut self,
        font_data: Option<&Bound<'_, PyBytes>>,
        family: &str,
        weight: u8,
        italic: bool,
    ) -> PyResult<Typeface> {
        if let Some(py_bytes) = font_data {
            let ptr = py_bytes.as_ptr() as usize;
            let ptr_key = (ptr, family.to_owned(), weight, italic);
            if let Some((_, typeface)) = self.typeface_by_ptr.get(&ptr_key) {
                return Ok(typeface.clone());
            }
            let typeface =
                self.cached_typeface(Some(py_bytes.as_bytes()), family, weight, italic)?;
            if self.typeface_by_ptr.len() >= 64 {
                if let Some(oldest) = self.typeface_by_ptr.keys().next().cloned() {
                    self.typeface_by_ptr.remove(&oldest);
                }
            }
            self.typeface_by_ptr
                .insert(ptr_key, (py_bytes.clone().unbind(), typeface.clone()));
            return Ok(typeface);
        }
        self.cached_typeface(None, family, weight, italic)
    }

    fn cached_serialized_typeface_py(
        &mut self,
        py_bytes: &Bound<'_, PyBytes>,
    ) -> PyResult<Typeface> {
        let ptr = py_bytes.as_ptr() as usize;
        if let Some((_, typeface)) = self.serialized_typeface_by_ptr.get(&ptr) {
            return Ok(typeface.clone());
        }
        let typeface = self.cached_serialized_typeface(py_bytes.as_bytes())?;
        if self.serialized_typeface_by_ptr.len() >= 64 {
            if let Some(oldest) = self.serialized_typeface_by_ptr.keys().next().copied() {
                self.serialized_typeface_by_ptr.remove(&oldest);
            }
        }
        self.serialized_typeface_by_ptr
            .insert(ptr, (py_bytes.clone().unbind(), typeface.clone()));
        Ok(typeface)
    }

    fn cached_typeface(
        &mut self,
        font_data: Option<&[u8]>,
        family: &str,
        weight: u8,
        italic: bool,
    ) -> PyResult<Typeface> {
        let key = (
            font_data.map(cache_key).unwrap_or_default(),
            family.to_owned(),
            weight,
            italic,
        );
        if let Some((cached_data, typeface)) = self.typeface_cache.get(&key) {
            if cached_data.as_deref() == font_data {
                return Ok(typeface.clone());
            }
        }

        let typeface = font_typeface(font_data, family, weight, italic)?;
        if self.typeface_cache.len() >= 64 {
            if let Some(oldest) = self.typeface_cache.keys().next().cloned() {
                self.typeface_cache.remove(&oldest);
            }
        }
        self.typeface_cache
            .insert(key, (font_data.map(|data| data.to_vec()), typeface.clone()));
        Ok(typeface)
    }

    fn cached_serialized_typeface(&mut self, data: &[u8]) -> PyResult<Typeface> {
        let key = cache_key(data);
        if let Some((cached_data, typeface)) = self.serialized_typeface_cache.get(&key) {
            if cached_data.as_slice() == data {
                return Ok(typeface.clone());
            }
        }

        let typeface = Typeface::make_deserialize(Cursor::new(data), Some(FontMgr::default()))
            .ok_or_else(|| PyValueError::new_err("Skia could not restore the shaped-text font"))?;
        if self.serialized_typeface_cache.len() >= 64 {
            if let Some(oldest) = self.serialized_typeface_cache.keys().next().copied() {
                self.serialized_typeface_cache.remove(&oldest);
            }
        }
        self.serialized_typeface_cache
            .insert(key, (data.to_vec(), typeface.clone()));
        Ok(typeface)
    }

    fn apply_transform(&mut self, scale: f32, offset_x: f32, offset_y: f32) {
        let canvas = self.surface.canvas();
        canvas.translate((offset_x, offset_y));
        canvas.scale((scale, scale));
        self.scale = scale;
        self.offset_x = offset_x;
        self.offset_y = offset_y;
    }
}

fn closed_polygon(points: Vec<(f64, f64)>) -> PyResult<skia_safe::Path> {
    if !(3..=4096).contains(&points.len()) {
        return Err(PyValueError::new_err("expected 3 to 4096 points"));
    }
    let mut vertices = Vec::with_capacity(points.len());
    for (x, y) in points {
        vertices.push(skia_safe::Point::new(finite(x, "x")?, finite(y, "y")?));
    }
    Ok(skia_safe::Path::polygon(&vertices, true, None, None))
}
