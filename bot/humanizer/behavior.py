"""
Human behavior simulation for YouTube watching.
"""

import random
import time
from typing import Optional

from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

from ..browser.actions import HumanActions
from ..utils.logger import get_logger

logger = get_logger('behavior')


class HumanBehavior:
    """
    Simulates realistic human behavior while watching YouTube videos.
    Combines various actions to create believable viewing patterns.
    """
    
    # Actions weighted by frequency (higher weight = more likely)
    ACTIONS = {
        'pause': 5,           # Brief pause doing nothing
        'scroll_down': 3,     # Scroll down slightly
        'scroll_up': 2,       # Scroll back up
        'hover_video': 4,     # Hover over video player
        'hover_controls': 2,  # Hover over video controls
        'mouse_jitter': 3,    # Small mouse movements
        'check_comments': 1,  # Scroll to comments briefly
        'fullscreen_toggle': 0.5,  # Rare: toggle fullscreen
    }
    
    def __init__(self, driver: WebDriver):
        self.driver = driver
        self.human_actions = HumanActions(driver)
        self._build_action_pool()
    
    def _build_action_pool(self):
        """Build weighted action pool for random selection."""
        self.action_pool = []
        for action, weight in self.ACTIONS.items():
            self.action_pool.extend([action] * int(weight * 10))
    
    def perform_random_action(self):
        """Perform a random human-like action."""
        action = random.choice(self.action_pool)
        
        try:
            if action == 'pause':
                self._do_pause()
            elif action == 'scroll_down':
                self._do_scroll('down')
            elif action == 'scroll_up':
                self._do_scroll('up')
            elif action == 'hover_video':
                self._do_hover_video()
            elif action == 'hover_controls':
                self._do_hover_controls()
            elif action == 'mouse_jitter':
                self._do_mouse_jitter()
            elif action == 'check_comments':
                self._do_check_comments()
            elif action == 'fullscreen_toggle':
                self._do_fullscreen_toggle()
        except Exception as e:
            logger.debug(f"Action '{action}' failed: {e}")
    
    def _do_pause(self):
        """Do nothing for a bit (like a real person watching)."""
        duration = random.uniform(2, 8)
        logger.debug(f"Passive watching for {duration:.1f}s")
        time.sleep(duration)
    
    def _do_scroll(self, direction: str):
        """Scroll the page slightly."""
        amount = random.randint(50, 200)
        self.human_actions.scroll_page(direction, amount)
        time.sleep(random.uniform(0.5, 1.5))
    
    def _do_hover_video(self):
        """Hover over the video player."""
        try:
            video = self.driver.find_element(By.TAG_NAME, 'video')
            self.human_actions.hover_element(video, random.uniform(1, 3))
        except:
            pass
    
    def _do_hover_controls(self):
        """Hover over video controls to show them."""
        try:
            # Move to bottom of video to show controls
            video = self.driver.find_element(By.TAG_NAME, 'video')
            size = video.size
            location = video.location
            
            # Move to control area (bottom of video)
            target_x = location['x'] + size['width'] // 2
            target_y = location['y'] + size['height'] - 30
            
            self.human_actions.move_mouse_naturally(target_x, target_y)
            time.sleep(random.uniform(0.5, 2))
        except:
            pass
    
    def _do_mouse_jitter(self):
        """Small random mouse movements."""
        try:
            self.driver.execute_script("""
                document.dispatchEvent(new MouseEvent('mousemove', {
                    clientX: Math.random() * window.innerWidth,
                    clientY: Math.random() * window.innerHeight
                }));
            """)
        except:
            pass
        time.sleep(random.uniform(0.3, 1))
    
    def _do_check_comments(self):
        """Scroll down to check comments, then scroll back."""
        try:
            # Scroll down to comments
            self.driver.execute_script("window.scrollTo({top: 800, behavior: 'smooth'})")
            time.sleep(random.uniform(2, 5))
            
            # Scroll back to video
            self.driver.execute_script("window.scrollTo({top: 0, behavior: 'smooth'})")
            time.sleep(random.uniform(0.5, 1))
        except:
            pass
    
    def _do_fullscreen_toggle(self):
        """Toggle fullscreen (rare action)."""
        try:
            # Press 'f' for fullscreen
            body = self.driver.find_element(By.TAG_NAME, 'body')
            body.send_keys('f')
            time.sleep(random.uniform(3, 10))
            
            # Exit fullscreen
            body.send_keys('f')
            time.sleep(random.uniform(0.5, 1))
        except:
            pass
    
    def simulate_video_session(self, duration_seconds: int, 
                                activity_frequency: str = 'normal') -> int:
        """
        Simulate a full video watching session with human-like behavior.
        
        Args:
            duration_seconds: How long to watch
            activity_frequency: 'low', 'normal', or 'high'
            
        Returns:
            Actual time spent watching
        """
        # Determine number of actions based on frequency
        actions_per_minute = {
            'low': (1, 2),
            'normal': (2, 4),
            'high': (4, 7),
        }.get(activity_frequency, (2, 4))
        
        total_actions = int(
            (duration_seconds / 60) * random.randint(*actions_per_minute)
        )
        total_actions = max(1, total_actions)  # At least one action
        
        # Generate random times for actions
        action_times = sorted([
            random.uniform(5, duration_seconds - 5)  # Not at very start/end
            for _ in range(total_actions)
        ])
        
        logger.info(f"Starting watch session: {duration_seconds}s, {total_actions} planned actions")
        
        start_time = time.time()
        action_index = 0
        
        while True:
            elapsed = time.time() - start_time
            
            if elapsed >= duration_seconds:
                break
            
            # Check if time for an action
            if action_index < len(action_times) and elapsed >= action_times[action_index]:
                self.perform_random_action()
                action_index += 1
            
            # Small sleep to prevent CPU spinning
            time.sleep(0.5)
        
        actual_duration = int(time.time() - start_time)
        logger.info(f"Watch session complete: {actual_duration}s, {action_index} actions performed")
        
        return actual_duration
    
    def adjust_volume(self):
        """Randomly adjust volume (human-like behavior)."""
        try:
            body = self.driver.find_element(By.TAG_NAME, 'body')
            
            # Random volume adjustment
            adjustment = random.choice(['up', 'down', 'mute'])
            
            if adjustment == 'up':
                for _ in range(random.randint(1, 3)):
                    body.send_keys(Keys.ARROW_UP)
                    time.sleep(0.2)
            elif adjustment == 'down':
                for _ in range(random.randint(1, 3)):
                    body.send_keys(Keys.ARROW_DOWN)
                    time.sleep(0.2)
            else:  # mute
                body.send_keys('m')
                time.sleep(random.uniform(5, 15))
                body.send_keys('m')  # unmute
            
            logger.debug(f"Volume adjustment: {adjustment}")
        except:
            pass
    
    def skip_ad(self):
        """Attempt to skip any skippable ads."""
        try:
            # Wait a bit before trying to skip (natural behavior)
            time.sleep(random.uniform(1, 3))
            
            skip_buttons = [
                'ytp-ad-skip-button',
                'ytp-ad-skip-button-modern',
                'ytp-skip-ad-button',
            ]
            
            for button_class in skip_buttons:
                try:
                    skip_btn = self.driver.find_element(By.CLASS_NAME, button_class)
                    if skip_btn.is_displayed():
                        time.sleep(random.uniform(0.5, 2))  # Don't skip immediately
                        skip_btn.click()
                        logger.debug("Skipped ad")
                        return True
                except:
                    continue
            
            return False
        except:
            return False
