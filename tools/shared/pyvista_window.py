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


def bring_pyvista_window_to_front(
    plotter: Any, delay_s: float = 0.25, *, activate: bool = True,
) -> None:
    """Raise the plotter's Windows render window, optionally giving it focus."""
    if plotter is None or os.name != "nt":
        return

    def raise_window() -> None:
        import ctypes
        import re

        try:
            render_window = getattr(plotter, "ren_win", None) or getattr(plotter, "render_window", None)
            if render_window is None:
                return
            user32 = ctypes.windll.user32
            for name in ("GetGenericWindowId", "GetWindowId"):
                getter = getattr(render_window, name, None)
                handle = getter() if callable(getter) else None
                if isinstance(handle, (str, bytes)):
                    if isinstance(handle, bytes):
                        handle = handle.decode("ascii", errors="replace")
                    match = re.fullmatch(r"_(\w+)_p_void", handle)
                    handle = int(match[1], 16) if match else 0
                if handle and user32.IsWindow(ctypes.c_void_p(int(handle))):
                    break
            else:
                return

            hwnd = ctypes.c_void_p(int(handle))
            flags = 0x0001 | 0x0002 | 0x0010 | 0x0040  # Keep size, position, and focus.
            if activate:
                user32.ShowWindow(hwnd, 5)
                user32.SetWindowPos(hwnd, ctypes.c_void_p(-1), 0, 0, 0, 0, flags)
                user32.SetWindowPos(hwnd, ctypes.c_void_p(-2), 0, 0, 0, 0, flags)
                user32.SetForegroundWindow(hwnd)
            else:
                if user32.IsIconic(hwnd):
                    user32.ShowWindow(hwnd, 4)  # Restore without activation.
                user32.SetWindowPos(hwnd, None, 0, 0, 0, 0, flags)
        except (AttributeError, RuntimeError, TypeError, ValueError, OSError):
            return

    if delay_s <= 0:
        raise_window()
        return

    def worker() -> None:
        time.sleep(delay_s)
        raise_window()

    threading.Thread(target=worker, daemon=True).start()


def bind_pyvista_controls(window: Any, get_plotter: Any) -> None:
    """Raise a live viewer when its Tk control window is clicked or focused."""
    pending = False

    def raise_viewer() -> None:
        nonlocal pending
        pending = False
        if window.winfo_viewable():
            bring_pyvista_window_to_front(get_plotter(), delay_s=0, activate=False)

    def schedule_raise(_event: Any) -> None:
        nonlocal pending
        if not pending:
            pending = True
            window.after_idle(raise_viewer)

    window.bind("<ButtonPress-1>", schedule_raise, add="+")
    window.bind("<FocusIn>", schedule_raise, add="+")
