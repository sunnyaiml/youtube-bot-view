"""
Enhanced YouTube View Bot Engine
Integrates all advanced features: warmup, engagement, session persistence, retry, and geo-targeting.
"""

import time
import random
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field

from .config import config
from .engine import YouTubeViewBot, ViewResult
from .browser.driver import StealthDriver
from .browser.actions import HumanActions
from .humanizer.timing import RandomTimer
from .humanizer.behavior import HumanBehavior
from .humanizer.referrer import ReferrerSimulator
from .playback.detector import PlaybackDetector
from .traffic.keyword_search import KeywordSearchSimulator
from .warmup.session_warmer import SessionWarmer
from .engagement.interaction import EngagementManager
from .session.persistence import SessionPersistence
from .retry.retry_handler import RetryHandler, RetryConfig
from .utils.logger import setup_logger, get_logger

logger = get_logger('enhanced_engine')


@dataclass
class EnhancedViewResult(ViewResult):
    """Extended result with additional metrics."""
    warmup_stats: Dict[str, Any] = field(default_factory=dict)
    engagement_stats: Dict[str, bool] = field(default_factory=dict)
    session_used: Optional[str] = None
    retry_attempts: int = 1
    is_returning_user: bool = False


class EnhancedYouTubeViewBot(YouTubeViewBot):
    """
    Enhanced YouTube View Bot with all advanced features.
    
    Additional Features:
    - Session warm-up (watch random videos before target)
    - Engagement actions (like, subscribe, comment)
    - Session persistence (returning user simulation)
    - Automatic retry with proxy rotation
    - Geographic targeting
    """
    
    def __init__(self, log_level: str = None):
        """Initialize enhanced bot with all components."""
        super().__init__(log_level)
        
        # Initialize new components
        self.session_persistence = SessionPersistence()
        self.retry_handler = RetryHandler(RetryConfig(
            max_retries=config.MAX_RETRIES,
            base_delay=config.RETRY_BASE_DELAY,
            max_delay=config.RETRY_MAX_DELAY,
            rotate_proxy_on_fail=config.ROTATE_PROXY_ON_FAIL
        ))
        
        logger.info("Enhanced YouTube View Bot initialized")
        logger.info(f"Warmup: {config.ENABLE_WARMUP}")
        logger.info(f"Engagement: {config.ENABLE_ENGAGEMENT}")
        logger.info(f"Session persistence: {config.ENABLE_SESSION_PERSISTENCE}")
        logger.info(f"Max retries: {config.MAX_RETRIES}")
    
    def view_video_enhanced(
        self,
        video_url: str,
        watch_duration: int,
        video_title: str = None,
        use_proxy: bool = True,
        headless: bool = None,
        search_keywords: List[str] = None,
        enable_warmup: bool = None,
        enable_engagement: bool = None,
        enable_session: bool = None,
        use_urban_vpn: bool = False
    ) -> EnhancedViewResult:
        """
        Execute an enhanced video view with all features.
        
        Args:
            video_url: YouTube video URL
            watch_duration: Target watch time in seconds
            video_title: Optional video title for search simulation
            use_proxy: Whether to use proxy rotation
            headless: Override headless setting
            search_keywords: Keywords for organic search
            enable_warmup: Override warmup setting
            enable_engagement: Override engagement setting
            enable_session: Override session persistence setting
            
        Returns:
            EnhancedViewResult with all metrics
        """
        # Resolve feature flags
        do_warmup = enable_warmup if enable_warmup is not None else config.ENABLE_WARMUP
        do_engagement = enable_engagement if enable_engagement is not None else config.ENABLE_ENGAGEMENT
        do_session = enable_session if enable_session is not None else config.ENABLE_SESSION_PERSISTENCE
        
        stealth = None
        driver = None
        
        result = EnhancedViewResult(
            success=False,
            watch_time=0,
            wall_time=0,
            buffer_events=0,
            proxy_used='None',
            user_agent='Default',
            traffic_source='direct',
            error=None,
            warmup_stats={},
            engagement_stats={},
            session_used=None,
            retry_attempts=1,
            is_returning_user=False
        )
        
        try:
            logger.info(f"Starting enhanced view session for: {video_url}")
            
            # Create stealth browser
            stealth = StealthDriver()
            driver = stealth.create(
                use_proxy=use_proxy, 
                headless=headless,
                use_urban_vpn=use_urban_vpn
            )
            
            result.proxy_used = str(stealth.current_proxy) if stealth.current_proxy else 'None'
            result.user_agent = stealth.current_user_agent or 'Default'
            
            # Load existing session (returning user simulation)
            if do_session:
                if self.session_persistence.should_use_existing_session(config.RETURNING_USER_CHANCE):
                    loaded = self.session_persistence.load_session(driver)
                    if loaded:
                        result.is_returning_user = True
                        result.session_used = self.session_persistence.current_session_id
                        logger.info(f"Loaded existing session: {result.session_used}")
            
            # Initialize components
            warmer = SessionWarmer(driver) if do_warmup else None
            engagement = EngagementManager(driver) if do_engagement else None
            referrer = ReferrerSimulator(driver)
            playback = PlaybackDetector(driver)
            behavior = HumanBehavior(driver) if config.ENABLE_HUMANIZATION else None
            
            # Perform session warm-up
            if warmer and not result.is_returning_user:
                warmup_stats = warmer.warm_up_session(
                    num_videos=config.WARMUP_VIDEO_COUNT,
                    browse_home=config.WARMUP_BROWSE_HOME
                )
                result.warmup_stats = warmup_stats
                logger.info(f"Warmup completed: {warmup_stats.get('videos_watched', 0)} videos watched")
            
            # Perform keyword search for organic traffic
            search_keyword = self.keyword_search.simulate_organic_traffic(
                driver, override_keywords=search_keywords
            )
            if search_keyword:
                logger.info(f"Performed organic search: '{search_keyword}'")
            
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
            logger.info(f"Target watch time: {actual_target}s")
            
            # Watch with buffer compensation
            callback = behavior.perform_random_action if behavior else None
            watch_stats = playback.watch_with_buffer_compensation(
                target_duration=actual_target,
                callback=callback
            )
            
            # Record watch results
            result.watch_time = watch_stats['actual_watch_time']
            result.wall_time = watch_stats['wall_time']
            result.buffer_events = watch_stats['buffer_count']
            result.success = watch_stats['success']
            
            # Perform engagement actions after watching
            if engagement and result.success:
                engagement_results = engagement.perform_random_engagement()
                result.engagement_stats = engagement_results
                logger.info(f"Engagement: liked={engagement_results.get('liked')}, "
                           f"subscribed={engagement_results.get('subscribed')}")
            
            # Save session for future use
            if do_session and result.success:
                session_id = self.session_persistence.save_session(driver)
                if not result.session_used:
                    result.session_used = session_id
            
            if result.success:
                self.successful_views += 1
                if stealth.current_proxy:
                    stealth.mark_proxy_success()
                logger.info(f"✓ Enhanced view successful: {result.watch_time:.0f}s watched")
            else:
                self.failed_views += 1
                logger.warning(f"✗ View incomplete: {result.watch_time:.0f}s watched")
                
        except Exception as e:
            result.error = str(e)
            self.failed_views += 1
            logger.error(f"Enhanced view failed: {e}")
            
            # Save screenshot
            if config.SAVE_ERROR_SCREENSHOTS and driver:
                self._save_error_screenshot(driver)
            
            if stealth and stealth.current_proxy:
                stealth.mark_proxy_failed()
                
        finally:
            self.total_views += 1
            if stealth:
                stealth.close()
        
        return result
    
    def view_video_with_retry(
        self,
        video_url: str,
        watch_duration: int,
        video_title: str = None,
        use_proxy: bool = True,
        headless: bool = None,
        search_keywords: List[str] = None,
        use_urban_vpn: bool = False
    ) -> EnhancedViewResult:
        """
        Execute a view with automatic retry on failure.
        
        Args:
            video_url: YouTube video URL
            watch_duration: Target watch time
            video_title: Optional video title
            use_proxy: Use proxy rotation
            headless: Headless mode
            search_keywords: Keywords for search
            
        Returns:
            EnhancedViewResult
        """
        attempt = 0
        last_result = None
        
        while attempt <= config.MAX_RETRIES:
            attempt += 1
            logger.info(f"View attempt {attempt}/{config.MAX_RETRIES + 1}")
            
            result = self.view_video_enhanced(
                video_url=video_url,
                watch_duration=watch_duration,
                video_title=video_title,
                use_proxy=use_proxy,
                headless=headless,
                search_keywords=search_keywords,
                use_urban_vpn=use_urban_vpn
            )
            
            result.retry_attempts = attempt
            last_result = result
            
            if result.success:
                return result
            
            # Check if should retry
            failure_type = self.retry_handler.detect_failure_type(result.error or '')
            
            if failure_type.value in ['video_not_found', 'captcha']:
                logger.info(f"Non-retryable error: {failure_type.value}")
                break
            
            if attempt <= config.MAX_RETRIES:
                delay = self.retry_handler.calculate_delay(attempt - 1)
                logger.info(f"Retrying in {delay:.1f}s...")
                time.sleep(delay)
        
        return last_result
    
    def run_enhanced_campaign(
        self,
        video_url: str,
        watch_duration: int,
        num_views: int,
        video_title: str = None,
        use_proxy: bool = True,
        headless: bool = None,
        search_keywords: List[str] = None,
        enable_retry: bool = True,
        use_urban_vpn: bool = False,
        callback: callable = None
    ) -> Dict[str, Any]:
        """
        Run an enhanced campaign with all features.
        
        Args:
            video_url: YouTube video URL
            watch_duration: Target watch time per view
            num_views: Number of views to generate
            video_title: Optional video title
            use_proxy: Use proxies
            headless: Headless mode
            search_keywords: Keywords for organic search
            enable_retry: Enable automatic retry on failure
            callback: Progress callback
            
        Returns:
            Campaign statistics
        """
        logger.info(f"Starting enhanced campaign: {num_views} views")
        
        stats = {
            'total_views': 0,
            'successful_views': 0,
            'failed_views': 0,
            'total_watch_time': 0,
            'total_wall_time': 0,
            'total_retry_attempts': 0,
            'engagement': {
                'likes': 0,
                'subscribes': 0,
            },
            'warmup_videos_watched': 0,
            'returning_users': 0,
            'results': []
        }
        
        for i in range(num_views):
            logger.info(f"--- View {i+1}/{num_views} ---")
            
            if enable_retry:
                result = self.view_video_with_retry(
                    video_url=video_url,
                    watch_duration=watch_duration,
                    video_title=video_title,
                    use_proxy=use_proxy,
                    headless=headless,
                    search_keywords=search_keywords,
                    use_urban_vpn=use_urban_vpn
                )
            else:
                result = self.view_video_enhanced(
                    video_url=video_url,
                    watch_duration=watch_duration,
                    video_title=video_title,
                    use_proxy=use_proxy,
                    headless=headless,
                    search_keywords=search_keywords,
                    use_urban_vpn=use_urban_vpn
                )
            
            # Update stats
            stats['total_views'] += 1
            stats['total_retry_attempts'] += result.retry_attempts
            
            if result.success:
                stats['successful_views'] += 1
            else:
                stats['failed_views'] += 1
            
            stats['total_watch_time'] += result.watch_time
            stats['total_wall_time'] += result.wall_time
            
            # Engagement stats
            if result.engagement_stats.get('liked'):
                stats['engagement']['likes'] += 1
            if result.engagement_stats.get('subscribed'):
                stats['engagement']['subscribes'] += 1
            
            # Warmup stats
            stats['warmup_videos_watched'] += result.warmup_stats.get('videos_watched', 0)
            
            if result.is_returning_user:
                stats['returning_users'] += 1
            
            stats['results'].append(result)
            
            # Callback
            if callback:
                try:
                    callback(result, i + 1, num_views)
                except Exception as e:
                    logger.warning(f"Callback error: {e}")
            
            # Delay between views
            if i < num_views - 1:
                delay = self.timer.get_instance_delay()
                logger.info(f"Waiting {delay}s before next view...")
                time.sleep(delay)
        
        # Calculate averages
        if stats['successful_views'] > 0:
            stats['avg_watch_time'] = stats['total_watch_time'] / stats['successful_views']
        else:
            stats['avg_watch_time'] = 0
        
        stats['success_rate'] = (
            stats['successful_views'] / stats['total_views'] * 100
            if stats['total_views'] > 0 else 0
        )
        
        stats['avg_retries'] = stats['total_retry_attempts'] / stats['total_views']
        
        logger.info(
            f"Enhanced campaign complete: "
            f"{stats['successful_views']}/{stats['total_views']} successful "
            f"({stats['success_rate']:.1f}%)"
        )
        
        return stats
    
    def _save_error_screenshot(self, driver) -> None:
        """Save screenshot on error."""
        try:
            import os
            from datetime import datetime
            
            os.makedirs(config.SCREENSHOTS_DIR, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"error_{timestamp}.png"
            path = os.path.join(config.SCREENSHOTS_DIR, filename)
            driver.save_screenshot(path)
            logger.info(f"Saved error screenshot: {path}")
        except Exception as e:
            logger.warning(f"Failed to save screenshot: {e}")
    
    def get_enhanced_stats(self) -> Dict[str, Any]:
        """Get comprehensive bot statistics."""
        base_stats = self.get_stats()
        
        session_stats = self.session_persistence.get_session_stats()
        failure_stats = self.retry_handler.get_failure_stats()
        
        return {
            **base_stats,
            'sessions': session_stats,
            'failure_types': failure_stats,
            'failed_proxies': len(self.retry_handler.get_failed_proxies()),
        }


# Convenience function
def create_enhanced_bot(log_level: str = None) -> EnhancedYouTubeViewBot:
    """Create an enhanced bot instance."""
    return EnhancedYouTubeViewBot(log_level=log_level)
