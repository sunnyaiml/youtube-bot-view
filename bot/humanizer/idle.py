"""
Idle & Micro-Pause Simulation — Natural pauses between actions.

Real humans have micro-pauses between every action. These pauses
follow an ex-Gaussian distribution (Gaussian + exponential tail).
The behavior_detector specifically checks for this distribution shape
and flags uniform or pure-Gaussian timing as suspicious.
"""

import random
import time
from .distributions import HumanDistributions
from ..utils.logger import get_logger

logger = get_logger('humanizer.idle')


class IdleSimulator:
    """
    Generates natural micro-pauses between actions.
    
    Uses ex-Gaussian distribution which matches real human
    inter-action timing better than uniform or pure Gaussian.
    """

    # Pause profiles for different activity states
    PROFILES = {
        'watching': {
            'mu': 0.5,     # Gaussian mean
            'sigma': 0.15,  # Gaussian std
            'tau': 0.2,     # Exponential tail
            'description': 'Watching video (mostly idle, occasional interaction)'
        },
        'browsing': {
            'mu': 0.3,
            'sigma': 0.1,
            'tau': 0.15,
            'description': 'Actively browsing (scrolling, clicking)'
        },
        'reading': {
            'mu': 1.5,
            'sigma': 0.5,
            'tau': 0.8,
            'description': 'Reading comments/description'
        },
        'searching': {
            'mu': 0.8,
            'sigma': 0.2,
            'tau': 0.3,
            'description': 'Searching for content'
        },
        'engaged': {
            'mu': 0.4,
            'sigma': 0.1,
            'tau': 0.2,
            'description': 'Actively engaging (liking, commenting)'
        },
    }

    def __init__(self, profile: str = 'watching'):
        """
        Args:
            profile: Activity profile name from PROFILES.
        """
        self._profile_name = profile
        self._profile = self.PROFILES.get(profile, self.PROFILES['watching'])
        self._pause_count = 0
        self._total_pause_time = 0

    def pause(self, profile: str = None) -> float:
        """
        Insert a human-like micro-pause.
        
        Args:
            profile: Override the activity profile for this pause.
            
        Returns:
            Actual pause duration in seconds.
        """
        p = self.PROFILES.get(profile, self._profile) if profile else self._profile
        duration = HumanDistributions.ex_gaussian(p['mu'], p['sigma'], p['tau'])
        duration = max(0.01, duration)  # Never negative

        time.sleep(duration)
        self._pause_count += 1
        self._total_pause_time += duration

        return duration

    def long_pause(self, min_seconds: float = 2.0, max_seconds: float = 8.0) -> float:
        """
        Insert a longer thinking pause (e.g., before commenting).
        Uses Pareto distribution for heavy-tailed delay.
        """
        duration = HumanDistributions.pareto_delay(alpha=2.0, x_min=min_seconds)
        duration = min(duration, max_seconds)

        time.sleep(duration)
        self._pause_count += 1
        self._total_pause_time += duration

        return duration

    def inter_action_delay(self) -> float:
        """
        Standard delay between two actions (e.g., after scrolling, before clicking).
        Shorter than a full pause but still human-like.
        """
        delay = HumanDistributions.ex_gaussian(0.15, 0.05, 0.08)
        delay = max(0.02, delay)
        time.sleep(delay)
        return delay

    def set_profile(self, profile: str):
        """Change the activity profile."""
        if profile in self.PROFILES:
            self._profile_name = profile
            self._profile = self.PROFILES[profile]
            logger.debug("Idle profile: %s", profile)

    def get_stats(self) -> dict:
        """Return idle simulation statistics."""
        return {
            'profile': self._profile_name,
            'pause_count': self._pause_count,
            'total_pause_seconds': round(self._total_pause_time, 2),
            'avg_pause': round(self._total_pause_time / max(self._pause_count, 1), 3),
        }
