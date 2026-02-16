"""
WebGL Spoofer — Proxy-based WebGL parameter interception.

Spoofs UNMASKED_VENDOR_WEBGL and UNMASKED_RENDERER_WEBGL using Proxy objects
that preserve native toString behavior to pass BotGuard checks.
"""

import random
from typing import Dict, Any
from ...utils.logger import get_logger

logger = get_logger('spoofers.webgl')


class WebGLSpoofer:
    """Generates WebGL-specific spoofing scripts using platform-consistent data."""

    # Platform-specific GPU configs from real-world data
    GPU_CONFIGS = {
        "Win32": [
            {"vendor": "Google Inc. (NVIDIA)", "renderer": "ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 Direct3D11 vs_5_0 ps_5_0, D3D11)"},
            {"vendor": "Google Inc. (NVIDIA)", "renderer": "ANGLE (NVIDIA, NVIDIA GeForce RTX 3080 Direct3D11 vs_5_0 ps_5_0, D3D11)"},
            {"vendor": "Google Inc. (NVIDIA)", "renderer": "ANGLE (NVIDIA, NVIDIA GeForce GTX 1650 Direct3D11 vs_5_0 ps_5_0, D3D11)"},
            {"vendor": "Google Inc. (NVIDIA)", "renderer": "ANGLE (NVIDIA, NVIDIA GeForce GTX 1660 Ti Direct3D11 vs_5_0 ps_5_0, D3D11)"},
            {"vendor": "Google Inc. (AMD)", "renderer": "ANGLE (AMD, AMD Radeon RX 580 Direct3D11 vs_5_0 ps_5_0, D3D11)"},
            {"vendor": "Google Inc. (AMD)", "renderer": "ANGLE (AMD, AMD Radeon RX 6700 XT Direct3D11 vs_5_0 ps_5_0, D3D11)"},
            {"vendor": "Google Inc. (Intel)", "renderer": "ANGLE (Intel, Intel(R) UHD Graphics 630 Direct3D11 vs_5_0 ps_5_0, D3D11)"},
            {"vendor": "Google Inc. (Intel)", "renderer": "ANGLE (Intel, Intel(R) UHD Graphics 770 Direct3D11 vs_5_0 ps_5_0, D3D11)"},
        ],
        "MacIntel": [
            {"vendor": "Google Inc. (Apple)", "renderer": "ANGLE (Apple, Apple M1, OpenGL 4.1)"},
            {"vendor": "Google Inc. (Apple)", "renderer": "ANGLE (Apple, Apple M2, OpenGL 4.1)"},
            {"vendor": "Google Inc. (Apple)", "renderer": "ANGLE (Apple, Apple M1 Pro, OpenGL 4.1)"},
            {"vendor": "Google Inc. (AMD)", "renderer": "ANGLE (AMD, AMD Radeon Pro 5500M, OpenGL 4.1)"},
        ],
        "Linux x86_64": [
            {"vendor": "Google Inc. (NVIDIA)", "renderer": "ANGLE (NVIDIA, NVIDIA GeForce RTX 3060, OpenGL 4.5)"},
            {"vendor": "Google Inc. (AMD)", "renderer": "ANGLE (AMD, AMD Radeon RX 580, OpenGL 4.6)"},
            {"vendor": "Mesa/X.org", "renderer": "Mesa Intel(R) UHD Graphics 630 (CFL GT2)"},
        ],
    }

    # WebGL parameters that must be consistent
    WEBGL_PARAMS = {
        0x9245: 'vendor',      # UNMASKED_VENDOR_WEBGL  
        0x9246: 'renderer',    # UNMASKED_RENDERER_WEBGL
        0x1F01: 'gl_version',  # VERSION
        0x8B8C: 'shading',     # SHADING_LANGUAGE_VERSION
    }

    @classmethod
    def get_config_for_platform(cls, platform: str) -> dict:
        """Get a random GPU config that matches the platform."""
        configs = cls.GPU_CONFIGS.get(platform, cls.GPU_CONFIGS["Win32"])
        config = random.choice(configs)
        config['gl_version'] = 'WebGL 2.0 (OpenGL ES 3.0 Chromium)'
        config['shading'] = 'WebGL GLSL ES 3.00 (OpenGL ES GLSL ES 3.0 Chromium)'
        return config

    @classmethod
    def generate_script(cls, config: dict) -> str:
        """Generate the Proxy-based WebGL spoofing script."""
        return f"""
        (function() {{
            const _overrides = {{
                0x9245: '{config["vendor"]}',
                0x9246: '{config["renderer"]}',
                0x1F01: '{config.get("gl_version", "WebGL 2.0 (OpenGL ES 3.0 Chromium)")}',
                0x8B8C: '{config.get("shading", "WebGL GLSL ES 3.00 (OpenGL ES GLSL ES 3.0 Chromium)")}'
            }};

            function patchContext(proto) {{
                if (!proto || !proto.getParameter) return;
                const _orig = proto.getParameter;
                const handler = {{
                    apply: function(target, thisArg, args) {{
                        const param = args[0];
                        if (param in _overrides) return _overrides[param];
                        
                        // Also intercept the debug extension
                        const ext = thisArg.getExtension && thisArg.getExtension('WEBGL_debug_renderer_info');
                        if (ext) {{
                            if (param === ext.UNMASKED_VENDOR_WEBGL) return _overrides[0x9245];
                            if (param === ext.UNMASKED_RENDERER_WEBGL) return _overrides[0x9246];
                        }}
                        
                        return Reflect.apply(target, thisArg, args);
                    }}
                }};
                proto.getParameter = new Proxy(_orig, handler);
                // Preserve native toString
                Object.defineProperty(proto.getParameter, 'toString', {{
                    value: function() {{ return 'function getParameter() {{ [native code] }}'; }},
                    writable: false, configurable: false
                }});
                Object.defineProperty(proto.getParameter, 'name', {{
                    value: 'getParameter', writable: false
                }});
            }}

            patchContext(WebGLRenderingContext.prototype);
            if (typeof WebGL2RenderingContext !== 'undefined') {{
                patchContext(WebGL2RenderingContext.prototype);
            }}
        }})();
        """
