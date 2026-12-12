//! C ABI for `wasm32-unknown-unknown` (no wasm-bindgen). Strings cross as UTF-8 bytes.
//! A result is one buffer: 4-byte little-endian length, then the bytes. Free it with
//! `dealloc(ptr, 4 + length)`. A null result means the input was not UTF-8.

fn leak(buf: Vec<u8>) -> *mut u8 {
    Box::into_raw(buf.into_boxed_slice()).cast()
}

fn output(s: String) -> *mut u8 {
    let len = u32::try_from(s.len()).expect("result under 4 GiB");
    let mut buf = Vec::with_capacity(4 + s.len());
    buf.extend_from_slice(&len.to_le_bytes());
    buf.extend_from_slice(s.as_bytes());
    leak(buf)
}

/// Reserve `len` bytes for the caller to fill.
#[unsafe(no_mangle)]
pub extern "C" fn alloc(len: usize) -> *mut u8 {
    leak(vec![0; len])
}

/// # Safety
/// `ptr` and `len` must come from one `alloc` call or one result buffer, freed once.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn dealloc(ptr: *mut u8, len: usize) {
    drop(unsafe { Box::from_raw(std::ptr::slice_from_raw_parts_mut(ptr, len)) });
}

unsafe fn run(ptr: *const u8, len: usize, f: impl Fn(&str) -> String) -> *mut u8 {
    let bytes = unsafe { std::slice::from_raw_parts(ptr, len) };
    match std::str::from_utf8(bytes) {
        Ok(text) => output(f(text)),
        Err(_) => std::ptr::null_mut(),
    }
}

/// `json.dumps(analyze(text), indent=2, ensure_ascii=False)`
///
/// # Safety
/// `ptr` must point to `len` readable bytes.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn analyze_json(ptr: *const u8, len: usize) -> *mut u8 {
    unsafe { run(ptr, len, |t| crate::analyze(t).to_json()) }
}

/// `report(analyze(text))`
///
/// # Safety
/// `ptr` must point to `len` readable bytes.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn report_text(ptr: *const u8, len: usize) -> *mut u8 {
    unsafe { run(ptr, len, |t| crate::report(&crate::analyze(t))) }
}
