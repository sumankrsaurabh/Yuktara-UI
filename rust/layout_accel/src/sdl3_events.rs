use pyo3::exceptions::{PyRuntimeError, PyValueError};
use pyo3::prelude::*;
use pyo3::types::PyBytes;
use std::ffi::{c_char, CStr};
use std::mem::size_of;

const SDL_EVENT_WINDOW_EXPOSED: u32 = 0x204;
const SDL_EVENT_WINDOW_RESIZED: u32 = 0x206;
const SDL_EVENT_WINDOW_PIXEL_SIZE_CHANGED: u32 = 0x207;
const SDL_EVENT_WINDOW_MINIMIZED: u32 = 0x209;
const SDL_EVENT_WINDOW_MAXIMIZED: u32 = 0x20A;
const SDL_EVENT_WINDOW_RESTORED: u32 = 0x20B;
const SDL_EVENT_WINDOW_FOCUS_GAINED: u32 = 0x20E;
const SDL_EVENT_WINDOW_FOCUS_LOST: u32 = 0x20F;
const SDL_EVENT_WINDOW_CLOSE_REQUESTED: u32 = 0x210;
const SDL_EVENT_WINDOW_DISPLAY_CHANGED: u32 = 0x213;
const SDL_EVENT_WINDOW_DISPLAY_SCALE_CHANGED: u32 = 0x214;
const SDL_EVENT_WINDOW_SAFE_AREA_CHANGED: u32 = 0x215;
const SDL_EVENT_QUIT: u32 = 0x100;
const SDL_EVENT_KEY_DOWN: u32 = 0x300;
const SDL_EVENT_KEY_UP: u32 = 0x301;
const SDL_EVENT_MOUSE_MOTION: u32 = 0x400;
const SDL_EVENT_MOUSE_BUTTON_DOWN: u32 = 0x401;
const SDL_EVENT_MOUSE_BUTTON_UP: u32 = 0x402;
const SDL_EVENT_MOUSE_WHEEL: u32 = 0x403;
const SDL_EVENT_FINGER_DOWN: u32 = 0x700;
const SDL_EVENT_FINGER_UP: u32 = 0x701;
const SDL_EVENT_FINGER_MOTION: u32 = 0x702;
const SDL_EVENT_FINGER_CANCELED: u32 = 0x703;

type PointerData = (f64, f64, f64, f64, f64, f64, i64, u8, u32, u8, u8);
type KeyData = (u32, i32, u16, bool);
type DecodedEvent = Option<(u8, u32, u64, (u32, i32, i32), PointerData, KeyData)>;
type PollEventFn = unsafe extern "C" fn(*mut u8) -> bool;
type WaitEventTimeoutFn = unsafe extern "C" fn(*mut u8, i32) -> bool;
type DelayPreciseFn = unsafe extern "C" fn(u64);

#[repr(C, align(16))]
struct SdlEventBuffer([u8; 128]);

#[pyclass(unsendable)]
pub(crate) struct NativeSDL3EventPump {
    poll_event: PollEventFn,
    wait_event_timeout: Option<WaitEventTimeoutFn>,
    delay_precise: Option<DelayPreciseFn>,
}

#[pymethods]
impl NativeSDL3EventPump {
    #[pyo3(signature = (function_pointer, wait_function_pointer=None, delay_precise_pointer=None))]
    #[new]
    fn new(
        function_pointer: usize,
        wait_function_pointer: Option<usize>,
        delay_precise_pointer: Option<usize>,
    ) -> PyResult<Self> {
        if function_pointer == 0 {
            return Err(PyValueError::new_err(
                "SDL_PollEvent pointer must be nonzero",
            ));
        }
        if wait_function_pointer == Some(0) {
            return Err(PyValueError::new_err(
                "SDL_WaitEventTimeout pointer must be nonzero",
            ));
        }
        if delay_precise_pointer == Some(0) {
            return Err(PyValueError::new_err(
                "SDL_DelayPrecise pointer must be nonzero",
            ));
        }
        let poll_event = unsafe { std::mem::transmute::<usize, PollEventFn>(function_pointer) };
        let wait_event_timeout = wait_function_pointer
            .map(|pointer| unsafe { std::mem::transmute::<usize, WaitEventTimeoutFn>(pointer) });
        let delay_precise = delay_precise_pointer
            .map(|pointer| unsafe { std::mem::transmute::<usize, DelayPreciseFn>(pointer) });
        Ok(Self {
            poll_event,
            wait_event_timeout,
            delay_precise,
        })
    }

    fn poll(&self, py: Python<'_>) -> Vec<(Py<PyBytes>, Option<Py<PyBytes>>)> {
        let mut events = Vec::new();
        loop {
            let mut event = SdlEventBuffer([0; 128]);
            if !unsafe { (self.poll_event)(event.0.as_mut_ptr()) } {
                break;
            }
            let text = event_text(&event.0);
            let raw = PyBytes::new(py, &event.0).unbind();
            let text = text.map(|bytes| PyBytes::new(py, &bytes).unbind());
            events.push((raw, text));
        }
        events
    }

    fn set_wait_event_timeout(&mut self, function_pointer: usize) -> PyResult<()> {
        if function_pointer == 0 {
            return Err(PyValueError::new_err(
                "SDL_WaitEventTimeout pointer must be nonzero",
            ));
        }
        self.wait_event_timeout =
            Some(unsafe { std::mem::transmute::<usize, WaitEventTimeoutFn>(function_pointer) });
        Ok(())
    }

    fn wait(&self, py: Python<'_>, timeout_ms: i32) -> PyResult<bool> {
        let wait = self
            .wait_event_timeout
            .ok_or_else(|| PyRuntimeError::new_err("SDL_WaitEventTimeout is not configured"))?;
        if timeout_ms < 0 {
            return Err(PyValueError::new_err("timeout_ms cannot be negative"));
        }
        Ok(py.detach(|| unsafe { wait(std::ptr::null_mut(), timeout_ms) }))
    }

    fn delay_precise(&self, py: Python<'_>, nanoseconds: u64) -> bool {
        if let Some(delay_precise) = self.delay_precise {
            py.detach(|| unsafe { delay_precise(nanoseconds) });
            true
        } else {
            false
        }
    }
}

fn event_text(raw: &[u8; 128]) -> Option<Vec<u8>> {
    let kind = u32::from_ne_bytes(raw[..4].try_into().ok()?);
    if kind != 0x302 && kind != 0x303 {
        return None;
    }
    let pointer_offset = (20 + size_of::<usize>() - 1) & !(size_of::<usize>() - 1);
    let pointer_end = pointer_offset + size_of::<usize>();
    let pointer = usize::from_ne_bytes(raw[pointer_offset..pointer_end].try_into().ok()?);
    if pointer == 0 {
        return None;
    }
    Some(
        unsafe { CStr::from_ptr(pointer as *const c_char) }
            .to_bytes()
            .to_vec(),
    )
}

fn read_u32(raw: &[u8], offset: usize) -> u32 {
    u32::from_ne_bytes(raw[offset..offset + 4].try_into().unwrap())
}

fn read_i32(raw: &[u8], offset: usize) -> i32 {
    i32::from_ne_bytes(raw[offset..offset + 4].try_into().unwrap())
}

fn read_u64(raw: &[u8], offset: usize) -> u64 {
    u64::from_ne_bytes(raw[offset..offset + 8].try_into().unwrap())
}

fn read_i64(raw: &[u8], offset: usize) -> i64 {
    i64::from_ne_bytes(raw[offset..offset + 8].try_into().unwrap())
}

fn read_f32(raw: &[u8], offset: usize) -> f64 {
    f32::from_ne_bytes(raw[offset..offset + 4].try_into().unwrap()) as f64
}

#[pyfunction]
pub(crate) fn decode_sdl3_event(raw: &Bound<'_, PyBytes>) -> PyResult<DecodedEvent> {
    let raw = raw.as_bytes();
    if raw.len() < 128 {
        return Err(PyValueError::new_err("SDL event buffer must be 128 bytes."));
    }

    let kind = read_u32(raw, 0);
    let timestamp = read_u64(raw, 8);
    let mut window = (0, 0, 0);
    let mut pointer: PointerData = (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0, 0, 0, 0, 0);

    let tag = match kind {
        SDL_EVENT_WINDOW_CLOSE_REQUESTED => 1,
        SDL_EVENT_WINDOW_EXPOSED => 2,
        SDL_EVENT_WINDOW_RESIZED => 3,
        SDL_EVENT_WINDOW_PIXEL_SIZE_CHANGED => 4,
        SDL_EVENT_WINDOW_MINIMIZED => 5,
        SDL_EVENT_WINDOW_MAXIMIZED => 6,
        SDL_EVENT_WINDOW_RESTORED => 7,
        SDL_EVENT_WINDOW_DISPLAY_CHANGED => 8,
        SDL_EVENT_WINDOW_DISPLAY_SCALE_CHANGED => 9,
        SDL_EVENT_WINDOW_SAFE_AREA_CHANGED => 10,
        SDL_EVENT_WINDOW_FOCUS_GAINED => 11,
        SDL_EVENT_WINDOW_FOCUS_LOST => 12,
        SDL_EVENT_QUIT => 21,
        SDL_EVENT_KEY_DOWN => 22,
        SDL_EVENT_KEY_UP => 23,
        SDL_EVENT_MOUSE_MOTION => 13,
        SDL_EVENT_MOUSE_BUTTON_DOWN => 14,
        SDL_EVENT_MOUSE_BUTTON_UP => 15,
        SDL_EVENT_FINGER_DOWN => 16,
        SDL_EVENT_FINGER_UP => 17,
        SDL_EVENT_FINGER_MOTION => 18,
        SDL_EVENT_FINGER_CANCELED => 19,
        SDL_EVENT_MOUSE_WHEEL => 20,
        _ => {
            if kind == 0x302 || kind == 0x303 {
                return Ok(None);
            }
            24
        }
    };
    let mut key: KeyData = (0, 0, 0, false);

    if tag <= 12 {
        window.0 = read_u32(raw, 16);
        if tag == 3 || tag == 4 || tag == 8 {
            window.1 = read_i32(raw, 20);
            window.2 = read_i32(raw, 24);
        }
    } else if (13..=20).contains(&tag) {
        let touch = (16..=19).contains(&tag);
        match tag {
            13 => {
                window.0 = read_u32(raw, 16);
                pointer.0 = read_f32(raw, 28);
                pointer.1 = read_f32(raw, 32);
                pointer.2 = read_f32(raw, 36);
                pointer.3 = read_f32(raw, 40);
                pointer.6 = read_u32(raw, 20) as i64;
                pointer.8 = read_u32(raw, 24);
            }
            14 | 15 => {
                window.0 = read_u32(raw, 16);
                pointer.0 = read_f32(raw, 28);
                pointer.1 = read_f32(raw, 32);
                pointer.6 = read_u32(raw, 20) as i64;
                pointer.7 = raw[24];
                pointer.9 = raw[26];
            }
            16..=19 => {
                window.0 = read_u32(raw, 52);
                pointer.0 = read_f32(raw, 32);
                pointer.1 = read_f32(raw, 36);
                pointer.2 = read_f32(raw, 40);
                pointer.3 = read_f32(raw, 44);
                pointer.6 = read_i64(raw, 24);
                pointer.7 = u8::from(tag == 16);
                pointer.10 = 1;
            }
            20 => {
                window.0 = read_u32(raw, 16);
                let direction = read_u32(raw, 32);
                let sign = if direction == 1 { -1.0 } else { 1.0 };
                pointer.0 = read_f32(raw, 36);
                pointer.1 = read_f32(raw, 40);
                pointer.4 = read_f32(raw, 24) * sign;
                pointer.5 = read_f32(raw, 28) * sign;
                pointer.6 = read_u32(raw, 20) as i64;
            }
            _ => unreachable!("supported pointer event tag"),
        }
        if !touch {
            pointer.10 = 0;
        }
    } else if tag == 22 || tag == 23 {
        key = (
            read_u32(raw, 28),
            read_i32(raw, 24),
            u16::from_ne_bytes(raw[32..34].try_into().unwrap()),
            raw[37] != 0,
        );
    }

    Ok(Some((tag, kind, timestamp, window, pointer, key)))
}
