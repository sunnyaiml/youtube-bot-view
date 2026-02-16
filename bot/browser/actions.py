"""
Human-like browser actions - Simulates natural user behavior.
"""

import random
import time
from typing import Optional, Tuple

from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from ..utils.logger import get_logger

logger = get_logger('actions')


class HumanActions:
    """
    Simulates human-like browser interactions.
    Makes bot activity appear more natural.
    """
    
    def __init__(self, driver: WebDriver):
        self.driver = driver
        self.actions = ActionChains(driver)
    
    def random_pause(self, min_seconds: float = 0.5, max_seconds: float = 3.0):
        """Pause for a random duration."""
        duration = random.uniform(min_seconds, max_seconds)
        logger.debug(f"Random pause: {duration:.2f}s")
        time.sleep(duration)
    
    def move_mouse_naturally(self, target_x: int, target_y: int, steps: int = None):
        """
        Move mouse to target position with natural curve.
        Uses Bezier-like path with micro-movements.
        """
        try:
            # Get current position (center of viewport as starting point)
            viewport_size = self.driver.execute_script(
                "return {width: window.innerWidth, height: window.innerHeight}"
            )
            start_x = random.randint(100, viewport_size['width'] - 100)
            start_y = random.randint(100, viewport_size['height'] - 100)
            
            steps = steps or random.randint(15, 30)
            
            # Generate curved path with some randomness
            for i in range(steps):
                progress = (i + 1) / steps
                # Add slight curve
                curve = random.uniform(-10, 10) * (1 - abs(progress - 0.5) * 2)
                
                current_x = int(start_x + (target_x - start_x) * progress + curve)
                current_y = int(start_y + (target_y - start_y) * progress + curve)
                
                self.actions.move_by_offset(
                    current_x - start_x if i == 0 else random.randint(-3, 3),
                    current_y - start_y if i == 0 else random.randint(-3, 3)
                ).perform()
                
                # Variable speed
                time.sleep(random.uniform(0.01, 0.03))
            
            logger.debug(f"Moved mouse to ({target_x}, {target_y})")
        except Exception as e:
            logger.debug(f"Mouse move failed: {e}")
    
    def scroll_page(self, direction: str = 'down', amount: int = None):
        """
        Scroll the page naturally.
        
        Args:
            direction: 'up' or 'down'
            amount: Pixels to scroll (random if None)
        """
        if amount is None:
            amount = random.randint(100, 500)
        
        if direction == 'up':
            amount = -amount
        
        # Scroll in smaller chunks to appear natural
        chunks = random.randint(3, 7)
        chunk_size = amount // chunks
        
        for _ in range(chunks):
            actual_chunk = chunk_size + random.randint(-20, 20)
            self.driver.execute_script(f"window.scrollBy(0, {actual_chunk})")
            time.sleep(random.uniform(0.05, 0.15))
        
        logger.debug(f"Scrolled {direction} {abs(amount)}px")
    
    def scroll_to_element(self, element):
        """Scroll element into view naturally."""
        try:
            # First scroll near the element
            self.driver.execute_script(
                "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});",
                element
            )
            self.random_pause(0.3, 0.8)
            
            # Add slight random adjustment
            adjustment = random.randint(-50, 50)
            self.driver.execute_script(f"window.scrollBy(0, {adjustment})")
        except Exception as e:
            logger.debug(f"Scroll to element failed: {e}")
    
    def hover_element(self, element, duration: float = None):
        """Hover over an element for a natural duration."""
        try:
            duration = duration or random.uniform(0.5, 2.0)
            self.actions.move_to_element(element).perform()
            time.sleep(duration)
            logger.debug(f"Hovered element for {duration:.2f}s")
        except Exception as e:
            logger.debug(f"Hover failed: {e}")
    
    def click_element(self, element, pre_pause: bool = True):
        """Click an element with natural timing."""
        try:
            if pre_pause:
                self.random_pause(0.1, 0.3)
            
            # Move to element first
            self.actions.move_to_element(element).perform()
            self.random_pause(0.1, 0.2)
            
            # Click
            element.click()
            logger.debug("Clicked element")
        except Exception as e:
            logger.debug(f"Click failed: {e}")
    
    def random_activity(self):
        """
        Perform random activity to appear human.
        Randomly chooses between scrolling, pausing, or slight mouse movements.
        """
        activity = random.choice(['scroll', 'pause', 'mouse_jitter', 'nothing'])
        
        if activity == 'scroll':
            direction = random.choice(['up', 'down'])
            self.scroll_page(direction, random.randint(50, 200))
        elif activity == 'pause':
            self.random_pause(0.5, 2.0)
        elif activity == 'mouse_jitter':
            # Small random mouse movement
            try:
                self.actions.move_by_offset(
                    random.randint(-20, 20),
                    random.randint(-20, 20)
                ).perform()
            except:
                pass
        # 'nothing' does nothing - sometimes humans just watch
        
        logger.debug(f"Random activity: {activity}")
    
    def type_naturally(self, element, text: str):
        """Type text with human-like speed variations."""
        element.click()
        self.random_pause(0.2, 0.5)
        
        for char in text:
            element.send_keys(char)
            # Variable typing speed
            delay = random.uniform(0.05, 0.15)
            # Occasional pause (thinking)
            if random.random() < 0.05:
                delay += random.uniform(0.3, 0.8)
            time.sleep(delay)
        
        logger.debug(f"Typed {len(text)} characters")
    
    def simulate_watch_session(self, duration_seconds: int, min_activities: int = 3, 
                                max_activities: int = 8):
        """
        Simulate a natural video watching session.
        Performs random activities throughout the watch duration.
        """
        logger.info(f"Starting watch session: {duration_seconds}s")
        
        # Determine number of activities
        num_activities = random.randint(min_activities, max_activities)
        
        # Generate random times for activities
        activity_times = sorted([random.uniform(0, duration_seconds) 
                                 for _ in range(num_activities)])
        
        start_time = time.time()
        activity_index = 0
        
        while (time.time() - start_time) < duration_seconds:
            elapsed = time.time() - start_time
            
            # Check if it's time for an activity
            if activity_index < len(activity_times) and elapsed >= activity_times[activity_index]:
                self.random_activity()
                activity_index += 1
            
            # Short sleep to prevent CPU spinning
            time.sleep(0.5)
        
        logger.info(f"Watch session complete. Performed {activity_index} activities.")
