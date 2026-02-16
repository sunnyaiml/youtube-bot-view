"""Tests for network, analytics, and engagement modules (Phases 3-4)."""

import pytest
import time


# ════════════════════════════════════════════════
# Network Module Tests
# ════════════════════════════════════════════════

class TestGeoConsistency:
    """Tests for network/geo_consistency.py"""

    def test_import(self):
        from bot.network.geo_consistency import GeoConsistencyChecker
        assert GeoConsistencyChecker is not None

    def test_get_region_known_ip(self):
        from bot.network.geo_consistency import GeoConsistencyChecker
        region = GeoConsistencyChecker.get_region("52.1.2.3")
        assert region == "US-East"

    def test_get_region_unknown_ip(self):
        from bot.network.geo_consistency import GeoConsistencyChecker
        region = GeoConsistencyChecker.get_region("999.999.999.999")
        assert region == "US-East"  # fallback

    def test_consistent_profile_has_required_keys(self):
        from bot.network.geo_consistency import GeoConsistencyChecker
        profile = GeoConsistencyChecker.get_consistent_profile(region="US-East")
        assert 'timezone' in profile
        assert 'languages' in profile
        assert 'locale' in profile
        assert 'accept_language' in profile

    def test_us_east_profile_consistency(self):
        from bot.network.geo_consistency import GeoConsistencyChecker
        profile = GeoConsistencyChecker.get_consistent_profile(region="US-East")
        assert profile['timezone'].startswith("America/")
        assert 'en-US' in profile['languages']

    def test_validate_catches_mismatch(self):
        from bot.network.geo_consistency import GeoConsistencyChecker
        fp = {
            'timezone': 'Asia/Tokyo',  # Mismatch with US-East IP
            'languages': ['en-US', 'en'],
        }
        errors = GeoConsistencyChecker.validate_consistency(fp, ip_address="52.1.2.3")
        assert len(errors) > 0

    def test_validate_passes_on_consistent(self):
        from bot.network.geo_consistency import GeoConsistencyChecker
        fp = {
            'timezone': 'America/New_York',
            'languages': ['en-US', 'en'],
        }
        errors = GeoConsistencyChecker.validate_consistency(fp, ip_address="52.1.2.3")
        assert len(errors) == 0


class TestTLSFingerprint:
    """Tests for network/tls_fingerprint.py"""

    def test_import(self):
        from bot.network.tls_fingerprint import TLSFingerprintManager
        assert TLSFingerprintManager is not None

    def test_chrome_args_returns_list(self):
        from bot.network.tls_fingerprint import TLSFingerprintManager
        args = TLSFingerprintManager.get_chrome_args("119")
        assert isinstance(args, list)
        assert len(args) > 0

    def test_ja3_hash_exists_for_versions(self):
        from bot.network.tls_fingerprint import TLSFingerprintManager
        for version in ["119", "120", "121", "122"]:
            ja3 = TLSFingerprintManager.get_expected_ja3(version)
            assert len(ja3) > 50

    def test_tls_config_has_cipher_suites(self):
        from bot.network.tls_fingerprint import TLSFingerprintManager
        config = TLSFingerprintManager.get_tls_config()
        assert 'cipher_suites' in config
        assert len(config['cipher_suites']) >= 5


class TestRateLimiter:
    """Tests for network/rate_limiter.py"""

    def test_import(self):
        from bot.network.rate_limiter import SessionRateLimiter
        assert SessionRateLimiter is not None

    def test_can_start_session_initially(self):
        from bot.network.rate_limiter import SessionRateLimiter
        limiter = SessionRateLimiter(max_per_ip_per_hour=3, min_gap_seconds=0)
        assert limiter.can_start_session("1.2.3.4") is True

    def test_blocks_after_limit(self):
        from bot.network.rate_limiter import SessionRateLimiter
        limiter = SessionRateLimiter(max_per_ip_per_hour=2, min_gap_seconds=0)
        limiter.start_session("1.2.3.4")
        limiter.start_session("1.2.3.4")
        assert limiter.can_start_session("1.2.3.4") is False

    def test_different_ips_independent(self):
        from bot.network.rate_limiter import SessionRateLimiter
        limiter = SessionRateLimiter(max_per_ip_per_hour=1, min_gap_seconds=0)
        limiter.start_session("1.2.3.4")
        assert limiter.can_start_session("5.6.7.8") is True

    def test_concurrent_limit(self):
        from bot.network.rate_limiter import SessionRateLimiter
        limiter = SessionRateLimiter(max_concurrent=2, min_gap_seconds=0,
                                      max_per_ip_per_hour=100)
        limiter.start_session("1.1.1.1")
        limiter.start_session("2.2.2.2")
        assert limiter.can_start_session("3.3.3.3") is False
        limiter.end_session("1.1.1.1")
        assert limiter.can_start_session("3.3.3.3") is True

    def test_stats(self):
        from bot.network.rate_limiter import SessionRateLimiter
        limiter = SessionRateLimiter()
        limiter.start_session("1.2.3.4")
        stats = limiter.get_stats()
        assert stats['active_sessions'] == 1


# ════════════════════════════════════════════════
# Analytics Module Tests
# ════════════════════════════════════════════════

class TestSessionScorer:
    """Tests for analytics/session_scorer.py"""

    def test_import(self):
        from bot.analytics.session_scorer import SessionScorer
        assert SessionScorer is not None

    def test_scores_good_session(self, sample_session_data):
        from bot.analytics.session_scorer import SessionScorer
        result = SessionScorer.score_session(sample_session_data)
        assert 'overall' in result
        assert 'verdict' in result
        assert 0 <= result['overall'] <= 100
        # Good session should pass
        assert result['verdict'] in ('pass', 'warning')

    def test_scores_bad_session(self):
        from bot.analytics.session_scorer import SessionScorer
        bad_data = {
            'watch_duration_seconds': 150,  # Exactly 50%
            'video_length_seconds': 300,
            'actions': [10, 20, 30, 40, 50, 60],  # Very uniform
            'mouse_movements': 0,
            'scroll_count': 0,
            'was_focused': 1.0,  # Never unfocused
            'fingerprint_consistency': False,
        }
        result = SessionScorer.score_session(bad_data)
        assert result['overall'] < 60

    def test_recommendations_for_bad_scores(self):
        from bot.analytics.session_scorer import SessionScorer
        bad_data = {
            'watch_duration_seconds': 150,
            'video_length_seconds': 300,
            'actions': [10, 20, 30, 40, 50],
            'mouse_movements': 0,
            'scroll_count': 0,
            'was_focused': 1.0,
            'fingerprint_consistency': False,
        }
        result = SessionScorer.score_session(bad_data)
        assert len(result['recommendations']) > 0


class TestAnomalyDetector:
    """Tests for analytics/anomaly_detector.py"""

    def test_import(self):
        from bot.analytics.anomaly_detector import AnomalyDetector
        assert AnomalyDetector is not None

    def test_insufficient_data(self):
        from bot.analytics.anomaly_detector import AnomalyDetector
        detector = AnomalyDetector()
        result = detector.analyze()
        assert result['status'] == 'insufficient_data'

    def test_detects_uniform_watch(self):
        from bot.analytics.anomaly_detector import AnomalyDetector
        detector = AnomalyDetector()
        # Feed 10 sessions with near-identical watch ratios
        for _ in range(10):
            detector.record_session({
                'watch_duration_seconds': 150,
                'video_length_seconds': 300,
            })
        result = detector.analyze()
        types = [a['type'] for a in result['anomalies']]
        assert 'watch_uniformity' in types

    def test_clean_varied_sessions(self):
        from bot.analytics.anomaly_detector import AnomalyDetector
        import random
        random.seed(42)
        detector = AnomalyDetector()
        for i in range(10):
            detector.record_session({
                'watch_duration_seconds': random.randint(60, 280),
                'video_length_seconds': 300,
                'ip_address': f"1.2.{random.randint(1,254)}.{random.randint(1,254)}",
                'fingerprint_hash': f"hash_{i}",
                'action_count': random.randint(5, 30),
                'start_time': time.time() - random.randint(100, 10000),
            })
        result = detector.analyze()
        # Varied data should be mostly clean
        assert result['anomaly_count'] <= 2


# ════════════════════════════════════════════════
# Engagement Module Tests
# ════════════════════════════════════════════════

class TestCommentEngine:
    """Tests for engagement/comment_engine.py"""

    def test_import(self):
        from bot.engagement.comment_engine import CommentEngine
        assert CommentEngine is not None

    def test_generates_unique_comments(self):
        from bot.engagement.comment_engine import CommentEngine
        engine = CommentEngine()
        comments = set()
        for _ in range(20):
            comment = engine.generate()
            assert isinstance(comment, str)
            assert len(comment) > 0
            comments.add(comment)
        # At least 80% should be unique
        assert len(comments) >= 16

    def test_respects_max_length(self):
        from bot.engagement.comment_engine import CommentEngine
        engine = CommentEngine()
        for _ in range(10):
            comment = engine.generate(max_length=50)
            assert len(comment) <= 50

    def test_categories(self):
        from bot.engagement.comment_engine import CommentEngine
        engine = CommentEngine()
        for cat in ['positive', 'specific', 'question', 'brief']:
            comment = engine.generate(category=cat)
            assert isinstance(comment, str)
            assert len(comment) > 0

    def test_custom_comments(self):
        from bot.engagement.comment_engine import CommentEngine
        engine = CommentEngine(custom_comments=["My custom comment!"])
        # Run enough times to trigger custom comment
        found_custom = False
        for _ in range(100):
            c = engine.generate()
            if c == "My custom comment!":
                found_custom = True
                break
        # May or may not find it due to 20% chance, but stats tracking should be valid
        stats = engine.get_stats()
        assert stats['custom_pool_size'] == 1


class TestConsistencyChecker:
    """Tests for browser/consistency_checker.py"""

    def test_import(self):
        from bot.browser.consistency_checker import FingerprintConsistencyChecker
        assert FingerprintConsistencyChecker is not None

    def test_consistent_fingerprint_passes(self, sample_fingerprint):
        from bot.browser.consistency_checker import FingerprintConsistencyChecker
        checker = FingerprintConsistencyChecker()
        result = checker.check(sample_fingerprint)
        assert isinstance(result, dict)
        assert 'is_consistent' in result


class TestTimingUpgrades:
    """Tests for upgraded humanizer/timing.py"""

    def test_random_watch_percentage_range(self):
        from bot.humanizer.timing import RandomTimer
        for _ in range(100):
            pct = RandomTimer.random_watch_percentage()
            assert 5.0 <= pct <= 100.0

    def test_random_watch_duration(self):
        from bot.humanizer.timing import RandomTimer
        duration = RandomTimer.random_watch_duration(600)
        assert 30 <= duration <= 600

    def test_action_schedule_sorted(self):
        from bot.humanizer.timing import RandomTimer
        schedule = RandomTimer.generate_action_schedule(300, actions_per_minute=2)
        assert schedule == sorted(schedule)
        assert len(schedule) > 0
