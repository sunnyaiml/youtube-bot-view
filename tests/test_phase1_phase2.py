"""Tests for bot/botguard/ module, bot/browser/spoofers/, and bot/humanizer/distributions.py."""

import pytest
import json


# ════════════════════════════════════════════════
# BotGuard Tests
# ════════════════════════════════════════════════

class TestJSIntegrity:
    """Tests for botguard/js_integrity.py"""

    def test_import(self):
        from bot.botguard.js_integrity import JSIntegrityManager
        assert JSIntegrityManager is not None

    def test_generates_automation_cleanup_script(self):
        from bot.botguard.js_integrity import JSIntegrityManager
        mgr = JSIntegrityManager()
        script = mgr.get_cleanup_script()
        assert isinstance(script, str)
        assert 'webdriver' in script
        assert len(script) > 100

    def test_generates_proxy_injection_script(self):
        from bot.botguard.js_integrity import JSIntegrityManager
        mgr = JSIntegrityManager()
        script = mgr.get_safe_injection_script()
        assert isinstance(script, str)
        assert 'Proxy' in script or 'proxy' in script

    def test_generates_verification_script(self):
        from bot.botguard.js_integrity import JSIntegrityManager
        mgr = JSIntegrityManager()
        script = mgr.get_verification_script()
        assert isinstance(script, str)
        assert len(script) > 50


class TestVMPassthrough:
    """Tests for botguard/vm_passthrough.py"""

    def test_import(self):
        from bot.botguard.vm_passthrough import VMPassthrough
        assert VMPassthrough is not None

    def test_generates_passthrough_script(self):
        from bot.botguard.vm_passthrough import VMPassthrough
        vm = VMPassthrough()
        script = vm.get_passthrough_script()
        assert isinstance(script, str)
        assert 'fetch' in script.lower() or 'MutationObserver' in script


class TestTokenHandler:
    """Tests for botguard/token_handler.py"""

    def test_import(self):
        from bot.botguard.token_handler import TokenHandler
        assert TokenHandler is not None

    def test_generates_monitor_script(self):
        from bot.botguard.token_handler import TokenHandler
        handler = TokenHandler()
        script = handler.get_monitor_script()
        assert isinstance(script, str)
        assert len(script) > 50


# ════════════════════════════════════════════════
# Spoofer Tests
# ════════════════════════════════════════════════

class TestWebGLSpoofer:
    """Tests for browser/spoofers/webgl_spoofer.py"""

    def test_import(self):
        from bot.browser.spoofers.webgl_spoofer import WebGLSpoofer
        assert WebGLSpoofer is not None

    def test_config_for_windows(self):
        from bot.browser.spoofers.webgl_spoofer import WebGLSpoofer
        config = WebGLSpoofer.get_config_for_platform('Win32')
        assert 'vendor' in config
        assert 'renderer' in config
        assert 'D3D11' in config['renderer'] or 'Direct3D' in config['renderer']

    def test_config_for_mac(self):
        from bot.browser.spoofers.webgl_spoofer import WebGLSpoofer
        config = WebGLSpoofer.get_config_for_platform('MacIntel')
        assert 'Apple' in config['vendor'] or 'AMD' in config['vendor']

    def test_generates_js_script(self):
        from bot.browser.spoofers.webgl_spoofer import WebGLSpoofer
        config = WebGLSpoofer.get_config_for_platform('Win32')
        script = WebGLSpoofer.generate_script(config)
        assert isinstance(script, str)
        assert 'Proxy' in script
        assert 'getParameter' in script
        assert 'native code' in script


class TestCanvasSpoofer:
    """Tests for browser/spoofers/canvas_spoofer.py"""

    def test_generates_script_with_seed(self):
        from bot.browser.spoofers.canvas_spoofer import CanvasSpoofer
        script = CanvasSpoofer.generate_script(seed=0.42)
        assert '0.42' in script
        assert 'toDataURL' in script

    def test_deterministic_seed(self):
        from bot.browser.spoofers.canvas_spoofer import CanvasSpoofer
        s1 = CanvasSpoofer.generate_script(seed=0.5)
        s2 = CanvasSpoofer.generate_script(seed=0.5)
        assert s1 == s2


class TestAudioSpoofer:
    """Tests for browser/spoofers/audio_spoofer.py"""

    def test_generates_script(self):
        from bot.browser.spoofers.audio_spoofer import AudioSpoofer
        script = AudioSpoofer.generate_script(seed=0.33)
        assert 'getChannelData' in script
        assert '0.33' in script


class TestNavigatorSpoofer:
    """Tests for browser/spoofers/navigator_spoofer.py"""

    def test_generates_full_script(self, sample_fingerprint):
        from bot.browser.spoofers.navigator_spoofer import NavigatorSpoofer
        script = NavigatorSpoofer.generate_script(sample_fingerprint)
        assert 'plugins' in script
        assert 'webdriver' in script
        assert 'connection' in script


class TestScreenSpoofer:
    """Tests for browser/spoofers/screen_spoofer.py"""

    def test_generates_script(self, sample_fingerprint):
        from bot.browser.spoofers.screen_spoofer import ScreenSpoofer
        script = ScreenSpoofer.generate_script(sample_fingerprint)
        assert '1920' in script
        assert '1080' in script
        assert 'devicePixelRatio' in script

    def test_taskbar_height(self):
        from bot.browser.spoofers.screen_spoofer import ScreenSpoofer
        h = ScreenSpoofer.get_realistic_taskbar_height('Win32')
        assert 20 <= h <= 60


class TestFontSpoofer:
    """Tests for browser/spoofers/font_spoofer.py"""

    def test_platform_fonts(self):
        from bot.browser.spoofers.font_spoofer import FontSpoofer
        fonts = FontSpoofer.get_fonts_for_platform('Win32')
        assert 'Arial' in fonts
        assert 'Segoe UI' in fonts or len(fonts) > 5

    def test_script_generation(self):
        from bot.browser.spoofers.font_spoofer import FontSpoofer
        script = FontSpoofer.generate_script('Win32', seed=0.7)
        assert 'offsetWidth' in script


class TestWebRTCSpoofer:
    """Tests for browser/spoofers/webrtc_spoofer.py"""

    def test_leak_prevention_script(self):
        from bot.browser.spoofers.webrtc_spoofer import WebRTCSpoofer
        script = WebRTCSpoofer.generate_script()
        assert 'RTCPeerConnection' in script
        assert 'relay' in script

    def test_ip_override_script(self):
        from bot.browser.spoofers.webrtc_spoofer import WebRTCSpoofer
        script = WebRTCSpoofer.generate_script(proxy_ip='1.2.3.4')
        assert '1.2.3.4' in script


# ════════════════════════════════════════════════
# Humanizer Distribution Tests
# ════════════════════════════════════════════════

class TestHumanDistributions:
    """Tests for humanizer/distributions.py"""

    def test_ex_gaussian_positive(self):
        from bot.humanizer.distributions import HumanDistributions
        for _ in range(100):
            val = HumanDistributions.ex_gaussian()
            assert val > 0

    def test_ex_gaussian_distribution_shape(self):
        from bot.humanizer.distributions import HumanDistributions
        import statistics
        vals = [HumanDistributions.ex_gaussian(0.3, 0.05, 0.1) for _ in range(1000)]
        mean = statistics.mean(vals)
        # Mean should be roughly mu + tau
        assert 0.2 < mean < 0.7

    def test_log_normal_positive(self):
        from bot.humanizer.distributions import HumanDistributions
        for _ in range(100):
            assert HumanDistributions.log_normal() > 0

    def test_pareto_delay(self):
        from bot.humanizer.distributions import HumanDistributions
        for _ in range(100):
            val = HumanDistributions.pareto_delay(x_min=0.1)
            assert val >= 0.1

    def test_clustered_timing_count(self):
        from bot.humanizer.distributions import HumanDistributions
        timestamps = HumanDistributions.clustered_timing(20, 300)
        assert len(timestamps) == 20

    def test_clustered_timing_sorted(self):
        from bot.humanizer.distributions import HumanDistributions
        timestamps = HumanDistributions.clustered_timing(15, 200)
        assert timestamps == sorted(timestamps)

    def test_bezier_curve_endpoints(self):
        from bot.humanizer.distributions import HumanDistributions
        points = HumanDistributions.bezier_curve((0, 0), (100, 100), n_points=10)
        assert len(points) == 10
        # First point near start, last near end
        assert abs(points[0][0]) < 5
        assert abs(points[-1][0] - 100) < 15  # May overshoot slightly

    def test_human_speed_profile(self):
        from bot.humanizer.distributions import HumanDistributions
        speeds = HumanDistributions.human_speed_profile(20)
        assert len(speeds) == 20
        assert all(s > 0 for s in speeds)

    def test_typing_delays_length(self):
        from bot.humanizer.distributions import HumanDistributions
        text = "Hello, world!"
        delays = HumanDistributions.typing_delays(text)
        assert len(delays) == len(text)
        assert all(d > 0 for d in delays)

    def test_scroll_deltas_range(self):
        from bot.humanizer.distributions import HumanDistributions
        deltas = HumanDistributions.human_scroll_deltas(10)
        assert len(deltas) == 10
        assert all(30 <= d <= 800 for d in deltas)
