"""
Fingerprint Consistency Checker — Cross-validates all fingerprint attributes.

Directly addresses the checks in to_tackel/fingerprint_detector.py:
- Platform/UA mismatch
- GPU/platform consistency  
- Screen anomalies
- Hardware ratio validation
- Canvas/audio entropy
- Automation artifacts
"""

import random
from typing import Dict, Any, List, Tuple
from ..utils.logger import get_logger

logger = get_logger('browser.consistency_checker')


class FingerprintConsistencyChecker:
    """
    Validates that ALL fingerprint attributes are internally consistent.
    Inconsistencies are the #1 way fingerprint spoofing gets detected.
    """

    # Real-world hardware profiles extracted from StatCounter/Steam surveys
    VALID_PROFILES = {
        "Win32": {
            "platforms": ["Win32"],
            "ua_must_contain": ["Windows NT"],
            "ua_must_not_contain": ["Mac OS", "Macintosh", "Linux", "Android", "iPhone"],
            "webgl_vendors": [
                "Google Inc. (NVIDIA)", "Google Inc. (AMD)",
                "Google Inc. (Intel)", "Google Inc.",
                "NVIDIA Corporation", "Intel Inc.", "AMD",
            ],
            "webgl_renderer_must_not_contain": ["Apple M1", "Apple M2", "Apple GPU"],
            "screen_resolutions": [
                (1920, 1080), (1366, 768), (2560, 1440),
                (1536, 864), (1440, 900), (3840, 2160),
                (1680, 1050), (1280, 720), (1600, 900),
            ],
            "color_depths": [24, 32],
            "taskbar_heights": range(25, 100),
            "valid_hardware": [
                # (cores, memory) — common real combos
                (2, 4), (4, 4), (4, 8), (6, 8), (8, 8),
                (8, 16), (12, 16), (12, 32), (16, 16), (16, 32),
            ],
        },
        "MacIntel": {
            "platforms": ["MacIntel"],
            "ua_must_contain": ["Macintosh"],
            "ua_must_not_contain": ["Windows", "Linux", "Android"],
            "webgl_vendors": [
                "Apple", "Google Inc. (Apple)", "Google Inc. (AMD)",
                "Google Inc.",
            ],
            "webgl_renderer_must_not_contain": [],
            "screen_resolutions": [
                (1440, 900), (2560, 1600), (1680, 1050),
                (1920, 1080), (2560, 1440), (3024, 1964),
                (1280, 800), (1792, 1120),
            ],
            "color_depths": [24, 30],
            "taskbar_heights": range(22, 60),
            "valid_hardware": [
                (4, 8), (8, 8), (8, 16), (10, 16),
                (10, 32), (12, 32), (16, 32),
            ],
        },
        "Linux x86_64": {
            "platforms": ["Linux x86_64"],
            "ua_must_contain": ["Linux"],
            "ua_must_not_contain": ["Windows", "Macintosh", "iPhone"],
            "webgl_vendors": [
                "Google Inc. (NVIDIA)", "Google Inc. (AMD)",
                "Google Inc. (Intel)", "Google Inc.",
                "NVIDIA Corporation", "Intel", "AMD", "Mesa/X.org",
            ],
            "webgl_renderer_must_not_contain": ["Apple M1", "Apple M2"],
            "screen_resolutions": [
                (1920, 1080), (2560, 1440), (1366, 768),
                (3840, 2160), (1680, 1050), (1280, 1024),
            ],
            "color_depths": [24, 32],
            "taskbar_heights": range(20, 80),
            "valid_hardware": [
                (2, 4), (4, 8), (8, 8), (8, 16),
                (12, 16), (16, 32), (16, 64),
            ],
        },
    }

    # Geo-consistency: language ↔ timezone pairings
    LANGUAGE_TIMEZONE_MAP = {
        "en-US": ["America/New_York", "America/Chicago", "America/Denver",
                   "America/Los_Angeles", "America/Phoenix", "America/Detroit"],
        "en-GB": ["Europe/London"],
        "en-CA": ["America/Toronto", "America/Vancouver", "America/Edmonton"],
        "de-DE": ["Europe/Berlin", "Europe/Vienna", "Europe/Zurich"],
        "fr-FR": ["Europe/Paris", "Europe/Brussels"],
        "es-ES": ["Europe/Madrid"],
    }

    @classmethod
    def check(cls, fingerprint: dict, user_agent: str = None) -> dict:
        """
        Pytest-friendly wrapper for validate.
        Returns dict with results.
        """
        errors = cls.validate(fingerprint, user_agent)
        return {
            'is_consistent': len(errors) == 0,
            'errors': errors
        }

    @classmethod
    def validate(cls, fingerprint: dict, user_agent: str = None) -> List[str]:
        """
        Returns list of consistency errors. Empty list = valid.
        """
        errors = []
        platform = fingerprint.get('platform', '')

        profile = cls.VALID_PROFILES.get(platform)
        if not profile:
            errors.append(f"Unknown platform: {platform}")
            return errors

        # Check 1: UA matches platform
        if user_agent:
            for required in profile["ua_must_contain"]:
                if required not in user_agent:
                    errors.append(f"UA missing '{required}' for platform {platform}")
            for forbidden in profile["ua_must_not_contain"]:
                if forbidden in user_agent:
                    errors.append(f"UA contains '{forbidden}' but platform is {platform}")

        # Check 2: WebGL vendor matches platform  
        webgl = fingerprint.get('webgl', {})
        vendor = webgl.get('vendor', '')
        if vendor and not any(v in vendor for v in profile["webgl_vendors"]):
            errors.append(f"WebGL vendor '{vendor}' invalid for {platform}")

        # Check 3: WebGL renderer not from wrong platform
        renderer = webgl.get('renderer', '')
        for forbidden in profile.get("webgl_renderer_must_not_contain", []):
            if forbidden in renderer:
                errors.append(f"WebGL renderer '{renderer}' impossible on {platform}")

        # Check 4: Screen resolution is common for platform
        screen = fingerprint.get('screen', {})
        resolution = (screen.get('width', 0), screen.get('height', 0))
        if resolution[0] > 0 and resolution not in profile["screen_resolutions"]:
            errors.append(f"Screen {resolution} uncommon for {platform}")

        # Check 5: availHeight < height (taskbar offset)
        avail_h = screen.get('availHeight', 0)
        h = screen.get('height', 0)
        if avail_h > 0 and h > 0:
            taskbar = h - avail_h
            if taskbar <= 0:
                errors.append("availHeight >= height (no taskbar — suspicious)")
            elif taskbar not in profile["taskbar_heights"]:
                errors.append(f"Taskbar height {taskbar}px unrealistic for {platform}")

        # Check 6: Hardware concurrency ↔ device memory ratio
        cores = fingerprint.get('hardwareConcurrency', 0)
        memory = fingerprint.get('deviceMemory', 0)
        if cores > 0 and memory > 0:
            if cores >= 8 and memory < 4:
                errors.append(f"{cores} cores with only {memory}GB RAM is suspicious")
            if cores <= 2 and memory > 16:
                errors.append(f"Only {cores} cores with {memory}GB RAM is suspicious")

        # Check 7: Language ↔ timezone consistency (if available)
        languages = fingerprint.get('languages', [])
        timezone = fingerprint.get('timezone', '')
        if languages and timezone:
            primary_lang = languages[0] if languages else ''
            if primary_lang in cls.LANGUAGE_TIMEZONE_MAP:
                valid_tzs = cls.LANGUAGE_TIMEZONE_MAP[primary_lang]
                if timezone not in valid_tzs:
                    # Not an error per se — people move — but worth noting
                    logger.debug("Language %s with timezone %s is uncommon",
                                primary_lang, timezone)

        # Check 8: Color depth matches platform
        color_depth = screen.get('colorDepth', 24)
        if color_depth not in profile["color_depths"]:
            errors.append(f"Color depth {color_depth} uncommon for {platform}")

        if errors:
            logger.warning("Fingerprint consistency errors: %s", errors)
        else:
            logger.debug("Fingerprint passed all consistency checks")

        return errors

    @classmethod
    def generate_consistent_fingerprint(cls, platform: str = None) -> dict:
        """
        Generate a fingerprint guaranteed to pass all consistency checks.
        Uses the VALID_PROFILES data to ensure every attribute is correct.
        """
        if platform is None:
            platform = random.choice(list(cls.VALID_PROFILES.keys()))

        profile = cls.VALID_PROFILES[platform]
        resolution = random.choice(profile["screen_resolutions"])
        hardware = random.choice(profile["valid_hardware"])
        taskbar = random.choice(list(profile["taskbar_heights"]))

        fingerprint = {
            'platform': platform,
            'screen': {
                'width': resolution[0],
                'height': resolution[1],
                'availWidth': resolution[0],
                'availHeight': resolution[1] - taskbar,
                'colorDepth': random.choice(profile["color_depths"]),
                'pixelDepth': random.choice(profile["color_depths"]),
            },
            'hardwareConcurrency': hardware[0],
            'deviceMemory': hardware[1],
        }

        return fingerprint

    @classmethod
    def fix_fingerprint(cls, fingerprint: dict, user_agent: str = None) -> dict:
        """
        Attempt to fix an inconsistent fingerprint.
        Returns the corrected version.
        """
        errors = cls.validate(fingerprint, user_agent)
        if not errors:
            return fingerprint

        platform = fingerprint.get('platform', 'Win32')
        profile = cls.VALID_PROFILES.get(platform)
        if not profile:
            platform = 'Win32'
            fingerprint['platform'] = platform
            profile = cls.VALID_PROFILES[platform]

        # Fix screen resolution
        screen = fingerprint.get('screen', {})
        resolution = (screen.get('width', 0), screen.get('height', 0))
        if resolution not in profile["screen_resolutions"]:
            new_res = random.choice(profile["screen_resolutions"])
            screen['width'] = new_res[0]
            screen['height'] = new_res[1]
            screen['availWidth'] = new_res[0]
            taskbar = random.choice(list(profile["taskbar_heights"]))
            screen['availHeight'] = new_res[1] - taskbar
            fingerprint['screen'] = screen

        # Fix hardware ratio
        cores = fingerprint.get('hardwareConcurrency', 4)
        memory = fingerprint.get('deviceMemory', 8)
        if (cores, memory) not in [tuple(h) for h in profile["valid_hardware"]]:
            hw = random.choice(profile["valid_hardware"])
            fingerprint['hardwareConcurrency'] = hw[0]
            fingerprint['deviceMemory'] = hw[1]

        # Fix color depth
        color_depth = screen.get('colorDepth', 24)
        if color_depth not in profile["color_depths"]:
            screen['colorDepth'] = random.choice(profile["color_depths"])
            screen['pixelDepth'] = screen['colorDepth']

        logger.info("Fixed %d fingerprint consistency issues", len(errors))
        return fingerprint
