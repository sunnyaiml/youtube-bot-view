"""
YouTube Shield - Engagement Fraud Detector
Detects fake likes, subscribes, and comments by analyzing timing,
probability patterns, and engagement sequences.
Directly counters techniques from bot/engagement/interaction.py.
"""

import statistics
from typing import Optional
from models import (
    SessionData, EngagementEvent, DetectionSignal, DetectionCategory
)


class EngagementDetector:
    """
    Detects fraudulent engagement by analyzing individual session engagement
    patterns and cross-session statistical anomalies.
    """

    def __init__(self, config: Optional[dict] = None):
        self.config = config or {}
        self.signals: list[DetectionSignal] = []

    def analyze(self, session: SessionData) -> list[DetectionSignal]:
        """Run all engagement fraud checks on a single session."""
        self.signals = []

        self._check_engagement_timing(session)
        self._check_engagement_sequence(session)
        self._check_scroll_before_click(session)
        self._check_comment_patterns(session)
        self._check_engagement_without_watching(session)

        return self.signals

    def analyze_batch(self, sessions: list[SessionData]) -> list[DetectionSignal]:
        """
        Cross-session analysis to detect coordinated engagement fraud.
        This is where the bot's probability-based engagement becomes visible.
        """
        batch_signals = []

        batch_signals.extend(self._check_engagement_rate_anomaly(sessions))
        batch_signals.extend(self._check_temporal_clustering(sessions))
        batch_signals.extend(self._check_engagement_uniformity(sessions))

        return batch_signals

    def _add_signal(self, name: str, confidence: float, severity: float,
                    description: str, evidence: dict = None):
        self.signals.append(DetectionSignal(
            category=DetectionCategory.ENGAGEMENT,
            signal_name=name,
            confidence=min(1.0, max(0.0, confidence)),
            severity=min(1.0, max(0.0, severity)),
            description=description,
            evidence=evidence or {}
        ))

    # ---------------------------------------------------------------
    # Single-Session Checks
    # ---------------------------------------------------------------

    def _check_engagement_timing(self, session: SessionData):
        """
        Bot waits a random duration into the video before engaging.
        Real users engage at natural breakpoints (after a funny moment,
        at the end, after a CTA). Bot engagement timing is independent
        of video content.
        """
        for event in session.engagement_events:
            # Engagement in first 5 seconds is suspicious
            if event.time_since_page_load < 5:
                self._add_signal(
                    "engagement_too_early",
                    confidence=0.8, severity=0.75,
                    description=f"'{event.action}' action occurred {event.time_since_page_load:.1f}s after page load",
                    evidence={
                        "action": event.action,
                        "seconds_after_load": round(event.time_since_page_load, 1)
                    }
                )

            # Engagement at exactly round percentages (bot watch_percent thresholds)
            watch_pct = event.video_watch_percent
            if watch_pct > 0:
                # Check if watch percentage is suspiciously close to common bot thresholds
                common_thresholds = [0.25, 0.30, 0.50, 0.75]
                for threshold in common_thresholds:
                    if abs(watch_pct - threshold) < 0.02:
                        self._add_signal(
                            "engagement_at_threshold",
                            confidence=0.4, severity=0.3,
                            description=(
                                f"'{event.action}' occurred at {watch_pct:.0%} watch time — "
                                f"close to common bot threshold {threshold:.0%}"
                            ),
                            evidence={
                                "action": event.action,
                                "watch_percent": round(watch_pct, 3),
                                "threshold": threshold
                            }
                        )

    def _check_engagement_sequence(self, session: SessionData):
        """
        Bot always follows: scroll → hover → click → verify.
        Real users just click. The scroll-hover-click pattern
        with consistent timing gaps is a bot signature.
        """
        events = session.engagement_events
        if len(events) < 2:
            return

        # Check if all engagement actions follow the same timing pattern
        action_gaps = []
        for i in range(1, len(events)):
            gap = events[i].timestamp - events[i-1].timestamp
            action_gaps.append(gap)

        if len(action_gaps) >= 2:
            mean_gap = statistics.mean(action_gaps)
            std_gap = statistics.stdev(action_gaps) if len(action_gaps) > 1 else 0

            if mean_gap > 0 and std_gap / mean_gap < 0.15:
                self._add_signal(
                    "engagement_sequence_regular",
                    confidence=0.7, severity=0.65,
                    description="Time gaps between engagement actions are suspiciously uniform",
                    evidence={
                        "mean_gap_s": round(mean_gap, 2),
                        "cv": round(std_gap / mean_gap, 3) if mean_gap > 0 else 0,
                        "actions": [e.action for e in events]
                    }
                )

        # Check for the specific like → subscribe → comment order
        # (bot's default escalation pattern)
        actions = [e.action for e in events]
        if actions == ["like", "subscribe", "comment"]:
            self._add_signal(
                "engagement_escalation_pattern",
                confidence=0.5, severity=0.5,
                description="Engagement follows exact like→subscribe→comment escalation typical of bots",
                evidence={"sequence": actions}
            )

    def _check_scroll_before_click(self, session: SessionData):
        """
        Bot explicitly scrolls to engagement buttons before clicking.
        Real users on YouTube don't need to scroll — buttons are visible
        below the player. Unnecessary scrolling before like/subscribe is suspicious.
        """
        if not session.engagement_events or not session.scroll_events:
            return

        for eng_event in session.engagement_events:
            # Find scroll events within 3 seconds before the engagement
            pre_scrolls = [
                s for s in session.scroll_events
                if 0 < (eng_event.timestamp - s.timestamp) < 3.0
            ]

            if len(pre_scrolls) >= 2:
                self._add_signal(
                    "scroll_before_engagement",
                    confidence=0.5, severity=0.4,
                    description=(
                        f"Multiple scroll events detected within 3s before '{eng_event.action}' — "
                        f"consistent with bot 'searching' for the button"
                    ),
                    evidence={
                        "action": eng_event.action,
                        "pre_scrolls": len(pre_scrolls),
                        "time_gap_s": round(eng_event.timestamp - pre_scrolls[0].timestamp, 2)
                    }
                )

    def _check_comment_patterns(self, session: SessionData):
        """
        Bot comments are selected from a predefined list.
        Detection requires cross-session analysis (see analyze_batch),
        but single-session checks can flag timing anomalies.
        """
        comments = [e for e in session.engagement_events if e.action == "comment"]
        if not comments:
            return

        for comment in comments:
            # Comments on very short watch sessions
            if comment.video_watch_percent < 0.1:
                self._add_signal(
                    "comment_without_watching",
                    confidence=0.75, severity=0.7,
                    description=(
                        f"Comment posted after watching only {comment.video_watch_percent:.0%} "
                        f"of the video"
                    ),
                    evidence={"watch_percent": round(comment.video_watch_percent, 3)}
                )

    def _check_engagement_without_watching(self, session: SessionData):
        """Flag sessions with engagement but minimal actual viewing."""
        if not session.engagement_events:
            return

        playback_time = sum(
            1 for e in session.playback_events
            if e.state == "playing"
        )

        if session.session_duration > 0 and playback_time / max(1, len(session.playback_events)) < 0.3:
            self._add_signal(
                "engagement_low_playback",
                confidence=0.6, severity=0.55,
                description="Engagement actions occurred but video was playing less than 30% of the session",
                evidence={
                    "playing_events": playback_time,
                    "total_events": len(session.playback_events),
                    "engagement_count": len(session.engagement_events)
                }
            )

    # ---------------------------------------------------------------
    # Cross-Session (Batch) Checks
    # ---------------------------------------------------------------

    def _check_engagement_rate_anomaly(self, sessions: list[SessionData]) -> list[DetectionSignal]:
        """
        Bot uses fixed probabilities: LIKE_CHANCE=30%, SUBSCRIBE_CHANCE=10%.
        Over many sessions, this produces eerily precise engagement rates.
        Real engagement rates are much noisier.
        """
        signals = []

        if len(sessions) < 20:
            return signals

        total = len(sessions)
        likes = sum(1 for s in sessions if any(e.action == "like" for e in s.engagement_events))
        subs = sum(1 for s in sessions if any(e.action == "subscribe" for e in s.engagement_events))
        comments = sum(1 for s in sessions if any(e.action == "comment" for e in s.engagement_events))

        like_rate = likes / total
        sub_rate = subs / total
        comment_rate = comments / total

        # Check for suspiciously round engagement rates
        # Bot's 30% chance → observed rate converges to ~0.30
        for action, rate, name in [
            ("like", like_rate, "like_rate"),
            ("subscribe", sub_rate, "subscribe_rate"),
            ("comment", comment_rate, "comment_rate")
        ]:
            if rate > 0:
                # Check if rate is suspiciously close to a round percentage
                rounded = round(rate * 20) / 20  # Nearest 5%
                if abs(rate - rounded) < 0.015 and total >= 50:
                    signals.append(DetectionSignal(
                        category=DetectionCategory.ENGAGEMENT,
                        signal_name=f"{name}_suspiciously_round",
                        confidence=0.6,
                        severity=0.55,
                        description=(
                            f"{action} rate is {rate:.1%} across {total} sessions — "
                            f"suspiciously close to {rounded:.0%} (configured probability?)"
                        ),
                        evidence={
                            "action": action,
                            "rate": round(rate, 4),
                            "sample_size": total,
                            "nearest_round": rounded
                        }
                    ))

        return signals

    def _check_temporal_clustering(self, sessions: list[SessionData]) -> list[DetectionSignal]:
        """
        Bot sessions arrive in parallel threads, creating temporal clusters.
        Real traffic has more natural arrival patterns.
        """
        signals = []

        if len(sessions) < 10:
            return signals

        timestamps = sorted(s.timestamp.timestamp() for s in sessions)
        intervals = [timestamps[i] - timestamps[i-1] for i in range(1, len(timestamps))]

        if not intervals:
            return signals

        mean_interval = statistics.mean(intervals)
        std_interval = statistics.stdev(intervals) if len(intervals) > 1 else 0

        if mean_interval > 0 and std_interval / mean_interval < 0.2:
            signals.append(DetectionSignal(
                category=DetectionCategory.ENGAGEMENT,
                signal_name="session_arrival_too_regular",
                confidence=0.7,
                severity=0.65,
                description=(
                    f"Session arrival intervals are too regular "
                    f"(CV={std_interval/mean_interval:.3f}) — suggests automated scheduling"
                ),
                evidence={
                    "mean_interval_s": round(mean_interval, 1),
                    "cv": round(std_interval / mean_interval, 3),
                    "sample_size": len(sessions)
                }
            ))

        return signals

    def _check_engagement_uniformity(self, sessions: list[SessionData]) -> list[DetectionSignal]:
        """
        Across bot sessions, the engagement watch_percent follows the
        bot's random distribution. Real engagement clusters around content
        moments (CTAs, punchlines, endings).
        """
        signals = []

        like_percents = []
        for s in sessions:
            for e in s.engagement_events:
                if e.action == "like" and e.video_watch_percent > 0:
                    like_percents.append(e.video_watch_percent)

        if len(like_percents) < 15:
            return signals

        # Real likes cluster at certain content moments
        # Bot likes are uniformly distributed across watch time
        mean_p = statistics.mean(like_percents)
        std_p = statistics.stdev(like_percents)

        # Uniform [0,1] has std ≈ 0.29; clustered behavior has lower std
        if std_p > 0.25:
            signals.append(DetectionSignal(
                category=DetectionCategory.ENGAGEMENT,
                signal_name="like_timing_too_dispersed",
                confidence=0.55,
                severity=0.5,
                description=(
                    f"Like actions are spread uniformly across video duration "
                    f"(std={std_p:.2f}) instead of clustering at content moments"
                ),
                evidence={
                    "std_watch_percent": round(std_p, 3),
                    "mean_watch_percent": round(mean_p, 3),
                    "sample_size": len(like_percents)
                }
            ))

        return signals
