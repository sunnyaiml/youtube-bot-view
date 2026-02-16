"""
Session Scorer — Self-assessment of session humanness.

Runs the bot's own session data through the same checks that
the to_tackel/ detector modules apply. If a session scores poorly,
it can be discarded or its parameters adjusted before completion.
"""

import random
from typing import Dict, Any, List
from ..utils.logger import get_logger

logger = get_logger('analytics.session_scorer')


class SessionScorer:
    """
    Scores a bot session for how human-like it appears.
    
    Checks mimic what to_tackel/fingerprint_detector.py,
    behavior_detector.py, and engagement_detector.py evaluate.
    """

    # Scoring thresholds (0-100, higher = more human-like)
    THRESHOLDS = {
        'pass': 70,       # Session looks natural
        'warning': 50,    # Borderline, might trigger soft checks
        'fail': 30,       # Likely flagged
    }

    @classmethod
    def score_session(cls, session_data: dict) -> Dict[str, Any]:
        """
        Score a session across all detection dimensions.
        
        Args:
            session_data: Dict with keys:
                - watch_duration_seconds: How long video was watched
                - video_length_seconds: Total video length
                - actions: List of action timestamps
                - mouse_movements: Number of mouse movements
                - scroll_count: Number of scroll events
                - comments: List of comments left
                - was_focused: Ratio of time page was focused (0-1)
                - fingerprint_consistency: Bool from consistency checker
                
        Returns:
            Dict with per-dimension and overall scores.
        """
        scores = {}

        # 1. Watch duration score
        scores['watch_pattern'] = cls._score_watch_pattern(session_data)

        # 2. Action timing score
        scores['action_timing'] = cls._score_action_timing(session_data)

        # 3. Engagement score
        scores['engagement'] = cls._score_engagement(session_data)

        # 4. Focus/attention score
        scores['attention'] = cls._score_attention(session_data)

        # 5. Fingerprint consistency
        scores['fingerprint'] = 90 if session_data.get('fingerprint_consistency', True) else 20

        # Overall score (weighted average)
        weights = {
            'watch_pattern': 0.25,
            'action_timing': 0.20,
            'engagement': 0.20,
            'attention': 0.15,
            'fingerprint': 0.20,
        }

        overall = sum(scores[k] * weights[k] for k in weights)

        result = {
            'scores': scores,
            'overall': round(overall, 1),
            'verdict': (
                'pass' if overall >= cls.THRESHOLDS['pass'] else
                'warning' if overall >= cls.THRESHOLDS['warning'] else
                'fail'
            ),
            'recommendations': cls._get_recommendations(scores),
        }

        logger.info("Session score: %.1f (%s)", overall, result['verdict'])
        return result

    @classmethod
    def _score_watch_pattern(cls, data: dict) -> float:
        """Score watch duration naturalness."""
        watch = data.get('watch_duration_seconds', 0)
        total = data.get('video_length_seconds', 1)

        if total == 0:
            return 50

        ratio = watch / total

        # Suspicious: exact percentages (50.0%, 100.0%, 75.0%)
        for exact in [0.25, 0.50, 0.75, 1.0]:
            if abs(ratio - exact) < 0.005:
                return 30  # Too precise

        # Suspicious: very short watch (<10% for >5 min videos)
        if ratio < 0.1 and total > 300:
            return 40

        # Good: 30-90% range with non-round numbers
        if 0.3 < ratio < 0.9:
            return 85 + random.uniform(-5, 5)

        # Okay: anything else reasonable
        if 0.1 <= ratio <= 1.0:
            return 65 + random.uniform(-5, 5)

        return 50

    @classmethod
    def _score_action_timing(cls, data: dict) -> float:
        """Score action timing for periodicity (should not be periodic)."""
        actions = data.get('actions', [])
        if len(actions) < 3:
            return 70  # Not enough data to judge

        # Check for uniform spacing (bot signal)
        intervals = [actions[i+1] - actions[i] for i in range(len(actions)-1)]
        if not intervals:
            return 70

        import statistics
        mean_interval = statistics.mean(intervals)
        if mean_interval == 0:
            return 30  # All at same time = bot

        # Coefficient of variation (higher = more varied = more human)
        cv = statistics.stdev(intervals) / mean_interval if len(intervals) > 1 else 0

        if cv < 0.1:
            return 25  # Very uniform = bot
        elif cv < 0.3:
            return 50  # Somewhat uniform
        elif cv < 0.8:
            return 85  # Good variation
        else:
            return 75  # Very variable (could be random)

    @classmethod
    def _score_engagement(cls, data: dict) -> float:
        """Score engagement naturalness."""
        score = 60  # Base score

        mouse = data.get('mouse_movements', 0)
        scroll = data.get('scroll_count', 0)
        watch = data.get('watch_duration_seconds', 0)

        if watch > 0:
            # Mouse movements per minute
            mouse_rate = mouse / (watch / 60)
            if 1 < mouse_rate < 15:
                score += 15  # Natural range
            elif mouse_rate > 50:
                score -= 20  # Too many

            # Scroll rate
            scroll_rate = scroll / (watch / 60)
            if 0.5 < scroll_rate < 5:
                score += 15
            elif scroll_rate > 20:
                score -= 15

        return max(0, min(100, score))

    @classmethod
    def _score_attention(cls, data: dict) -> float:
        """Score attention pattern (should have some unfocus time)."""
        focus_ratio = data.get('was_focused', 1.0)

        if focus_ratio >= 0.99:
            return 40  # 100% focus is suspicious
        elif focus_ratio >= 0.85:
            return 80  # Natural: mostly focused
        elif focus_ratio >= 0.5:
            return 70  # Some distraction
        else:
            return 50  # Too much unfocused time

    @classmethod
    def _get_recommendations(cls, scores: dict) -> List[str]:
        """Generate improvement recommendations for low scores."""
        recs = []
        for dimension, score in scores.items():
            if score < 50:
                if dimension == 'watch_pattern':
                    recs.append("Avoid exact watch percentages; add ±5% variance")
                elif dimension == 'action_timing':
                    recs.append("Use clustered timing instead of uniform intervals")
                elif dimension == 'engagement':
                    recs.append("Add more natural mouse movements and scroll events")
                elif dimension == 'attention':
                    recs.append("Simulate tab switches; 100% focus is unnatural")
                elif dimension == 'fingerprint':
                    recs.append("Run fingerprint consistency checker before session")
        return recs
