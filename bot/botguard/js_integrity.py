"""
BotGuard JS Integrity — Ensures injected scripts don't break BotGuard's checks.

BotGuard detects:
1. Prototype pollution (direct property assignment)
2. toString() leak (spoofed functions revealing Proxy/wrapper)
3. Extra properties on navigator/window
4. Broken prototype chains

This module provides safe injection templates using Proxy objects that
preserve native toString behavior and prototype chains.
"""

from typing import Dict, Any, List
from ..utils.logger import get_logger

logger = get_logger('botguard.js_integrity')


class JSIntegrityManager:
    """
    Generates safe JS injection scripts that pass BotGuard's integrity checks.
    Uses Proxy-based interception instead of direct prototype modification.
    """

    # Template uses Proxy + toString override to avoid prototype lie detection
    WEBGL_INJECTION_TEMPLATE = """
    (function() {{
        const _original = WebGLRenderingContext.prototype.getParameter;
        const handler = {{
            apply: function(target, thisArg, args) {{
                const param = args[0];
                if (param === 0x9245) return '{webgl_vendor}';
                if (param === 0x9246) return '{webgl_renderer}';
                return Reflect.apply(target, thisArg, args);
            }}
        }};
        WebGLRenderingContext.prototype.getParameter = new Proxy(_original, handler);
        // Preserve native toString
        Object.defineProperty(WebGLRenderingContext.prototype.getParameter, 'toString', {{
            value: function() {{ return 'function getParameter() {{ [native code] }}'; }}
        }});
        Object.defineProperty(WebGLRenderingContext.prototype.getParameter, 'name', {{
            value: 'getParameter'
        }});

        // Same for WebGL2
        if (typeof WebGL2RenderingContext !== 'undefined') {{
            const _original2 = WebGL2RenderingContext.prototype.getParameter;
            WebGL2RenderingContext.prototype.getParameter = new Proxy(_original2, handler);
            Object.defineProperty(WebGL2RenderingContext.prototype.getParameter, 'toString', {{
                value: function() {{ return 'function getParameter() {{ [native code] }}'; }}
            }});
        }}
    }})();
    """

    NAVIGATOR_CLEANUP_TEMPLATE = """
    (function() {{
        // Remove automation markers that BotGuard checks for
        const suspicious = [
            '__driver_evaluate', '__webdriver_evaluate',
            '__selenium_evaluate', '__fxdriver_evaluate',
            '__driver_unwrapped', '__webdriver_unwrapped',
            '__selenium_unwrapped', '__fxdriver_unwrapped',
            '_Selenium_IDE_Recorder', '_selenium',
            'calledSelenium', '_WEBDRIVER_ELEM_CACHE',
            'ChromeDriverw', 'driver-evaluate',
            '__webdriverFunc', '__lastWatirAlert',
            '__lastWatirConfirm', '__lastWatirPrompt',
            '$cdc_asdjflasutopfhvcZLmcfl_',
            '$chrome_asyncScriptInfo'
        ];

        suspicious.forEach(prop => {{
            try {{ delete window[prop]; }} catch(e) {{}}
            try {{ delete document[prop]; }} catch(e) {{}}
            try {{ delete navigator[prop]; }} catch(e) {{}}
        }});

        // Ensure webdriver flag is properly hidden
        Object.defineProperty(navigator, 'webdriver', {{
            get: () => undefined,
            configurable: true
        }});

        // Ensure chrome.runtime exists (headless detection signal)
        if (!window.chrome) window.chrome = {{}};
        if (!window.chrome.runtime) {{
            window.chrome.runtime = {{
                connect: function() {{}},
                sendMessage: function() {{}}
            }};
        }}

        // Ensure plugins are present (headless giveaway if empty)
        if (navigator.plugins.length === 0) {{
            Object.defineProperty(navigator, 'plugins', {{
                get: () => [
                    {{ name: 'Chrome PDF Plugin', filename: 'internal-pdf-viewer',
                       description: 'Portable Document Format', length: 1 }},
                    {{ name: 'Chrome PDF Viewer', filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai',
                       description: '', length: 1 }},
                    {{ name: 'Native Client', filename: 'internal-nacl-plugin',
                       description: '', length: 2 }}
                ]
            }});
        }}
    }})();
    """

    PERMISSIONS_FIX_TEMPLATE = """
    (function() {{
        // Fix permissions API to not instantly deny (bot detection signal)
        const originalQuery = navigator.permissions.query;
        navigator.permissions.query = function(desc) {{
            if (desc.name === 'notifications') {{
                return Promise.resolve({{ state: Notification.permission || 'prompt',
                    onchange: null }});
            }}
            return originalQuery.apply(this, arguments);
        }};
    }})();
    """

    @classmethod
    def get_cleanup_script(cls) -> str:
        """Return the automation marker cleanup script."""
        return cls.NAVIGATOR_CLEANUP_TEMPLATE

    @classmethod
    def get_safe_injection_script(cls, fingerprint: dict = None) -> str:
        """Return the safe Proxy-based injection script."""
        if fingerprint:
            return cls.generate_safe_injection(fingerprint)
        return cls.WEBGL_INJECTION_TEMPLATE + "\n" + cls.PERMISSIONS_FIX_TEMPLATE

    @classmethod
    def get_verification_script(cls) -> str:
        """Return the JS script used for verification checks."""
        return """
        (function() {
            const checks = {};
            checks['webgl_toString'] = WebGLRenderingContext.prototype.getParameter.toString().includes('[native code]');
            checks['webdriver_hidden'] = navigator.webdriver === undefined;
            return checks;
        })();
        """

    @classmethod
    def generate_safe_injection(cls, fingerprint: dict) -> str:
        """Generate a complete safe injection script for a fingerprint."""
        scripts = []

        # WebGL spoofing with Proxy
        webgl = fingerprint.get('webgl', {})
        if webgl:
            scripts.append(cls.WEBGL_INJECTION_TEMPLATE.format(
                webgl_vendor=webgl.get('vendor', 'Google Inc. (NVIDIA)'),
                webgl_renderer=webgl.get('renderer', 'ANGLE (NVIDIA GeForce RTX 3060)')
            ))

        # Clean up automation artifacts
        scripts.append(cls.NAVIGATOR_CLEANUP_TEMPLATE)

        # Fix permissions API
        scripts.append(cls.PERMISSIONS_FIX_TEMPLATE)

        combined = "\n".join(scripts)
        logger.debug("Generated safe injection script (%d chars)", len(combined))
        return combined

    @staticmethod
    def verify_no_prototype_leaks(driver) -> Dict[str, bool]:
        """
        Run verification checks that BotGuard itself would run.
        Returns dict of check_name -> passed (True/False).
        """
        checks = {}

        try:
            # Check 1: WebGL toString shows [native code]
            checks['webgl_toString'] = driver.execute_script("""
                return WebGLRenderingContext.prototype.getParameter.toString()
                    .includes('[native code]');
            """)
        except Exception:
            checks['webgl_toString'] = False

        try:
            # Check 2: No extra suspicious properties on navigator
            checks['navigator_clean'] = driver.execute_script("""
                const suspicious = ['__driver_evaluate', '__webdriver_evaluate',
                    '__selenium_evaluate', '$cdc_asdjflasutopfhvcZLmcfl_',
                    '$chrome_asyncScriptInfo'];
                return suspicious.filter(p => p in navigator || p in window || p in document).length === 0;
            """)
        except Exception:
            checks['navigator_clean'] = False

        try:
            # Check 3: Prototype chain intact
            checks['prototype_chain'] = driver.execute_script("""
                return Object.getPrototypeOf(navigator) === Navigator.prototype;
            """)
        except Exception:
            checks['prototype_chain'] = False

        try:
            # Check 4: webdriver flag hidden
            checks['webdriver_hidden'] = driver.execute_script("""
                return navigator.webdriver === undefined || navigator.webdriver === false;
            """)
        except Exception:
            checks['webdriver_hidden'] = False

        try:
            # Check 5: chrome.runtime exists
            checks['chrome_runtime'] = driver.execute_script("""
                return typeof window.chrome !== 'undefined'
                    && typeof window.chrome.runtime !== 'undefined';
            """)
        except Exception:
            checks['chrome_runtime'] = False

        try:
            # Check 6: plugins present
            checks['plugins_present'] = driver.execute_script("""
                return navigator.plugins.length > 0;
            """)
        except Exception:
            checks['plugins_present'] = False

        passed = sum(1 for v in checks.values() if v)
        total = len(checks)
        logger.info("BotGuard integrity check: %d/%d passed", passed, total)

        return checks

    @staticmethod
    def get_integrity_score(checks: Dict[str, bool]) -> float:
        """Return 0.0-1.0 score from integrity check results."""
        if not checks:
            return 0.0
        return sum(1 for v in checks.values() if v) / len(checks)
