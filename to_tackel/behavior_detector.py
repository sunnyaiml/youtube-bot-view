"""
YouTube Shield - Bot Behavior Pattern Detector
Analyzes mouse movements, scrolling, timing distributions, and interaction
patterns to detect non-human behavior.
Directly counters techniques from bot/humanizer/ (behavior.py, timing.py).
"""

import math
import statistics
from typing import Optional
from models import (
    SessionData, MouseEvent, ScrollEvent, PlaybackEvent,
    DetectionSignal, DetectionCategory
)


class BehaviorDetector:
    """
    Detects bot behavior by analyzing the statistical properties of user
    interactions. Real humans produce noisy, variable input; bots (even
    "humanized" ones) produce subtly patterned input.
    """

    def __init__(self, config: Optional[dict] = None):
        self.config = config or {}
        self.signals: list[DetectionSignal] = []

    def analyze(self, session: SessionData) -> list[DetectionSignal]:
        """Run all behavior analysis checks."""
        self.signals = []

        self._check_mouse_linearity(session.mouse_events)
        self._check_mouse_velocity_distribution(session.mouse_events)
        self._check_click_timing_patterns(session.mouse_events)
        self._check_scroll_patterns(session.scroll_events)
        self._check_action_periodicity(session)
        self._check_playback_monitoring(session.playback_events, session.session_duration)
        self._check_interaction_absence(session)
        self._check_timing_distributions(session)

        return self.signals

    def _add_signal(self, name: str, confidence: float, severity: float,
                    description: str, evidence: dict = None):
        self.signals.append(DetectionSignal(
            category=DetectionCategory.BEHAVIOR,
            signal_name=name,
            confidence=min(1.0, max(0.0, confidence)),
            severity=min(1.0, max(0.0, severity)),
            description=description,
            evidence=evidence or {}
        ))

    # ---------------------------------------------------------------
    # Detection 1: Mouse Movement Linearity
    # Bézier curves used by bots produce smooth, predictable paths.
    # Real humans have micro-corrections, tremors, and path noise.
    # ---------------------------------------------------------------
    def _check_mouse_linearity(self, events: list[MouseEvent]):
        """
        Measure how closely mouse paths follow straight lines or smooth curves.
        High R² on polynomial fit = bot; low R² with high residuals = human.
        """
        moves = [e for e in events if e.event_type == "move"]
        if len(moves) < 20:
            return

        # Calculate path segments and measure angular deviation
        angular_changes = []
        for i in range(2, len(moves)):
            p1, p2, p3 = moves[i-2], moves[i-1], moves[i]
            dx1 = p2.x - p1.x
            dy1 = p2.y - p1.y
            dx2 = p3.x - p2.x
            dy2 = p3.y - p2.y

            len1 = math.sqrt(dx1**2 + dy1**2)
            len2 = math.sqrt(dx2**2 + dy2**2)

            if len1 < 1 or len2 < 1:
                continue

            # Cross product gives sine of angle between vectors
            cross = dx1 * dy2 - dy1 * dx2
            angle = math.asin(max(-1, min(1, cross / (len1 * len2))))
            angular_changes.append(abs(angle))

        if len(angular_changes) < 10:
            return

        mean_angle = statistics.mean(angular_changes)
        std_angle = statistics.stdev(angular_changes) if len(angular_changes) > 1 else 0

        # Bot Bézier curves: very low mean angle with low std dev
        # Real humans: higher mean angle with higher std dev
        if mean_angle < 0.02 and std_angle < 0.01:
            self._add_signal(
                "mouse_too_smooth",
                confidence=0.85, severity=0.8,
                description="Mouse paths are unnaturally smooth — consistent with Bézier curve generation",
                evidence={
                    "mean_angular_change": round(mean_angle, 4),
                    "std_angular_change": round(std_angle, 4),
                    "sample_size": len(angular_changes)
                }
            )
        elif mean_angle < 0.05 and std_angle < 0.02:
            self._add_signal(
                "mouse_suspiciously_smooth",
                confidence=0.5, severity=0.4,
                description="Mouse movements are smoother than typical human input",
                evidence={
                    "mean_angular_change": round(mean_angle, 4),
                    "std_angular_change": round(std_angle, 4)
                }
            )

    # ---------------------------------------------------------------
    # Detection 2: Mouse Velocity Distribution
    # Humans follow a skewed bell curve; bots often show uniform or
    # bimodal distributions (constant speed + occasional jitter).
    # ---------------------------------------------------------------
    def _check_mouse_velocity_distribution(self, events: list[MouseEvent]):
        moves = [e for e in events if e.event_type == "move" and e.velocity > 0]
        if len(moves) < 30:
            return

        velocities = [e.velocity for e in moves]
        mean_v = statistics.mean(velocities)
        std_v = statistics.stdev(velocities)

        if mean_v == 0:
            return

        # Coefficient of variation: humans typically 0.5 - 1.5
        cv = std_v / mean_v

        if cv < 0.15:
            self._add_signal(
                "mouse_velocity_too_uniform",
                confidence=0.8, severity=0.75,
                description="Mouse velocity has very low variance — machine-like constant speed",
                evidence={"cv": round(cv, 3), "mean": round(mean_v, 1), "std": round(std_v, 1)}
            )

        # Check for bimodal distribution (fast moves + stationary jitter)
        low_v = [v for v in velocities if v < mean_v * 0.3]
        high_v = [v for v in velocities if v > mean_v * 1.7]
        mid_v = [v for v in velocities if mean_v * 0.3 <= v <= mean_v * 1.7]

        if len(mid_v) < len(velocities) * 0.3:
            self._add_signal(
                "mouse_velocity_bimodal",
                confidence=0.65, severity=0.6,
                description="Mouse velocity shows bimodal pattern — typical of bot jitter injection",
                evidence={
                    "low_pct": round(len(low_v) / len(velocities), 2),
                    "mid_pct": round(len(mid_v) / len(velocities), 2),
                    "high_pct": round(len(high_v) / len(velocities), 2)
                }
            )

    # ---------------------------------------------------------------
    # Detection 3: Click Timing Patterns
    # Bot clicks on "Like" or "Subscribe" follow predictable timing
    # from the action pool scheduler.
    # ---------------------------------------------------------------
    def _check_click_timing_patterns(self, events: list[MouseEvent]):
        clicks = [e for e in events if e.event_type == "click"]
        if len(clicks) < 5:
            return

        # Inter-click intervals
        intervals = [
            clicks[i].timestamp - clicks[i-1].timestamp
            for i in range(1, len(clicks))
        ]

        if len(intervals) < 4:
            return

        mean_interval = statistics.mean(intervals)
        std_interval = statistics.stdev(intervals)

        # Suspiciously regular clicking (bots use random.uniform but
        # the distribution is still too even compared to human clicking)
        if mean_interval > 0 and std_interval / mean_interval < 0.1:
            self._add_signal(
                "click_timing_too_regular",
                confidence=0.75, severity=0.7,
                description="Click intervals are suspiciously regular",
                evidence={
                    "mean_interval_s": round(mean_interval, 2),
                    "cv": round(std_interval / mean_interval, 3)
                }
            )

        # Check for minimum inter-click time (bots set floors)
        min_interval = min(intervals)
        if min_interval > 2.0 and all(i > 2.0 for i in intervals):
            self._add_signal(
                "click_minimum_floor",
                confidence=0.5, severity=0.4,
                description="All click intervals exceed a suspiciously uniform minimum threshold",
                evidence={"min_interval": round(min_interval, 2)}
            )

    # ---------------------------------------------------------------
    # Detection 4: Scroll Patterns
    # Bot scrolling uses fixed increments or smooth scroll APIs.
    # Humans produce variable, velocity-dependent scroll deltas.
    # ---------------------------------------------------------------
    def _check_scroll_patterns(self, events: list[ScrollEvent]):
        if len(events) < 10:
            return

        deltas = [abs(e.delta) for e in events if e.delta != 0]
        if len(deltas) < 5:
            return

        unique_deltas = set(deltas)
        delta_ratio = len(unique_deltas) / len(deltas)

        # Real mouse wheels produce varied deltas; trackpads even more
        # Bots using scrollBy(0, fixed) produce very few unique values
        if delta_ratio < 0.1:
            self._add_signal(
                "scroll_fixed_delta",
                confidence=0.8, severity=0.7,
                description="Scroll events use very few distinct delta values — typical of programmatic scrolling",
                evidence={
                    "unique_deltas": len(unique_deltas),
                    "total_scrolls": len(deltas),
                    "ratio": round(delta_ratio, 3)
                }
            )

        # Check scroll direction consistency (bots often do down-down-up-up patterns)
        directions = [e.direction for e in events]
        direction_changes = sum(
            1 for i in range(1, len(directions))
            if directions[i] != directions[i-1]
        )
        change_rate = direction_changes / len(directions)

        # Very low change rate = bot scrolling straight down then up
        # Very high change rate = random bot scrolling
        if change_rate > 0.6:
            self._add_signal(
                "scroll_direction_erratic",
                confidence=0.55, severity=0.4,
                description="Scroll direction changes too frequently — possible random bot scrolling",
                evidence={"change_rate": round(change_rate, 3)}
            )

    # ---------------------------------------------------------------
    # Detection 5: Action Periodicity
    # Bots schedule N actions per minute at random times, but the
    # distribution still differs from real human attention patterns.
    # ---------------------------------------------------------------
    def _check_action_periodicity(self, session: SessionData):
        """
        The bot uses 'actions_per_minute' scheduling. This creates
        a roughly uniform distribution of actions per time window.
        Real humans cluster actions (scrolling while reading, then
        long pauses while watching, then a burst of engagement).
        """
        all_events = []
        for e in session.mouse_events:
            all_events.append(e.timestamp)
        for e in session.scroll_events:
            all_events.append(e.timestamp)

        if len(all_events) < 20 or session.session_duration < 60:
            return

        all_events.sort()

        # Divide session into 30-second windows and count events per window
        window_size = 30.0
        n_windows = max(1, int(session.session_duration / window_size))
        counts = [0] * n_windows

        for t in all_events:
            idx = min(int(t / window_size), n_windows - 1)
            counts[idx] += 1

        if not counts:
            return

        mean_count = statistics.mean(counts)
        std_count = statistics.stdev(counts) if len(counts) > 1 else 0

        if mean_count == 0:
            return

        cv = std_count / mean_count

        # Uniform distribution (bot) has CV ≈ 0.3-0.5
        # Bursty human behavior has CV > 1.0
        if cv < 0.35 and n_windows >= 4:
            self._add_signal(
                "action_distribution_too_uniform",
                confidence=0.7, severity=0.65,
                description="User actions are too evenly distributed over time — lacks natural attention bursts",
                evidence={
                    "cv": round(cv, 3),
                    "windows": n_windows,
                    "mean_actions_per_window": round(mean_count, 1)
                }
            )

    # ---------------------------------------------------------------
    # Detection 6: Playback Monitoring Patterns
    # Bots poll video.currentTime at regular intervals. Real players
    # use event-driven updates.
    # ---------------------------------------------------------------
    def _check_playback_monitoring(self, events: list[PlaybackEvent], session_duration: float):
        if len(events) < 10:
            return

        # Check polling interval regularity
        wall_times = [e.wall_time for e in events]
        intervals = [wall_times[i] - wall_times[i-1] for i in range(1, len(wall_times))]

        if not intervals:
            return

        mean_int = statistics.mean(intervals)
        std_int = statistics.stdev(intervals) if len(intervals) > 1 else 0

        if mean_int > 0 and std_int / mean_int < 0.05:
            self._add_signal(
                "playback_polling_regular",
                confidence=0.7, severity=0.6,
                description="Playback state is being polled at suspiciously regular intervals",
                evidence={
                    "mean_interval_s": round(mean_int, 3),
                    "cv": round(std_int / mean_int, 4) if mean_int > 0 else 0
                }
            )

    # ---------------------------------------------------------------
    # Detection 7: Interaction Absence
    # Extended viewing with zero mouse/scroll activity
    # ---------------------------------------------------------------
    def _check_interaction_absence(self, session: SessionData):
        total_events = (
            len(session.mouse_events)
            + len(session.scroll_events)
        )

        if session.session_duration > 120 and total_events < 3:
            self._add_signal(
                "ghost_viewer",
                confidence=0.6, severity=0.5,
                description="Long viewing session with almost no mouse or scroll interaction",
                evidence={
                    "duration_s": round(session.session_duration, 1),
                    "total_events": total_events
                }
            )

    # ---------------------------------------------------------------
    # Detection 8: Timing Distribution Analysis
    # Bot timing uses random.uniform or random.gauss — detectable
    # because real human reaction times follow an ex-Gaussian distribution.
    # ---------------------------------------------------------------
    def _check_timing_distributions(self, session: SessionData):
        """
        Real human reaction/action times follow an ex-Gaussian distribution
        (Gaussian + exponential tail). Bot random.uniform produces flat
        distributions; random.gauss is close but lacks the positive skew.
        """
        clicks = [e for e in session.mouse_events if e.event_type == "click"]
        if len(clicks) < 10:
            return

        intervals = [
            clicks[i].timestamp - clicks[i-1].timestamp
            for i in range(1, len(clicks))
        ]

        if len(intervals) < 8:
            return

        # Calculate skewness — ex-Gaussian has positive skew (> 0.5 typically)
        mean_i = statistics.mean(intervals)
        std_i = statistics.stdev(intervals)

        if std_i == 0:
            return

        skewness = sum((x - mean_i)**3 for x in intervals) / (len(intervals) * std_i**3)

        # Uniform distribution: skewness ≈ 0
        # Normal distribution: skewness ≈ 0
        # Human ex-Gaussian: skewness typically 0.5 - 2.0
        if abs(skewness) < 0.15:
            self._add_signal(
                "timing_lacks_skew",
                confidence=0.55, severity=0.5,
                description="Action timing distribution lacks the positive skew of natural human reaction times",
                evidence={
                    "skewness": round(skewness, 3),
                    "expected_range": "0.5 - 2.0 for humans"
                }
            )
