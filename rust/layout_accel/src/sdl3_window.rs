use pyo3::exceptions::{PyRuntimeError, PyValueError};
use pyo3::prelude::*;
use std::collections::HashMap;
use std::ffi::{c_char, c_void, CStr, CString};

type CreateWindowFn = unsafe extern "C" fn(*const c_char, i32, i32, u64) -> *mut c_void;
type DestroyWindowFn = unsafe extern "C" fn(*mut c_void);
type SetWindowSizeFn = unsafe extern "C" fn(*mut c_void, i32, i32) -> bool;
type SetWindowMinimumSizeFn = unsafe extern "C" fn(*mut c_void, i32, i32) -> bool;
type SyncWindowFn = unsafe extern "C" fn(*mut c_void) -> bool;
type GetWindowSizeFn = unsafe extern "C" fn(*mut c_void, *mut i32, *mut i32) -> bool;
type GetWindowPixelDensityFn = unsafe extern "C" fn(*mut c_void) -> f32;
type GetWindowFlagsFn = unsafe extern "C" fn(*mut c_void) -> u64;
type SetWindowFullscreenFn = unsafe extern "C" fn(*mut c_void, bool) -> bool;
type WindowOperationFn = unsafe extern "C" fn(*mut c_void) -> bool;
type PushEventFn = unsafe extern "C" fn(*mut c_void) -> bool;
type GetErrorFn = unsafe extern "C" fn() -> *const c_char;

#[repr(C, align(8))]
struct SDLEventBuffer([u8; 128]);

#[pyclass(unsendable)]
pub(crate) struct NativeSDL3Window {
    window: *mut c_void,
    destroy_window: DestroyWindowFn,
    set_window_size: SetWindowSizeFn,
    set_window_minimum_size: SetWindowMinimumSizeFn,
    sync_window: Option<SyncWindowFn>,
    get_window_size: GetWindowSizeFn,
    get_window_size_in_pixels: Option<GetWindowSizeFn>,
    get_window_pixel_density: Option<GetWindowPixelDensityFn>,
    get_window_display_scale: Option<GetWindowPixelDensityFn>,
    minimize_window: WindowOperationFn,
    get_window_flags: GetWindowFlagsFn,
    set_window_fullscreen: SetWindowFullscreenFn,
    maximize_window: WindowOperationFn,
    restore_window: WindowOperationFn,
    push_event: PushEventFn,
    get_error: GetErrorFn,
}

#[pymethods]
impl NativeSDL3Window {
    #[new]
    fn new(
        title: &str,
        width: i32,
        height: i32,
        flags: u64,
        functions: HashMap<String, usize>,
    ) -> PyResult<Self> {
        if width <= 0 || height <= 0 {
            return Err(PyValueError::new_err(
                "SDL window dimensions must be positive",
            ));
        }
        let title = CString::new(title)
            .map_err(|_| PyValueError::new_err("SDL window title cannot contain null bytes"))?;
        let create_window: CreateWindowFn = function(&functions, "create_window")?;
        let destroy_window: DestroyWindowFn = function(&functions, "destroy_window")?;
        let set_window_size: SetWindowSizeFn = function(&functions, "set_window_size")?;
        let set_window_minimum_size: SetWindowMinimumSizeFn =
            function(&functions, "set_window_minimum_size")?;
        let sync_window = optional_function(&functions, "sync_window")?;
        let get_window_size: GetWindowSizeFn = function(&functions, "get_window_size")?;
        let get_window_size_in_pixels = optional_function(&functions, "get_window_size_in_pixels")?;
        let get_window_pixel_density = optional_function(&functions, "get_window_pixel_density")?;
        let get_window_display_scale = optional_function(&functions, "get_window_display_scale")?;
        let minimize_window: WindowOperationFn = function(&functions, "minimize_window")?;
        let get_window_flags: GetWindowFlagsFn = function(&functions, "get_window_flags")?;
        let set_window_fullscreen: SetWindowFullscreenFn =
            function(&functions, "set_window_fullscreen")?;
        let maximize_window: WindowOperationFn = function(&functions, "maximize_window")?;
        let restore_window: WindowOperationFn = function(&functions, "restore_window")?;
        let push_event: PushEventFn = function(&functions, "push_event")?;
        let get_error: GetErrorFn = function(&functions, "get_error")?;
        let window = unsafe { create_window(title.as_ptr(), width, height, flags) };
        if window.is_null() {
            return Err(sdl_error(get_error, "SDL_CreateWindow"));
        }
        Ok(Self {
            window,
            destroy_window,
            set_window_size,
            set_window_minimum_size,
            sync_window,
            get_window_size,
            get_window_size_in_pixels,
            get_window_pixel_density,
            get_window_display_scale,
            minimize_window,
            get_window_flags,
            set_window_fullscreen,
            maximize_window,
            restore_window,
            push_event,
            get_error,
        })
    }

    fn close(&mut self) {
        if !self.window.is_null() {
            unsafe { (self.destroy_window)(self.window) };
            self.window = std::ptr::null_mut();
        }
    }

    #[getter]
    fn window_pointer(&self) -> usize {
        self.window as usize
    }

    fn resize(&self, width: i32, height: i32) -> PyResult<()> {
        self.require_open()?;
        if width <= 0 || height <= 0 {
            return Err(PyValueError::new_err(
                "SDL window dimensions must be positive",
            ));
        }
        if !unsafe { (self.set_window_size)(self.window, width, height) } {
            return Err(sdl_error(self.get_error, "SDL_SetWindowSize"));
        }
        Ok(())
    }

    fn set_minimum_size(&self, width: i32, height: i32) -> PyResult<()> {
        self.require_open()?;
        if width <= 0 || height <= 0 {
            return Err(PyValueError::new_err(
                "SDL window minimum dimensions must be positive",
            ));
        }
        if !unsafe { (self.set_window_minimum_size)(self.window, width, height) } {
            return Err(sdl_error(self.get_error, "SDL_SetWindowMinimumSize"));
        }
        Ok(())
    }

    fn sync(&self) -> bool {
        if self.window.is_null() {
            return false;
        }
        if let Some(sync_window) = self.sync_window {
            unsafe {
                sync_window(self.window);
            }
            true
        } else {
            false
        }
    }

    fn get_sizes(&self) -> (i32, i32, i32, i32, Option<f32>, Option<f32>) {
        if self.window.is_null() {
            return (0, 0, 0, 0, None, None);
        }
        let mut logical_width = 0;
        let mut logical_height = 0;
        unsafe {
            (self.get_window_size)(self.window, &mut logical_width, &mut logical_height);
        }
        let mut pixel_width = logical_width;
        let mut pixel_height = logical_height;
        if let Some(get_window_size_in_pixels) = self.get_window_size_in_pixels {
            if !unsafe {
                get_window_size_in_pixels(self.window, &mut pixel_width, &mut pixel_height)
            } {
                pixel_width = logical_width;
                pixel_height = logical_height;
            }
        }
        let pixel_density = self
            .get_window_pixel_density
            .map(|get_density| unsafe { get_density(self.window) });
        let display_scale = self
            .get_window_display_scale
            .map(|get_scale| unsafe { get_scale(self.window) });
        (
            logical_width,
            logical_height,
            pixel_width,
            pixel_height,
            pixel_density,
            display_scale,
        )
    }

    fn minimize(&self) -> PyResult<()> {
        self.require_open()?;
        if !unsafe { (self.minimize_window)(self.window) } {
            return Err(sdl_error(self.get_error, "SDL_MinimizeWindow"));
        }
        Ok(())
    }

    fn toggle_fullscreen(&self) -> PyResult<()> {
        self.require_open()?;
        let flags = unsafe { (self.get_window_flags)(self.window) };
        let fullscreen = flags & 0x0000_0001 != 0;
        if !unsafe { (self.set_window_fullscreen)(self.window, !fullscreen) } {
            return Err(sdl_error(self.get_error, "SDL_SetWindowFullscreen"));
        }
        Ok(())
    }

    fn toggle_maximize(&self) -> PyResult<()> {
        self.require_open()?;
        let flags = unsafe { (self.get_window_flags)(self.window) };
        let (operation, name) = if flags & 0x0000_0080 != 0 {
            (self.restore_window, "SDL_RestoreWindow")
        } else {
            (self.maximize_window, "SDL_MaximizeWindow")
        };
        if !unsafe { operation(self.window) } {
            return Err(sdl_error(self.get_error, name));
        }
        Ok(())
    }

    fn request_close(&self) -> PyResult<()> {
        let mut event = SDLEventBuffer([0; 128]);
        event.0[..4].copy_from_slice(&0x0000_0100_u32.to_ne_bytes());
        if !unsafe { (self.push_event)((&mut event as *mut SDLEventBuffer).cast()) } {
            return Err(sdl_error(self.get_error, "SDL_PushEvent"));
        }
        Ok(())
    }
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

fn optional_function<T: Copy>(
    functions: &HashMap<String, usize>,
    name: &str,
) -> PyResult<Option<T>> {
    match functions.get(name).copied().filter(|pointer| *pointer != 0) {
        Some(pointer) => {
            if std::mem::size_of::<T>() != std::mem::size_of::<usize>() {
                return Err(PyValueError::new_err(
                    "SDL function pointer has an unsupported platform size",
                ));
            }
            Ok(Some(unsafe { std::mem::transmute_copy(&pointer) }))
        }
        None => Ok(None),
    }
}

impl NativeSDL3Window {
    fn require_open(&self) -> PyResult<()> {
        if self.window.is_null() {
            return Err(PyRuntimeError::new_err("SDL window has been closed"));
        }
        Ok(())
    }
}

impl Drop for NativeSDL3Window {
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
