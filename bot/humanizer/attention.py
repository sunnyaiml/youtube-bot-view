"""
Attention Pattern Simulation — Tab focus/blur, visibility changes.

Real users switch tabs, minimize windows, check notifications.
A bot that maintains constant focus on the video is suspicious.
This module dispatches realistic visibilitychange, blur, and focus events.
"""

import random
import time
from typing import Optional

from selenium.webdriver.remote.webdriver import WebDriver

from .distributions import HumanDistributions
from ..utils.logger import get_logger

logger = get_logger('humanizer.attention')


class AttentionSimulator:
    """
    Simulates natural attention patterns during video watching.
    
    Real viewing sessions include:
    - 1-3 tab switches per 10 minutes
    - Window minimizations
    - Brief unfocus events (notification clicks)
    """

    def __init__(self, focus_loss_rate: float = 0.15):
        """
        Args:
            focus_loss_rate: Probability of losing focus per minute (default 15%)
        """
        self.focus_loss_rate = focus_loss_rate
        self._total_blur_time = 0
        self._blur_count = 0

    def maybe_lose_focus(self, driver: WebDriver, elapsed_minutes: float) -> float:
        """
        Probabilistically simulate losing focus (tab switch, minimize).
        
        Args:
            driver: WebDriver instance
            elapsed_minutes: Minutes into the session
            
        Returns:
            Time spent unfocused (seconds), or 0 if focus maintained.
        """
        # Probability increases over time (people get bored)
        boredom_factor = 1 + (elapsed_minutes / 10) * 0.3
        if random.random() > self.focus_loss_rate * boredom_factor:
            return 0.0

        # Choose blur type
        blur_type = random.choices(
            ['tab_switch', 'minimize', 'notification'],
            weights=[50, 20, 30],
            k=1
        )[0]

        blur_duration = self._get_blur_duration(blur_type)

        # Dispatch blur event
        self._dispatch_blur(driver)

        # Wait
        time.sleep(blur_duration)

        # Dispatch focus event
        self._dispatch_focus(driver)

        self._total_blur_time += blur_duration
        self._blur_count += 1

        logger.debug("Attention: %s for %.1fs (total %d blurs, %.1fs blurred)",
                     blur_type, blur_duration, self._blur_count, self._total_blur_time)

        return blur_duration

    def simulate_session_attention(self, driver: WebDriver,
                                   total_seconds: float) -> dict:
        """
        Schedule attention events throughout a viewing session.
        
        Returns:
            Dict with attention statistics.
        """
        elapsed = 0
        check_interval = 30  # Check every 30 seconds

        while elapsed < total_seconds:
            minutes = elapsed / 60
            blur_time = self.maybe_lose_focus(driver, minutes)
            elapsed += check_interval + blur_time
            time.sleep(min(check_interval, total_seconds - elapsed + blur_time))

        return {
            'blur_count': self._blur_count,
            'total_blur_seconds': self._total_blur_time,
            'blur_ratio': self._total_blur_time / max(total_seconds, 1),
        }

    def _get_blur_duration(self, blur_type: str) -> float:
        """Get realistic duration for a focus loss event."""
        if blur_type == 'tab_switch':
            # User checks another tab: 3-30 seconds (ex-Gaussian)
            return HumanDistributions.ex_gaussian(8.0, 4.0, 5.0)
        elif blur_type == 'minimize':
            # Window minimized: 10-120 seconds
            return HumanDistributions.ex_gaussian(30.0, 15.0, 20.0)
        else:  # notification
            # Quick notification check: 1-5 seconds
            return HumanDistributions.ex_gaussian(2.0, 0.8, 0.5)

    @staticmethod
    def _dispatch_blur(driver: WebDriver):
        """Dispatch realistic blur/visibility change events."""
        try:
            driver.execute_script("""
                document.dispatchEvent(new Event('visibilitychange'));
                Object.defineProperty(document, 'hidden', {
                    get: () => true, configurable: true
                });
                Object.defineProperty(document, 'visibilityState', {
                    get: () => 'hidden', configurable: true
                });
                window.dispatchEvent(new Event('blur'));
            """)
        except Exception as e:
            logger.debug("Failed to dispatch blur: %s", e)

    @staticmethod
    def _dispatch_focus(driver: WebDriver):
        """Dispatch focus restoration events."""
        try:
            driver.execute_script("""
                Object.defineProperty(document, 'hidden', {
                    get: () => false, configurable: true
                });
                Object.defineProperty(document, 'visibilityState', {
                    get: () => 'visible', configurable: true
                });
                document.dispatchEvent(new Event('visibilitychange'));
                window.dispatchEvent(new Event('focus'));
            """)
        except Exception as e:
            logger.debug("Failed to dispatch focus: %s", e)

    def get_stats(self) -> dict:
        """Return attention simulation statistics."""
        return {
            'blur_count': self._blur_count,
            'total_blur_seconds': round(self._total_blur_time, 1),
        }
