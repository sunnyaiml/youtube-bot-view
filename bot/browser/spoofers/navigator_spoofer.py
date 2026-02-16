"""
Navigator Spoofer — Comprehensive navigator property override.

Spoofs plugins, mimeTypes, connection info, permissions API, and other
navigator properties that fingerprint scripts check.
"""

import random
import json
from typing import Dict, Any, List
from ...utils.logger import get_logger

logger = get_logger('spoofers.navigator')


class NavigatorSpoofer:
    """Full navigator property spoofing with realistic values."""

    # Chrome default plugins (headless Chrome has 0 — dead giveaway)
    CHROME_PLUGINS = [
        {"name": "Chrome PDF Plugin", "filename": "internal-pdf-viewer",
         "description": "Portable Document Format"},
        {"name": "Chrome PDF Viewer", "filename": "mhjfbmdgcfjbbpaeojofohoefgiehjai",
         "description": ""},
        {"name": "Native Client", "filename": "internal-nacl-plugin",
         "description": ""},
    ]

    # Network connection types (weighted by real-world distribution)
    CONNECTION_TYPES = [
        {"effectiveType": "4g", "downlink": 10.0, "rtt": 50, "weight": 60},
        {"effectiveType": "4g", "downlink": 5.0, "rtt": 100, "weight": 20},
        {"effectiveType": "3g", "downlink": 1.5, "rtt": 300, "weight": 10},
        {"effectiveType": "4g", "downlink": 15.0, "rtt": 30, "weight": 10},
    ]

    @classmethod
    def generate_script(cls, fingerprint: dict) -> str:
        """Generate navigator spoofing script."""
        platform = fingerprint.get('platform', 'Win32')
        languages = fingerprint.get('languages', ['en-US', 'en'])
        cores = fingerprint.get('hardwareConcurrency', 8)
        memory = fingerprint.get('deviceMemory', 8)
        brands = fingerprint.get('brands', [
            {'brand': 'Chromium', 'version': '119'},
            {'brand': 'Google Chrome', 'version': '119'},
            {'brand': 'Not?A_Brand', 'version': '24'}
        ])

        # Select connection type based on weights
        conn_weights = [c['weight'] for c in cls.CONNECTION_TYPES]
        conn = random.choices(cls.CONNECTION_TYPES, weights=conn_weights, k=1)[0]

        dnt = random.choice(['1', 'null', 'unspecified'])
        max_touch = 0 if platform in ('Win32', 'MacIntel', 'Linux x86_64') else random.choice([1, 5, 10])

        return f"""
        (function() {{
            // Core navigator properties
            const navOverrides = {{
                'webdriver': undefined,
                'languages': {json.dumps(languages)},
                'hardwareConcurrency': {cores},
                'deviceMemory': {memory},
                'platform': '{platform}',
                'maxTouchPoints': {max_touch},
                'pdfViewerEnabled': true,
                'doNotTrack': {f"'{dnt}'" if dnt != 'null' else 'null'},
                'cookieEnabled': true,
                'onLine': true,
                'vendor': 'Google Inc.',
                'vendorSub': ''
            }};

            for (const [key, value] of Object.entries(navOverrides)) {{
                try {{
                    Object.defineProperty(navigator, key, {{
                        get: () => value, configurable: true
                    }});
                }} catch(e) {{}}
            }}

            // Plugins (critical — 0 plugins = headless flag)
            const pluginData = {json.dumps(cls.CHROME_PLUGINS)};
            const pluginArray = pluginData.map(p => ({{
                name: p.name,
                filename: p.filename,
                description: p.description,
                length: 1,
                item: function(i) {{ return null; }},
                namedItem: function(n) {{ return null; }}
            }}));
            pluginArray.item = function(i) {{ return pluginArray[i]; }};
            pluginArray.namedItem = function(n) {{
                return pluginArray.find(p => p.name === n) || null;
            }};
            pluginArray.refresh = function() {{}};
            Object.defineProperty(navigator, 'plugins', {{
                get: () => pluginArray, configurable: true
            }});

            // MimeTypes
            const mimeTypes = [
                {{ type: 'application/pdf', suffixes: 'pdf', description: 'Portable Document Format' }},
                {{ type: 'text/pdf', suffixes: 'pdf', description: '' }}
            ];
            Object.defineProperty(navigator, 'mimeTypes', {{
                get: () => mimeTypes, configurable: true
            }});

            // Network Connection API
            if (navigator.connection) {{
                const conn = {{
                    effectiveType: '{conn["effectiveType"]}',
                    downlink: {conn["downlink"]},
                    rtt: {conn["rtt"]},
                    saveData: false,
                    type: 'wifi',
                    addEventListener: function() {{}},
                    removeEventListener: function() {{}},
                    onchange: null
                }};
                Object.defineProperty(navigator, 'connection', {{
                    get: () => conn, configurable: true
                }});
            }}

            // userAgentData (Client Hints)
            if (navigator.userAgentData) {{
                const uaData = {{
                    brands: {json.dumps(brands)},
                    mobile: false,
                    platform: '{
                        "Windows" if platform == "Win32" else
                        "macOS" if platform == "MacIntel" else "Linux"
                    }',
                    getHighEntropyValues: function(hints) {{
                        return Promise.resolve({{
                            brands: this.brands,
                            mobile: false,
                            platform: this.platform,
                            architecture: '{"x86" if platform != "MacIntel" else "arm"}',
                            bitness: '64',
                            model: '',
                            platformVersion: '{"15.0.0" if platform == "Win32" else "13.0.0" if platform == "MacIntel" else "6.1.0"}',
                            uaFullVersion: '119.0.6045.105'
                        }});
                    }}
                }};
                Object.defineProperty(navigator, 'userAgentData', {{
                    get: () => uaData, configurable: true
                }});
            }}
        }})();
        """
