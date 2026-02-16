"""
Font Spoofer — Control font enumeration to match platform defaults.

Font detection works by measuring invisible text rendered with different fonts.
We control this by slightly varying the measurements per-session while keeping
the font list consistent with the platform.
"""

import random
from typing import List
from ...utils.logger import get_logger

logger = get_logger('spoofers.font')


class FontSpoofer:
    """Generates platform-specific font enumeration scripts."""

    # Fonts that exist on real installations (by platform)
    PLATFORM_FONTS = {
        "Win32": [
            "Arial", "Calibri", "Cambria", "Candara", "Comic Sans MS",
            "Consolas", "Constantia", "Corbel", "Courier New", "Georgia",
            "Impact", "Lucida Console", "Lucida Sans Unicode", "Microsoft Sans Serif",
            "Palatino Linotype", "Segoe Print", "Segoe Script", "Segoe UI",
            "Tahoma", "Times New Roman", "Trebuchet MS", "Verdana",
        ],
        "MacIntel": [
            "Arial", "Avenir", "Avenir Next", "Comic Sans MS", "Courier New",
            "Futura", "Geneva", "Georgia", "Gill Sans", "Helvetica",
            "Helvetica Neue", "Impact", "Lucida Grande", "Marker Felt",
            "Menlo", "Monaco", "Optima", "Palatino", "SF Pro Display",
            "SF Pro Text", "Times New Roman", "Trebuchet MS", "Verdana",
        ],
        "Linux x86_64": [
            "Arial", "Cantarell", "Comic Sans MS", "Courier New",
            "DejaVu Sans", "DejaVu Sans Mono", "DejaVu Serif",
            "Droid Sans", "FreeSans", "Georgia", "Impact",
            "Liberation Mono", "Liberation Sans", "Liberation Serif",
            "Noto Sans", "Noto Serif", "Times New Roman", "Ubuntu",
            "Ubuntu Mono", "Verdana",
        ],
    }

    @classmethod
    def get_fonts_for_platform(cls, platform: str) -> List[str]:
        """Get appropriate font list for a platform."""
        fonts = cls.PLATFORM_FONTS.get(platform, cls.PLATFORM_FONTS["Win32"])
        # Slightly vary the list (some apps install extra fonts)
        base = fonts[:random.randint(12, len(fonts))]
        return base

    @classmethod
    def generate_script(cls, platform: str, seed: float = None) -> str:
        """
        Generate font detection control script.
        
        Uses deterministic measurement offsets so the font fingerprint
        is unique per session but stable within a session.
        """
        if seed is None:
            seed = random.random()

        return f"""
        (function() {{
            const SEED = {seed};
            
            // Deterministic hash
            function hashSeed(str) {{
                let h = SEED * 9999;
                for (let i = 0; i < str.length; i++) {{
                    h = ((h << 5) - h) + str.charCodeAt(i);
                    h |= 0;
                }}
                return Math.abs(h) % 3;  // Returns 0, 1, or 2
            }}
            
            // Patch offsetWidth and offsetHeight for font detection elements
            const origWidth = Object.getOwnPropertyDescriptor(HTMLElement.prototype, 'offsetWidth');
            const origHeight = Object.getOwnPropertyDescriptor(HTMLElement.prototype, 'offsetHeight');
            
            if (origWidth && origWidth.get) {{
                Object.defineProperty(HTMLElement.prototype, 'offsetWidth', {{
                    get: function() {{
                        const val = origWidth.get.call(this);
                        // Only modify when used for font detection (invisible elements)
                        if (this.style && this.style.position === 'absolute' 
                            && this.style.left === '-9999px') {{
                            const font = this.style.fontFamily || '';
                            return val + hashSeed(font);
                        }}
                        return val;
                    }},
                    configurable: true
                }});
            }}
            
            if (origHeight && origHeight.get) {{
                Object.defineProperty(HTMLElement.prototype, 'offsetHeight', {{
                    get: function() {{
                        const val = origHeight.get.call(this);
                        if (this.style && this.style.position === 'absolute' 
                            && this.style.left === '-9999px') {{
                            const font = this.style.fontFamily || '';
                            return val + hashSeed(font);
                        }}
                        return val;
                    }},
                    configurable: true
                }});
            }}
        }})();
        """
