"""
Session Warmer - Watches random videos before target to establish session authenticity.

This module helps make the bot appear as a real user by:
1. Watching 1-3 random "warm-up" videos before the target video
2. Simulating natural browsing patterns
3. Building cookie/session history
"""

import random
import time
from pathlib import Path
from typing import List, Optional

from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from ..config import config
from ..utils.logger import get_logger
from ..browser.actions import HumanActions

logger = get_logger('session_warmer')


class SessionWarmer:
    """
    Warms up browser sessions by watching random videos before the target.
    
    This helps:
    - Build cookies and session history
    - Make the browser appear as a real user
    - Avoid detection patterns of direct video access
    """
    
    YOUTUBE_URL = "https://www.youtube.com"
    DEFAULT_WARMUP_VIDEOS_PATH = "./settings/warm_up_videos.txt"
    
    def __init__(self, driver: WebDriver):
        """
        Initialize session warmer.
        
        Args:
            driver: Selenium WebDriver instance
        """
        self.driver = driver
        self.actions = HumanActions(driver)
        self.warmup_videos: List[str] = []
        self._load_warmup_videos()
    
    def _load_warmup_videos(self) -> None:
        """Load warm-up video URLs from file."""
        warmup_path = Path(config.WARMUP_VIDEOS_PATH if hasattr(config, 'WARMUP_VIDEOS_PATH') 
                          else self.DEFAULT_WARMUP_VIDEOS_PATH)
        
        # Handle relative paths
        if not warmup_path.is_absolute():
            warmup_path = Path(__file__).parent.parent.parent / warmup_path
        
        try:
            with open(warmup_path, 'r', encoding='utf-8') as f:
                self.warmup_videos = [line.strip() for line in f if line.strip() and 
                                      line.strip().startswith('http')]
            logger.info(f"Loaded {len(self.warmup_videos)} warm-up videos from {warmup_path}")
        except FileNotFoundError:
            logger.warning(f"Warm-up videos file not found: {warmup_path}")
            self.warmup_videos = []
        except Exception as e:
            logger.error(f"Error loading warm-up videos: {e}")
            self.warmup_videos = []
    
    def get_random_warmup_video(self) -> Optional[str]:
        """Get a random warm-up video URL."""
        if not self.warmup_videos:
            return None
        return random.choice(self.warmup_videos)
    
    def _handle_consent(self) -> None:
        """Handle YouTube cookie consent dialog if present."""
        try:
            # Look for consent button
            consent_selectors = [
                "//button[@aria-label='Accept all']",
                "//button[contains(text(), 'Accept all')]",
                "//button[contains(text(), 'I agree')]",
                "//button[@aria-label='Accept the use of cookies']",
                "//button[contains(@class, 'VfPpkd-LgbsSe')]//span[contains(text(), 'Accept')]/..",
            ]
            
            for selector in consent_selectors:
                try:
                    btn = self.driver.find_element(By.XPATH, selector)
                    if btn.is_displayed():
                        self.actions.click_element(btn)
                        logger.debug("Clicked consent button")
                        time.sleep(1)
                        return
                except NoSuchElementException:
                    continue
        except Exception as e:
            logger.debug(f"Consent handling: {e}")
    
    def _watch_video_briefly(self, video_url: str, duration: int = None) -> bool:
        """
        Watch a video for a brief period.
        
        Args:
            video_url: YouTube video URL
            duration: How long to watch (random 10-40s if None)
            
        Returns:
            True if successfully watched
        """
        try:
            duration = duration or random.randint(10, 40)
            logger.info(f"Warming up with video: {video_url[:50]}... for {duration}s")
            
            # Navigate to video
            self.driver.get(video_url)
            time.sleep(random.uniform(2, 4))
            
            # Handle consent if needed
            self._handle_consent()
            
            # Wait for video player
            try:
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.ID, "movie_player"))
                )
            except TimeoutException:
                logger.warning("Video player not found during warm-up")
                return False
            
            # Skip ads if present
            self._try_skip_ads()
            
            # Wait for video to start
            time.sleep(random.uniform(2, 4))
            
            # Try to click play if paused
            self._try_start_playback()
            
            # Watch for the duration with random actions
            watch_start = time.time()
            while (time.time() - watch_start) < duration:
                # Random action occasionally
                if random.random() < 0.2:
                    self.actions.random_activity()
                
                # Skip ads if they appear
                self._try_skip_ads()
                
                time.sleep(random.uniform(0.5, 2))
            
            logger.info(f"Warm-up video watched for {int(time.time() - watch_start)}s")
            return True
            
        except Exception as e:
            logger.warning(f"Warm-up video failed: {e}")
            return False
    
    def _try_skip_ads(self) -> None:
        """Attempt to skip any skippable ads."""
        try:
            skip_selectors = [
                "button.ytp-ad-skip-button",
                "button.ytp-ad-skip-button-modern",
                ".ytp-ad-skip-button-container button",
                "button[class*='skip']",
            ]
            
            for selector in skip_selectors:
                try:
                    skip_btn = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if skip_btn.is_displayed() and skip_btn.is_enabled():
                        time.sleep(random.uniform(0.5, 1.5))  # Human-like delay
                        skip_btn.click()
                        logger.debug("Skipped ad during warm-up")
                        return
                except NoSuchElementException:
                    continue
        except Exception:
            pass
    
    def _try_start_playback(self) -> None:
        """Try to start video playback if paused."""
        try:
            # Check if video is paused and click play
            player = self.driver.find_element(By.ID, "movie_player")
            
            # Try clicking the player to start
            is_paused = self.driver.execute_script(
                "return document.querySelector('#movie_player')?.classList.contains('paused-mode')"
            )
            
            if is_paused:
                player.click()
                logger.debug("Clicked player to start during warm-up")
        except Exception:
            pass
    
    def browse_youtube_home(self, duration: int = None) -> None:
        """
        Browse YouTube homepage like a real user.
        
        Args:
            duration: How long to browse (random 5-20s if None)
        """
        duration = duration or random.randint(5, 20)
        logger.info(f"Browsing YouTube home for {duration}s")
        
        try:
            self.driver.get(self.YOUTUBE_URL)
            time.sleep(random.uniform(2, 4))
            
            # Handle consent
            self._handle_consent()
            
            # Scroll and browse
            browse_start = time.time()
            while (time.time() - browse_start) < duration:
                # Random scroll
                scroll_amount = random.randint(100, 400)
                self.driver.execute_script(f"window.scrollBy(0, {scroll_amount});")
                time.sleep(random.uniform(1, 3))
                
                # Occasionally scroll up a bit
                if random.random() < 0.2:
                    up_scroll = random.randint(50, 150)
                    self.driver.execute_script(f"window.scrollBy(0, -{up_scroll});")
                    time.sleep(random.uniform(0.5, 1.5))
                
                # Hover over a video occasionally
                if random.random() < 0.3:
                    try:
                        videos = self.driver.find_elements(By.CSS_SELECTOR, "ytd-rich-item-renderer")
                        if videos:
                            random_video = random.choice(videos[:10])  # Top 10 visible
                            self.actions.hover_element(random_video, duration=random.uniform(0.5, 1.5))
                    except Exception:
                        pass
            
            logger.info("YouTube home browsing completed")
            
        except Exception as e:
            logger.warning(f"YouTube home browsing failed: {e}")
    
    def warm_up_session(self, num_videos: int = None, browse_home: bool = True) -> dict:
        """
        Perform full session warm-up.
        
        Args:
            num_videos: Number of warm-up videos to watch (random 1-3 if None)
            browse_home: Whether to browse YouTube home first
            
        Returns:
            Warm-up statistics dict
        """
        stats = {
            'videos_watched': 0,
            'total_warm_up_time': 0,
            'home_browsed': False,
            'success': False
        }
        
        start_time = time.time()
        
        try:
            # Optionally browse YouTube home first
            if browse_home:
                self.browse_youtube_home()
                stats['home_browsed'] = True
            
            # Determine number of warm-up videos
            if num_videos is None:
                num_videos = random.randint(1, 3)
            
            num_videos = min(num_videos, len(self.warmup_videos))
            
            if num_videos == 0:
                logger.warning("No warm-up videos available")
                stats['success'] = True  # Still consider it a success
                return stats
            
            # Watch warm-up videos
            videos_to_watch = random.sample(self.warmup_videos, num_videos)
            
            for video_url in videos_to_watch:
                if self._watch_video_briefly(video_url):
                    stats['videos_watched'] += 1
                
                # Brief pause between videos
                if stats['videos_watched'] < num_videos:
                    time.sleep(random.uniform(1, 3))
            
            stats['total_warm_up_time'] = int(time.time() - start_time)
            stats['success'] = stats['videos_watched'] > 0
            
            logger.info(f"Session warm-up complete: watched {stats['videos_watched']}/{num_videos} videos "
                       f"in {stats['total_warm_up_time']}s")
            
        except Exception as e:
            logger.error(f"Session warm-up failed: {e}")
            stats['total_warm_up_time'] = int(time.time() - start_time)
        
        return stats
    
    def quick_warm_up(self) -> bool:
        """
        Quick warm-up: just browse home and watch 1 short video.
        
        Returns:
            True if successful
        """
        logger.info("Performing quick warm-up...")
        
        try:
            # Brief home browse
            self.browse_youtube_home(duration=random.randint(3, 8))
            
            # Watch 1 video briefly
            video_url = self.get_random_warmup_video()
            if video_url:
                return self._watch_video_briefly(video_url, duration=random.randint(8, 20))
            
            return True
            
        except Exception as e:
            logger.warning(f"Quick warm-up failed: {e}")
            return False
