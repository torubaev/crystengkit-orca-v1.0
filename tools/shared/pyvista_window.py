"""Cross-platform window handling shared by PyVista-based tools."""

from __future__ import annotations

import os
import threading
import time
from typing import Any


def save_pyvista_screenshot(plotter: Any, path: str, background: str, **kwargs: Any) -> Any:
    """Save an opaque screenshot that preserves the selected scene background."""
    try:
        return plotter.screenshot(path, transparent_background=False, **kwargs)
    except TypeError:
        # Compatibility with older PyVista versions that do not expose the
        # transparent_background keyword.
        return plotter.screenshot(path, **kwargs)


def copy_pyvista_screenshot_to_clipboard(plotter: Any) -> None:
    """Copy the current PyVista render window to the Windows image clipboard."""
    if os.name != "nt":
        raise RuntimeError("Copy image is currently available on Windows only.")
    try:
        import ctypes
        import io
        from PIL import Image
    except Exception as exc:
        raise RuntimeError("Copy image requires Pillow on Windows.") from exc

    rgb_image = plotter.screenshot(return_img=True, window_size=plotter.window_size, scale=1)
    output = io.BytesIO()
    Image.fromarray(rgb_image).convert("RGB").save(output, "BMP")
    data = output.getvalue()[14:]
    output.close()

    kernel32 = ctypes.windll.kernel32
    user32 = ctypes.windll.user32
    kernel32.GlobalAlloc.argtypes = (ctypes.c_uint, ctypes.c_size_t)
    kernel32.GlobalAlloc.restype = ctypes.c_void_p
    kernel32.GlobalLock.argtypes = (ctypes.c_void_p,)
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = (ctypes.c_void_p,)
    kernel32.GlobalFree.argtypes = (ctypes.c_void_p,)
    user32.OpenClipboard.argtypes = (ctypes.c_void_p,)
    user32.SetClipboardData.argtypes = (ctypes.c_uint, ctypes.c_void_p)
    user32.SetClipboardData.restype = ctypes.c_void_p
    handle = kernel32.GlobalAlloc(0x0002, len(data))  # GMEM_MOVEABLE
    if not handle:
        raise RuntimeError("Windows could not allocate clipboard memory.")
    pointer = kernel32.GlobalLock(handle)
    if not pointer:
        kernel32.GlobalFree(handle)
        raise RuntimeError("Windows could not lock clipboard memory.")
    ctypes.memmove(pointer, data, len(data))
    kernel32.GlobalUnlock(handle)
    if not user32.OpenClipboard(None):
        kernel32.GlobalFree(handle)
        raise RuntimeError("The Windows clipboard is busy. Try Copy image again.")
    try:
        user32.EmptyClipboard()
        if not user32.SetClipboardData(8, handle):  # CF_DIB
            kernel32.GlobalFree(handle)
            handle = None
            raise RuntimeError("Windows could not place the image on the clipboard.")
        handle = None  # Clipboard now owns the allocation.
    finally:
        user32.CloseClipboard()
        if handle:
            kernel32.GlobalFree(handle)


def bring_pyvista_window_to_front(plotter: Any, delay_s: float = 0.25) -> None:
    """Best-effort foreground activation for a PyVista render window."""

    def worker() -> None:
        try:
            if delay_s > 0:
                time.sleep(delay_s)
            render_window = getattr(plotter, "ren_win", None) or getattr(plotter, "render_window", None)
            if render_window is None:
                return
            handle = None
            for attr in ("GetGenericWindowId", "GetWindowId"):
                getter = getattr(render_window, attr, None)
                if callable(getter):
                    handle = getter()
                    if handle:
                        break
            if not handle or os.name != "nt":
                return
            hwnd = int(handle)
            import ctypes

            user32 = ctypes.windll.user32
            flags = 0x0001 | 0x0002 | 0x0040
            user32.ShowWindow(hwnd, 5)
            user32.SetWindowPos(hwnd, -1, 0, 0, 0, 0, flags)
            user32.SetWindowPos(hwnd, -2, 0, 0, 0, 0, flags)
            user32.SetForegroundWindow(hwnd)
        except Exception:
            pass

    threading.Thread(target=worker, daemon=True).start()
