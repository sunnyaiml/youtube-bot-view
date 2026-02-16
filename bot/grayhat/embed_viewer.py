"""
Embed Viewer - Generate views through embedded YouTube players.

This is a gray hat technique that simulates views from:
1. Embedded players on external websites
2. Different referrer sources
3. Playlist-based viewing
"""

import random
import time
import tempfile
import os
from typing import Optional, List, Dict, Any
from datetime import datetime

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

from ..config import config
from ..utils.logger import get_logger
from ..browser.driver import StealthDriver

logger = get_logger('embed_viewer')


class EmbedViewer:
    """
    Generates views through embedded YouTube players.
    
    Techniques:
    - Create temporary HTML page with embedded video
    - Simulate external website traffic
    - Playlist-based viewing
    - Various embed sources
    """
    
    # Common websites that embed YouTube videos
    FAKE_REFERRERS = [
        'https://www.reddit.com/',
        'https://www.facebook.com/',
        'https://twitter.com/',
        'https://www.tumblr.com/',
        'https://medium.com/',
        'https://www.quora.com/',
        'https://wordpress.com/',
        'https://www.blogger.com/',
        'https://stackoverflow.com/',
        'https://www.theverge.com/',
    ]
    
    def __init__(self):
        """Initialize embed viewer."""
        self.temp_dir = tempfile.mkdtemp()
        logger.info(f"EmbedViewer initialized with temp dir: {self.temp_dir}")
    
    def _extract_video_id(self, video_url: str) -> Optional[str]:
        """Extract video ID from YouTube URL."""
        import re
        
        patterns = [
            r'(?:v=|/v/|youtu\.be/)([a-zA-Z0-9_-]{11})',
            r'(?:embed/)([a-zA-Z0-9_-]{11})',
            r'^([a-zA-Z0-9_-]{11})$',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, video_url)
            if match:
                return match.group(1)
        
        return None
    
    def _create_embed_html(self, video_id: str, autoplay: bool = True,
                          width: int = 800, height: int = 450) -> str:
        """
        Create HTML page with embedded YouTube video.
        
        Args:
            video_id: YouTube video ID
            autoplay: Start playing automatically
            width: Embed width
            height: Embed height
            
        Returns:
            Path to created HTML file
        """
        autoplay_param = "1" if autoplay else "0"
        
        html_content = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Video Player</title>
    <style>
        body {{
            margin: 0;
            padding: 20px;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            align-items: center;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            color: #e0e0e0;
        }}
        h1 {{
            color: #fff;
            margin-bottom: 20px;
            font-weight: 300;
        }}
        .video-container {{
            position: relative;
            width: 100%;
            max-width: {width}px;
            margin: 20px auto;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.5);
            border-radius: 12px;
            overflow: hidden;
        }}
        .video-container::before {{
            content: '';
            display: block;
            padding-top: 56.25%;
        }}
        .video-container iframe {{
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            border: none;
        }}
        .description {{
            max-width: {width}px;
            margin: 20px auto;
            padding: 20px;
            background: rgba(255, 255, 255, 0.05);
            border-radius: 8px;
            line-height: 1.6;
        }}
        .comments {{
            max-width: {width}px;
            margin: 20px auto;
            padding: 20px;
        }}
        .comment {{
            background: rgba(255, 255, 255, 0.05);
            padding: 15px;
            border-radius: 8px;
            margin-bottom: 10px;
        }}
    </style>
</head>
<body>
    <h1>Featured Video</h1>
    <div class="video-container">
        <iframe 
            src="https://www.youtube.com/embed/{video_id}?autoplay={autoplay_param}&rel=0&modestbranding=1&enablejsapi=1"
            allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" 
            allowfullscreen>
        </iframe>
    </div>
    <div class="description">
        <p>Check out this amazing video! Share your thoughts in the comments below.</p>
    </div>
    <div class="comments">
        <h3>Comments</h3>
        <div class="comment">
            <strong>User123:</strong> Great video, very informative!
        </div>
        <div class="comment">
            <strong>VideoFan:</strong> Thanks for sharing this!
        </div>
        <div class="comment">
            <strong>Anonymous:</strong> Subscribed! More content like this please.
        </div>
    </div>
    <script>
        // Simulate user activity
        setInterval(() => {{
            window.scrollBy(0, Math.random() * 50 - 25);
        }}, 5000);
    </script>
</body>
</html>'''
        
        # Save to temp file
        timestamp = int(time.time())
        filename = f"embed_{video_id}_{timestamp}.html"
        filepath = os.path.join(self.temp_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        logger.debug(f"Created embed HTML: {filepath}")
        return filepath
    
    def _create_playlist_html(self, video_ids: List[str], 
                              autoplay: bool = True) -> str:
        """
        Create HTML page with YouTube playlist.
        
        Args:
            video_ids: List of video IDs
            autoplay: Start playing automatically
            
        Returns:
            Path to created HTML file
        """
        playlist_param = ','.join(video_ids)
        autoplay_param = "1" if autoplay else "0"
        
        html_content = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Playlist Player</title>
    <style>
        body {{
            margin: 0;
            padding: 20px;
            background: #0f0f0f;
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 100vh;
        }}
        .player {{
            width: 100%;
            max-width: 900px;
        }}
        iframe {{
            width: 100%;
            height: 500px;
            border: none;
            border-radius: 12px;
        }}
    </style>
</head>
<body>
    <div class="player">
        <iframe 
            src="https://www.youtube.com/embed/{video_ids[0]}?autoplay={autoplay_param}&playlist={playlist_param}&rel=0"
            allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
            allowfullscreen>
        </iframe>
    </div>
</body>
</html>'''
        
        timestamp = int(time.time())
        filename = f"playlist_{timestamp}.html"
        filepath = os.path.join(self.temp_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return filepath
    
    def view_via_embed(
        self,
        video_url: str,
        watch_duration: int,
        headless: bool = None,
        use_proxy: bool = True,
        use_urban_vpn: bool = False
    ) -> Dict[str, Any]:
        """
        Generate view through embedded player.
        
        Args:
            video_url: YouTube video URL
            watch_duration: How long to watch
            headless: Headless mode
            use_proxy: Use proxy
            use_urban_vpn: Use Urban VPN extension
            
        Returns:
            View result dictionary
        """
        result = {
            'success': False,
            'watch_time': 0,
            'method': 'embed',
            'referrer': None,
            'error': None,
            'started_at': datetime.now().isoformat()
        }
        
        video_id = self._extract_video_id(video_url)
        if not video_id:
            result['error'] = "Could not extract video ID"
            return result
        
        stealth = None
        driver = None
        embed_path = None
        
        try:
            # Create embed HTML
            embed_path = self._create_embed_html(video_id)
            fake_referrer = random.choice(self.FAKE_REFERRERS)
            result['referrer'] = fake_referrer
            
            # Create browser
            stealth = StealthDriver()
            driver = stealth.create(
                use_proxy=use_proxy, headless=headless,
                use_urban_vpn=use_urban_vpn
            )
            
            # Set referrer
            try:
                driver.execute_cdp_cmd('Network.setExtraHTTPHeaders', {
                    'headers': {'Referer': fake_referrer}
                })
            except:
                pass # Ignore if CDP not available (e.g. Firefox)
            
            logger.info(f"Loading embed from: {embed_path}")
            logger.info(f"Simulated referrer: {fake_referrer}")
            
            # Load embed page
            driver.get(f"file:///{embed_path}")
            time.sleep(random.uniform(2, 4))
            
            # Wait for iframe to load
            try:
                WebDriverWait(driver, 15).until(
                    EC.presence_of_element_located((By.TAG_NAME, "iframe"))
                )
            except TimeoutException:
                result['error'] = "Iframe not loaded"
                return result
            
            # Switch to iframe to control player
            try:
                iframe = driver.find_element(By.TAG_NAME, "iframe")
                driver.switch_to.frame(iframe)
                logger.debug("Switched to iframe")
                
                # Try to start playback if not playing
                # Wait for video element
                WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.TAG_NAME, "video"))
                )
                
                # Check playback state
                is_playing = driver.execute_script("""
                    const video = document.querySelector('video');
                    return video && !video.paused && !video.ended;
                """)
                
                if not is_playing:
                    logger.info("Autoplay failed, attempting to force play...")
                    
                    # Try clicking large play button
                    try:
                        play_btn = driver.find_element(By.CSS_SELECTOR, ".ytp-large-play-button")
                        play_btn.click()
                        time.sleep(1)
                    except:
                        # Try JS force play
                        driver.execute_script("""
                            const video = document.querySelector('video');
                            if (video) video.play();
                        """)
                
                # Verify playback started
                start_check = time.time()
                started = False
                while (time.time() - start_check) < 10:
                    is_playing = driver.execute_script("""
                        const video = document.querySelector('video');
                        return video && !video.paused && !video.ended && video.currentTime > 0;
                    """)
                    if is_playing:
                        started = True
                        break
                    time.sleep(1)
                
                if not started:
                    logger.warning("Could not verify playback started")
                    # We continue anyway as sometimes JS detection fails but video is playing
                else:
                    logger.info("Playback confirmed")
                    
                # Switch back to main content for scrolling
                driver.switch_to.default_content()
                
            except Exception as e:
                logger.warning(f"Error interacting with player: {e}")
                # Try to recover context
                driver.switch_to.default_content()
            
            # Randomize duration
            actual_duration = watch_duration + random.randint(-15, 15)
            
            # Watch video
            watch_start = time.time()
            logger.info(f"Watching embed for {actual_duration}s...")
            
            while (time.time() - watch_start) < actual_duration:
                # Simulate scrolling on main page
                if random.random() < 0.3:
                    try:
                        scroll = random.randint(-50, 100)
                        driver.execute_script(f"window.scrollBy(0, {scroll});")
                    except:
                        pass
                
                time.sleep(random.uniform(2, 5))
            
            result['watch_time'] = time.time() - watch_start
            result['success'] = True
            
            logger.info(f"✓ Embed view completed: {result['watch_time']:.0f}s")
            
        except Exception as e:
            result['error'] = str(e)
            logger.error(f"Embed view failed: {e}")
            
        finally:
            result['completed_at'] = datetime.now().isoformat()
            if stealth:
                stealth.close()
            
            # Clean up temp file
            try:
                if embed_path and os.path.exists(embed_path):
                    os.remove(embed_path)
            except Exception:
                pass
        
        return result
    
    def view_via_playlist(
        self,
        video_urls: List[str],
        watch_duration_per_video: int = 30,
        max_videos: int = 3,
        headless: bool = None,
        use_proxy: bool = True
    ) -> Dict[str, Any]:
        """
        Generate views through playlist player.
        
        Args:
            video_urls: List of YouTube video URLs
            watch_duration_per_video: Duration per video
            max_videos: Maximum videos to watch
            headless: Headless mode
            use_proxy: Use proxy
            
        Returns:
            View result dictionary
        """
        result = {
            'success': False,
            'total_watch_time': 0,
            'videos_watched': 0,
            'method': 'playlist',
            'error': None
        }
        
        # Extract video IDs
        video_ids = []
        for url in video_urls[:max_videos]:
            vid = self._extract_video_id(url)
            if vid:
                video_ids.append(vid)
        
        if not video_ids:
            result['error'] = "No valid video IDs"
            return result
        
        stealth = None
        driver = None
        playlist_path = None
        
        try:
            # Create playlist HTML
            playlist_path = self._create_playlist_html(video_ids)
            
            # Create browser
            stealth = StealthDriver()
            driver = stealth.create(use_proxy=use_proxy, headless=headless)
            
            # Load playlist
            driver.get(f"file:///{playlist_path}")
            time.sleep(random.uniform(3, 5))
            
            # Watch videos
            total_duration = watch_duration_per_video * len(video_ids)
            watch_start = time.time()
            
            logger.info(f"Watching playlist ({len(video_ids)} videos) for ~{total_duration}s...")
            
            while (time.time() - watch_start) < total_duration:
                if random.random() < 0.2:
                    driver.execute_script(f"window.scrollBy(0, {random.randint(-50, 50)});")
                time.sleep(random.uniform(3, 8))
            
            result['total_watch_time'] = time.time() - watch_start
            result['videos_watched'] = len(video_ids)
            result['success'] = True
            
            logger.info(f"✓ Playlist view completed: {result['total_watch_time']:.0f}s, "
                       f"{result['videos_watched']} videos")
            
        except Exception as e:
            result['error'] = str(e)
            logger.error(f"Playlist view failed: {e}")
            
        finally:
            if stealth:
                stealth.close()
            if playlist_path and os.path.exists(playlist_path):
                try:
                    os.remove(playlist_path)
                except Exception:
                    pass
        
        return result
    
    def run_embed_campaign(
        self,
        video_url: str,
        num_views: int,
        watch_duration: int = 60,
        headless: bool = None,
        use_proxy: bool = True,
        callback: callable = None
    ) -> Dict[str, Any]:
        """
        Run campaign using embed views.
        
        Args:
            video_url: Target video
            num_views: Number of embed views
            watch_duration: Duration per view
            headless: Headless mode
            use_proxy: Use proxies
            callback: Progress callback
            
        Returns:
            Campaign statistics
        """
        logger.info(f"Starting embed campaign: {num_views} views")
        
        results = []
        
        for i in range(num_views):
            logger.info(f"--- Embed View {i+1}/{num_views} ---")
            
            result = self.view_via_embed(
                video_url=video_url,
                watch_duration=watch_duration,
                headless=headless,
                use_proxy=use_proxy
            )
            
            results.append(result)
            
            if callback:
                try:
                    callback(result, i + 1, num_views)
                except Exception:
                    pass
            
            # Delay between views
            if i < num_views - 1:
                delay = random.uniform(10, 30)
                logger.info(f"Waiting {delay:.0f}s...")
                time.sleep(delay)
        
        successful = [r for r in results if r['success']]
        
        stats = {
            'total_views': len(results),
            'successful': len(successful),
            'failed': len(results) - len(successful),
            'total_watch_time': sum(r['watch_time'] for r in results),
            'avg_watch_time': (
                sum(r['watch_time'] for r in successful) / len(successful)
                if successful else 0
            ),
            'results': results
        }
        
        logger.info(f"Embed campaign complete: {stats['successful']}/{stats['total_views']} successful")
        
        return stats
    
    def cleanup(self) -> None:
        """Clean up temporary files."""
        import shutil
        try:
            shutil.rmtree(self.temp_dir)
            logger.info("Cleaned up temp files")
        except Exception as e:
            logger.warning(f"Cleanup failed: {e}")
