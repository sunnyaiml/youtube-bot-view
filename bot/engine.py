"""
YouTube View Bot - Main Bot Engine
Coordinates all components for stealthy video viewing.
"""

import time
import random
from typing import Optional, Dict, Any
from dataclasses import dataclass

from .config import config
from .browser.driver import StealthDriver, create_stealth_driver
from .browser.actions import HumanActions
from .humanizer.timing import RandomTimer
from .humanizer.behavior import HumanBehavior
from .humanizer.referrer import ReferrerSimulator
from .playback.detector import PlaybackDetector
from .traffic.keyword_search import KeywordSearchSimulator
from .utils.logger import setup_logger, get_logger

logger = get_logger('bot_engine')


@dataclass
class ViewResult:
    """Result of a single view attempt."""
    success: bool
    watch_time: float
    wall_time: float
    buffer_events: int
    proxy_used: str
    user_agent: str
    traffic_source: str
    error: Optional[str] = None


class YouTubeViewBot:
    """
    Main bot engine that coordinates all viewing components.
    
    Features:
    - Proxy rotation
    - User-agent rotation  
    - Browser fingerprint spoofing
    - Human-like behavior simulation
    - Traffic source simulation
    - Smart playback detection with buffer compensation
    """
    
        # Initialize ProxyManager once
        self.proxy_manager = ProxyManager()
        
        logger.info("YouTube View Bot initialized")
        providers = ', '.join(config.PROXY_PROVIDERS) if config.PROXY_PROVIDERS else 'None'
        logger.info(f"Proxy providers configured: {providers}")
        logger.info(f"Headless mode: {config.HEADLESS_MODE}")
        logger.info(f"Humanization: {config.ENABLE_HUMANIZATION}")
        logger.info(f"Keyword search: {config.ENABLE_KEYWORD_SEARCH}")
    
    def view_video(self, video_url: str, watch_duration: int,
                   video_title: str = None, use_proxy: bool = True,
                   headless: bool = None, search_keywords: list = None) -> ViewResult:
        """
        Execute a single video view.
        
        Args:
            video_url: YouTube video URL
            watch_duration: Target watch time in seconds
            video_title: Optional video title for search simulation
            use_proxy: Whether to use proxy rotation
            headless: Override headless setting
            
        Returns:
            ViewResult with details about the view attempt
        """
        stealth = None
        driver = None
        
        result = ViewResult(
            success=False,
            watch_time=0,
            wall_time=0,
            buffer_events=0,
            proxy_used='None',
            user_agent='Default',
            traffic_source='direct',
            error=None
        )
        
        try:
            # Create stealth browser
            logger.info(f"Starting view session for: {video_url}")
            
            # Use the persistent proxy manager
            stealth = StealthDriver(self.proxy_manager)
            driver = stealth.create(use_proxy=use_proxy, headless=headless)
            
            result.proxy_used = str(stealth.current_proxy) if stealth.current_proxy else 'None'
            result.user_agent = stealth.current_user_agent or 'Default'
            
            # Initialize components
            referrer = ReferrerSimulator(driver)
            playback = PlaybackDetector(driver)
            behavior = HumanBehavior(driver) if config.ENABLE_HUMANIZATION else None
            
            # Perform keyword search for organic traffic simulation
            search_keyword = self.keyword_search.simulate_organic_traffic(driver, override_keywords=search_keywords)
            if search_keyword:
                logger.info(f"Performed organic search with keyword: '{search_keyword}'")
            
            # Navigate to video with traffic source simulation
            if config.ENABLE_REFERRER_SPOOFING:
                source = referrer.get_random_source()
                result.traffic_source = source
                referrer.navigate_with_source(video_url, video_title, source)
            else:
                driver.get(video_url)
                time.sleep(random.uniform(2, 4))
            
            # Handle ads
            ads_skipped = playback.skip_ads(max_wait=30)
            if ads_skipped:
                logger.debug(f"Skipped {ads_skipped} ads")
            
            # Randomize watch duration
            actual_target = self.timer.get_random_duration(watch_duration)
            logger.info(f"Target watch time: {actual_target}s (base: {watch_duration}s)")
            
            # Watch with smart buffer compensation
            callback = behavior.perform_random_action if behavior else None
            watch_stats = playback.watch_with_buffer_compensation(
                target_duration=actual_target,
                callback=callback
            )
            
            # Record results
            result.watch_time = watch_stats['actual_watch_time']
            result.wall_time = watch_stats['wall_time']
            result.buffer_events = watch_stats['buffer_count']
            result.success = watch_stats['success']
            
            if result.success:
                self.successful_views += 1
                if stealth.current_proxy:
                    stealth.mark_proxy_success()
                logger.info(f"✓ View successful: {result.watch_time:.0f}s watched")
            else:
                self.failed_views += 1
                logger.warning(f"✗ View incomplete: only {result.watch_time:.0f}s watched")
                
        except Exception as e:
            result.error = str(e)
            self.failed_views += 1
            logger.error(f"View failed: {e}")
            
            # Save screenshot on failure
            if config.SAVE_ERROR_SCREENSHOTS and driver:
                try:
                    import os
                    from datetime import datetime
                    
                    os.makedirs(config.SCREENSHOTS_DIR, exist_ok=True)
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"error_{timestamp}.png"
                    path = os.path.join(config.SCREENSHOTS_DIR, filename)
                    driver.save_screenshot(path)
                    logger.info(f"Saved error screenshot to: {path}")
                except Exception as s_e:
                    logger.warning(f"Failed to save screenshot: {s_e}")
            
            if stealth and stealth.current_proxy:
                stealth.mark_proxy_failed()
                
        finally:
            # Cleanup
            self.total_views += 1
            
            if stealth:
                stealth.close()
        
        return result
    
    def run_campaign(self, video_url: str, watch_duration: int,
                     num_views: int, video_title: str = None,
                     use_proxy: bool = True, headless: bool = None,
                     search_keywords: list = None,
                     callback: callable = None) -> Dict[str, Any]:
        """
        Run a view campaign with multiple views.
        
        Args:
            video_url: YouTube video URL
            watch_duration: Target watch time per view (seconds)
            num_views: Number of views to generate
            video_title: Optional video title for search simulation
            use_proxy: Whether to use proxy rotation
            headless: Override headless setting
            callback: Optional callback after each view (receives ViewResult)
            
        Returns:
            Campaign statistics dictionary
        """
        logger.info(f"Starting campaign: {num_views} views, {watch_duration}s each")
        
        campaign_stats = {
            'total_views': 0,
            'successful_views': 0,
            'failed_views': 0,
            'total_watch_time': 0,
            'total_wall_time': 0,
            'results': []
        }
        
        for i in range(num_views):
            logger.info(f"--- View {i+1}/{num_views} ---")
            
            # Execute view
            result = self.view_video(
                video_url=video_url,
                watch_duration=watch_duration,
                video_title=video_title,
                use_proxy=use_proxy,
                headless=headless,
                search_keywords=search_keywords
            )
            
            # Update stats
            campaign_stats['total_views'] += 1
            if result.success:
                campaign_stats['successful_views'] += 1
            else:
                campaign_stats['failed_views'] += 1
            campaign_stats['total_watch_time'] += result.watch_time
            campaign_stats['total_wall_time'] += result.wall_time
            campaign_stats['results'].append(result)
            
            # Callback
            if callback:
                try:
                    callback(result, i + 1, num_views)
                except Exception as e:
                    logger.warning(f"Callback error: {e}")
            
            # Delay between views
            if i < num_views - 1:  # Don't delay after last view
                delay = self.timer.get_instance_delay()
                logger.info(f"Waiting {delay}s before next view...")
                time.sleep(delay)
        
        # Calculate averages
        if campaign_stats['successful_views'] > 0:
            campaign_stats['avg_watch_time'] = (
                campaign_stats['total_watch_time'] / campaign_stats['successful_views']
            )
        else:
            campaign_stats['avg_watch_time'] = 0
        
        campaign_stats['success_rate'] = (
            campaign_stats['successful_views'] / campaign_stats['total_views'] * 100
            if campaign_stats['total_views'] > 0 else 0
        )
        
        logger.info(f"Campaign complete: {campaign_stats['successful_views']}/{campaign_stats['total_views']} "
                   f"successful ({campaign_stats['success_rate']:.1f}%)")
        
        return campaign_stats
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cumulative bot statistics."""
        return {
            'total_views': self.total_views,
            'successful_views': self.successful_views,
            'failed_views': self.failed_views,
            'success_rate': (
                self.successful_views / self.total_views * 100 
                if self.total_views > 0 else 0
            )
        }


def run_single_view(video_url: str, watch_duration: int = 60, 
                    use_proxy: bool = True) -> ViewResult:
    """
    Convenience function to run a single view.
    
    Args:
        video_url: YouTube video URL
        watch_duration: Watch time in seconds (default 60)
        use_proxy: Whether to use proxy
        
    Returns:
        ViewResult
    """
    bot = YouTubeViewBot()
    return bot.view_video(video_url, watch_duration, use_proxy=use_proxy)
