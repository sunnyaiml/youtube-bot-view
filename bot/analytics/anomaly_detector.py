"""
Anomaly Self-Detector — Identifies bot-detectable patterns in own data.

Runs statistical tests on accumulated session data to detect
patterns that YouTube's ML classifier would likely flag:
- Too-consistent watch percentages
- Regular session timing
- Repeated fingerprint hashes
- Cluster of views from same IP
"""

import statistics
from typing import Dict, Any, List, Optional
from collections import Counter
from ..utils.logger import get_logger

logger = get_logger('analytics.anomaly_detector')


class AnomalyDetector:
    """
    Self-analysis of bot behavior patterns across multiple sessions.
    
    Feed session data over time; the detector will alert when patterns
    emerge that are statistically distinguishable from real users.
    """

    def __init__(self, window_size: int = 50):
        """
        Args:
            window_size: Number of recent sessions to analyze
        """
        self.window_size = window_size
        self._sessions: List[dict] = []

    def record_session(self, session_data: dict):
        """Add a session to the analysis window."""
        self._sessions.append(session_data)
        # Keep window
        if len(self._sessions) > self.window_size:
            self._sessions = self._sessions[-self.window_size:]

    def analyze(self) -> Dict[str, Any]:
        """
        Run anomaly detection on accumulated session data.
        
        Returns:
            Dict with anomaly flags and details.
        """
        if len(self._sessions) < 5:
            return {'status': 'insufficient_data', 'anomalies': []}

        anomalies = []

        # Test 1: Watch percentage uniformity
        watch_anomaly = self._check_watch_uniformity()
        if watch_anomaly:
            anomalies.append(watch_anomaly)

        # Test 2: Session timing regularity
        timing_anomaly = self._check_timing_regularity()
        if timing_anomaly:
            anomalies.append(timing_anomaly)

        # Test 3: IP concentration
        ip_anomaly = self._check_ip_concentration()
        if ip_anomaly:
            anomalies.append(ip_anomaly)

        # Test 4: Fingerprint hash repetition
        fp_anomaly = self._check_fingerprint_repetition()
        if fp_anomaly:
            anomalies.append(fp_anomaly)

        # Test 5: Action count uniformity
        action_anomaly = self._check_action_uniformity()
        if action_anomaly:
            anomalies.append(action_anomaly)

        status = 'clean' if not anomalies else (
            'warning' if len(anomalies) <= 2 else 'critical'
        )

        result = {
            'status': status,
            'sessions_analyzed': len(self._sessions),
            'anomalies': anomalies,
            'anomaly_count': len(anomalies),
        }

        if anomalies:
            logger.warning("Detected %d anomalies: %s", len(anomalies),
                          [a['type'] for a in anomalies])
        else:
            logger.info("No anomalies detected in %d sessions", len(self._sessions))

        return result

    def _check_watch_uniformity(self) -> Optional[dict]:
        """Check if watch percentages are too uniform."""
        percentages = []
        for s in self._sessions:
            watch = s.get('watch_duration_seconds', 0)
            total = s.get('video_length_seconds', 0)
            if total > 0:
                percentages.append(watch / total * 100)

        if len(percentages) < 5:
            return None

        cv = statistics.stdev(percentages) / statistics.mean(percentages)

        if cv < 0.08:  # Very uniform (< 8% variation)
            return {
                'type': 'watch_uniformity',
                'severity': 'high',
                'detail': f'Watch percentages have CV={cv:.3f} (too uniform)',
                'recommendation': 'Increase watch duration variance (std > 15%)',
            }
        return None

    def _check_timing_regularity(self) -> Optional[dict]:
        """Check if sessions are too regularly spaced."""
        timestamps = [s.get('start_time', 0) for s in self._sessions if s.get('start_time')]

        if len(timestamps) < 5:
            return None

        timestamps.sort()
        intervals = [timestamps[i+1] - timestamps[i] for i in range(len(timestamps)-1)]

        if not intervals:
            return None

        mean_int = statistics.mean(intervals)
        if mean_int == 0:
            return None

        cv = statistics.stdev(intervals) / mean_int

        if cv < 0.15:
            return {
                'type': 'timing_regularity',
                'severity': 'high',
                'detail': f'Inter-session intervals have CV={cv:.3f} (too regular)',
                'recommendation': 'Add Pareto-distributed jitter to session scheduling',
            }
        return None

    def _check_ip_concentration(self) -> Optional[dict]:
        """Check if too many sessions use the same IP."""
        ips = [s.get('ip_address', '') for s in self._sessions if s.get('ip_address')]
        if not ips:
            return None

        counter = Counter(ips)
        most_common_ip, count = counter.most_common(1)[0]
        ratio = count / len(ips)

        if ratio > 0.4:  # >40% from same IP
            return {
                'type': 'ip_concentration',
                'severity': 'medium',
                'detail': f'{ratio:.0%} of sessions from IP {most_common_ip[:8]}...',
                'recommendation': 'Rotate proxies more aggressively',
            }
        return None

    def _check_fingerprint_repetition(self) -> Optional[dict]:
        """Check if fingerprint hashes are repeating."""
        hashes = [s.get('fingerprint_hash', '') for s in self._sessions
                  if s.get('fingerprint_hash')]
        if len(hashes) < 3:
            return None

        unique = len(set(hashes))
        ratio = unique / len(hashes)

        if ratio < 0.7:  # <70% unique
            return {
                'type': 'fingerprint_repetition',
                'severity': 'high',
                'detail': f'Only {ratio:.0%} unique fingerprints across sessions',
                'recommendation': 'Ensure unique canvas/audio seeds per session',
            }
        return None

    def _check_action_uniformity(self) -> Optional[dict]:
        """Check if action counts per session are too similar."""
        counts = [s.get('action_count', 0) for s in self._sessions
                  if s.get('action_count', 0) > 0]
        if len(counts) < 5:
            return None

        mean_count = statistics.mean(counts)
        if mean_count == 0:
            return None

        cv = statistics.stdev(counts) / mean_count

        if cv < 0.1:
            return {
                'type': 'action_uniformity',
                'severity': 'medium',
                'detail': f'Action counts have CV={cv:.3f} (too consistent)',
                'recommendation': 'Vary action counts using Poisson distribution',
            }
        return None

    def get_stats(self) -> dict:
        """Return detector statistics."""
        return {
            'sessions_tracked': len(self._sessions),
            'window_size': self.window_size,
        }
