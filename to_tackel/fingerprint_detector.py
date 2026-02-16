"""
YouTube Shield - Fingerprint Spoofing Detector
Detects inconsistencies that arise when bots inject JS to fake browser fingerprints.
Directly counters techniques from bot/browser/fingerprint.py.
"""

import re
import math
from typing import Optional
from models import (
    FingerprintData, DetectionSignal, DetectionCategory, SessionData
)


# --- Known valid hardware combinations ---
VALID_GPU_PLATFORM_MAP = {
    # WebGL renderer substring -> valid platforms
    "NVIDIA": ["Win32", "Linux x86_64"],
    "AMD": ["Win32", "Linux x86_64"],
    "Radeon": ["Win32", "Linux x86_64"],
    "Intel": ["Win32", "Linux x86_64", "MacIntel"],
    "Apple": ["MacIntel", "iPhone", "iPad"],
    "Mali": ["Linux armv", "Linux aarch64"],
    "Adreno": ["Linux armv", "Linux aarch64"],
    "PowerVR": ["iPhone", "iPad"],
}

COMMON_RESOLUTIONS = {
    (1920, 1080), (2560, 1440), (3840, 2160), (1366, 768),
    (1536, 864), (1440, 900), (1280, 720), (1600, 900),
    (3440, 1440), (2560, 1080), (1280, 800), (1024, 768),
    # Mobile
    (390, 844), (393, 852), (414, 896), (375, 812),
    (360, 800), (412, 915), (360, 780),
}

VALID_CONCURRENCY_MEMORY = {
    # (hardware_concurrency, device_memory) - common real combos
    (2, 2), (2, 4), (4, 4), (4, 8), (6, 8), (8, 8),
    (8, 16), (10, 16), (12, 16), (12, 32), (16, 16),
    (16, 32), (20, 32), (24, 32), (24, 64), (32, 64),
}

# User-Agent platform tokens
UA_PLATFORM_MAP = {
    "Windows NT": "Win32",
    "Macintosh": "MacIntel",
    "Linux": "Linux",
    "Android": "Linux",
    "iPhone": "iPhone",
    "iPad": "iPad",
}


class FingerprintDetector:
    """
    Detects spoofed browser fingerprints by cross-referencing attributes
    that bots often fail to keep internally consistent.
    """

    def __init__(self, config: Optional[dict] = None):
        self.config = config or {}
        self.signals: list[DetectionSignal] = []

    def analyze(self, session: SessionData) -> list[DetectionSignal]:
        """Run all fingerprint checks against a session."""
        self.signals = []
        fp = session.fingerprint

        self._check_webdriver_flags(fp)
        self._check_platform_ua_mismatch(fp)
        self._check_gpu_platform_consistency(fp)
        self._check_screen_anomalies(fp)
        self._check_hardware_consistency(fp)
        self._check_canvas_audio_entropy(fp)
        self._check_navigator_anomalies(fp)
        self._check_automation_artifacts(fp)

        return self.signals

    def _add_signal(self, name: str, confidence: float, severity: float,
                    description: str, evidence: dict = None):
        self.signals.append(DetectionSignal(
            category=DetectionCategory.FINGERPRINT,
            signal_name=name,
            confidence=min(1.0, max(0.0, confidence)),
            severity=min(1.0, max(0.0, severity)),
            description=description,
            evidence=evidence or {}
        ))

    # ---------------------------------------------------------------
    # Detection 1: WebDriver / Automation Flags
    # Bots using Selenium often leave traces even after stealth patches
    # ---------------------------------------------------------------
    def _check_webdriver_flags(self, fp: FingerprintData):
        """
        Check for residual automation markers.
        Selenium stealth removes navigator.webdriver, but often misses:
        - window.cdc_adoQpoasnfa76pfcZLmcfl_ (ChromeDriver)
        - document.$chrome_asyncScriptInfo
        - navigator.plugins length == 0
        """
        evidence = {}

        if fp.webdriver_flag is True:
            self._add_signal(
                "webdriver_detected",
                confidence=0.99, severity=1.0,
                description="navigator.webdriver is true — direct automation indicator",
                evidence={"webdriver": True}
            )

        auto = fp.automation_flags
        cdc_keys = [k for k in auto if k.startswith("cdc_") or "chrome_async" in k.lower()]
        if cdc_keys:
            self._add_signal(
                "chromedriver_artifacts",
                confidence=0.95, severity=0.95,
                description="ChromeDriver property artifacts detected in window/document scope",
                evidence={"keys_found": cdc_keys}
            )

        if fp.plugins_count == 0 and "Chrome" in fp.user_agent:
            self._add_signal(
                "zero_plugins_chrome",
                confidence=0.7, severity=0.6,
                description="Chrome browser reports 0 plugins — unusual for non-headless",
                evidence={"plugins_count": 0, "ua": fp.user_agent[:80]}
            )

    # ---------------------------------------------------------------
    # Detection 2: Platform ↔ User-Agent Mismatch
    # Bots spoof navigator.platform independently from the UA string
    # ---------------------------------------------------------------
    def _check_platform_ua_mismatch(self, fp: FingerprintData):
        """
        The bot doc shows platform spoofing that may not match the UA.
        Example: UA says 'Windows NT 10.0' but platform says 'MacIntel'.
        """
        if not fp.user_agent or not fp.platform:
            return

        expected_platform = None
        for ua_token, plat in UA_PLATFORM_MAP.items():
            if ua_token in fp.user_agent:
                expected_platform = plat
                break

        if expected_platform and expected_platform != fp.platform:
            # Allow Linux variants
            if expected_platform.startswith("Linux") and fp.platform.startswith("Linux"):
                return

            self._add_signal(
                "platform_ua_mismatch",
                confidence=0.92, severity=0.85,
                description=(
                    f"navigator.platform '{fp.platform}' contradicts "
                    f"User-Agent which indicates '{expected_platform}'"
                ),
                evidence={
                    "platform": fp.platform,
                    "expected": expected_platform,
                    "ua_snippet": fp.user_agent[:100]
                }
            )

    # ---------------------------------------------------------------
    # Detection 3: GPU ↔ Platform Consistency
    # Bots randomize WebGL renderer but may pick impossible combos
    # ---------------------------------------------------------------
    def _check_gpu_platform_consistency(self, fp: FingerprintData):
        """
        Bot picks 'Apple M1' as WebGL renderer but runs on Win32 platform.
        Real Apple GPUs only appear on Apple platforms.
        """
        if not fp.webgl_renderer or not fp.platform:
            return

        renderer = fp.webgl_renderer
        valid_platforms = []

        for gpu_key, platforms in VALID_GPU_PLATFORM_MAP.items():
            if gpu_key.lower() in renderer.lower():
                valid_platforms = platforms
                break

        if valid_platforms and not any(
            fp.platform.startswith(p) for p in valid_platforms
        ):
            self._add_signal(
                "gpu_platform_mismatch",
                confidence=0.93, severity=0.9,
                description=(
                    f"WebGL renderer '{renderer}' is incompatible with "
                    f"platform '{fp.platform}'"
                ),
                evidence={
                    "renderer": renderer,
                    "platform": fp.platform,
                    "valid_platforms": valid_platforms
                }
            )

    # ---------------------------------------------------------------
    # Detection 4: Screen Resolution Anomalies
    # Bots pick from lists but may create impossible combinations
    # ---------------------------------------------------------------
    def _check_screen_anomalies(self, fp: FingerprintData):
        if not fp.screen_width or not fp.screen_height:
            return

        res = (fp.screen_width, fp.screen_height)

        # Check available vs total screen (taskbar should take some space)
        if fp.avail_width and fp.avail_height:
            if fp.avail_width > fp.screen_width or fp.avail_height > fp.screen_height:
                self._add_signal(
                    "screen_avail_exceeds_total",
                    confidence=0.95, severity=0.8,
                    description="availWidth/Height exceeds screen dimensions — physically impossible",
                    evidence={
                        "screen": res,
                        "avail": (fp.avail_width, fp.avail_height)
                    }
                )

            # On real desktops, availHeight is usually less than height (taskbar)
            if fp.avail_height == fp.screen_height and fp.avail_width == fp.screen_width:
                # Not definitive but suspicious for desktop platforms
                if fp.platform in ("Win32", "MacIntel"):
                    self._add_signal(
                        "screen_no_taskbar_offset",
                        confidence=0.3, severity=0.2,
                        description="availHeight equals screen height — no taskbar detected (unusual on desktop)",
                        evidence={"screen": res}
                    )

        # Check for very uncommon resolutions (bot-generated random values)
        if res not in COMMON_RESOLUTIONS:
            # Allow close matches (within 10px, for scaling)
            close_match = any(
                abs(res[0] - cr[0]) <= 10 and abs(res[1] - cr[1]) <= 10
                for cr in COMMON_RESOLUTIONS
            )
            if not close_match:
                self._add_signal(
                    "uncommon_resolution",
                    confidence=0.5, severity=0.4,
                    description=f"Screen resolution {res[0]}x{res[1]} is uncommon",
                    evidence={"resolution": res}
                )

    # ---------------------------------------------------------------
    # Detection 5: Hardware Attribute Consistency
    # Bots randomize concurrency/memory independently
    # ---------------------------------------------------------------
    def _check_hardware_consistency(self, fp: FingerprintData):
        if not fp.hardware_concurrency or not fp.device_memory:
            return

        combo = (fp.hardware_concurrency, fp.device_memory)

        # device_memory must be power of 2
        if fp.device_memory > 0 and not (
            fp.device_memory & int(fp.device_memory - 1) == 0
            if fp.device_memory == int(fp.device_memory) else False
        ):
            self._add_signal(
                "device_memory_not_power_of_2",
                confidence=0.85, severity=0.7,
                description=f"deviceMemory={fp.device_memory} is not a power of 2 — browsers only report powers of 2",
                evidence={"device_memory": fp.device_memory}
            )

        # hardware_concurrency should be even (almost always on real hardware)
        if fp.hardware_concurrency % 2 != 0 and fp.hardware_concurrency > 1:
            self._add_signal(
                "odd_concurrency",
                confidence=0.4, severity=0.3,
                description=f"hardwareConcurrency={fp.hardware_concurrency} is odd — rare on real CPUs",
                evidence={"concurrency": fp.hardware_concurrency}
            )

        # Memory should be >= concurrency (roughly)
        if fp.device_memory < fp.hardware_concurrency / 4:
            self._add_signal(
                "low_memory_high_cores",
                confidence=0.6, severity=0.5,
                description="Very low memory relative to CPU cores — unusual hardware profile",
                evidence={"concurrency": fp.hardware_concurrency, "memory": fp.device_memory}
            )

    # ---------------------------------------------------------------
    # Detection 6: Canvas/Audio Hash Entropy
    # Bots add noise to defeat fingerprinting, but the noise itself
    # can be detected via cross-session entropy analysis
    # ---------------------------------------------------------------
    def _check_canvas_audio_entropy(self, fp: FingerprintData):
        """
        Bots add random noise to canvas/audio to produce unique hashes.
        Detection: Collect hashes over time; real browsers produce STABLE
        hashes per hardware config. If the same IP/profile produces
        different hashes across sessions, it's injecting noise.

        Note: This check is a placeholder for the cross-session analysis.
        In production, compare against a hash frequency database.
        """
        if fp.canvas_hash:
            # Check for obviously synthetic patterns
            if self._is_low_entropy_hash(fp.canvas_hash):
                self._add_signal(
                    "canvas_hash_low_entropy",
                    confidence=0.6, severity=0.5,
                    description="Canvas hash shows suspiciously low entropy",
                    evidence={"hash": fp.canvas_hash[:32]}
                )

        if fp.audio_hash:
            if self._is_low_entropy_hash(fp.audio_hash):
                self._add_signal(
                    "audio_hash_low_entropy",
                    confidence=0.6, severity=0.5,
                    description="Audio fingerprint hash shows suspiciously low entropy",
                    evidence={"hash": fp.audio_hash[:32]}
                )

    # ---------------------------------------------------------------
    # Detection 7: Navigator Property Anomalies
    # ---------------------------------------------------------------
    def _check_navigator_anomalies(self, fp: FingerprintData):
        if fp.languages:
            # Bot may set languages that don't match typical browser defaults
            if len(fp.languages) == 1 and fp.languages[0] == "en":
                # Very generic — real browsers usually have locale (en-US)
                self._add_signal(
                    "generic_language",
                    confidence=0.3, severity=0.2,
                    description="navigator.languages=['en'] is unusually generic (missing locale)",
                    evidence={"languages": fp.languages}
                )

        if fp.color_depth and fp.color_depth not in (24, 30, 32, 48):
            self._add_signal(
                "invalid_color_depth",
                confidence=0.8, severity=0.6,
                description=f"colorDepth={fp.color_depth} is not a valid display value",
                evidence={"color_depth": fp.color_depth}
            )

    # ---------------------------------------------------------------
    # Detection 8: Stealth Plugin Artifacts
    # ---------------------------------------------------------------
    def _check_automation_artifacts(self, fp: FingerprintData):
        """Check for artifacts left by selenium-stealth and undetected-chromedriver."""
        auto = fp.automation_flags

        # Check for Permission API inconsistencies
        # Bots often override Notification permission to "default" but
        # real browsers remember user choices
        if auto.get("permissions_inconsistent"):
            self._add_signal(
                "permissions_api_inconsistent",
                confidence=0.7, severity=0.6,
                description="Permissions API returns inconsistent state with actual browser behavior",
                evidence=auto.get("permissions_detail", {})
            )

        # Check for missing Web APIs that should exist
        missing_apis = auto.get("missing_apis", [])
        critical_apis = {"SharedArrayBuffer", "Intl", "WebAssembly"}
        missing_critical = set(missing_apis) & critical_apis
        if missing_critical:
            self._add_signal(
                "missing_critical_apis",
                confidence=0.75, severity=0.7,
                description=f"Browser missing expected APIs: {missing_critical}",
                evidence={"missing": list(missing_critical)}
            )

    # ---------------------------------------------------------------
    # Utility Methods
    # ---------------------------------------------------------------
    @staticmethod
    def _is_low_entropy_hash(hash_str: str) -> bool:
        """Check if a hash string has suspiciously low Shannon entropy."""
        if not hash_str or len(hash_str) < 8:
            return True
        freq = {}
        for c in hash_str:
            freq[c] = freq.get(c, 0) + 1
        entropy = -sum(
            (count / len(hash_str)) * math.log2(count / len(hash_str))
            for count in freq.values()
        )
        # A good hash should have entropy close to log2(charset_size)
        return entropy < 2.0
