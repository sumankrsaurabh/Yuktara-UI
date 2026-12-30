use crate::rust_renderer::NativeSkiaSurface;
use pyo3::exceptions::{PyRuntimeError, PyValueError};
use pyo3::prelude::*;
use pyo3::types::PyBytes;
use std::collections::HashMap;
use std::ffi::{c_char, c_void, CStr};

type CreateTextureFn = unsafe extern "C" fn(*mut c_void, u32, i32, i32, i32) -> *mut c_void;
type CreateRendererFn = unsafe extern "C" fn(*mut c_void, *const c_char) -> *mut c_void;
type DestroyRendererFn = unsafe extern "C" fn(*mut c_void);
type DestroyTextureFn = unsafe extern "C" fn(*mut c_void);
type UpdateTextureFn = unsafe extern "C" fn(*mut c_void, *const c_void, *const c_void, i32) -> bool;
type SetDrawColorFn = unsafe extern "C" fn(*mut c_void, u8, u8, u8, u8) -> bool;
type RenderClearFn = unsafe extern "C" fn(*mut c_void) -> bool;
type RenderTextureFn =
    unsafe extern "C" fn(*mut c_void, *mut c_void, *const FRect, *const FRect) -> bool;
type RenderPresentFn = unsafe extern "C" fn(*mut c_void);
type GetOutputSizeFn = unsafe extern "C" fn(*mut c_void, *mut i32, *mut i32) -> bool;
type GetErrorFn = unsafe extern "C" fn() -> *const c_char;

#[repr(C)]
struct FRect {
    x: f32,
    y: f32,
    width: f32,
    height: f32,
}

#[repr(C)]
struct IntRect {
    x: i32,
    y: i32,
    width: i32,
    height: i32,
}

#[pyclass(unsendable)]
pub(crate) struct NativeSDL3Presenter {
    renderer: *mut c_void,
    owns_renderer: bool,
    destroy_renderer: Option<DestroyRendererFn>,
    pixel_format: u32,
    texture_access: i32,
    create_texture: CreateTextureFn,
    destroy_texture: DestroyTextureFn,
    update_texture: UpdateTextureFn,
    set_draw_color: SetDrawColorFn,
    render_clear: RenderClearFn,
    render_texture: RenderTextureFn,
    render_present: RenderPresentFn,
    get_output_size: GetOutputSizeFn,
    get_error: GetErrorFn,
    texture: *mut c_void,
    texture_size: Option<(i32, i32)>,
}

#[pymethods]
impl NativeSDL3Presenter {
    #[pyo3(signature = (renderer_pointer, pixel_format, texture_access, functions, window_pointer=None))]
    #[new]
    fn new(
        renderer_pointer: usize,
        pixel_format: u32,
        texture_access: i32,
        functions: HashMap<String, usize>,
        window_pointer: Option<usize>,
    ) -> PyResult<Self> {
        if renderer_pointer == 0 && window_pointer.unwrap_or(0) == 0 {
            return Err(PyValueError::new_err(
                "SDL_Renderer pointer must be nonzero",
            ));
        }
        if renderer_pointer != 0 && window_pointer.is_some() {
            return Err(PyValueError::new_err(
                "provide either an SDL_Renderer or an SDL_Window, not both",
            ));
        }
        let create_renderer = if renderer_pointer == 0 {
            Some(function::<CreateRendererFn>(&functions, "create_renderer")?)
        } else {
            None
        };
        let destroy_renderer = if renderer_pointer == 0 {
            Some(function::<DestroyRendererFn>(
                &functions,
                "destroy_renderer",
            )?)
        } else {
            None
        };
        let create_texture = function(&functions, "create_texture")?;
        let destroy_texture = function(&functions, "destroy_texture")?;
        let update_texture = function(&functions, "update_texture")?;
        let set_draw_color = function(&functions, "set_draw_color")?;
        let render_clear = function(&functions, "render_clear")?;
        let render_texture = function(&functions, "render_texture")?;
        let render_present = function(&functions, "render_present")?;
        let get_output_size = function(&functions, "get_output_size")?;
        let get_error: GetErrorFn = function(&functions, "get_error")?;
        let renderer = if let Some(create_renderer) = create_renderer {
            let window = window_pointer.unwrap() as *mut c_void;
            let renderer = unsafe { create_renderer(window, std::ptr::null()) };
            if renderer.is_null() {
                return Err(sdl_error(get_error, "SDL_CreateRenderer"));
            }
            renderer
        } else {
            renderer_pointer as *mut c_void
        };
        Ok(Self {
            renderer,
            owns_renderer: renderer_pointer == 0,
            destroy_renderer,
            pixel_format,
            texture_access,
            create_texture,
            destroy_texture,
            update_texture,
            set_draw_color,
            render_clear,
            render_texture,
            render_present,
            get_output_size,
            get_error,
            texture: std::ptr::null_mut(),
            texture_size: None,
        })
    }

    fn present(
        &mut self,
        width: i32,
        height: i32,
        pixels: &Bound<'_, PyBytes>,
        row_bytes: i32,
        letterbox_color: (u8, u8, u8, u8),
        preserve_aspect: bool,
    ) -> PyResult<()> {
        self.present_pixels(
            width,
            height,
            pixels.as_bytes(),
            row_bytes,
            None,
            letterbox_color,
            preserve_aspect,
        )
    }

    fn present_damage(
        &mut self,
        width: i32,
        height: i32,
        pixels: &Bound<'_, PyBytes>,
        row_bytes: i32,
        dirty_rects: Vec<(i32, i32, i32, i32)>,
        letterbox_color: (u8, u8, u8, u8),
        preserve_aspect: bool,
    ) -> PyResult<()> {
        self.present_pixels(
            width,
            height,
            pixels.as_bytes(),
            row_bytes,
            Some(&dirty_rects),
            letterbox_color,
            preserve_aspect,
        )
    }

    fn present_surface(
        &mut self,
        py: Python<'_>,
        mut surface: PyRefMut<'_, NativeSkiaSurface>,
        letterbox_color: (u8, u8, u8, u8),
        preserve_aspect: bool,
    ) -> PyResult<()> {
        let (width, height, pixels) = surface.rgba_pixels_vec(py)?;
        let row_bytes = width
            .checked_mul(4)
            .ok_or_else(|| PyValueError::new_err("frame row stride overflow"))?;
        self.present_pixels(
            width,
            height,
            &pixels,
            row_bytes,
            None,
            letterbox_color,
            preserve_aspect,
        )
    }

    fn close(&mut self) {
        self.destroy_current_texture();
        if let Some(destroy_renderer) = self.destroy_renderer.take() {
            if !self.renderer.is_null() {
                unsafe { destroy_renderer(self.renderer) };
            }
            self.renderer = std::ptr::null_mut();
            self.owns_renderer = false;
        }
    }

    #[getter]
    fn texture_size(&self) -> Option<(i32, i32)> {
        self.texture_size
    }

    #[getter]
    fn renderer_pointer(&self) -> usize {
        self.renderer as usize
    }

    #[getter]
    fn owns_renderer(&self) -> bool {
        self.owns_renderer
    }
}

impl NativeSDL3Presenter {
    fn present_pixels(
        &mut self,
        width: i32,
        height: i32,
        pixels: &[u8],
        row_bytes: i32,
        dirty_rects: Option<&[(i32, i32, i32, i32)]>,
        letterbox_color: (u8, u8, u8, u8),
        preserve_aspect: bool,
    ) -> PyResult<()> {
        if self.renderer.is_null() {
            return Err(PyRuntimeError::new_err("SDL renderer has been closed"));
        }
        if width <= 0 || height <= 0 || row_bytes < 0 {
            return Err(PyValueError::new_err(
                "frame dimensions and row stride must be positive",
            ));
        }
        let minimum_row_bytes = width
            .checked_mul(4)
            .ok_or_else(|| PyValueError::new_err("frame row stride overflow"))?;
        if row_bytes < minimum_row_bytes {
            return Err(PyValueError::new_err(
                "frame row stride cannot be smaller than width * 4",
            ));
        }
        let expected_len = (row_bytes as usize)
            .checked_mul(height as usize)
            .ok_or_else(|| PyValueError::new_err("frame buffer size overflow"))?;
        if pixels.len() != expected_len {
            return Err(PyValueError::new_err(format!(
                "expected {expected_len} pixel bytes, got {}",
                pixels.len()
            )));
        }

        let texture_reused = !self.texture.is_null() && self.texture_size == Some((width, height));
        self.ensure_texture(width, height)?;
        if let Some(rects) = dirty_rects.filter(|r| texture_reused && !r.is_empty()) {
            for &(rx, ry, rw, rh) in rects {
                if rw <= 0 || rh <= 0 {
                    continue;
                }
                let x0 = rx.max(0).min(width);
                let y0 = ry.max(0).min(height);
                let x1 = rx.saturating_add(rw).max(0).min(width);
                let y1 = ry.saturating_add(rh).max(0).min(height);
                let cw = x1 - x0;
                let ch = y1 - y0;
                if cw <= 0 || ch <= 0 {
                    continue;
                }
                let offset = (y0 as usize) * (row_bytes as usize) + (x0 as usize) * 4;
                let sub_rect = IntRect {
                    x: x0,
                    y: y0,
                    width: cw,
                    height: ch,
                };
                if !unsafe {
                    (self.update_texture)(
                        self.texture,
                        &sub_rect as *const IntRect as *const c_void,
                        pixels.as_ptr().add(offset) as *const c_void,
                        row_bytes,
                    )
                } {
                    return Err(self.sdl_error("SDL_UpdateTexture"));
                }
            }
        } else if !unsafe {
            (self.update_texture)(
                self.texture,
                std::ptr::null(),
                pixels.as_ptr() as *const c_void,
                row_bytes,
            )
        } {
            return Err(self.sdl_error("SDL_UpdateTexture"));
        }
        if !unsafe {
            (self.set_draw_color)(
                self.renderer,
                letterbox_color.0,
                letterbox_color.1,
                letterbox_color.2,
                letterbox_color.3,
            )
        } {
            return Err(self.sdl_error("SDL_SetRenderDrawColor"));
        }
        if !unsafe { (self.render_clear)(self.renderer) } {
            return Err(self.sdl_error("SDL_RenderClear"));
        }

        let destination = if preserve_aspect {
            let mut output_width = 0;
            let mut output_height = 0;
            if !unsafe {
                (self.get_output_size)(self.renderer, &mut output_width, &mut output_height)
            } {
                return Err(self.sdl_error("SDL_GetRenderOutputSize"));
            }
            if output_width <= 0 || output_height <= 0 {
                return Err(PyRuntimeError::new_err(
                    "SDL returned invalid renderer output dimensions",
                ));
            }
            let scale =
                (output_width as f64 / width as f64).min(output_height as f64 / height as f64);
            let fitted_width = width as f64 * scale;
            let fitted_height = height as f64 * scale;
            Some(FRect {
                x: ((output_width as f64 - fitted_width) / 2.0) as f32,
                y: ((output_height as f64 - fitted_height) / 2.0) as f32,
                width: fitted_width as f32,
                height: fitted_height as f32,
            })
        } else {
            None
        };
        let destination_pointer = destination
            .as_ref()
            .map_or(std::ptr::null(), |rect| rect as *const FRect);
        if !unsafe {
            (self.render_texture)(
                self.renderer,
                self.texture,
                std::ptr::null(),
                destination_pointer,
            )
        } {
            return Err(self.sdl_error("SDL_RenderTexture"));
        }
        unsafe { (self.render_present)(self.renderer) };
        Ok(())
    }
    fn ensure_texture(&mut self, width: i32, height: i32) -> PyResult<()> {
        if self.renderer.is_null() {
            return Err(PyRuntimeError::new_err("SDL renderer has been closed"));
        }
        if !self.texture.is_null() && self.texture_size == Some((width, height)) {
            return Ok(());
        }
        self.destroy_current_texture();
        let texture = unsafe {
            (self.create_texture)(
                self.renderer,
                self.pixel_format,
                self.texture_access,
                width,
                height,
            )
        };
        if texture.is_null() {
            return Err(self.sdl_error("SDL_CreateTexture"));
        }
        self.texture = texture;
        self.texture_size = Some((width, height));
        Ok(())
    }

    fn destroy_current_texture(&mut self) {
        if !self.texture.is_null() {
            unsafe { (self.destroy_texture)(self.texture) };
            self.texture = std::ptr::null_mut();
        }
        self.texture_size = None;
    }

    fn sdl_error(&self, operation: &str) -> PyErr {
        sdl_error(self.get_error, operation)
    }
}

impl Drop for NativeSDL3Presenter {
    fn drop(&mut self) {
        self.close();
    }
}

fn sdl_error(get_error: GetErrorFn, operation: &str) -> PyErr {
    let pointer = unsafe { get_error() };
    let message = if pointer.is_null() {
        "unknown SDL error".to_owned()
    } else {
        unsafe { CStr::from_ptr(pointer) }
            .to_string_lossy()
            .into_owned()
    };
    PyRuntimeError::new_err(format!("{operation} failed: {message}"))
}

fn function<T: Copy>(functions: &HashMap<String, usize>, name: &str) -> PyResult<T> {
    let pointer = functions
        .get(name)
        .copied()
        .filter(|pointer| *pointer != 0)
        .ok_or_else(|| PyValueError::new_err(format!("missing SDL function pointer: {name}")))?;
    if std::mem::size_of::<T>() != std::mem::size_of::<usize>() {
        return Err(PyValueError::new_err(
            "SDL function pointer has an unsupported platform size",
        ));
    }
    Ok(unsafe { std::mem::transmute_copy(&pointer) })
}
