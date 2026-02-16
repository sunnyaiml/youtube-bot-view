"""Browser spoofer modules for fine-grained fingerprint control."""

from .webgl_spoofer import WebGLSpoofer
from .canvas_spoofer import CanvasSpoofer
from .audio_spoofer import AudioSpoofer
from .navigator_spoofer import NavigatorSpoofer
from .screen_spoofer import ScreenSpoofer
from .font_spoofer import FontSpoofer
from .webrtc_spoofer import WebRTCSpoofer

__all__ = [
    'WebGLSpoofer', 'CanvasSpoofer', 'AudioSpoofer',
    'NavigatorSpoofer', 'ScreenSpoofer', 'FontSpoofer', 'WebRTCSpoofer',
]
