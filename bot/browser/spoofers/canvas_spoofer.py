"""
Canvas Spoofer — Session-stable canvas fingerprint noise injection.

Adds deterministic noise to canvas readback operations.
Key: noise is based on a seed so it's consistent within a session but
unique across sessions (exactly what a real browser does).
"""

import random
from typing import Dict, Any
from ...utils.logger import get_logger

logger = get_logger('spoofers.canvas')


class CanvasSpoofer:
    """Injects deterministic noise into canvas operations."""

    @classmethod
    def generate_script(cls, seed: float = None) -> str:
        """
        Generate canvas spoofing script with deterministic noise.
        
        Args:
            seed: Noise seed, 0.0-1.0. Same seed = same fingerprint.
        """
        if seed is None:
            seed = random.random()

        return f"""
        (function() {{
            const SEED = {seed};
            
            // Deterministic PRNG (mulberry32) for consistent noise
            function mulberry32(a) {{
                return function() {{
                    a |= 0; a = a + 0x6D2B79F5 | 0;
                    var t = Math.imul(a ^ a >>> 15, 1 | a);
                    t ^= t + Math.imul(t ^ t >>> 7, 61 | t);
                    return ((t ^ t >>> 14) >>> 0) / 4294967296;
                }};
            }}
            
            const rng = mulberry32(Math.floor(SEED * 0xFFFFFFFF));
            
            // Patch toDataURL on HTMLCanvasElement
            const _origToDataURL = HTMLCanvasElement.prototype.toDataURL;
            HTMLCanvasElement.prototype.toDataURL = function() {{
                const ctx = this.getContext('2d');
                if (ctx) {{
                    const imageData = ctx.getImageData(0, 0, this.width, this.height);
                    for (let i = 0; i < imageData.data.length; i += 4) {{
                        // Tiny noise: ±1 on R channel only, deterministic
                        imageData.data[i] = imageData.data[i] + (rng() > 0.5 ? 1 : -1);
                    }}
                    ctx.putImageData(imageData, 0, 0);
                }}
                return _origToDataURL.apply(this, arguments);
            }};
            // Preserve toString
            Object.defineProperty(HTMLCanvasElement.prototype.toDataURL, 'toString', {{
                value: function() {{ return 'function toDataURL() {{ [native code] }}'; }}
            }});
            
            // Patch toBlob
            const _origToBlob = HTMLCanvasElement.prototype.toBlob;
            if (_origToBlob) {{
                HTMLCanvasElement.prototype.toBlob = function(callback) {{
                    const ctx = this.getContext('2d');
                    if (ctx) {{
                        const imageData = ctx.getImageData(0, 0, this.width, this.height);
                        for (let i = 0; i < imageData.data.length; i += 4) {{
                            imageData.data[i] = imageData.data[i] + (rng() > 0.5 ? 1 : -1);
                        }}
                        ctx.putImageData(imageData, 0, 0);
                    }}
                    return _origToBlob.apply(this, arguments);
                }};
            }}
            
            // Patch getImageData
            const _origGetImageData = CanvasRenderingContext2D.prototype.getImageData;
            CanvasRenderingContext2D.prototype.getImageData = function() {{
                const result = _origGetImageData.apply(this, arguments);
                for (let i = 0; i < result.data.length; i += 4) {{
                    result.data[i] = result.data[i] + (rng() > 0.5 ? 1 : -1);
                }}
                return result;
            }};
        }})();
        """
