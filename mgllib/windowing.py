"""Windowing backend selection: EGL (Wayland), GLX (X11/XWayland) or WGL (Windows).

PYVR_WINDOWING=auto|egl|glx forces a mode when auto-detection is wrong;
auto mirrors GLFW's platform choice. Import before OpenGL/glfw: this
aligns PYOPENGL_PLATFORM and pins GLFW's bundled X11 build for GLX mode
(a system libglfw can otherwise win glfw's version search and pick the
Wayland backend).
"""

import os
import sys

ENV_VAR = "PYVR_WINDOWING"
_MODES = ("auto", "egl", "glx")
_IS_WINDOWS = sys.platform == "win32"


def _glfw_is_wayland() -> bool:
    """True if glfw will load its Wayland build (mirrors glfw/library.py)."""
    lib = os.environ.get("PYGLFW_LIBRARY", "")
    if lib:
        return "wayland" in os.path.normpath(lib).lower().split(os.sep)
    variant = os.environ.get("PYGLFW_LIBRARY_VARIANT", "").lower()
    if variant in ("wayland", "x11"):
        return variant == "wayland"
    return os.environ.get("XDG_SESSION_TYPE", "") == "wayland"


def _package_glfw_lib(variant: str):
    """Absolute path to glfw's bundled <variant> build, if present."""
    import importlib.util
    try:
        spec = importlib.util.find_spec("glfw")
    except (ImportError, ValueError):
        return None
    if not spec or not spec.origin:
        return None
    path = os.path.join(os.path.dirname(spec.origin), variant, "libglfw.so")
    return path if os.path.exists(path) else None


def _resolve():
    raw = os.environ.get(ENV_VAR, "").strip().lower()
    if raw:
        if raw not in _MODES:
            raise RuntimeError(f"{ENV_VAR}={raw!r} invalid; expected one of: {', '.join(_MODES)}")
        if raw != "auto":
            return raw.upper(), True
    if _IS_WINDOWS:
        return "WGL", False
    if not sys.platform.startswith("linux"):
        raise NotImplementedError(f"no OpenGL windowing support for {sys.platform!r} (Linux or Windows only)")
    return ("EGL" if _glfw_is_wayland() else "GLX"), False


INTERFACE, FORCED = _resolve()

if not _IS_WINDOWS:
    os.environ["PYOPENGL_PLATFORM"] = "egl" if INTERFACE == "EGL" else "glx"
    if INTERFACE == "GLX" and not os.environ.get("PYGLFW_LIBRARY") and _glfw_is_wayland():
        lib = _package_glfw_lib("x11")
        if lib:
            os.environ["PYGLFW_LIBRARY"] = lib
        else:
            os.environ.setdefault("PYGLFW_LIBRARY_VARIANT", "x11")


def info_string() -> str:
    """One-line backend report (HUD overlay)."""
    if INTERFACE == "WGL":
        server = "Windows"
    else:
        wayland = bool(os.environ.get("WAYLAND_DISPLAY"))
        x11 = bool(os.environ.get("DISPLAY"))
        if INTERFACE == "EGL":
            server = "Wayland" if wayland else ("XWayland" if x11 else "X11")
        else:
            server = "XWayland" if (wayland and x11) else "X11"
    return f"GL: {INTERFACE} / {server} ({'forced' if FORCED else 'auto'})"