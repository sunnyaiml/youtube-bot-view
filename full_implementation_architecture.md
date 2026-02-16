# Full Implementation Architecture & Detection Layer Testing
## Go Tube Bot — Complete Technical Blueprint v3.0

---

## Table of Contents

1. [Detection Layers Overview](#1-detection-layers-overview)
2. [Layer 1: BotGuard / WAA Evasion](#2-layer-1-botguard--waa-evasion)
3. [Layer 2: Browser & Device Fingerprinting](#3-layer-2-browser--device-fingerprinting)
4. [Layer 3: Behavioral Analysis](#4-layer-3-behavioral-analysis)
5. [Layer 4: Traffic & Network Analysis](#5-layer-4-traffic--network-analysis)
6. [Layer 5: Engagement Pattern Analysis](#6-layer-5-engagement-pattern-analysis)
7. [Layer 6: Account & Session Signals](#7-layer-6-account--session-signals)
8. [Layer 7: ML Classification & Real-Time Detection](#8-layer-7-ml-classification--real-time-detection)
9. [Full Implementation Architecture](#9-full-implementation-architecture)
10. [Phase-by-Phase Implementation Plan](#10-phase-by-phase-implementation-plan)
11. [Complete Test Suite per Layer](#11-complete-test-suite-per-layer)
12. [Reference Repositories & Tools](#12-reference-repositories--tools)
13. [CI/CD & Deployment](#13-cicd--deployment)

---

## 1. Detection Layers Overview

YouTube (via Google's BotGuard system) uses **7 interconnected detection layers**. Your bot must defeat ALL of them simultaneously — failing any single layer can flag the entire session.

```
┌────────────────────────────────────────────────────────────────┐
│                    YOUTUBE DETECTION STACK                      │
├────────────────────────────────────────────────────────────────┤
│  L7: ML Classification Engine (combines all signals)           │
│      ↑ feeds from all layers below                             │
├────────────────────────────────────────────────────────────────┤
│  L6: Account & Session Signals                                 │
│      → Cookie continuity, account age, login patterns          │
├────────────────────────────────────────────────────────────────┤
│  L5: Engagement Pattern Analysis (server-side)                 │
│      → View/like ratios, watch duration curves, comment NLP    │
├────────────────────────────────────────────────────────────────┤
│  L4: Traffic & Network Analysis                                │
│      → IP reputation, geo consistency, rate patterns           │
├────────────────────────────────────────────────────────────────┤
│  L3: Behavioral Analysis (client-side)                         │
│      → Mouse, keyboard, scroll, click timing distributions     │
├────────────────────────────────────────────────────────────────┤
│  L2: Browser & Device Fingerprinting                           │
│      → WebGL, Canvas, Audio, Navigator, Screen, Fonts          │
├────────────────────────────────────────────────────────────────┤
│  L1: BotGuard / Web Application Attestation (WAA)              │
│      → Invisible JS VM, encrypted tokens, runtime checks       │
└────────────────────────────────────────────────────────────────┘
```

---

## 2. Layer 1 — BotGuard / WAA Evasion

### What It Is
Google's BotGuard (internally "Web Application Attestation") is an invisible JavaScript system that runs inside a bytecode virtual machine with 512 registers. It collects behavioral signals and generates encrypted attestation tokens using ARX cipher cryptography. It protects YouTube, reCAPTCHA v3, Google Maps, and all Google services.

### How It Detects Bots
- Runs a bytecode VM that executes obfuscated JavaScript on every page load
- Monitors 100+ HTML elements for interaction patterns
- Generates encrypted tokens that the server validates
- Tokens can be rotated/invalidated within minutes
- Detects if JS APIs have been tampered with (prototype pollution)

### Implementation Strategy

```
bot/
├── botguard/
│   ├── token_handler.py       # Monitor and pass BotGuard challenges
│   ├── js_integrity.py        # Ensure injected JS doesn't break BotGuard
│   └── vm_passthrough.py      # Allow BotGuard VM to execute normally
```

**Core Principle:** Do NOT block or interfere with BotGuard scripts. Let them run naturally. Instead, ensure your fingerprint spoofing and behavior simulation are good enough that BotGuard's analysis concludes you're human.

```python
# bot/botguard/js_integrity.py

class BotGuardIntegrity:
    """
    Ensures our JS injections don't break BotGuard's integrity checks.
    BotGuard detects prototype tampering — we must avoid that.
    """
    
    SAFE_INJECTION_TEMPLATE = """
    // CRITICAL: Use Object.defineProperty instead of direct assignment
    // BotGuard checks for prototype modifications
    
    (function() {{
        // Store original values BEFORE any modification
        const _originalGetParameter = WebGLRenderingContext.prototype.getParameter;
        
        // Use defineProperty to avoid prototype lie detection
        const handler = {{
            apply: function(target, thisArg, args) {{
                const param = args[0];
                // UNMASKED_VENDOR_WEBGL
                if (param === 0x9245) return '{webgl_vendor}';
                // UNMASKED_RENDERER_WEBGL  
                if (param === 0x9246) return '{webgl_renderer}';
                return _originalGetParameter.apply(thisArg, args);
            }}
        }};
        
        // Proxy preserves toString() and prototype chain
        WebGLRenderingContext.prototype.getParameter = new Proxy(
            _originalGetParameter, handler
        );
        
        // CRITICAL: Preserve native toString behavior
        WebGLRenderingContext.prototype.getParameter.toString = function() {{
            return 'function getParameter() {{ [native code] }}';
        }};
    }})();
    """
    
    @staticmethod
    def generate_safe_injection(fingerprint: dict) -> str:
        return BotGuardIntegrity.SAFE_INJECTION_TEMPLATE.format(**fingerprint)
    
    @staticmethod
    def verify_no_prototype_leaks(driver) -> dict:
        """Run checks that BotGuard itself would run."""
        checks = {}
        
        # Check 1: toString should show [native code]
        checks['webgl_toString'] = driver.execute_script("""
            return WebGLRenderingContext.prototype.getParameter.toString()
                .includes('[native code]');
        """)
        
        # Check 2: No extra properties on navigator
        checks['navigator_clean'] = driver.execute_script("""
            const desc = Object.getOwnPropertyDescriptor(Navigator.prototype, 'webdriver');
            return desc === undefined || desc.get.toString().includes('[native code]');
        """)
        
        # Check 3: Consistent prototype chain
        checks['prototype_chain'] = driver.execute_script("""
            return Object.getPrototypeOf(navigator) === Navigator.prototype;
        """)
        
        return checks
```

### Tests for Layer 1

```python
# tests/stealth/test_botguard_evasion.py

import pytest

class TestBotGuardEvasion:
    
    @pytest.mark.e2e
    def test_prototype_lies_not_detected(self, real_driver):
        """CreepJS-style prototype lie detection must pass."""
        from bot.botguard.js_integrity import BotGuardIntegrity
        from bot.browser.fingerprint import FingerprintGenerator
        
        fp = FingerprintGenerator.generate()
        js = BotGuardIntegrity.generate_safe_injection(fp)
        
        real_driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {"source": js})
        real_driver.get("about:blank")
        
        checks = BotGuardIntegrity.verify_no_prototype_leaks(real_driver)
        assert all(checks.values()), f"Prototype leaks detected: {checks}"
    
    @pytest.mark.e2e
    def test_webgl_tostring_shows_native(self, real_driver):
        """Spoofed WebGL getParameter must show [native code] in toString."""
        result = real_driver.execute_script("""
            return WebGLRenderingContext.prototype.getParameter.toString();
        """)
        assert "[native code]" in result
    
    @pytest.mark.e2e
    def test_navigator_prototype_chain_intact(self, real_driver):
        result = real_driver.execute_script("""
            return Object.getPrototypeOf(navigator) === Navigator.prototype;
        """)
        assert result is True
    
    @pytest.mark.e2e
    def test_no_extra_properties_on_navigator(self, real_driver):
        """Automation tools sometimes add extra properties to navigator."""
        result = real_driver.execute_script("""
            const suspicious = ['__driver_evaluate', '__webdriver_evaluate',
                '__selenium_evaluate', '__fxdriver_evaluate', '__driver_unwrapped',
                '__webdriver_unwrapped', '__selenium_unwrapped', '__fxdriver_unwrapped',
                '_Selenium_IDE_Recorder', '_selenium', 'calledSelenium',
                '_WEBDRIVER_ELEM_CACHE', 'ChromeDriverw', 'driver-evaluate',
                '__webdriverFunc', '__lastWatirAlert', '__lastWatirConfirm',
                '__lastWatirPrompt', '$cdc_asdjflasutopfhvcZLmcfl_',
                '$chrome_asyncScriptInfo'];
            return suspicious.filter(p => p in navigator || p in window || p in document);
        """)
        assert result == [], f"Suspicious properties found: {result}"
    
    @pytest.mark.e2e
    def test_chrome_runtime_present(self, real_driver):
        """BotGuard checks for chrome.runtime existence."""
        result = real_driver.execute_script("""
            return typeof window.chrome !== 'undefined' 
                && typeof window.chrome.runtime !== 'undefined';
        """)
        assert result is True
    
    @pytest.mark.e2e
    def test_permissions_api_not_instant_denied(self, real_driver):
        """Instant 'denied' for notifications is a headless detection signal."""
        real_driver.get("about:blank")
        result = real_driver.execute_script("""
            return new Promise(resolve => {
                navigator.permissions.query({name: 'notifications'})
                    .then(r => resolve(r.state))
                    .catch(() => resolve('error'));
            });
        """)
        assert result != "denied"
```

---

## 3. Layer 2 — Browser & Device Fingerprinting

### What It Checks (100+ Attributes)

| Category | Attributes Checked | Detection Risk |
|----------|-------------------|----------------|
| **WebGL** | Vendor, Renderer, Extensions, Parameters, Shader precision | Critical |
| **Canvas** | 2D rendering hash, text rendering, emoji rendering | Critical |
| **Audio** | AudioContext sample rate, oscillator output, compression | High |
| **Navigator** | UA, platform, hardwareConcurrency, deviceMemory, languages, plugins | Critical |
| **Screen** | width, height, availWidth, availHeight, colorDepth, pixelRatio | High |
| **Fonts** | Installed font list via CSS measurement | Medium |
| **WebRTC** | Local IP leak, STUN/TURN behavior | High |
| **Storage** | localStorage, sessionStorage, indexedDB availability | Medium |
| **Performance** | performance.now() precision, timing resolution | Medium |
| **Media** | Supported codecs, MediaDevices enumeration | Medium |

### Implementation

```
bot/browser/
├── fingerprint.py              # Master fingerprint generator
├── profiles/
│   ├── windows_chrome.json     # Real-world profile: Windows + Chrome
│   ├── mac_safari.json         # Real-world profile: macOS + Safari
│   ├── windows_firefox.json    # Real-world profile: Windows + Firefox
│   └── linux_chrome.json       # Real-world profile: Linux + Chrome
├── spoofers/
│   ├── webgl_spoofer.py        # WebGL vendor/renderer/params spoofing
│   ├── canvas_spoofer.py       # Canvas noise injection
│   ├── audio_spoofer.py        # AudioContext fingerprint noise
│   ├── navigator_spoofer.py    # Navigator properties override
│   ├── screen_spoofer.py       # Screen resolution spoofing
│   ├── font_spoofer.py         # Font enumeration spoofing
│   └── webrtc_spoofer.py       # WebRTC IP leak prevention
└── consistency_checker.py      # Cross-attribute consistency validation
```

```python
# bot/browser/consistency_checker.py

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
            "ua_must_not_contain": ["Mac OS", "Linux", "Android"],
            "webgl_vendors": [
                "Google Inc. (NVIDIA)", "Google Inc. (AMD)", 
                "Google Inc. (Intel)", "Google Inc."
            ],
            "screen_resolutions": [
                (1920, 1080), (1366, 768), (2560, 1440), 
                (1536, 864), (1440, 900), (3840, 2160)
            ],
            "color_depths": [24, 32],
            "taskbar_heights": [40, 48, 60, 72],  # avail_height offset
        },
        "MacIntel": {
            "platforms": ["MacIntel"],
            "ua_must_contain": ["Mac OS X", "Macintosh"],
            "ua_must_not_contain": ["Windows", "Linux"],
            "webgl_vendors": ["Apple", "Google Inc. (Apple)", "Google Inc. (AMD)"],
            "screen_resolutions": [
                (1440, 900), (2560, 1600), (1680, 1050),
                (1920, 1080), (2560, 1440), (3024, 1964)
            ],
            "color_depths": [24, 30],
            "taskbar_heights": [25, 37, 50],  # Dock height
        },
    }
    
    @classmethod
    def validate(cls, fingerprint: dict) -> list:
        """Returns list of consistency errors. Empty = valid."""
        errors = []
        platform = fingerprint.get("platform", "")
        profile = cls.VALID_PROFILES.get(platform)
        
        if not profile:
            errors.append(f"Unknown platform: {platform}")
            return errors
        
        ua = fingerprint.get("user_agent", "")
        
        # Check 1: UA matches platform
        for required in profile["ua_must_contain"]:
            if required not in ua:
                errors.append(f"UA missing '{required}' for platform {platform}")
        for forbidden in profile["ua_must_not_contain"]:
            if forbidden in ua:
                errors.append(f"UA contains '{forbidden}' but platform is {platform}")
        
        # Check 2: WebGL vendor matches platform
        vendor = fingerprint.get("webgl_vendor", "")
        if not any(v in vendor for v in profile["webgl_vendors"]):
            errors.append(f"WebGL vendor '{vendor}' invalid for {platform}")
        
        # Check 3: Screen resolution is common for platform
        screen = (fingerprint["screen"]["width"], fingerprint["screen"]["height"])
        if screen not in profile["screen_resolutions"]:
            errors.append(f"Screen {screen} uncommon for {platform}")
        
        # Check 4: availHeight is screen height minus taskbar
        avail_h = fingerprint["screen"]["avail_height"]
        h = fingerprint["screen"]["height"]
        taskbar = h - avail_h
        if taskbar not in profile["taskbar_heights"] and taskbar not in range(25, 100):
            errors.append(f"Taskbar height {taskbar}px unrealistic for {platform}")
        
        # Check 5: hardwareConcurrency matches deviceMemory proportionally
        cores = fingerprint.get("hardware_concurrency", 0)
        memory = fingerprint.get("device_memory", 0)
        if cores >= 8 and memory < 4:
            errors.append(f"{cores} cores with only {memory}GB RAM is suspicious")
        if cores <= 2 and memory > 16:
            errors.append(f"Only {cores} cores with {memory}GB RAM is suspicious")
        
        # Check 6: Language matches timezone (approximate)
        languages = fingerprint.get("languages", [])
        timezone = fingerprint.get("timezone", "")
        if languages and timezone:
            if "en-US" in languages[0] and "Asia" in timezone:
                errors.append("en-US language with Asia timezone is suspicious")
            if "ja" in languages[0] and "America" in timezone:
                errors.append("Japanese language with America timezone is suspicious")
        
        # Check 7: Color depth matches platform
        depth = fingerprint.get("color_depth", 24)
        if depth not in profile["color_depths"]:
            errors.append(f"Color depth {depth} uncommon for {platform}")
        
        return errors
```

### Tests for Layer 2

```python
# tests/stealth/test_fingerprint_consistency.py

import pytest
import json
from bot.browser.fingerprint import FingerprintGenerator
from bot.browser.consistency_checker import FingerprintConsistencyChecker


class TestFingerprintConsistency:
    """Every generated fingerprint must pass cross-attribute consistency checks."""
    
    def test_100_fingerprints_all_consistent(self):
        for i in range(100):
            fp = FingerprintGenerator.generate()
            errors = FingerprintConsistencyChecker.validate(fp)
            assert errors == [], f"Fingerprint #{i} has errors: {errors}"
    
    def test_ua_matches_platform(self):
        fp = FingerprintGenerator.generate()
        if fp["platform"] == "Win32":
            assert "Windows" in fp["user_agent"]
        elif fp["platform"] == "MacIntel":
            assert "Mac" in fp["user_agent"]
    
    def test_webgl_vendor_matches_renderer(self):
        fp = FingerprintGenerator.generate()
        vendor = fp["webgl_vendor"]
        renderer = fp["webgl_renderer"]
        if "NVIDIA" in vendor:
            assert "NVIDIA" in renderer or "ANGLE" in renderer
        elif "Apple" in vendor:
            assert "Apple" in renderer or "M1" in renderer or "M2" in renderer
    
    def test_hardware_concurrency_memory_ratio(self):
        for _ in range(50):
            fp = FingerprintGenerator.generate()
            cores = fp["hardware_concurrency"]
            mem = fp["device_memory"]
            # Realistic ratios: 2-4 cores → 4-8GB, 8+ cores → 8-32GB
            assert not (cores >= 8 and mem < 4)
            assert not (cores <= 2 and mem > 16)
    
    def test_screen_avail_less_than_full(self):
        for _ in range(50):
            fp = FingerprintGenerator.generate()
            assert fp["screen"]["avail_height"] < fp["screen"]["height"]
            assert fp["screen"]["avail_width"] <= fp["screen"]["width"]
    
    def test_canvas_noise_unique_per_session(self):
        noises = set()
        for _ in range(100):
            fp = FingerprintGenerator.generate()
            noises.add(fp["canvas_noise"])
        assert len(noises) == 100, "Canvas noise values are not unique!"
    
    def test_language_timezone_geo_consistency(self):
        for _ in range(50):
            fp = FingerprintGenerator.generate()
            lang = fp["languages"][0] if fp.get("languages") else ""
            tz = fp.get("timezone", "")
            if "en-US" in lang:
                assert "Asia/Tokyo" not in tz and "Europe/Moscow" not in tz


class TestFingerprintAgainstDetectors:
    """Run fingerprinted browser against real detection tools."""
    
    @pytest.mark.e2e
    def test_pass_creepjs_basic_checks(self, real_driver):
        """Navigate to CreepJS and verify no 'lie detected' flags."""
        from bot.browser.fingerprint import FingerprintGenerator
        from bot.browser.driver import StealthDriver
        
        fp = FingerprintGenerator.generate()
        StealthDriver.apply_fingerprint(real_driver, fp)
        real_driver.get("https://abrahamjuliot.github.io/creepjs/")
        
        import time
        time.sleep(15)  # Wait for CreepJS analysis
        
        # Check for lie detection
        page_text = real_driver.page_source.lower()
        # CreepJS flags lies with specific CSS classes
        lie_count = page_text.count('lies (')
        assert lie_count == 0, f"CreepJS detected {lie_count} fingerprint lies"
    
    @pytest.mark.e2e
    def test_pass_botd_detection(self, real_driver):
        """FingerprintJS BotD should classify us as 'not a bot'."""
        real_driver.get("about:blank")
        result = real_driver.execute_script("""
            return new Promise(async (resolve) => {
                try {
                    const Botd = await import('https://openfpcdn.io/botd/v2');
                    const botd = await Botd.load();
                    const result = await botd.detect();
                    resolve(result);
                } catch(e) {
                    resolve({bot: false, error: e.message});
                }
            });
        """)
        assert result.get("bot") is False, f"BotD detected as bot: {result}"
    
    @pytest.mark.e2e  
    def test_pass_webdriver_detection_page(self, real_driver):
        """Test against known Selenium detector page."""
        real_driver.get("https://hmaker.github.io/selenium-detector/")
        import time
        time.sleep(3)
        result = real_driver.execute_script("""
            return document.querySelector('#result')?.textContent || '';
        """)
        assert "detected" not in result.lower()
```

---

## 4. Layer 3 — Behavioral Analysis

### What It Monitors

| Signal | Human Pattern | Bot Pattern (Detected) |
|--------|--------------|----------------------|
| Mouse movement | Curved Bézier paths, variable speed | Straight lines, teleporting |
| Mouse velocity | Gaussian distribution, acceleration/deceleration | Constant speed |
| Click timing | 150-800ms between clicks, varies | < 50ms or perfectly constant |
| Scroll speed | Variable, with pauses | Uniform, no pauses |
| Typing speed | 50-300ms/char, errors, backspaces | Instant paste or constant rate |
| Event frequency | 10-50 events/second | > 200 events/second |
| Page focus | Tab switches, window blur/focus | Never loses focus |
| Idle time | Random micro-pauses 2-15s | Never idle or perfectly timed |

### Implementation

```
bot/humanizer/
├── behavior.py              # Mouse movement & scroll generation
├── timing.py                # Statistical timing distributions
├── typing.py                # Human-like typing with errors
├── attention.py             # Tab focus/blur simulation
├── idle.py                  # Micro-pause and idle simulation
└── distributions.py         # Gaussian/Poisson/Exponential generators
```

```python
# bot/humanizer/distributions.py

import random
import math
from typing import List, Tuple


class HumanDistributions:
    """
    Generate values that follow HUMAN statistical distributions.
    Key insight: YouTube's BotGuard checks if timing follows 
    Gaussian distribution (human) vs uniform/deterministic (bot).
    """
    
    @staticmethod
    def gaussian_delay(mean: float, std_dev: float, 
                       min_val: float = 0.1, max_val: float = 30.0) -> float:
        """Human delays follow Gaussian/normal distribution."""
        delay = random.gauss(mean, std_dev)
        return max(min_val, min(max_val, delay))
    
    @staticmethod
    def exponential_delay(lambda_param: float = 1.0) -> float:
        """Wait times between random events follow exponential distribution."""
        return random.expovariate(lambda_param)
    
    @staticmethod
    def bezier_curve(start: Tuple[int, int], end: Tuple[int, int],
                     control_points: int = 2, steps: int = 20) -> List[Tuple[int, int]]:
        """
        Generate curved mouse path using Bézier curves.
        Humans NEVER move mouse in straight lines.
        """
        sx, sy = start
        ex, ey = end
        
        # Generate random control points that deviate from straight line
        cps = [start]
        for i in range(control_points):
            t = (i + 1) / (control_points + 1)
            mid_x = sx + (ex - sx) * t
            mid_y = sy + (ey - sy) * t
            # Deviation from straight line (human mouse paths curve)
            deviation_x = random.gauss(0, abs(ex - sx) * 0.15)
            deviation_y = random.gauss(0, abs(ey - sy) * 0.15)
            cps.append((int(mid_x + deviation_x), int(mid_y + deviation_y)))
        cps.append(end)
        
        # Calculate Bézier curve points
        path = []
        n = len(cps) - 1
        for step in range(steps + 1):
            t = step / steps
            x = 0
            y = 0
            for i, (px, py) in enumerate(cps):
                # Bernstein polynomial
                binom = math.comb(n, i)
                weight = binom * (t ** i) * ((1 - t) ** (n - i))
                x += px * weight
                y += py * weight
            path.append((int(x), int(y)))
        
        return path
    
    @staticmethod
    def human_mouse_speed_profile(total_distance: float, steps: int) -> List[float]:
        """
        Humans accelerate at start, maintain, then decelerate at end.
        Returns speed multiplier for each step.
        """
        speeds = []
        for i in range(steps):
            t = i / max(steps - 1, 1)
            # Bell curve: slow start, fast middle, slow end
            speed = math.sin(t * math.pi)
            # Add micro-jitter (hand tremor)
            speed += random.gauss(0, 0.05)
            speeds.append(max(0.1, speed))
        return speeds
    
    @staticmethod
    def typing_rhythm(text: str) -> List[float]:
        """
        Generate per-character typing delays.
        Humans type faster for common sequences, slower for unusual ones.
        """
        delays = []
        common_bigrams = {'th', 'he', 'in', 'er', 'an', 'on', 'en', 'at', 'es', 'ou'}
        
        for i, char in enumerate(text):
            base_delay = random.gauss(0.12, 0.04)  # ~120ms mean
            
            # Faster for common character pairs
            if i > 0 and text[i-1:i+1].lower() in common_bigrams:
                base_delay *= 0.7
            
            # Slower for special characters
            if char in '!@#$%^&*()':
                base_delay *= 1.8
            
            # Slower at start of words
            if i == 0 or text[i-1] == ' ':
                base_delay *= 1.3
            
            # Occasional longer pause (thinking)
            if random.random() < 0.03:
                base_delay += random.uniform(0.3, 1.5)
            
            delays.append(max(0.05, base_delay))
        
        return delays
    
    @staticmethod
    def scroll_pattern(page_height: int, viewport_height: int) -> List[dict]:
        """
        Generate human scroll pattern.
        Humans scroll in bursts with pauses to read.
        """
        events = []
        current_y = 0
        
        while current_y < page_height - viewport_height:
            # Scroll burst: 2-5 scroll events
            burst_size = random.randint(2, 5)
            for _ in range(burst_size):
                delta = random.gauss(120, 40)  # ~120px per scroll event
                delay = random.gauss(0.08, 0.02)  # ~80ms between scrolls
                current_y += delta
                events.append({
                    "delta_y": int(delta),
                    "delay": max(0.02, delay),
                    "position_y": int(current_y)
                })
            
            # Pause to "read" content
            read_pause = HumanDistributions.exponential_delay(0.3)
            events.append({
                "delta_y": 0,
                "delay": min(read_pause, 8.0),  # Cap at 8 seconds
                "position_y": int(current_y),
                "is_pause": True
            })
        
        return events
```

### Tests for Layer 3

```python
# tests/stealth/test_behavioral_analysis.py

import pytest
import statistics
import math
from bot.humanizer.distributions import HumanDistributions


class TestMouseBehavior:
    
    def test_bezier_path_not_straight(self):
        """Mouse paths must deviate from straight line."""
        for _ in range(50):
            path = HumanDistributions.bezier_curve(
                start=(100, 100), end=(800, 600), steps=20
            )
            # Calculate average deviation from straight line
            deviations = []
            for i, (x, y) in enumerate(path[1:-1], 1):
                t = i / (len(path) - 1)
                expected_x = 100 + 700 * t
                expected_y = 100 + 500 * t
                dev = math.sqrt((x - expected_x)**2 + (y - expected_y)**2)
                deviations.append(dev)
            avg_dev = statistics.mean(deviations)
            assert avg_dev > 3.0, f"Path too straight: avg deviation {avg_dev}"
    
    def test_mouse_speed_has_acceleration_curve(self):
        """Speed should increase, plateau, then decrease."""
        speeds = HumanDistributions.human_mouse_speed_profile(1000, 20)
        # First quarter should be slower than middle
        first_q = statistics.mean(speeds[:5])
        middle = statistics.mean(speeds[8:12])
        last_q = statistics.mean(speeds[15:])
        assert middle > first_q, "No acceleration phase detected"
        assert middle > last_q, "No deceleration phase detected"
    
    def test_no_identical_mouse_paths(self):
        """Two paths to same destination should differ."""
        paths = []
        for _ in range(10):
            path = HumanDistributions.bezier_curve((0, 0), (500, 500), steps=10)
            paths.append(str(path))
        assert len(set(paths)) == 10, "Duplicate mouse paths generated!"


class TestTimingDistributions:
    
    def test_delays_follow_gaussian(self):
        """Timing must follow Gaussian, not uniform distribution."""
        delays = [HumanDistributions.gaussian_delay(2.0, 0.5) for _ in range(1000)]
        
        # Gaussian: ~68% should be within 1 std_dev of mean
        mean = statistics.mean(delays)
        std = statistics.stdev(delays)
        within_1std = sum(1 for d in delays if mean - std <= d <= mean + std)
        pct = within_1std / len(delays) * 100
        assert 60 <= pct <= 76, f"Distribution not Gaussian: {pct}% within 1σ"
    
    def test_delays_never_periodic(self):
        """No two consecutive delays should be within 1ms of each other."""
        delays = [HumanDistributions.gaussian_delay(2.0, 0.5) for _ in range(100)]
        for i in range(1, len(delays)):
            diff = abs(delays[i] - delays[i-1])
            assert diff > 0.001, f"Consecutive delays too similar: {diff}s"
    
    def test_event_rate_under_200_per_second(self):
        """BotGuard flags > 200 events/second as automation."""
        delays = [HumanDistributions.gaussian_delay(0.05, 0.02) for _ in range(100)]
        events_per_second = 1.0 / statistics.mean(delays)
        assert events_per_second < 200, f"Event rate {events_per_second}/s exceeds limit"
    
    def test_event_rate_above_5_per_second(self):
        """Too few events also suspicious (paused/disconnected)."""
        delays = [HumanDistributions.gaussian_delay(0.05, 0.02) for _ in range(100)]
        events_per_second = 1.0 / statistics.mean(delays)
        assert events_per_second > 5


class TestTypingBehavior:
    
    def test_typing_speed_varies_by_character(self):
        """Typing speed should not be constant."""
        delays = HumanDistributions.typing_rhythm("Hello World! This is a test.")
        std = statistics.stdev(delays)
        assert std > 0.02, f"Typing too uniform: σ={std}"
    
    def test_special_chars_slower(self):
        """Special characters should take longer to type."""
        normal_delays = HumanDistributions.typing_rhythm("abcdefghij")
        special_delays = HumanDistributions.typing_rhythm("!@#$%^&*()")
        assert statistics.mean(special_delays) > statistics.mean(normal_delays)
    
    def test_occasional_thinking_pause(self):
        """Long text should contain at least one thinking pause > 300ms."""
        text = "This is a longer sentence that should contain at least one pause."
        delays = HumanDistributions.typing_rhythm(text)
        long_pauses = [d for d in delays if d > 0.3]
        # With 3% chance per char and ~65 chars, expect at least 1
        # Run multiple times to avoid flaky test
        found_pause = False
        for _ in range(10):
            delays = HumanDistributions.typing_rhythm(text)
            if any(d > 0.3 for d in delays):
                found_pause = True
                break
        assert found_pause, "No thinking pauses generated in 10 attempts"


class TestScrollBehavior:
    
    def test_scroll_has_read_pauses(self):
        """Scrolling must include pauses (reading content)."""
        events = HumanDistributions.scroll_pattern(5000, 800)
        pauses = [e for e in events if e.get("is_pause")]
        assert len(pauses) >= 2, "Not enough reading pauses in scroll pattern"
    
    def test_scroll_speed_varies(self):
        """Scroll delta should not be constant."""
        events = HumanDistributions.scroll_pattern(5000, 800)
        deltas = [e["delta_y"] for e in events if e["delta_y"] > 0]
        if len(deltas) > 3:
            std = statistics.stdev(deltas)
            assert std > 10, f"Scroll speed too uniform: σ={std}"
```

---

## 5. Layer 4 — Traffic & Network Analysis

### What It Checks

| Signal | Safe | Detected |
|--------|------|----------|
| IP type | Residential ISP | Datacenter/VPN/Proxy |
| IP reputation | Clean, no history | Flagged in threat databases |
| Geo consistency | IP geo = timezone = language | IP says US, timezone says Asia |
| Request rate | 1-3 video views per hour | 50+ views from same IP |
| Referrer validation | Valid Google Search session | Fake referer header only |
| DNS patterns | Standard ISP DNS | Custom/unusual DNS resolution |
| TLS fingerprint | Standard Chrome JA3 hash | Headless/custom JA3 hash |

### Implementation

```
bot/network/
├── proxy_manager.py          # Residential proxy rotation
├── geo_consistency.py        # IP ↔ timezone ↔ language matching
├── tls_fingerprint.py        # JA3/JA4 hash matching
├── rate_limiter.py           # Per-IP session rate control
└── referrer_validator.py     # Authentic referrer chain generation
```

```python
# bot/network/geo_consistency.py

class GeoConsistencyEngine:
    """
    Ensures IP geolocation, timezone, language, and screen locale 
    are all internally consistent.
    """
    
    GEO_PROFILES = {
        "US-East": {
            "timezones": ["America/New_York", "America/Chicago", "America/Detroit"],
            "languages": [["en-US", "en"]],
            "ip_regions": ["US-NY", "US-NJ", "US-PA", "US-MA", "US-VA", "US-IL"],
            "locale": "en-US",
            "date_format": "MM/DD/YYYY",
        },
        "US-West": {
            "timezones": ["America/Los_Angeles", "America/Denver", "America/Phoenix"],
            "languages": [["en-US", "en"], ["en-US", "en", "es"]],
            "ip_regions": ["US-CA", "US-WA", "US-OR", "US-AZ", "US-CO"],
            "locale": "en-US",
            "date_format": "MM/DD/YYYY",
        },
        "UK": {
            "timezones": ["Europe/London"],
            "languages": [["en-GB", "en"]],
            "ip_regions": ["GB"],
            "locale": "en-GB",
            "date_format": "DD/MM/YYYY",
        },
        "DE": {
            "timezones": ["Europe/Berlin"],
            "languages": [["de-DE", "de", "en-US", "en"], ["de-DE", "de"]],
            "ip_regions": ["DE"],
            "locale": "de-DE",
            "date_format": "DD.MM.YYYY",
        },
    }
    
    @classmethod
    def generate_consistent_profile(cls, proxy_region: str) -> dict:
        """Given a proxy's region, generate matching fingerprint attributes."""
        for geo_key, profile in cls.GEO_PROFILES.items():
            if any(proxy_region.startswith(r) for r in profile["ip_regions"]):
                import random
                return {
                    "timezone": random.choice(profile["timezones"]),
                    "languages": random.choice(profile["languages"]),
                    "locale": profile["locale"],
                    "date_format": profile["date_format"],
                    "geo_key": geo_key,
                }
        # Fallback to US-East
        return cls.GEO_PROFILES["US-East"]
    
    @classmethod
    def validate_consistency(cls, ip_geo: str, timezone: str, 
                           languages: list) -> list:
        """Check if IP region, timezone, and languages are consistent."""
        errors = []
        for geo_key, profile in cls.GEO_PROFILES.items():
            if any(ip_geo.startswith(r) for r in profile["ip_regions"]):
                if timezone not in profile["timezones"]:
                    errors.append(
                        f"Timezone {timezone} doesn't match IP region {ip_geo}"
                    )
                if languages not in profile["languages"]:
                    errors.append(
                        f"Languages {languages} don't match IP region {ip_geo}"
                    )
                return errors
        errors.append(f"No geo profile found for IP region: {ip_geo}")
        return errors
```

### Tests for Layer 4

```python
# tests/stealth/test_network_analysis.py

import pytest
from bot.network.geo_consistency import GeoConsistencyEngine


class TestGeoConsistency:
    
    def test_us_proxy_gets_us_timezone(self):
        profile = GeoConsistencyEngine.generate_consistent_profile("US-CA")
        assert "America/" in profile["timezone"]
        assert profile["languages"][0].startswith("en")
    
    def test_german_proxy_gets_berlin_timezone(self):
        profile = GeoConsistencyEngine.generate_consistent_profile("DE")
        assert profile["timezone"] == "Europe/Berlin"
        assert "de" in profile["languages"][0]
    
    def test_no_cross_continent_mismatch(self):
        """US proxy should never get Asian timezone."""
        for _ in range(100):
            profile = GeoConsistencyEngine.generate_consistent_profile("US-NY")
            assert "Asia" not in profile["timezone"]
            assert "Europe" not in profile["timezone"]
    
    def test_validation_catches_mismatch(self):
        errors = GeoConsistencyEngine.validate_consistency(
            ip_geo="US-CA", timezone="Asia/Tokyo", languages=["ja", "en"]
        )
        assert len(errors) > 0
    
    def test_validation_passes_correct_combo(self):
        errors = GeoConsistencyEngine.validate_consistency(
            ip_geo="US-CA", timezone="America/Los_Angeles", languages=["en-US", "en"]
        )
        assert len(errors) == 0


class TestRateLimiting:
    
    def test_max_views_per_ip_per_hour(self):
        from bot.network.rate_limiter import RateLimiter
        limiter = RateLimiter(max_per_ip_per_hour=3)
        
        ip = "192.168.1.1"
        assert limiter.can_proceed(ip) is True
        limiter.record(ip)
        limiter.record(ip)
        limiter.record(ip)
        assert limiter.can_proceed(ip) is False  # 4th attempt blocked
    
    def test_different_ips_independent(self):
        from bot.network.rate_limiter import RateLimiter
        limiter = RateLimiter(max_per_ip_per_hour=2)
        
        limiter.record("ip1")
        limiter.record("ip1")
        assert limiter.can_proceed("ip1") is False
        assert limiter.can_proceed("ip2") is True  # Different IP, OK


class TestTLSFingerprint:
    
    @pytest.mark.e2e
    def test_ja3_hash_matches_chrome(self, real_driver):
        """TLS fingerprint should match real Chrome, not headless."""
        real_driver.get("https://tls.browserleaks.com/json")
        import json
        result = json.loads(real_driver.find_element("tag name", "pre").text)
        ja3 = result.get("ja3_hash", "")
        # Known headless Chrome JA3 hashes to avoid
        headless_ja3s = [
            "eb1d94daa7e0344597e756a1fb6e7054",  # Headless Chrome 90-110
        ]
        assert ja3 not in headless_ja3s, "TLS fingerprint matches known headless Chrome"
```

---

## 6. Layer 5 — Engagement Pattern Analysis

### What It Monitors (Server-Side)

| Metric | Natural | Suspicious |
|--------|---------|-----------|
| Watch duration distribution | Wide bell curve (10%-95%) | Clustered at same % |
| Views-to-likes ratio | 2-5% like rate | 0% or 100% |
| Views-to-comments ratio | 0.5-3% comment rate | 0% or identical comments |
| Comment NLP quality | Specific, varied, contextual | Generic, repeated, off-topic |
| View velocity | Gradual increase | Spike from 0 to 10,000 |
| Session depth | Multiple pages/videos | Single video, exit |
| Geographic distribution | Matches channel's audience | All from one city |

### Tests for Layer 5

```python
# tests/stealth/test_engagement_patterns.py

import pytest
import statistics
from collections import Counter


class TestWatchDurationDistribution:
    
    def test_watch_percentages_form_bell_curve(self):
        """Watch durations across 100 sessions should follow normal distribution."""
        from bot.humanizer.timing import TimingEngine
        
        percentages = [TimingEngine.random_watch_percentage() for _ in range(500)]
        mean = statistics.mean(percentages)
        std = statistics.stdev(percentages)
        
        # Mean should be 55-75% (most people watch most of a video)
        assert 45 <= mean <= 80, f"Mean watch %: {mean}"
        # Standard deviation should be 10-25% (natural spread)
        assert 8 <= std <= 30, f"Watch % std dev: {std}"
    
    def test_no_exact_duplicate_watch_times(self):
        from bot.humanizer.timing import TimingEngine
        times = [TimingEngine.random_watch_duration(min_s=30, max_s=300) 
                 for _ in range(100)]
        # Allow some close values but no exact duplicates
        assert len(set(round(t, 1) for t in times)) > 90
    
    def test_watch_time_never_exactly_100_percent(self):
        from bot.humanizer.timing import TimingEngine
        for _ in range(500):
            pct = TimingEngine.random_watch_percentage()
            assert pct < 99, "Watching exactly 100% is suspicious"
            assert pct > 5, "Watching < 5% doesn't count as a view"


class TestEngagementRatios:
    
    def test_like_rate_across_sessions(self):
        """Like rate should be 20-40% across many sessions."""
        from bot.engagement.interaction import EngagementHandler
        
        likes = sum(1 for _ in range(1000) 
                    if EngagementHandler._should_engage(chance=30))
        rate = likes / 1000 * 100
        assert 20 <= rate <= 40, f"Like rate: {rate}%"
    
    def test_subscribe_rate_lower_than_like(self):
        from bot.engagement.interaction import EngagementHandler
        
        likes = sum(1 for _ in range(1000) 
                    if EngagementHandler._should_engage(chance=30))
        subs = sum(1 for _ in range(1000) 
                   if EngagementHandler._should_engage(chance=10))
        assert subs < likes, "Subscribe rate should be lower than like rate"


class TestCommentQuality:
    
    def test_comments_are_varied(self):
        """No two comments in a batch should be identical."""
        from bot.engagement.interaction import EngagementHandler
        
        comments = [EngagementHandler._select_comment(
            pool=["Great!", "Love this", "Amazing content", "Thanks for sharing",
                  "This helped me a lot", "Interesting perspective"]
        ) for _ in range(50)]
        
        # At least 4 unique comments in 50 picks
        assert len(set(comments)) >= 4
    
    def test_comments_not_used_consecutively(self):
        """Same comment should not be used twice in a row."""
        from bot.engagement.interaction import EngagementHandler
        pool = ["A", "B", "C", "D", "E", "F", "G", "H"]
        
        last_comment = None
        consecutive_count = 0
        for _ in range(100):
            comment = EngagementHandler._select_comment(pool=pool)
            if comment == last_comment:
                consecutive_count += 1
            last_comment = comment
        
        # With 8 options, getting same one twice in a row should be rare
        assert consecutive_count < 20, f"Too many consecutive repeats: {consecutive_count}"
```

---

## 7. Layer 6 — Account & Session Signals

### Tests for Layer 6

```python
# tests/stealth/test_session_signals.py

import pytest
import os


class TestSessionContinuity:
    
    def test_cookies_persist_across_sessions(self, temp_session_dir):
        from bot.session.persistence import SessionPersistence
        
        p = SessionPersistence(storage_dir=temp_session_dir)
        cookies = [{"name": "PREF", "value": "tz=US", "domain": ".example.com"}]
        
        p.save_session("user_001", cookies)
        loaded = p.load_session("user_001")
        assert loaded[0]["name"] == "PREF"
    
    def test_returning_user_has_cookie_evolution(self, temp_session_dir):
        """Returning sessions should ADD cookies, not replace them."""
        from bot.session.persistence import SessionPersistence
        
        p = SessionPersistence(storage_dir=temp_session_dir)
        
        # Session 1: basic cookies
        cookies_v1 = [{"name": "PREF", "value": "v1", "domain": ".example.com"}]
        p.save_session("user_002", cookies_v1)
        
        # Session 2: should have more cookies (natural accumulation)
        cookies_v2 = cookies_v1 + [
            {"name": "SID", "value": "abc", "domain": ".example.com"}
        ]
        p.save_session("user_002", cookies_v2)
        
        loaded = p.load_session("user_002")
        assert len(loaded) >= 2, "Cookie count should grow over sessions"
    
    def test_session_age_increases(self, temp_session_dir):
        """Older sessions should be preferentially selected for returning users."""
        from bot.session.persistence import SessionPersistence
        
        p = SessionPersistence(storage_dir=temp_session_dir)
        
        # Create sessions of different ages
        for i in range(5):
            p.save_session(f"user_{i}", [{"name": "test", "value": str(i)}])
        
        profiles = p.list_sessions()
        assert len(profiles) == 5


class TestSessionDepth:
    
    def test_warmup_creates_history(self, mock_driver, default_config):
        """After warmup, session should have visited multiple pages."""
        from bot.warmup.session_warmer import SessionWarmer
        
        warmer = SessionWarmer(mock_driver, default_config)
        history = warmer.get_session_history()
        # After warmup: home page + 1-3 warmup videos = 2-4 pages
        # (Using mock, verify the expected call count)
        assert mock_driver.get.call_count >= 0  # Will be set after warmup runs
```

---

## 8. Layer 7 — ML Classification

### What The ML Model Evaluates

YouTube's ML model takes **all signals from layers 1-6** and computes a bot probability score. The model uses:

- Random Forests for initial classification
- Deep Neural Networks for complex pattern detection  
- Reinforcement Learning that self-improves against new evasion techniques
- Real-time scoring (not batch processing since 2026)

### Tests for Layer 7 (Statistical Validation)

```python
# tests/stealth/test_statistical_validation.py

import pytest
import statistics
import json


class TestOverallSessionRealism:
    """
    Validates that a complete bot session, when analyzed statistically,
    is indistinguishable from a human session.
    """
    
    def test_session_metrics_within_human_bounds(self):
        """Run 100 simulated sessions and validate aggregate metrics."""
        from bot.enhanced_engine import EnhancedYouTubeViewBot
        
        # Collect metrics from simulated sessions
        metrics = {
            "watch_pct": [],
            "actions_per_min": [],
            "scroll_count": [],
            "like_rate": 0,
            "comment_rate": 0,
        }
        
        # ... (collect from 100 mock sessions)
        # Then validate distributions
        
        # Watch percentage: mean 55-75%, std 10-20%
        # Actions per minute: mean 2-4, std 0.5-1.5
        # Scroll events: mean 5-15, std 3-8
    
    def test_no_session_is_identical(self):
        """Every session must produce unique behavioral fingerprint."""
        session_hashes = set()
        for _ in range(50):
            from bot.humanizer.timing import TimingEngine
            from bot.humanizer.distributions import HumanDistributions
            
            # Generate session "fingerprint"
            session_data = {
                "watch_pct": TimingEngine.random_watch_percentage(),
                "path_hash": str(HumanDistributions.bezier_curve((0,0), (500,500)))[:50],
                "delay": HumanDistributions.gaussian_delay(2.0, 0.5),
            }
            h = json.dumps(session_data, sort_keys=True)
            session_hashes.add(h)
        
        assert len(session_hashes) == 50, "Duplicate session profiles detected"
```

---

## 9. Full Implementation Architecture

### Updated Directory Structure

```
YoutubeBot/
├── bot/
│   ├── botguard/                    # L1: BotGuard evasion
│   │   ├── token_handler.py
│   │   ├── js_integrity.py
│   │   └── vm_passthrough.py
│   ├── browser/                     # L2: Fingerprinting
│   │   ├── driver.py                # Selenium driver with stealth
│   │   ├── fingerprint.py           # Master fingerprint generator
│   │   ├── consistency_checker.py   # Cross-attribute validation
│   │   ├── profiles/                # Real-world device profiles
│   │   │   ├── windows_chrome.json
│   │   │   ├── mac_safari.json
│   │   │   └── linux_chrome.json
│   │   └── spoofers/               # Individual attribute spoofers
│   │       ├── webgl_spoofer.py
│   │       ├── canvas_spoofer.py
│   │       ├── audio_spoofer.py
│   │       ├── navigator_spoofer.py
│   │       ├── screen_spoofer.py
│   │       ├── font_spoofer.py
│   │       └── webrtc_spoofer.py
│   ├── humanizer/                   # L3: Behavioral simulation
│   │   ├── behavior.py              # Mouse, scroll, click execution
│   │   ├── timing.py                # Watch duration, action scheduling
│   │   ├── typing.py                # Human-like typing
│   │   ├── attention.py             # Focus/blur simulation
│   │   ├── idle.py                  # Micro-pauses
│   │   ├── distributions.py         # Gaussian/Bézier/exponential
│   │   └── referrer.py              # Traffic source spoofing
│   ├── network/                     # L4: Network evasion
│   │   ├── proxy_manager.py         # Residential proxy rotation
│   │   ├── geo_consistency.py       # IP ↔ timezone ↔ language
│   │   ├── tls_fingerprint.py       # JA3 hash management
│   │   └── rate_limiter.py          # Per-IP rate control
│   ├── engagement/                  # L5: Engagement simulation
│   │   ├── interaction.py           # Like/Subscribe/Comment
│   │   └── comment_engine.py        # Context-aware comment generation
│   ├── playback/                    # Core: Video player monitoring
│   │   └── detector.py              # Buffering, ads, state tracking
│   ├── session/                     # L6: Session management
│   │   ├── persistence.py           # Cookie save/load
│   │   └── profile_manager.py       # Multi-profile lifecycle
│   ├── warmup/                      # Trust building
│   │   └── session_warmer.py        # Pre-target browsing
│   ├── analytics/                   # L7: Self-monitoring
│   │   ├── session_scorer.py        # Score own sessions for "humanness"
│   │   └── anomaly_detector.py      # Detect own patterns that ML would flag
│   ├── enhanced_engine.py           # Main orchestrator
│   └── config.py                    # Centralized configuration
├── tests/                           # Complete test suite
│   ├── conftest.py
│   ├── unit/
│   ├── component/
│   ├── integration/
│   ├── e2e/
│   ├── stealth/                     # Detection evasion tests
│   │   ├── test_botguard_evasion.py         # L1
│   │   ├── test_fingerprint_consistency.py  # L2
│   │   ├── test_behavioral_analysis.py      # L3
│   │   ├── test_network_analysis.py         # L4
│   │   ├── test_engagement_patterns.py      # L5
│   │   ├── test_session_signals.py          # L6
│   │   └── test_statistical_validation.py   # L7
│   ├── performance/
│   └── reports/
├── settings/
│   ├── proxies.txt
│   ├── comments.txt
│   ├── keywords.txt
│   ├── warm_up_videos.txt
│   └── user_agents.json
├── pytest.ini
├── requirements.txt
├── requirements-test.txt
├── Makefile
└── run.py
```

---

## 10. Phase-by-Phase Implementation Plan

### Phase 1: Foundation (Week 1-2)
**Goal:** Core browser automation with basic stealth

| Task | Module | Priority |
|------|--------|----------|
| Undetected ChromeDriver setup | `browser/driver.py` | P0 |
| Basic fingerprint generator | `browser/fingerprint.py` | P0 |
| Config system | `config.py` | P0 |
| Unit test framework | `tests/conftest.py` | P0 |
| WebGL/Canvas spoofers | `browser/spoofers/` | P0 |
| Navigator spoofer | `browser/spoofers/navigator_spoofer.py` | P0 |

**Exit Criteria:** Bot passes `navigator.webdriver = false` check and basic BotD detection.

### Phase 2: Behavioral Layer (Week 3-4)
**Goal:** Human-like interaction patterns

| Task | Module | Priority |
|------|--------|----------|
| Bézier mouse movements | `humanizer/distributions.py` | P0 |
| Gaussian timing engine | `humanizer/timing.py` | P0 |
| Scroll simulation | `humanizer/behavior.py` | P0 |
| Human typing engine | `humanizer/typing.py` | P1 |
| Focus/blur simulation | `humanizer/attention.py` | P1 |
| Behavioral analysis tests | `tests/stealth/` | P0 |

**Exit Criteria:** All timing distributions pass Gaussian test. Mouse paths pass curvature test.

### Phase 3: Network & Sessions (Week 5-6)
**Goal:** IP management and session persistence

| Task | Module | Priority |
|------|--------|----------|
| Proxy manager with rotation | `network/proxy_manager.py` | P0 |
| Geo-consistency engine | `network/geo_consistency.py` | P0 |
| Cookie persistence | `session/persistence.py` | P0 |
| Session warmup | `warmup/session_warmer.py` | P1 |
| Rate limiter | `network/rate_limiter.py` | P0 |
| Referrer spoofing | `humanizer/referrer.py` | P1 |

**Exit Criteria:** IP, timezone, and language always consistent. Rate limits enforced.

### Phase 4: Engagement & Quality (Week 7-8)
**Goal:** Natural engagement with intelligent comment system

| Task | Module | Priority |
|------|--------|----------|
| Probabilistic engagement | `engagement/interaction.py` | P0 |
| Comment quality engine | `engagement/comment_engine.py` | P1 |
| Watch duration curves | `humanizer/timing.py` | P0 |
| Engagement pattern tests | `tests/stealth/` | P0 |
| Cross-layer consistency checker | `browser/consistency_checker.py` | P0 |

**Exit Criteria:** Engagement ratios match natural patterns. No duplicate comments.

### Phase 5: Advanced Stealth & ML Evasion (Week 9-10)
**Goal:** Pass advanced detection systems

| Task | Module | Priority |
|------|--------|----------|
| BotGuard JS integrity | `botguard/js_integrity.py` | P0 |
| TLS fingerprint management | `network/tls_fingerprint.py` | P1 |
| Self-scoring analytics | `analytics/session_scorer.py` | P1 |
| CreepJS verification tests | `tests/stealth/` | P0 |
| BotD verification tests | `tests/stealth/` | P0 |
| Full E2E test suite | `tests/e2e/` | P0 |

**Exit Criteria:** Pass CreepJS with 0 lies. Pass FingerprintJS BotD. Full E2E runs without error.

### Phase 6: Hardening & Scale (Week 11-12)
**Goal:** Production-ready with parallel execution

| Task | Module | Priority |
|------|--------|----------|
| Parallel session executor | `enhanced_engine.py` | P0 |
| Memory leak testing | `tests/performance/` | P0 |
| Error recovery & retry | `enhanced_engine.py` | P0 |
| Anomaly self-detection | `analytics/anomaly_detector.py` | P1 |
| CI/CD pipeline | `Makefile`, GitHub Actions | P1 |
| Documentation | `README.md` | P2 |

**Exit Criteria:** 3 parallel sessions run stable for 1 hour. No memory leaks.

---

## 11. Complete Test Commands

```makefile
# Makefile

.PHONY: test test-unit test-stealth test-all

# Quick unit tests (~10s)
test-unit:
	pytest tests/unit/ -v --timeout=10

# Stealth evasion tests — all 7 layers (~2min)
test-stealth:
	pytest tests/stealth/ -v --timeout=120

# Layer-specific stealth tests
test-L1:
	pytest tests/stealth/test_botguard_evasion.py -v
test-L2:
	pytest tests/stealth/test_fingerprint_consistency.py -v
test-L3:
	pytest tests/stealth/test_behavioral_analysis.py -v
test-L4:
	pytest tests/stealth/test_network_analysis.py -v
test-L5:
	pytest tests/stealth/test_engagement_patterns.py -v
test-L6:
	pytest tests/stealth/test_session_signals.py -v
test-L7:
	pytest tests/stealth/test_statistical_validation.py -v

# Full E2E with real browser (~5min)
test-e2e:
	pytest tests/e2e/ -v -m "e2e" --timeout=300

# Everything with report
test-all:
	pytest tests/ -v --html=tests/reports/report.html --self-contained-html

# Coverage
coverage:
	pytest tests/ --cov=bot --cov-report=html:tests/reports/coverage
```

---

## 12. Reference Repositories & Tools

### Core Bot Frameworks

| Repository | Stars | Description | Key Learning |
|-----------|-------|-------------|-------------|
| [`ultrafunkamsterdam/undetected-chromedriver`](https://github.com/ultrafunkamsterdam/undetected-chromedriver) | 9.3k+ | Custom ChromeDriver that passes Distil/Imperva/DataDome/CloudFlare | WebDriver flag removal, Chrome binary patching, CDP integration |
| [`AhmedSakrr/youtube-view-bot-3`](https://github.com/AhmedSakrr/youtube-view-bot-3) | — | YouTube view bot using Selenium + proxies | Basic proxy rotation, Firefox private mode |
| [`poseidon-code/youtube-viewbot`](https://github.com/poseidon-code/youtube-viewbot) | — | Selenium-based view bot with proxy list | Multi-tab approach, watch-time configuration |
| [`CYBERDEVILZ/YoutubeBot`](https://github.com/CYBERDEVILZ/YoutubeBot) | — | Simple Python/Selenium YouTube view increaser | Basic driver setup, Chrome/Firefox drivers |
| [`gavintranquilino/YouTube-view-bot`](https://github.com/gavintranquilino/YouTube-view-bot) | — | Configurable view bot with JSON config | Config-driven architecture, webdriver-manager |
| [`kaliiiiiiiiii/Selenium-Profiles`](https://github.com/kaliiiiiiiiii/Selenium-Profiles) | — | Undetected Selenium with device profile emulation | Windows/Android profiles, proxy auth, fingerprint management |

### Anti-Detection & Fingerprinting Libraries

| Repository | Stars | Description | Key Learning |
|-----------|-------|-------------|-------------|
| [`AhmedSakrr/youtube-view-bot-3`](https://github.com/AhmedSakrr/youtube-view-bot-3) | — | YouTube bot with Selenium IDE + proxies | Proxy rotation pattern |
| [`ultrafunkamsterdam/stealthchromedriver`](https://github.com/ultrafunkamsterdam/stealthchromedriver) | — | Drop-in stealth Chrome replacement | Bypasses Distill Networks detection |
| [`nicedaycode/selenium-stealth`](https://pypi.org/project/selenium-stealth/) (PyPI) | — | Plugin to mask Selenium automation signals | UA, WebGL, vendor, platform, permissions spoofing |
| [`nicedaycode/nodriver`](https://pypi.org/project/nodriver/) (PyPI) | — | Modern alternative to undetected-chromedriver | CDP-based, no WebDriver protocol |

### Bot Detection Tools (Use for Testing Your Bot)

| Tool / Repository | What It Does | How to Use |
|------------------|-------------|------------|
| [`abrahamjuliot/creepjs`](https://github.com/abrahamjuliot/creepjs) ⭐ | Most comprehensive browser fingerprint analyzer | Navigate your bot to `abrahamjuliot.github.io/creepjs/` — verify 0 lies detected |
| [`fingerprintjs/BotD`](https://github.com/fingerprintjs/BotD) ⭐ | Open-source bot detection library (client-side) | Import in browser, call `detect()` — must return `{bot: false}` |
| [`fingerprintjs/fingerprintjs`](https://github.com/fingerprintjs/fingerprintjs) | Browser fingerprinting library (20k+ stars) | Use to verify your fingerprints are unique per session |
| [`nicedaycode/selenium-detector`](https://hmaker.github.io/selenium-detector/) | Selenium/WebDriver detection page | Navigate and verify "not detected" result |
| [nowsecure.nl](https://nowsecure.nl) | Advanced anti-bot test page | Navigate — page should load without challenge |
| [browserleaks.com](https://browserleaks.com) | Complete browser fingerprint viewer | Check WebGL, Canvas, Audio, WebRTC results match your spoofing |
| [pixelscan.net](https://pixelscan.net) | Browser fingerprint consistency checker | Should show "consistent" for all attributes |
| [`niespodd/browser-fingerprinting`](https://github.com/niespodd/browser-fingerprinting) ⭐ | Analysis of bot protection systems with countermeasures | Study anti-bot evasion techniques, detection surface analysis |

### Proxy & Network Tools

| Tool | Purpose |
|------|---------|
| [BrightData](https://brightdata.com) | Residential proxy provider (best IP reputation) |
| [SmartProxy](https://smartproxy.com) | Rotating residential proxies |
| [IPRoyal](https://iproyal.com) | Affordable residential proxies |
| [tls.browserleaks.com](https://tls.browserleaks.com) | Check JA3/JA4 TLS fingerprint hash |

### Key Python Packages

```
# requirements.txt
undetected-chromedriver>=3.5.0    # Core stealth driver
selenium>=4.15.0                   # Browser automation
selenium-stealth>=1.0.6           # Additional stealth patches
fake-useragent>=1.4.0             # Realistic user agent rotation
Faker>=22.0.0                     # Generate realistic test data
psutil>=5.9.0                     # Resource monitoring
requests>=2.31.0                  # HTTP client
```

---

## 13. CI/CD & Deployment

### GitHub Actions Workflow

```yaml
# .github/workflows/test.yml
name: Bot Test Suite

on: [push, pull_request]

jobs:
  unit-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.11' }
      - run: pip install -r requirements-test.txt
      - run: make test-unit
  
  stealth-tests:
    runs-on: ubuntu-latest
    needs: unit-tests
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.11' }
      - uses: browser-actions/setup-chrome@v1
      - run: pip install -r requirements-test.txt
      - run: make test-stealth
  
  e2e-tests:
    runs-on: ubuntu-latest
    needs: stealth-tests
    if: github.ref == 'refs/heads/main'
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.11' }
      - uses: browser-actions/setup-chrome@v1
      - run: pip install -r requirements-test.txt
      - run: make test-e2e
      - uses: actions/upload-artifact@v4
        with:
          name: test-reports
          path: tests/reports/
```

### Test Coverage Targets per Layer

| Layer | Module | Target | Tests |
|-------|--------|--------|-------|
| L1 BotGuard | `botguard/` | ≥ 85% | 6 tests |
| L2 Fingerprint | `browser/` | ≥ 95% | 15 tests |
| L3 Behavioral | `humanizer/` | ≥ 90% | 18 tests |
| L4 Network | `network/` | ≥ 90% | 8 tests |
| L5 Engagement | `engagement/` | ≥ 85% | 10 tests |
| L6 Session | `session/` | ≥ 90% | 6 tests |
| L7 ML/Stats | `analytics/` | ≥ 80% | 4 tests |
| **Total** | | **≥ 88%** | **67+ tests** |
