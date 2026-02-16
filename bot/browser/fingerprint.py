"""
Browser Fingerprint Spoofing - Makes each browser session look unique.
"""

import random
from typing import Dict, Any, Tuple

from ..config import config
from ..utils.logger import get_logger

logger = get_logger('fingerprint')


class FingerprintSpoofer:
    """
    Generates and applies unique, deep browser fingerprints.
    Spoofs hardware, software, and behavioral characteristics to bypass advanced detection.
    """
    
    # Comprehensive WebGL configurations
    WEBGL_CONFIGS = [
        {"vendor": "Intel Inc.", "renderer": "Intel Iris OpenGL Engine", "gl_version": "WebGL 1.0", "shading_language": "WebGL GLSL ES 1.0"},
        {"vendor": "Intel Inc.", "renderer": "Intel(R) UHD Graphics 630", "gl_version": "WebGL 2.0", "shading_language": "WebGL GLSL ES 3.00"},
        {"vendor": "NVIDIA Corporation", "renderer": "NVIDIA GeForce RTX 3060/PCIe/SSE2", "gl_version": "WebGL 2.0", "shading_language": "WebGL GLSL ES 3.00"},
        {"vendor": "NVIDIA Corporation", "renderer": "NVIDIA GeForce GTX 1650/PCIe/SSE2", "gl_version": "WebGL 2.0", "shading_language": "WebGL GLSL ES 3.00"},
        {"vendor": "AMD", "renderer": "AMD Radeon RX 580 Series", "gl_version": "WebGL 2.0", "shading_language": "WebGL GLSL ES 3.00"},
        {"vendor": "Google Inc. (NVIDIA)", "renderer": "ANGLE (NVIDIA, NVIDIA GeForce RTX 3080 Direct3D11 vs_5_0 ps_5_0)", "gl_version": "WebGL 2.0", "shading_language": "WebGL GLSL ES 3.00"},
        {"vendor": "Apple Inc.", "renderer": "Apple M1", "gl_version": "WebGL 2.0", "shading_language": "WebGL GLSL ES 3.00"},
    ]
    
    # Common timezone offsets and names
    TIMEZONES = [
        {'name': 'America/New_York', 'offset': -300},
        {'name': 'America/Chicago', 'offset': -360},
        {'name': 'America/Los_Angeles', 'offset': -480},
        {'name': 'Europe/London', 'offset': 0},
        {'name': 'Europe/Paris', 'offset': 60},
        {'name': 'Asia/Tokyo', 'offset': 540},
        {'name': 'Asia/Dubai', 'offset': 240},
        {'name': 'Asia/Kolkata', 'offset': 330},
    ]
    
    # Common languages
    LANGUAGES = [
        ['en-US', 'en'],
        ['en-GB', 'en'],
        ['en-CA', 'en'],
        ['de-DE', 'de', 'en'],
        ['fr-FR', 'fr', 'en'],
        ['es-ES', 'es', 'en'],
    ]
    
    # Fonts common across platforms
    BASE_FONTS = [
        "Arial", "Verdana", "Times New Roman", "Courier New", "Georgia", 
        "Comic Sans MS", "Trebuchet MS", "Impact", "Lucida Sans Unicode"
    ]

    def __init__(self):
        self.current_fingerprint = None
    
    def generate(self, user_agent: str = None) -> Dict[str, Any]:
        """Generate a deep, realistic fingerprint aligned with UA."""
        resolutions = config.get_parsed_resolutions()
        resolution = random.choice(resolutions)
        tz = random.choice(self.TIMEZONES)
        
        # Determine platform based on UA
        platform = 'Win32'
        if user_agent:
            ua_lower = user_agent.lower()
            if 'macintosh' in ua_lower or 'mac os' in ua_lower:
                platform = 'MacIntel'
            elif 'linux' in ua_lower:
                platform = 'Linux x86_64'
            elif 'iphone' in ua_lower or 'ipad' in ua_lower:
                platform = 'iPhone'
            elif 'android' in ua_lower:
                platform = 'Linux armv8l'
        else:
            platform = random.choice(['Win32', 'MacIntel', 'Linux x86_64'])
        
        # Determine brands for Client Hints based on UA
        brands = [
            {'brand': 'Chromium', 'version': '119'},
            {'brand': 'Google Chrome', 'version': '119'},
            {'brand': 'Not?A_Brand', 'version': '24'}
        ]
        if user_agent:
            if 'Edge' in user_agent or 'Edg' in user_agent:
                brands = [
                    {'brand': 'Chromium', 'version': '119'},
                    {'brand': 'Microsoft Edge', 'version': '119'},
                    {'brand': 'Not?A_Brand', 'version': '24'}
                ]

        fingerprint = {
            'screen': {
                'width': resolution[0],
                'height': resolution[1],
                'availWidth': resolution[0],
                'availHeight': resolution[1] - random.randint(30, 80),
                'colorDepth': 24,
                'pixelDepth': 24,
            },
            'webgl': random.choice(self.WEBGL_CONFIGS),
            'timezone': tz['name'],
            'timezoneOffset': tz['offset'],
            'languages': random.choice(self.LANGUAGES),
            'hardwareConcurrency': random.choice([2, 4, 8, 12, 16]),
            'deviceMemory': random.choice([4, 8, 16, 32]),
            'platform': platform,
            'brands': brands,
            'fonts': random.sample(self.BASE_FONTS, random.randint(5, len(self.BASE_FONTS))),
            'canvas_seed': random.uniform(0, 1),
            'audio_seed': random.uniform(0, 1),
            'battery': {
                'charging': random.choice([True, False]),
                'level': random.uniform(0.1, 1.0),
                'chargingTime': 0 if random.choice([True, False]) else float('inf'),
                'dischargingTime': float('inf')
            }
        }
        
        self.current_fingerprint = fingerprint
        return fingerprint
    
    def get_cdp_scripts(self, fingerprint: Dict[str, Any] = None) -> str:
        """Generate comprehensive injection scripts."""
        fp = fingerprint or self.current_fingerprint or self.generate()
        
        scripts = [
            self._get_navigator_script(fp),
            self._get_screen_script(fp),
            self._get_webgl_script(fp),
            self._get_canvas_script(fp),
            self._get_audio_script(fp),
            self._get_font_script(fp),
            self._get_timezone_script(fp),
            self._get_battery_script(fp),
            self._get_media_script(fp)
        ]
        
        return "\n".join(scripts)

    def _get_navigator_script(self, fp: Dict[str, Any]) -> str:
        return f"""
        (() => {{
            const Navigator = window.navigator;
            const values = {{
                webdriver: undefined,
                languages: {fp['languages']},
                hardwareConcurrency: {fp['hardwareConcurrency']},
                deviceMemory: {fp['deviceMemory']},
                platform: '{fp['platform']}',
                maxTouchPoints: {random.choice([0, 1, 5, 10])},
                pdfViewerEnabled: true,
                doNotTrack: '{random.choice(['1', '0', 'unspecified'])}'
            }};

            for (const [key, value] of Object.entries(values)) {{
                Object.defineProperty(Navigator, key, {{ get: () => value }});
            }}

            // Spoof userAgentData for modern Client Hints
            if (Navigator.userAgentData) {{
                const brands = {fp['brands']};
                Object.defineProperty(Navigator.userAgentData, 'brands', {{ get: () => brands }});
                Object.defineProperty(Navigator.userAgentData, 'mobile', {{ get: () => false }});
            }}
        }})();
        """

    def _get_screen_script(self, fp: Dict[str, Any]) -> str:
        return f"""
        (() => {{
            const screenProps = {{
                width: {fp['screen']['width']},
                height: {fp['screen']['height']},
                availWidth: {fp['screen']['availWidth']},
                availHeight: {fp['screen']['availHeight']},
                colorDepth: {fp['screen']['colorDepth']},
                pixelDepth: {fp['screen']['pixelDepth']}
            }};
            for (const [key, value] of Object.entries(screenProps)) {{
                Object.defineProperty(window.screen, key, {{ get: () => value }});
            }}
            window.innerWidth = {fp['screen']['width']};
            window.innerHeight = {fp['screen']['availHeight']};
        }})();
        """

    def _get_webgl_script(self, fp: Dict[str, Any]) -> str:
        return f"""
        (() => {{
            const getParameterProxy = (target, thisArg, args) => {{
                const param = args[0];
                if (param === 37445) return '{fp['webgl']['vendor']}';
                if (param === 37446) return '{fp['webgl']['renderer']}';
                if (param === 7937) return '{fp['webgl']['vendor']}';
                if (param === 7938) return '{fp['webgl']['gl_version']}';
                if (param === 35724) return '{fp['webgl']['shading_language']}';
                return Reflect.apply(target, thisArg, args);
            }};

            const proxyContext = (proto) => {{
                if (!proto) return;
                proto.getParameter = new Proxy(proto.getParameter, {{ apply: getParameterProxy }});
            }};

            proxyContext(WebGLRenderingContext.prototype);
            proxyContext(WebGL2RenderingContext.prototype);
        }})();
        """

    def _get_canvas_script(self, fp: Dict[str, Any]) -> str:
        return f"""
        (() => {{
            const seed = {fp['canvas_seed']};
            const originalGetImageData = CanvasRenderingContext2D.prototype.getImageData;
            
            CanvasRenderingContext2D.prototype.getImageData = function() {{
                const res = originalGetImageData.apply(this, arguments);
                for (let i = 0; i < res.data.length; i += 4) {{
                    res.data[i] += (seed > 0.5 ? 1 : -1);
                }}
                return res;
            }};
        }})();
        """

    def _get_audio_script(self, fp: Dict[str, Any]) -> str:
        return f"""
        (() => {{
            const seed = {fp['audio_seed']};
            const originalGetChannelData = AudioBuffer.prototype.getChannelData;
            AudioBuffer.prototype.getChannelData = function() {{
                const res = originalGetChannelData.apply(this, arguments);
                for (let i = 0; i < res.length; i += 100) {{
                    res[i] += (seed - 0.5) * 1e-7;
                }}
                return res;
            }};
        }})();
        """

    def _get_font_script(self, fp: Dict[str, Any]) -> str:
        # We can't easily change installed fonts, but we can interfere with measurements
        return f"""
        (() => {{
            const originalOffsetWidth = Object.getOwnPropertyDescriptor(HTMLElement.prototype, 'offsetWidth').get;
            Object.defineProperty(HTMLElement.prototype, 'offsetWidth', {{
                get: function() {{
                    const val = originalOffsetWidth.apply(this);
                    if (this.style && this.style.fontFamily) return val + (Math.random() > 0.5 ? 1 : 0);
                    return val;
                }}
            }});
        }})();
        """

    def _get_timezone_script(self, fp: Dict[str, Any]) -> str:
        return f"""
        (() => {{
            const offset = {fp['timezoneOffset']};
            const zone = '{fp['timezone']}';
            Date.prototype.getTimezoneOffset = () => -offset;
            const originalDateTimeFormat = Intl.DateTimeFormat;
            Intl.DateTimeFormat = function(locales, options = {{}}) {{
                options.timeZone = options.timeZone || zone;
                return new originalDateTimeFormat(locales, options);
            }};
        }})();
        """

    def _get_battery_script(self, fp: Dict[str, Any]) -> str:
        return f"""
        (() => {{
            if (navigator.getBattery) {{
                const battery = {fp['battery']};
                navigator.getBattery = () => Promise.resolve({{
                    ...battery,
                    addEventListener: () => {{}}
                }});
            }}
        }})();
        """

    def _get_media_script(self, fp: Dict[str, Any]) -> str:
        return f"""
        (() => {{
            if (navigator.mediaDevices && navigator.mediaDevices.enumerateDevices) {{
                const originalEnumerate = navigator.mediaDevices.enumerateDevices;
                navigator.mediaDevices.enumerateDevices = async () => [
                    {{ kind: 'audioinput', label: 'Default Microphone', deviceId: 'default' }},
                    {{ kind: 'videoinput', label: 'FaceTime HD Camera', deviceId: 'cam1' }},
                    {{ kind: 'audiooutput', label: 'Internal Speakers', deviceId: 'speaker1' }}
                ];
            }}
        }})();
        """

    def get_window_size(self, fingerprint: Dict[str, Any] = None) -> Tuple[int, int]:
        """Get window size matching the fingerprint."""
        fp = fingerprint or self.current_fingerprint or self.generate()
        return (fp['screen']['width'], fp['screen']['height'])

