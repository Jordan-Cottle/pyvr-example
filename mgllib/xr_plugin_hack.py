"""Quest colour-space fix: force the swapchain color format to SRGB8_ALPHA8.

Windowing/binding construction moved to mgllib.glfw_context (pyopenxr now
ships EGL natively); the matching GL_FRAMEBUFFER_SRGB disable lives there.
https://communityforums.atmeta.com/t5/OpenXR-Development/sRGB-RGB-giving-washed-out-bright-image/td-p/957475
"""

from OpenGL import GL

from .const import FORCE_SRGB


def hack_pyopenxr():
    """Install the Quest sRGB swapchain-format fix onto OpenGLGraphics."""
    from xr.utils.gl import OpenGLGraphics

    if not FORCE_SRGB:
        return

    @staticmethod
    def select_color_swapchain_format(runtime_formats):
        # Force SRGB8_ALPHA8 along with disabling GL_FRAMEBUFFER_SRGB to
        # correct color on Quest. This format is not listed in the runtime's
        # "supported formats" even though it functions fine when used, which
        # is why it must be forced.
        return GL.GL_SRGB8_ALPHA8

    OpenGLGraphics.select_color_swapchain_format = select_color_swapchain_format