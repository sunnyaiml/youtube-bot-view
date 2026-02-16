"""
Engagement Manager - Handles video interactions like likes, subscribes, and comments.

YouTube values engagement alongside views. This module provides:
1. Like button interaction
2. Subscribe button interaction  
3. Comment posting with human-like typing
4. Configurable engagement chances
"""

import random
import time
from pathlib import Path
from typing import List, Optional

from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException, 
    NoSuchElementException, 
    ElementClickInterceptedException,
    ElementNotInteractableException
)

from ..config import config
from ..utils.logger import get_logger
from ..browser.actions import HumanActions

logger = get_logger('engagement')


class EngagementManager:
    """
    Manages video engagement actions: likes, subscribes, comments.
    
    Features:
    - Configurable engagement chances
    - Human-like interaction timing
    - Random comment selection from file
    - Safe error handling
    """
    
    DEFAULT_COMMENTS_PATH = "./settings/comments.txt"
    
    # Engagement chance defaults (configurable via env)
    DEFAULT_LIKE_CHANCE = 30      # 30% chance to like
    DEFAULT_SUBSCRIBE_CHANCE = 10  # 10% chance to subscribe
    DEFAULT_COMMENT_CHANCE = 5     # 5% chance to comment
    
    def __init__(self, driver: WebDriver):
        """
        Initialize engagement manager.
        
        Args:
            driver: Selenium WebDriver instance
        """
        self.driver = driver
        self.actions = HumanActions(driver)
        self.comments: List[str] = []
        self._load_comments()
        
        # Load chances from config or use defaults
        self.like_chance = getattr(config, 'ENGAGEMENT_LIKE_CHANCE', self.DEFAULT_LIKE_CHANCE)
        self.subscribe_chance = getattr(config, 'ENGAGEMENT_SUBSCRIBE_CHANCE', self.DEFAULT_SUBSCRIBE_CHANCE)
        self.comment_chance = getattr(config, 'ENGAGEMENT_COMMENT_CHANCE', self.DEFAULT_COMMENT_CHANCE)
    
    def _load_comments(self) -> None:
        """Load comments from file."""
        comments_path = Path(getattr(config, 'COMMENTS_FILE_PATH', self.DEFAULT_COMMENTS_PATH))
        
        # Handle relative paths
        if not comments_path.is_absolute():
            comments_path = Path(__file__).parent.parent.parent / comments_path
        
        try:
            with open(comments_path, 'r', encoding='utf-8') as f:
                self.comments = [line.strip() for line in f if line.strip()]
            logger.info(f"Loaded {len(self.comments)} comments from {comments_path}")
        except FileNotFoundError:
            logger.warning(f"Comments file not found: {comments_path}")
            # Default comments if file not found
            self.comments = [
                "Great video!",
                "Thanks for sharing!",
                "Very helpful, thanks!",
                "Awesome content!",
                "Love this!",
                "Keep it up!",
                "Nice work!",
                "👍",
                "🔥",
                "Amazing!",
            ]
        except Exception as e:
            logger.error(f"Error loading comments: {e}")
            self.comments = ["Great video!", "Thanks!"]
    
    def get_random_comment(self) -> str:
        """Get a random comment from the loaded list."""
        if not self.comments:
            return "Great video!"
        return random.choice(self.comments)
    
    def _should_perform(self, chance: int) -> bool:
        """Determine if action should be performed based on chance percentage."""
        return random.randint(1, 100) <= chance
    
    def _scroll_to_buttons(self) -> None:
        """Scroll down to make sure action buttons are visible."""
        try:
            # Scroll down a bit to reveal like/subscribe buttons
            self.driver.execute_script("window.scrollBy(0, 200);")
            time.sleep(random.uniform(0.5, 1))
        except Exception:
            pass
    
    def like_video(self, force: bool = False) -> bool:
        """
        Like the currently playing video.
        
        Args:
            force: If True, always attempt to like (ignore chance)
            
        Returns:
            True if like was successful
        """
        if not force and not self._should_perform(self.like_chance):
            logger.debug("Skipping like (random chance)")
            return False
        
        logger.info("Attempting to like video...")
        
        try:
            self._scroll_to_buttons()
            time.sleep(random.uniform(0.5, 1.5))
            
            # Multiple selectors for like button (YouTube changes these frequently)
            like_selectors = [
                # New YouTube layout
                "ytd-menu-renderer button[aria-label*='like']",
                "ytd-menu-renderer #top-level-buttons-computed button:first-child",
                "ytd-segmented-like-dislike-button-renderer button:first-child",
                "#segmented-like-button button",
                "like-button-view-model button",
                # Legacy selectors
                "ytd-toggle-button-renderer.ytd-menu-renderer button[aria-label*='like']",
                "#info-contents ytd-toggle-button-renderer button",
                "button[aria-label*='like this video']",
                "yt-button-shape button[aria-label*='like']",
            ]
            
            for selector in like_selectors:
                try:
                    like_btn = self.driver.find_element(By.CSS_SELECTOR, selector)
                    
                    # Check if already liked
                    aria_pressed = like_btn.get_attribute("aria-pressed")
                    if aria_pressed == "true":
                        logger.info("Video already liked")
                        return True
                    
                    if like_btn.is_displayed():
                        # Human-like delay before clicking
                        time.sleep(random.uniform(0.3, 0.8))
                        
                        # Scroll to element and click
                        self.actions.scroll_to_element(like_btn)
                        time.sleep(random.uniform(0.2, 0.5))
                        
                        like_btn.click()
                        logger.info("✓ Video liked successfully")
                        time.sleep(random.uniform(0.5, 1.5))
                        return True
                        
                except (NoSuchElementException, ElementClickInterceptedException):
                    continue
            
            # Try JavaScript click as fallback
            try:
                result = self.driver.execute_script("""
                    const likeBtn = document.querySelector('#segmented-like-button button') 
                        || document.querySelector('like-button-view-model button')
                        || document.querySelector('ytd-toggle-button-renderer button');
                    if (likeBtn) {
                        likeBtn.click();
                        return true;
                    }
                    return false;
                """)
                if result:
                    logger.info("✓ Video liked via JS")
                    return True
            except Exception:
                pass
            
            logger.warning("Could not find like button")
            return False
            
        except Exception as e:
            logger.warning(f"Like action failed: {e}")
            return False
    
    def subscribe_channel(self, force: bool = False) -> bool:
        """
        Subscribe to the video's channel.
        
        Args:
            force: If True, always attempt to subscribe (ignore chance)
            
        Returns:
            True if subscribe was successful
        """
        if not force and not self._should_perform(self.subscribe_chance):
            logger.debug("Skipping subscribe (random chance)")
            return False
        
        logger.info("Attempting to subscribe to channel...")
        
        try:
            self._scroll_to_buttons()
            time.sleep(random.uniform(0.5, 1.5))
            
            # Multiple selectors for subscribe button
            subscribe_selectors = [
                "#subscribe-button button",
                "#subscribe-button-shape button",
                "ytd-subscribe-button-renderer button",
                "#subscribe-button yt-button-shape button",
                "button[aria-label*='Subscribe']",
                "#owner #subscribe-button button",
            ]
            
            for selector in subscribe_selectors:
                try:
                    sub_btn = self.driver.find_element(By.CSS_SELECTOR, selector)
                    
                    # Check if already subscribed
                    btn_text = sub_btn.text.lower()
                    aria_label = (sub_btn.get_attribute("aria-label") or "").lower()
                    
                    if "subscribed" in btn_text or "subscribed" in aria_label:
                        logger.info("Already subscribed to channel")
                        return True
                    
                    if sub_btn.is_displayed() and "subscribe" in (btn_text + aria_label):
                        # Human-like delay
                        time.sleep(random.uniform(0.5, 1.2))
                        
                        self.actions.scroll_to_element(sub_btn)
                        time.sleep(random.uniform(0.2, 0.5))
                        
                        sub_btn.click()
                        logger.info("✓ Subscribed to channel successfully")
                        time.sleep(random.uniform(0.5, 1.5))
                        return True
                        
                except (NoSuchElementException, ElementClickInterceptedException):
                    continue
            
            logger.warning("Could not find subscribe button")
            return False
            
        except Exception as e:
            logger.warning(f"Subscribe action failed: {e}")
            return False
    
    def post_comment(self, comment: str = None, force: bool = False) -> bool:
        """
        Post a comment on the video.
        
        NOTE: This requires the user to be logged in to a Google account.
        
        Args:
            comment: Comment text to post (random if None)
            force: If True, always attempt to comment (ignore chance)
            
        Returns:
            True if comment was posted successfully
        """
        if not force and not self._should_perform(self.comment_chance):
            logger.debug("Skipping comment (random chance)")
            return False
        
        logger.info("Attempting to post comment...")
        
        try:
            # Scroll to comments section
            self.driver.execute_script("window.scrollBy(0, 500);")
            time.sleep(random.uniform(1, 2))
            
            # Wait for comments to load
            try:
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.ID, "comments"))
                )
            except TimeoutException:
                logger.warning("Comments section not found")
                return False
            
            # Find comment input placeholder
            comment_box_selectors = [
                "#simplebox-placeholder",
                "#placeholder-area",
                "ytd-comment-simplebox-renderer #placeholder-area",
                "#creation-box",
            ]
            
            comment_box = None
            for selector in comment_box_selectors:
                try:
                    comment_box = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if comment_box.is_displayed():
                        break
                except NoSuchElementException:
                    continue
            
            if not comment_box:
                logger.warning("Comment box not found - user may not be logged in")
                return False
            
            # Click to activate comment box
            self.actions.scroll_to_element(comment_box)
            time.sleep(random.uniform(0.5, 1))
            comment_box.click()
            time.sleep(random.uniform(1, 2))
            
            # Find the actual text input
            input_selectors = [
                "#contenteditable-root",
                "#creation-box #contenteditable-root",
                "div[contenteditable='true']",
            ]
            
            text_input = None
            for selector in input_selectors:
                try:
                    text_input = WebDriverWait(self.driver, 5).until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                    )
                    break
                except TimeoutException:
                    continue
            
            if not text_input:
                logger.warning("Comment text input not found")
                return False
            
            # Get comment text
            comment_text = comment or self.get_random_comment()
            
            # Type comment with human-like delays
            text_input.click()
            time.sleep(random.uniform(0.3, 0.6))
            
            for char in comment_text:
                text_input.send_keys(char)
                time.sleep(random.uniform(0.05, 0.15))
            
            time.sleep(random.uniform(0.5, 1))
            
            # Find and click submit button
            submit_selectors = [
                "#submit-button",
                "#submit-button button",
                "ytd-button-renderer#submit-button button",
                "#submit-button yt-button-shape button",
            ]
            
            for selector in submit_selectors:
                try:
                    submit_btn = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if submit_btn.is_displayed() and submit_btn.is_enabled():
                        time.sleep(random.uniform(0.3, 0.8))
                        submit_btn.click()
                        logger.info(f"✓ Comment posted: '{comment_text[:30]}...'")
                        time.sleep(random.uniform(1, 2))
                        return True
                except (NoSuchElementException, ElementClickInterceptedException):
                    continue
            
            logger.warning("Submit button not found")
            return False
            
        except Exception as e:
            logger.warning(f"Comment action failed: {e}")
            return False
    
    def perform_random_engagement(self) -> dict:
        """
        Perform random engagement based on configured chances.
        
        Returns:
            Dict with results of each action
        """
        results = {
            'liked': False,
            'subscribed': False,
            'commented': False,
        }
        
        logger.info("Performing random engagement actions...")
        
        # Small delay before engagement
        time.sleep(random.uniform(1, 3))
        
        # Try to like
        results['liked'] = self.like_video()
        
        # Small delay between actions
        if results['liked']:
            time.sleep(random.uniform(1, 2))
        
        # Try to subscribe
        results['subscribed'] = self.subscribe_channel()
        
        # Comment is riskiest, do last
        if results['subscribed']:
            time.sleep(random.uniform(1, 2))
        
        # Note: Comment typically requires login
        # results['commented'] = self.post_comment()
        
        engagement_count = sum(results.values())
        logger.info(f"Engagement complete: {engagement_count} actions performed")
        
        return results
    
    def set_engagement_chances(self, like: int = None, subscribe: int = None, comment: int = None) -> None:
        """
        Update engagement chances at runtime.
        
        Args:
            like: Chance to like (0-100)
            subscribe: Chance to subscribe (0-100)
            comment: Chance to comment (0-100)
        """
        if like is not None:
            self.like_chance = max(0, min(100, like))
        if subscribe is not None:
            self.subscribe_chance = max(0, min(100, subscribe))
        if comment is not None:
            self.comment_chance = max(0, min(100, comment))
        
        logger.info(f"Engagement chances updated: like={self.like_chance}%, "
                   f"subscribe={self.subscribe_chance}%, comment={self.comment_chance}%")
