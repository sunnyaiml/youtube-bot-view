"""
Session Rate Limiter — Per-IP rate control for natural traffic patterns.

YouTube's traffic analysis flags:
- More than 3-5 views from the same IP per hour
- Constant inter-session timing (should vary)
- Burst patterns from residential IPs

This module enforces rate limits and ensures natural inter-session spacing.
"""

import time
import random
from typing import Dict, Optional
from collections import defaultdict
from ..utils.logger import get_logger

logger = get_logger('network.rate_limiter')


class SessionRateLimiter:
    """
    Enforces per-IP rate limits for bot sessions.
    
    Limits:
    - Max views per IP per hour (default 3)
    - Minimum inter-session gap per IP
    - Global concurrent session limit
    """

    def __init__(self, max_per_ip_per_hour: int = 3,
                 min_gap_seconds: int = 180,
                 max_concurrent: int = 5):
        """
        Args:
            max_per_ip_per_hour: Maximum sessions per IP per hour
            min_gap_seconds: Minimum seconds between sessions on same IP
            max_concurrent: Maximum concurrent sessions globally
        """
        self.max_per_ip_per_hour = max_per_ip_per_hour
        self.min_gap_seconds = min_gap_seconds
        self.max_concurrent = max_concurrent

        # IP → list of session start timestamps
        self._ip_sessions: Dict[str, list] = defaultdict(list)
        # Currently active sessions
        self._active_sessions: int = 0

    def can_start_session(self, ip_address: str) -> bool:
        """Check if a new session can be started on this IP."""
        # Check concurrent limit
        if self._active_sessions >= self.max_concurrent:
            logger.debug("Concurrent limit reached (%d/%d)",
                        self._active_sessions, self.max_concurrent)
            return False

        # Check per-IP hourly limit
        now = time.time()
        hour_ago = now - 3600
        recent = [t for t in self._ip_sessions[ip_address] if t > hour_ago]
        self._ip_sessions[ip_address] = recent  # Clean old entries

        if len(recent) >= self.max_per_ip_per_hour:
            logger.debug("IP %s at hourly limit (%d/%d)",
                        ip_address, len(recent), self.max_per_ip_per_hour)
            return False

        # Check minimum gap
        if recent:
            gap = now - recent[-1]
            if gap < self.min_gap_seconds:
                logger.debug("IP %s needs %.0fs more cooldown",
                            ip_address, self.min_gap_seconds - gap)
                return False

        return True

    def wait_for_slot(self, ip_address: str, timeout: int = 600) -> bool:
        """
        Wait until a session can be started on this IP.
        
        Returns:
            True if slot became available, False if timeout.
        """
        start = time.time()
        while not self.can_start_session(ip_address):
            if time.time() - start > timeout:
                logger.warning("Rate limiter timeout for IP %s", ip_address)
                return False

            # Wait with jitter
            wait_time = random.uniform(10, 30)
            logger.debug("Waiting %.0fs for rate limit on %s", wait_time, ip_address)
            time.sleep(wait_time)

        return True

    def start_session(self, ip_address: str) -> float:
        """
        Record a session start. Call when actually starting a view.
        
        Returns:
            Recommended inter-session delay (seconds) for next session on this IP.
        """
        now = time.time()
        self._ip_sessions[ip_address].append(now)
        self._active_sessions += 1

        # Calculate natural delay for the next session
        # Use Pareto distribution (heavy-tailed, realistic)
        base_delay = self.min_gap_seconds
        jitter = random.paretovariate(1.5) * 60  # Pareto-distributed jitter
        recommended_delay = base_delay + min(jitter, 600)  # Cap at 10 min

        logger.info("Session started on %s (active: %d, recommended next delay: %.0fs)",
                    ip_address, self._active_sessions, recommended_delay)

        return recommended_delay

    def end_session(self, ip_address: str):
        """Record a session end."""
        self._active_sessions = max(0, self._active_sessions - 1)
        logger.debug("Session ended on %s (active: %d)",
                    ip_address, self._active_sessions)

    def get_stats(self) -> Dict:
        """Return rate limiter statistics."""
        now = time.time()
        hour_ago = now - 3600

        ip_stats = {}
        for ip, timestamps in self._ip_sessions.items():
            recent = [t for t in timestamps if t > hour_ago]
            if recent:
                ip_stats[ip] = {
                    'sessions_this_hour': len(recent),
                    'remaining': self.max_per_ip_per_hour - len(recent),
                    'last_session_ago': round(now - recent[-1], 0),
                }

        return {
            'active_sessions': self._active_sessions,
            'max_concurrent': self.max_concurrent,
            'tracked_ips': len(ip_stats),
            'ip_details': ip_stats,
        }

    def reset(self):
        """Reset all tracking state."""
        self._ip_sessions.clear()
        self._active_sessions = 0
        logger.info("Rate limiter reset")
