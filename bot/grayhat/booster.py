"""
Gray Hat View Booster - Combines multiple techniques for maximum view generation.

This is the main controller that orchestrates:
1. Multi-browser parallel views
2. Embed/external site views
3. Playlist views
4. Watch history simulation
5. Mobile user-agent views
6. Various traffic source spoofing
"""

import random
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, List, Dict, Any, Callable
from datetime import datetime

from ..config import config
from ..utils.logger import get_logger
from ..enhanced_engine import EnhancedYouTubeViewBot
from .multi_browser import MultiBrowserRunner, BrowserType
from .embed_viewer import EmbedViewer

logger = get_logger('grayhat_booster')


class ViewMethod(Enum):
    """Available view generation methods."""
    DIRECT = "direct"              # Normal direct view
    EMBED = "embed"                 # Embedded player view
    PLAYLIST = "playlist"           # Playlist-based view
    MULTI_BROWSER = "multi_browser" # Multiple browsers simultaneously
    SEARCH = "search"               # Via keyword search
    MOBILE = "mobile"               # Mobile user-agent
    INCOGNITO = "incognito"         # Incognito/private mode


@dataclass
class BoostStats:
    """Statistics for boost campaign."""
    total_attempts: int = 0
    successful_views: int = 0
    failed_views: int = 0
    total_watch_time: float = 0
    methods_used: Dict[str, int] = field(default_factory=dict)
    browser_stats: Dict[str, int] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)


class GrayHatViewBooster:
    """
    Advanced view booster using multiple gray hat techniques.
    
    Features:
    - Multi-method view generation
    - Browser diversity (Chrome, Firefox, Edge)
    - Embed and playlist views
    - Mobile simulation
    - Traffic source diversity
    """
    
    # Method weights for random selection
    DEFAULT_METHOD_WEIGHTS = {
        ViewMethod.DIRECT: 35,
        ViewMethod.MULTI_BROWSER: 25,
        ViewMethod.EMBED: 15,
        ViewMethod.SEARCH: 15,
        ViewMethod.INCOGNITO: 10,
    }
    
    def __init__(self, methods: List[ViewMethod] = None):
        """
        Initialize the booster.
        
        Args:
            methods: Specific methods to use (all if None)
        """
        # Load methods from config if not provided
        if methods is None:
            config_methods = getattr(config, 'GRAY_HAT_METHODS', [])
            if config_methods:
                methods = []
                for m in config_methods:
                    try:
                        methods.append(ViewMethod(m))
                    except ValueError:
                        logger.warning(f"Unknown method in config: {m}")
        
        self.methods = methods or list(ViewMethod)
        self.multi_browser = MultiBrowserRunner()
        self.embed_viewer = EmbedViewer()
        self.enhanced_bot = EnhancedYouTubeViewBot()
        
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        
        # Load weights from config
        self.method_weights = getattr(config, 'GRAY_HAT_METHOD_WEIGHTS', self.DEFAULT_METHOD_WEIGHTS)
        
        logger.info(f"GrayHatViewBooster initialized with methods: {[m.value for m in self.methods]}")
    
    def _get_random_method(self) -> ViewMethod:
        """Select a random method based on weights."""
        available_methods = [m for m in self.methods if m.value in self.method_weights]
        
        if not available_methods:
            # Fallback to any method in self.methods if none are in weights
            return random.choice(self.methods) if self.methods else ViewMethod.DIRECT
        
        weights = [self.method_weights.get(m.value, 10) for m in available_methods]
        return random.choices(available_methods, weights=weights, k=1)[0]
    
    def _execute_direct_view(
        self,
        video_url: str,
        watch_duration: int,
        headless: bool = None,
        use_proxy: bool = True,
        search_keywords: List[str] = None,
        use_urban_vpn: bool = False
    ) -> Dict[str, Any]:
        """Execute direct view using enhanced bot."""
        logger.info("Executing DIRECT view...")
        
        result = self.enhanced_bot.view_video_enhanced(
            video_url=video_url,
            watch_duration=watch_duration,
            headless=headless,
            use_proxy=use_proxy,
            search_keywords=search_keywords,
            use_urban_vpn=use_urban_vpn
        )
        
        return {
            'method': ViewMethod.DIRECT.value,
            'success': result.success,
            'watch_time': result.watch_time,
            'error': result.error
        }
    
    def _execute_multi_browser_view(
        self,
        video_url: str,
        watch_duration: int,
        headless: bool = None,
        use_urban_vpn: bool = False
    ) -> Dict[str, Any]:
        """Execute views across multiple browsers simultaneously."""
        logger.info("Executing MULTI-BROWSER parallel views...")
        
        # Select browsers to use
        browsers = [
            BrowserType.CHROME,
            BrowserType.FIREFOX,
            BrowserType.EDGE,
        ]
        
        # Filter to available browsers
        available = [b for b in browsers if b in self.multi_browser.browsers]
        
        if not available:
            available = [BrowserType.CHROME, BrowserType.CHROME_INCOGNITO]
        
        stats = self.multi_browser.run_parallel_views(
            video_url=video_url,
            watch_duration=watch_duration,
            browsers_to_use=available[:3],  # Max 3 browsers
            headless=headless or False,
            use_urban_vpn=use_urban_vpn
        )
        
        return {
            'method': ViewMethod.MULTI_BROWSER.value,
            'success': stats['successful'] > 0,
            'watch_time': stats['total_watch_time'],
            'views_generated': stats['successful'],
            'browsers_used': stats.get('browsers_used', []),
            'error': None if stats['successful'] > 0 else 'All browsers failed'
        }
    
    def _execute_embed_view(
        self,
        video_url: str,
        watch_duration: int,
        headless: bool = None,
        use_proxy: bool = True,
        use_urban_vpn: bool = False
    ) -> Dict[str, Any]:
        """Execute view through embedded player."""
        logger.info("Executing EMBED view...")
        
        result = self.embed_viewer.view_via_embed(
            video_url=video_url,
            watch_duration=watch_duration,
            headless=headless,
            use_proxy=use_proxy,
            use_urban_vpn=use_urban_vpn
        )
        
        return {
            'method': ViewMethod.EMBED.value,
            'success': result['success'],
            'watch_time': result['watch_time'],
            'referrer': result.get('referrer'),
            'error': result.get('error')
        }
    
    def _execute_search_view(
        self,
        video_url: str,
        watch_duration: int,
        video_title: str = None,
        headless: bool = None,
        use_proxy: bool = True,
        search_keywords: List[str] = None,
        use_urban_vpn: bool = False
    ) -> Dict[str, Any]:
        """Execute view via keyword search (organic-looking)."""
        logger.info("Executing SEARCH view...")
        
        # Use provided keywords or default to generic ones
        keywords = search_keywords or ['video', 'watch', 'youtube']
        
        result = self.enhanced_bot.view_video_enhanced(
            video_url=video_url,
            watch_duration=watch_duration,
            video_title=video_title,
            headless=headless,
            use_proxy=use_proxy,
            search_keywords=keywords,
            use_urban_vpn=use_urban_vpn
        )
        
        return {
            'method': ViewMethod.SEARCH.value,
            'success': result.success,
            'watch_time': result.watch_time,
            'traffic_source': result.traffic_source,
            'error': result.error
        }
    
    def _execute_incognito_view(
        self,
        video_url: str,
        watch_duration: int,
        headless: bool = None,
        use_urban_vpn: bool = False
    ) -> Dict[str, Any]:
        """Execute view in incognito/private mode."""
        logger.info("Executing INCOGNITO view...")
        
        # Use incognito browsers
        browsers = [
            BrowserType.CHROME_INCOGNITO,
            BrowserType.FIREFOX_PRIVATE,
            BrowserType.EDGE_INPRIVATE,
        ]
        
        # Pick random incognito browser
        browser = random.choice([b for b in browsers if b in self.multi_browser.browsers] or [BrowserType.CHROME_INCOGNITO])
        
        stats = self.multi_browser.run_parallel_views(
            video_url=video_url,
            watch_duration=watch_duration,
            browsers_to_use=[browser],
            headless=headless or False,
            use_urban_vpn=use_urban_vpn
        )
        
        return {
            'method': ViewMethod.INCOGNITO.value,
            'success': stats['successful'] > 0,
            'watch_time': stats['total_watch_time'],
            'browser': browser.value,
            'error': None if stats['successful'] > 0 else 'Incognito view failed'
        }
    
    def boost_single_view(
        self,
        video_url: str,
        watch_duration: int = 60,
        method: ViewMethod = None,
        video_title: str = None,
        headless: bool = None,
        use_proxy: bool = True,
        search_keywords: List[str] = None,
        use_urban_vpn: bool = False
    ) -> Dict[str, Any]:
        """
        Generate a single view using specified or random method.
        
        Args:
            video_url: YouTube video URL
            watch_duration: Target watch duration
            method: Specific method to use (random if None)
            video_title: Optional video title
            headless: Headless mode
            use_proxy: Use proxy
            search_keywords: Keywords for search
            use_urban_vpn: Use Urban VPN for this view
            
        Returns:
            Result dictionary
        """
        method = method or self._get_random_method()
        logger.info(f"Boost Method: {method.value.upper()}")
        
        try:
            if method == ViewMethod.DIRECT:
                return self._execute_direct_view(
                    video_url, watch_duration, headless, use_proxy, search_keywords, use_urban_vpn
                )
            elif method == ViewMethod.MULTI_BROWSER:
                return self._execute_multi_browser_view(
                    video_url, watch_duration, headless, use_urban_vpn
                )
            elif method == ViewMethod.EMBED:
                return self._execute_embed_view(
                    video_url, watch_duration, headless, use_proxy, use_urban_vpn
                )
            elif method == ViewMethod.SEARCH:
                return self._execute_search_view(
                    video_url, watch_duration, video_title, headless, use_proxy, search_keywords, use_urban_vpn
                )
            elif method == ViewMethod.INCOGNITO:
                return self._execute_incognito_view(
                    video_url, watch_duration, headless, use_urban_vpn
                )
            else:
                # Default to direct
                return self._execute_direct_view(
                    video_url, watch_duration, headless, use_proxy, search_keywords, use_urban_vpn
                )
        except Exception as e:
            logger.error(f"View execution failed: {e}")
            return {
                'method': method.value,
                'success': False,
                'watch_time': 0,
                'error': str(e)
            }
    
    def boost_campaign(
        self,
        video_url: str,
        target_views: int,
        watch_duration: int = 60,
        video_title: str = None,
        headless: bool = None,
        use_proxy: bool = True,
        search_keywords: List[str] = None,
        use_urban_vpn: bool = False,
        callback: Callable = None
    ) -> BoostStats:
        """
        Run a full boost campaign with mixed methods.
        
        Args:
            video_url: Target video URL
            target_views: Number of views to generate
            watch_duration: Duration per view
            video_title: Optional title
            headless: Headless mode
            use_proxy: Use proxies
            search_keywords: Keywords
            use_urban_vpn: Use Urban VPN for all views in this campaign
            callback: Progress callback
            
        Returns:
            BoostStats with campaign results
        """
        logger.info(f"🚀 Starting Gray Hat Boost campaign for: {video_url}")
        logger.info(f"🎯 Target views: {target_views}, Duration: {watch_duration}s")
        logger.info(f"Methods available: {[m.value for m in self.methods]}")
        
        stats = BoostStats()
        self._stop_event.clear()
        
        view_count = 0
        while view_count < target_views and not self._stop_event.is_set():
            view_count += 1
            stats.total_attempts += 1
            
            # Select method for this iteration
            method = self._get_random_method()
            logger.info(f"=== View {view_count}/{target_views} using {method.value.upper()} ===")
            
            try:
                result = self.boost_single_view(
                    video_url=video_url,
                    watch_duration=watch_duration,
                    method=method,
                    video_title=video_title,
                    headless=headless,
                    use_proxy=use_proxy,
                    search_keywords=search_keywords,
                    use_urban_vpn=use_urban_vpn
                )
                
                # Update stats
                stats.methods_used[method.value] = stats.methods_used.get(method.value, 0) + 1
                
                if result.get('success'):
                    stats.successful_views += 1
                    stats.total_watch_time += result.get('watch_time', 0)
                    
                    # Multi-browser can generate multiple views
                    extra_views = result.get('views_generated', 1) - 1
                    if extra_views > 0:
                        view_count += extra_views
                        stats.successful_views += extra_views
                        logger.info(f"Multi-browser generated {extra_views + 1} views")
                else:
                    stats.failed_views += 1
                    if result.get('error'):
                        stats.errors.append(f"{method.value}: {result['error']}")
                
                # Callback
                if callback:
                    try:
                        callback(result, view_count, target_views)
                    except Exception:
                        pass
                
            except Exception as e:
                stats.failed_views += 1
                stats.errors.append(str(e))
                logger.error(f"View failed: {e}")
            
            # Delay between views (variable)
            if view_count < target_views:
                delay = random.uniform(8, 25)
                logger.info(f"Waiting {delay:.0f}s before next view...")
                time.sleep(delay)
        
        # Log summary
        success_rate = (
            stats.successful_views / stats.total_attempts * 100
            if stats.total_attempts > 0 else 0
        )
        
        logger.info("=" * 50)
        logger.info("BOOST CAMPAIGN COMPLETE")
        logger.info(f"  Total attempts: {stats.total_attempts}")
        logger.info(f"  Successful: {stats.successful_views}")
        logger.info(f"  Failed: {stats.failed_views}")
        logger.info(f"  Success rate: {success_rate:.1f}%")
        logger.info(f"  Total watch time: {stats.total_watch_time:.0f}s")
        logger.info(f"  Methods used: {stats.methods_used}")
        logger.info("=" * 50)
        
        return stats
    
    def boost_aggressive(
        self,
        video_url: str,
        duration_minutes: int = 30,
        watch_duration: int = 45,
        max_concurrent: int = 3,
        headless: bool = True
    ) -> BoostStats:
        """
        Aggressive boost mode: Multiple concurrent views for set duration.
        
        Args:
            video_url: Target video
            duration_minutes: How long to run
            watch_duration: Duration per view
            max_concurrent: Max concurrent browsers
            headless: Headless mode (recommended True)
            
        Returns:
            BoostStats
        """
        stats = BoostStats()
        end_time = time.time() + (duration_minutes * 60)
        
        logger.info(f"AGGRESSIVE BOOST: Running for {duration_minutes} minutes")
        
        def generate_view():
            method = self._get_random_method()
            return self.boost_single_view(
                video_url=video_url,
                watch_duration=watch_duration,
                method=method,
                headless=headless
            )
        
        while time.time() < end_time:
            if self._stop_event.is_set():
                break
            
            # Run batch of concurrent views
            with ThreadPoolExecutor(max_workers=max_concurrent) as executor:
                futures = [executor.submit(generate_view) for _ in range(max_concurrent)]
                
                for future in as_completed(futures):
                    try:
                        result = future.result()
                        stats.total_attempts += 1
                        
                        if result.get('success'):
                            stats.successful_views += 1
                            stats.total_watch_time += result.get('watch_time', 0)
                        else:
                            stats.failed_views += 1
                    except Exception as e:
                        stats.failed_views += 1
                        stats.errors.append(str(e))
            
            # Short break between batches
            time.sleep(random.uniform(5, 15))
        
        logger.info(f"Aggressive boost complete: {stats.successful_views} successful views")
        return stats
    
    def stop(self) -> None:
        """Stop any running campaign."""
        self._stop_event.set()
        logger.info("Stop signal sent")
    
    def cleanup(self) -> None:
        """Clean up resources."""
        self.embed_viewer.cleanup()
        logger.info("Cleanup complete")


# Convenience functions
def quick_boost(video_url: str, num_views: int = 10, headless: bool = True) -> BoostStats:
    """Quick boost function for simple usage."""
    booster = GrayHatViewBooster()
    try:
        return booster.boost_campaign(
            video_url=video_url,
            target_views=num_views,
            watch_duration=60,
            headless=headless
        )
    finally:
        booster.cleanup()


def multi_browser_boost(video_url: str, watch_minutes: int = 2) -> Dict[str, Any]:
    """Run views on all available browsers simultaneously."""
    runner = MultiBrowserRunner()
    return runner.run_parallel_views(
        video_url=video_url,
        watch_duration=watch_minutes * 60,
        headless=False  # Visible for debugging
    )
