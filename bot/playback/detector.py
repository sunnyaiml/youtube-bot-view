"""
Smart Video Playback Detection - Monitors actual video playback state.
"""

import time
import random
from typing import Optional, Dict, Any

from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from ..config import config
from ..utils.logger import get_logger

logger = get_logger('playback')


class PlaybackDetector:
    """
    Monitors YouTube video playback state.
    Provides smart waiting that accounts for buffering and loading.
    """
    
    def __init__(self, driver: WebDriver):
        self.driver = driver
    
    def get_video_element(self) -> Optional[Any]:
        """Get the video element from the page."""
        try:
            return self.driver.find_element(By.TAG_NAME, 'video')
        except:
            return None
    
    def get_playback_state(self) -> Dict[str, Any]:
        """
        Get current playback state information.
        
        Returns:
            Dictionary with:
            - current_time: Current playback position (seconds)
            - duration: Total video duration (seconds)
            - paused: Whether video is paused
            - buffered: Amount buffered (seconds)
            - ready_state: Video ready state (0-4)
            - playing: Whether video is actively playing
        """
        try:
            state = self.driver.execute_script("""
                const video = document.querySelector('video');
                if (!video) return null;
                
                let bufferedEnd = 0;
                if (video.buffered.length > 0) {
                    bufferedEnd = video.buffered.end(video.buffered.length - 1);
                }
                
                return {
                    currentTime: video.currentTime,
                    duration: video.duration,
                    paused: video.paused,
                    buffered: bufferedEnd,
                    readyState: video.readyState,
                    playing: !video.paused && !video.ended && video.readyState > 2
                };
            """)
            return state or {}
        except Exception as e:
            logger.debug(f"Failed to get playback state: {e}")
            return {}
    
    def is_video_ready(self) -> bool:
        """Check if video is ready to play."""
        state = self.get_playback_state()
        # readyState 3 = HAVE_FUTURE_DATA, 4 = HAVE_ENOUGH_DATA
        return state.get('readyState', 0) >= 3
    
    def is_playing(self) -> bool:
        """Check if video is currently playing (not paused/buffering)."""
        state = self.get_playback_state()
        return state.get('playing', False)
    
    def is_buffering(self) -> bool:
        """Check if video is currently buffering."""
        state = self.get_playback_state()
        # Video is buffering if not paused but not playing (readyState < 3)
        if state.get('paused', True):
            return False
        return state.get('readyState', 4) < 3
    
    def get_current_time(self) -> float:
        """Get current playback position in seconds."""
        state = self.get_playback_state()
        return state.get('currentTime', 0)
    
    def get_duration(self) -> float:
        """Get video duration in seconds."""
        state = self.get_playback_state()
        return state.get('duration', 0)
    
    def wait_for_video_ready(self, timeout: int = None) -> bool:
        """
        Wait for video to be ready to play.
        
        Args:
            timeout: Maximum wait time in seconds (uses config if None)
            
        Returns:
            True if video became ready, False if timeout
        """
        timeout = timeout or config.MAX_PLAYBACK_WAIT
        check_interval = config.PLAYBACK_CHECK_INTERVAL
        
        logger.debug(f"Waiting for video ready (timeout: {timeout}s)")
        
        start_time = time.time()
        while (time.time() - start_time) < timeout:
            if self.is_video_ready():
                logger.debug("Video is ready")
                return True
            time.sleep(check_interval)
        
        logger.warning("Timeout waiting for video ready")
        return False
    
    def wait_for_playback_start(self, timeout: int = None) -> bool:
        """
        Wait for video to actually start playing.
        
        Args:
            timeout: Maximum wait time in seconds
            
        Returns:
            True if playback started, False if timeout
        """
        timeout = timeout or config.MAX_PLAYBACK_WAIT
        check_interval = config.PLAYBACK_CHECK_INTERVAL
        
        logger.debug(f"Waiting for playback to start (timeout: {timeout}s)")
        
        initial_time = self.get_current_time()
        start_time = time.time()
        
        while (time.time() - start_time) < timeout:
            current = self.get_current_time()
            
            # Check if time has advanced
            if current > initial_time + 0.5:
                logger.debug(f"Playback confirmed at {current:.1f}s")
                return True
            
            # Try to start playback if paused
            if not self.is_playing():
                self._try_start_playback()
            
            time.sleep(check_interval)
        
        logger.warning("Timeout waiting for playback start")
        return False
    
    def _try_start_playback(self):
        """Attempt to start video playback."""
        try:
            # Click play button
            play_buttons = [
                'button.ytp-play-button',
                '.ytp-large-play-button',
                'button[aria-label*="Play"]',
            ]
            
            for selector in play_buttons:
                try:
                    btn = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if btn.is_displayed():
                        btn.click()
                        time.sleep(0.5)
                        return
                except:
                    continue
            
            # Fallback: use JavaScript
            self.driver.execute_script("""
                const video = document.querySelector('video');
                if (video && video.paused) video.play();
            """)
        except Exception as e:
            logger.debug(f"Failed to start playback: {e}")
    
    def watch_with_buffer_compensation(self, target_duration: int, 
                                        callback: callable = None) -> Dict[str, Any]:
        """
        Watch video for target duration, compensating for buffering.
        
        This smart watching method:
        1. Waits for video to start playing
        2. Tracks actual playback time (not wall clock)
        3. Extends watching if buffering occurs
        4. Calls optional callback for periodic actions
        
        Args:
            target_duration: Target watch time in seconds
            callback: Optional function to call periodically (every 5-15s)
            
        Returns:
            Dictionary with watch statistics:
            - actual_watch_time: Actual time video played
            - wall_time: Total wall clock time
            - buffer_count: Number of buffering events
            - buffer_time: Time spent buffering
        """
        logger.info(f"Smart watching for {target_duration}s")
        
        # Wait for playback to start
        if not self.wait_for_playback_start():
            logger.error("Could not start playback")
            return {
                'actual_watch_time': 0,
                'wall_time': 0,
                'buffer_count': 0,
                'buffer_time': 0,
                'success': False
            }
        
        stats = {
            'actual_watch_time': 0,
            'wall_time': 0,
            'buffer_count': 0,
            'buffer_time': 0,
            'success': False
        }
        
        check_interval = 1  # Check every second
        callback_interval = random.randint(5, 15)  # Random callback timing
        last_callback = 0
        
        start_playback_time = self.get_current_time()
        start_wall_time = time.time()
        
        while stats['actual_watch_time'] < target_duration:
            current_time = self.get_current_time()
            wall_elapsed = time.time() - start_wall_time
            
            # Calculate actual watch time
            stats['actual_watch_time'] = current_time - start_playback_time
            stats['wall_time'] = wall_elapsed
            
            # Check for buffering
            if self.is_buffering():
                stats['buffer_count'] += 1
                buffer_start = time.time()
                
                # Wait for buffering to end
                while self.is_buffering() and (time.time() - buffer_start) < 30:
                    time.sleep(0.5)
                
                stats['buffer_time'] += time.time() - buffer_start
                logger.debug(f"Buffering event #{stats['buffer_count']}")
            
            # Call callback if specified
            if callback and (wall_elapsed - last_callback) >= callback_interval:
                try:
                    callback()
                except Exception as e:
                    logger.debug(f"Callback error: {e}")
                last_callback = wall_elapsed
                callback_interval = random.randint(5, 15)  # New random interval
            
            # Timeout protection (wall time shouldn't exceed 3x target)
            if wall_elapsed > target_duration * 3:
                logger.warning("Watch session timeout (too much buffering)")
                break
            
            time.sleep(check_interval)
        
        stats['success'] = stats['actual_watch_time'] >= target_duration * 0.9
        
        logger.info(f"Watch complete: {stats['actual_watch_time']:.0f}s actual, "
                   f"{stats['wall_time']:.0f}s wall, "
                   f"{stats['buffer_count']} buffer events")
        
        return stats
    
    def skip_ads(self, max_wait: int = 30) -> int:
        """
        Handle and skip ads during playback.
        
        Args:
            max_wait: Maximum time to wait for ad to become skippable
            
        Returns:
            Number of ads skipped
        """
        ads_skipped = 0
        start_time = time.time()
        
        while (time.time() - start_time) < max_wait:
            try:
                # Check for skip button
                skip_selectors = [
                    'button.ytp-ad-skip-button',
                    'button.ytp-ad-skip-button-modern',
                    '.ytp-ad-skip-button-slot button',
                ]
                
                for selector in skip_selectors:
                    try:
                        skip_btn = self.driver.find_element(By.CSS_SELECTOR, selector)
                        if skip_btn.is_displayed() and skip_btn.is_enabled():
                            time.sleep(random.uniform(0.5, 2))  # Natural delay
                            skip_btn.click()
                            ads_skipped += 1
                            logger.debug(f"Skipped ad #{ads_skipped}")
                            time.sleep(1)
                            break
                    except:
                        continue
                
                # Check if ad is playing
                ad_playing = self.driver.execute_script("""
                    const container = document.querySelector('.ad-showing');
                    return container !== null;
                """)
                
                if not ad_playing:
                    break  # No ad playing, exit
                
                time.sleep(1)
                
            except Exception as e:
                logger.debug(f"Ad skip error: {e}")
                break
        
        return ads_skipped
