"""
Audio Spoofer — AudioContext fingerprint noise injection.

The AudioContext API produces deterministic frequency-domain fingerprints
based on the hardware audio stack. We inject tiny noise to make each
session's hash unique but stable within the session.
"""

import random
from ...utils.logger import get_logger

logger = get_logger('spoofers.audio')


class AudioSpoofer:
    """Injects deterministic noise into AudioContext operations."""

    @classmethod
    def generate_script(cls, seed: float = None) -> str:
        """Generate audio spoofing script."""
        if seed is None:
            seed = random.random()

        return f"""
        (function() {{
            const SEED = {seed};
            
            // Deterministic noise for consistent fingerprint
            function seededNoise(i) {{
                const x = Math.sin(i * 12.9898 + SEED * 78.233) * 43758.5453;
                return x - Math.floor(x);
            }}
            
            // Patch getChannelData
            const _origGetChannelData = AudioBuffer.prototype.getChannelData;
            AudioBuffer.prototype.getChannelData = function(channel) {{
                const data = _origGetChannelData.call(this, channel);
                for (let i = 0; i < data.length; i += 100) {{
                    data[i] += (seededNoise(i) - 0.5) * 1e-7;
                }}
                return data;
            }};
            Object.defineProperty(AudioBuffer.prototype.getChannelData, 'toString', {{
                value: function() {{ return 'function getChannelData() {{ [native code] }}'; }}
            }});
            
            // Patch copyFromChannel
            const _origCopyFromChannel = AudioBuffer.prototype.copyFromChannel;
            if (_origCopyFromChannel) {{
                AudioBuffer.prototype.copyFromChannel = function(dest, channel, offset) {{
                    _origCopyFromChannel.call(this, dest, channel, offset || 0);
                    for (let i = 0; i < dest.length; i += 100) {{
                        dest[i] += (seededNoise(i + (offset || 0)) - 0.5) * 1e-7;
                    }}
                }};
            }}
            
            // Patch AnalyserNode frequency data
            const _origGetFloatFreq = AnalyserNode.prototype.getFloatFrequencyData;
            if (_origGetFloatFreq) {{
                AnalyserNode.prototype.getFloatFrequencyData = function(array) {{
                    _origGetFloatFreq.call(this, array);
                    for (let i = 0; i < array.length; i += 50) {{
                        array[i] += (seededNoise(i) - 0.5) * 0.01;
                    }}
                }};
            }}
        }})();
        """
