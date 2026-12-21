"""Origin-local storage with a serialized read-modify-write operation."""


def read(key):
    from js import localStorage
    return localStorage.getItem(key)


async def update(key, merge):
    from js import localStorage, navigator
    from pyodide.ffi import create_proxy

    if not getattr(navigator, "locks", None):
        raise RuntimeError("Saving requires browser Web Locks. Use HTTPS or localhost.")
    result = error = None

    def write(_lock):
        nonlocal result, error
        try:
            result = merge()
            localStorage.setItem(key, result.encode())
        except Exception as exc:
            error = exc

    callback = create_proxy(write)
    try:
        await navigator.locks.request(key, callback)
    finally:
        callback.destroy()
    if error is not None:
        raise error
    return result
