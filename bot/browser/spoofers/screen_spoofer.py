"""
Screen Spoofer — Resolution, color depth, and pixel ratio spoofing.

Ensures screen properties have realistic taskbar offsets and match
platform-specific resolutions from real usage data.
"""

import random
from typing import Dict, Any, Tuple
from ...utils.logger import get_logger

logger = get_logger('spoofers.screen')


class ScreenSpoofer:
    """Generates platform-consistent screen property overrides."""

    # Pixel ratios seen on real devices (weighted)
    PIXEL_RATIOS = {
        "Win32": [(1.0, 40), (1.25, 25), (1.5, 20), (2.0, 10), (1.75, 5)],
        "MacIntel": [(2.0, 80), (1.0, 15), (1.5, 5)],
        "Linux x86_64": [(1.0, 60), (2.0, 25), (1.5, 15)],
    }

    @classmethod
    def generate_script(cls, fingerprint: dict) -> str:
        """Generate screen property spoofing script."""
        screen = fingerprint.get('screen', {})
        width = screen.get('width', 1920)
        height = screen.get('height', 1080)
        avail_width = screen.get('availWidth', width)
        avail_height = screen.get('availHeight', height - 40)
        color_depth = screen.get('colorDepth', 24)
        pixel_depth = screen.get('pixelDepth', color_depth)

        platform = fingerprint.get('platform', 'Win32')
        ratios = cls.PIXEL_RATIOS.get(platform, cls.PIXEL_RATIOS["Win32"])
        values, weights = zip(*ratios)
        pixel_ratio = random.choices(values, weights=weights, k=1)[0]

        return f"""
        (function() {{
            // Screen properties
            const screenOverrides = {{
                width: {width},
                height: {height},
                availWidth: {avail_width},
                availHeight: {avail_height},
                colorDepth: {color_depth},
                pixelDepth: {pixel_depth}
            }};

            for (const [key, value] of Object.entries(screenOverrides)) {{
                try {{
                    Object.defineProperty(window.screen, key, {{
                        get: () => value, configurable: true
                    }});
                }} catch(e) {{}}
            }}

            // Pixel ratio
            Object.defineProperty(window, 'devicePixelRatio', {{
                get: () => {pixel_ratio}, configurable: true
            }});

            // Window dimensions (must match screen for maximized windows)
            Object.defineProperty(window, 'outerWidth', {{
                get: () => {width}, configurable: true
            }});
            Object.defineProperty(window, 'outerHeight', {{
                get: () => {height}, configurable: true
            }});

            // Inner dimensions should be slightly less (chrome UI)
            const chromeHeight = {random.randint(70, 130)};
            Object.defineProperty(window, 'innerHeight', {{
                get: () => {avail_height} - chromeHeight, configurable: true
            }});
            Object.defineProperty(window, 'innerWidth', {{
                get: () => {width}, configurable: true
            }});
        }})();
        """

    @classmethod
    def get_realistic_taskbar_height(cls, platform: str) -> int:
        """Return a realistic taskbar height for the platform."""
        if platform == "Win32":
            return random.choice([30, 40, 48])  # Windows 10/11 taskbar
        elif platform == "MacIntel":
            return random.choice([22, 25, 37])  # macOS menu bar + dock
        elif platform == "Linux x86_64":
            return random.choice([24, 28, 36, 48])  # GNOME/KDE panel
        return 40
