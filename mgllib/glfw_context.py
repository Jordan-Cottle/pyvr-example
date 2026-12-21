"""GLFW window + context provider for pyopenxr's ContextObject.

GLX mode exposes nothing (the built-in GLXGraphicsBinding reads the current
handles); EGL mode exposes typed .display/.context/.config for the built-in
EGLGraphicsBinding - glfw returns plain ints, but pyopenxr's binding fields
are typed pointer classes that reject them.
"""

import sys
from ctypes import byref, c_void_p, cast

import xr
from xr.utils import GraphicsContextProvider

from . import windowing  # must precede glfw: aligns PYOPENGL_PLATFORM / GLFW library

import glfw


def _typed_egl_handle(name, value):
    """Cast a raw EGL handle to the binding struct's typed pointer class."""
    raw = value.value if isinstance(value, c_void_p) else int(value)
    field_type = dict(type(xr.GraphicsBindingEGLMNDX())._fields_)[name]
    return cast(c_void_p(raw), field_type)


class GlfwContextProvider(GraphicsContextProvider):
    def __init__(self, size=(640, 480), title='VR Test', egl=None):
        if egl is None:
            egl = windowing.INTERFACE == 'EGL'
        self.egl = egl
        if not glfw.init():
            raise RuntimeError('GLFW initialization failed')
        glfw.window_hint(glfw.DOUBLEBUFFER, False)
        glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 4)
        glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 5)
        glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
        if egl:
            glfw.window_hint(glfw.CONTEXT_CREATION_API, glfw.EGL_CONTEXT_API)
        self.window = glfw.create_window(size[0], size[1], title, None, None)
        if self.window is None:
            raise RuntimeError('Failed to create GLFW window')
        glfw.make_context_current(self.window)
        glfw.swap_interval(0)  # vsync would fight the OpenXR frame loop
        # Quest double-applies sRGB to swapchain color; pairs with the forced
        # SRGB8_ALPHA8 format (see xr_plugin_hack).
        # https://communityforums.atmeta.com/t5/OpenXR-Development/sRGB-RGB-giving-washed-out-bright-image/td-p/957475
        from OpenGL import GL
        GL.glDisable(GL.GL_FRAMEBUFFER_SRGB)
        if egl:
            self._init_egl_handles()
        elif sys.platform.startswith('linux'):
            self._check_glx()

    def _init_egl_handles(self):
        """Expose typed EGL handles for pyopenxr's EGLGraphicsBinding."""
        from OpenGL import EGL
        display = glfw.get_egl_display()
        context = glfw.get_egl_context(self.window)
        if not display or not context:
            raise RuntimeError('GLFW returned no EGL display/context')
        config_id = EGL.EGLint()
        EGL.eglQueryContext(display, context, EGL.EGL_CONFIG_ID, byref(config_id))
        num = EGL.EGLint()
        EGL.eglGetConfigs(display, None, 0, byref(num))
        configs = (c_void_p * num.value)()
        EGL.eglGetConfigs(display, configs, num.value, byref(num))
        config = None
        for i in range(num.value):
            got = EGL.EGLint()
            EGL.eglGetConfigAttrib(display, configs[i], EGL.EGL_CONFIG_ID, byref(got))
            if got.value == config_id.value:
                config = configs[i]
                break
        if config is None:
            raise RuntimeError('No matching EGL config found')
        self.display = _typed_egl_handle('display', display)
        self.context = _typed_egl_handle('context', context)
        self.config = _typed_egl_handle('config', config)

    def _check_glx(self):
        from OpenGL import GLX
        if not GLX.glXGetCurrentDisplay():
            raise RuntimeError('No GLX context current: GLX mode needs XWayland '
                               'or a plain X11 session; use PYVR_WINDOWING=egl '
                               'for pure Wayland')

    def make_current(self):
        glfw.make_context_current(self.window)

    def done_current(self):
        glfw.make_context_current(None)

    def destroy(self):
        glfw.destroy_window(self.window)