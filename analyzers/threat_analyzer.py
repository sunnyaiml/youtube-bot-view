"""
YouTube Shield - Threat Analyzer
Orchestrates all detectors, computes composite threat scores,
and produces actionable ThreatReports.
"""

from datetime import datetime
from typing import Optional
from models import (
    SessionData, ThreatReport, ThreatLevel, DetectionSignal, DetectionCategory
)
from detectors.fingerprint_detector import FingerprintDetector
from detectors.behavior_detector import BehaviorDetector
from detectors.traffic_detector import TrafficDetector
from detectors.engagement_detector import EngagementDetector


# Category weights for composite scoring
DEFAULT_WEIGHTS = {
    DetectionCategory.FINGERPRINT: 0.30,
    DetectionCategory.BEHAVIOR: 0.30,
    DetectionCategory.TRAFFIC: 0.20,
    DetectionCategory.ENGAGEMENT: 0.20,
}

# Threat level thresholds
THREAT_THRESHOLDS = {
    ThreatLevel.CRITICAL: 0.85,
    ThreatLevel.HIGH: 0.65,
    ThreatLevel.MEDIUM: 0.40,
    ThreatLevel.LOW: 0.20,
}


class ThreatAnalyzer:
    """
    Central analysis engine. Runs all detectors against a session,
    aggregates signals, and produces a ThreatReport with a composite score.
    """

    def __init__(self, config: Optional[dict] = None):
        self.config = config or {}
        self.weights = self.config.get("weights", DEFAULT_WEIGHTS)

        # Initialize detectors
        self.fingerprint_detector = FingerprintDetector(config)
        self.behavior_detector = BehaviorDetector(config)
        self.traffic_detector = TrafficDetector(config)
        self.engagement_detector = EngagementDetector(config)

    def analyze_session(self, session: SessionData) -> ThreatReport:
        """
        Analyze a single session and return a comprehensive ThreatReport.
        """
        all_signals: list[DetectionSignal] = []

        # Run each detector
        all_signals.extend(self.fingerprint_detector.analyze(session))
        all_signals.extend(self.behavior_detector.analyze(session))
        all_signals.extend(self.traffic_detector.analyze(session))
        all_signals.extend(self.engagement_detector.analyze(session))

        # Compute category scores
        category_scores = self._compute_category_scores(all_signals)

        # Compute composite score (weighted average)
        composite = sum(
            category_scores.get(cat, 0.0) * weight
            for cat, weight in self.weights.items()
        )

        # Determine threat level
        threat_level = ThreatLevel.CLEAN
        for level, threshold in sorted(
            THREAT_THRESHOLDS.items(), key=lambda x: x[1], reverse=True
        ):
            if composite >= threshold:
                threat_level = level
                break

        # Generate recommendation
        recommendation = self._generate_recommendation(threat_level, all_signals)

        return ThreatReport(
            session_id=session.session_id,
            timestamp=datetime.now(),
            threat_level=threat_level,
            composite_score=round(composite, 4),
            signals=all_signals,
            category_scores={cat.value: round(score, 4) for cat, score in category_scores.items()},
            recommendation=recommendation
        )

    def analyze_batch(self, sessions: list[SessionData]) -> dict:
        """
        Analyze a batch of sessions for a single video.
        Returns individual reports plus cross-session analysis.
        """
        individual_reports = [
            self.analyze_session(session) for session in sessions
        ]

        # Cross-session engagement analysis
        batch_signals = self.engagement_detector.analyze_batch(sessions)

        # Summary statistics
        scores = [r.composite_score for r in individual_reports]
        bot_count = sum(1 for r in individual_reports if r.is_bot)
        total = len(individual_reports)

        return {
            "individual_reports": individual_reports,
            "batch_signals": batch_signals,
            "summary": {
                "total_sessions": total,
                "bot_sessions": bot_count,
                "bot_rate": round(bot_count / max(1, total), 4),
                "mean_threat_score": round(
                    sum(scores) / max(1, len(scores)), 4
                ),
                "max_threat_score": round(max(scores, default=0), 4),
                "threat_distribution": {
                    level.value: sum(
                        1 for r in individual_reports if r.threat_level == level
                    )
                    for level in ThreatLevel
                }
            }
        }

    def _compute_category_scores(
        self, signals: list[DetectionSignal]
    ) -> dict[DetectionCategory, float]:
        """
        Compute a score for each detection category.
        Uses a "noisy-OR" model: each signal independently contributes
        to the probability that the session is a bot.

        P(bot | signals) = 1 - ∏(1 - confidence_i * severity_i)
        """
        category_signals: dict[DetectionCategory, list[DetectionSignal]] = {}
        for signal in signals:
            category_signals.setdefault(signal.category, []).append(signal)

        scores = {}
        for category in DetectionCategory:
            cat_signals = category_signals.get(category, [])
            if not cat_signals:
                scores[category] = 0.0
                continue

            # Noisy-OR: probability that at least one signal is correct
            prob_not_bot = 1.0
            for s in cat_signals:
                signal_strength = s.confidence * s.severity
                prob_not_bot *= (1 - signal_strength)

            scores[category] = round(1 - prob_not_bot, 4)

        return scores

    def _generate_recommendation(
        self, level: ThreatLevel, signals: list[DetectionSignal]
    ) -> str:
        """Generate an actionable recommendation based on threat assessment."""
        if level == ThreatLevel.CLEAN:
            return "No action needed. Session appears legitimate."

        if level == ThreatLevel.LOW:
            return "Monitor. Minor anomalies detected but insufficient for flagging."

        if level == ThreatLevel.MEDIUM:
            top_signals = sorted(signals, key=lambda s: s.confidence * s.severity, reverse=True)[:3]
            details = "; ".join(s.signal_name for s in top_signals)
            return f"Flag for review. Key indicators: {details}"

        if level == ThreatLevel.HIGH:
            return "High confidence bot session. Recommend discounting this view from metrics."

        # CRITICAL
        return "Critical bot indicators. Recommend immediate exclusion and IP/fingerprint blocklist review."
