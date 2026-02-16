"""
Timing utilities for humanized bot behavior.
"""

import random
import time
from typing import Tuple

from ..config import config
from ..utils.logger import get_logger

logger = get_logger('timing')


class RandomTimer:
    """
    Provides randomized timing for bot operations.
    Makes the bot's timing patterns appear human-like.
    """
    
    def __init__(self, variance_percent: int = None):
        """
        Initialize timer with variance percentage.
        
        Args:
            variance_percent: How much to vary times (e.g., 20 means ±20%)
                            Uses config value if not specified.
        """
        self.variance_percent = variance_percent or config.DURATION_VARIANCE_PERCENT
    
    def get_random_duration(self, base_seconds: int) -> int:
        """
        Get a randomized duration based on a base value.
        
        Args:
            base_seconds: The target duration in seconds
            
        Returns:
            Randomized duration within variance range
        """
        variance = base_seconds * (self.variance_percent / 100)
        min_duration = max(1, int(base_seconds - variance))
        max_duration = int(base_seconds + variance)
        
        result = random.randint(min_duration, max_duration)
        logger.debug(f"Randomized duration: {base_seconds}s -> {result}s")
        return result
    
    def get_random_delay(self, min_seconds: float = 0.5, max_seconds: float = 3.0) -> float:
        """Get a random delay within a range."""
        return random.uniform(min_seconds, max_seconds)
    
    def get_instance_delay(self) -> int:
        """
        Get delay between bot instances.
        Based on config with added variance.
        """
        base = config.DELAY_BETWEEN_INSTANCES
        variance = base * 0.3  # 30% variance
        return max(1, int(random.uniform(base - variance, base + variance)))
    
    @staticmethod
    def sleep_random(min_seconds: float, max_seconds: float):
        """Sleep for a random duration."""
        duration = random.uniform(min_seconds, max_seconds)
        time.sleep(duration)
        return duration
    
    @staticmethod
    def get_watch_time_range(target_seconds: int, variance_percent: int = 20) -> Tuple[int, int]:
        """
        Get min/max watch time range.
        
        Returns:
            Tuple of (min_seconds, max_seconds)
        """
        variance = target_seconds * (variance_percent / 100)
        return (
            max(30, int(target_seconds - variance)),  # Minimum 30 seconds
            int(target_seconds + variance)
        )
    
    @staticmethod
    def format_duration(seconds: int) -> str:
        """Format seconds as HH:MM:SS string."""
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        secs = seconds % 60
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    
    @staticmethod
    def parse_duration(duration_str: str) -> int:
        """Parse HH:MM:SS string to seconds."""
        parts = duration_str.strip().split(':')
        if len(parts) == 3:
            return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
        elif len(parts) == 2:
            return int(parts[0]) * 60 + int(parts[1])
        elif len(parts) == 1:
            return int(parts[0])
        return 0

    @staticmethod
    def random_watch_percentage(mean: float = 65.0, std: float = 18.0) -> float:
        """
        Generate a realistic watch percentage.
        
        Real viewer watch percentages follow a roughly normal distribution
        centered around 55-75% with std 15-25%. The engagement_detector
        checks for suspiciously uniform watch percentages.
        
        Returns:
            Watch percentage (5.0 to 100.0)
        """
        pct = random.gauss(mean, std)
        return max(5.0, min(100.0, pct))

    @staticmethod
    def random_watch_duration(video_length_seconds: int, 
                              watch_percentage: float = None) -> int:
        """
        Generate a realistic watch duration for a video.
        
        Args:
            video_length_seconds: Total video length
            watch_percentage: Override percentage (default: generate random)
            
        Returns:
            Watch duration in seconds
        """
        if watch_percentage is None:
            watch_percentage = RandomTimer.random_watch_percentage()

        duration = int(video_length_seconds * (watch_percentage / 100.0))
        return max(30, duration)  # Minimum 30 seconds for YouTube to count

    @staticmethod
    def generate_action_schedule(total_seconds: float,
                                 actions_per_minute: float = 2.0) -> list:
        """
        Generate a schedule of action timestamps with human-like clustering.
        
        Uses clustered timing instead of uniform distribution.
        The behavior_detector checks for periodicity via autocorrelation.
        
        Returns:
            List of timestamps (seconds from start)
        """
        total_actions = max(1, int(total_seconds / 60 * actions_per_minute))

        # Import locally to avoid circular imports
        from .distributions import HumanDistributions
        return HumanDistributions.clustered_timing(total_actions, total_seconds)

