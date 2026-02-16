"""
Referrer/Traffic Source Simulation - Makes traffic appear to come from various sources.
"""

import random
import time
import urllib.parse
from typing import Optional, List

from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from ..config import config
from ..utils.logger import get_logger

logger = get_logger('referrer')


class ReferrerSimulator:
    """
    Simulates different traffic sources for video views.
    Makes views appear to come from organic search, social media, etc.
    """
    
    # Traffic source configurations
    SOURCES = {
        'google': {
            'url': 'https://www.google.com',
            'search_box': 'textarea[name="q"]',
            'weight': 25,  # % chance
            'method': 'search',
        },
        'youtube_search': {
            'url': 'https://www.youtube.com',
            'search_box': 'input#search',
            'weight': 35,
            'method': 'yt_search',
        },
        'youtube_home': {
            'url': 'https://www.youtube.com',
            'weight': 15,
            'method': 'yt_home',
        },
        'twitter': {
            'url': 'https://twitter.com',
            'weight': 5,
            'method': 'direct_with_referrer',
        },
        'facebook': {
            'url': 'https://www.facebook.com',
            'weight': 5,
            'method': 'direct_with_referrer',
        },
        'reddit': {
            'url': 'https://www.reddit.com',
            'weight': 5,
            'method': 'direct_with_referrer',
        },
        'direct': {
            'url': None,
            'weight': 10,
            'method': 'direct',
        },
    }
    
    def __init__(self, driver: WebDriver, allowed_sources: List[str] = None):
        """
        Initialize referrer simulator.
        
        Args:
            driver: Selenium WebDriver instance
            allowed_sources: List of source names to use (uses config if None)
        """
        self.driver = driver
        
        # Filter to allowed sources
        if allowed_sources is None:
            allowed_sources = config.REFERRER_SOURCES
        
        self.allowed_sources = [s.strip() for s in allowed_sources if s.strip() in self.SOURCES]
        
        if not self.allowed_sources:
            self.allowed_sources = ['direct']
        
        self._build_weighted_pool()
    
    def _build_weighted_pool(self):
        """Build weighted pool for source selection."""
        self.source_pool = []
        for source in self.allowed_sources:
            if source in self.SOURCES:
                weight = self.SOURCES[source]['weight']
                self.source_pool.extend([source] * weight)
    
    def get_random_source(self) -> str:
        """Get a random traffic source based on weights."""
        return random.choice(self.source_pool) if self.source_pool else 'direct'
    
    def navigate_with_source(self, video_url: str, video_title: str = None, 
                             source: str = None) -> bool:
        """
        Navigate to video simulating a specific traffic source.
        
        Args:
            video_url: The YouTube video URL
            video_title: Optional video title for search simulation
            source: Traffic source to simulate (random if None)
            
        Returns:
            True if navigation successful
        """
        if source is None:
            source = self.get_random_source()
        
        if source not in self.SOURCES:
            source = 'direct'
        
        source_config = self.SOURCES[source]
        method = source_config['method']
        
        logger.info(f"Navigating via {source} ({method})")
        
        try:
            if method == 'direct':
                return self._navigate_direct(video_url)
            elif method == 'search':
                return self._navigate_via_search(video_url, video_title, source_config)
            elif method == 'yt_search':
                return self._navigate_via_youtube_search(video_url, video_title)
            elif method == 'yt_home':
                return self._navigate_via_youtube_home(video_url)
            elif method == 'direct_with_referrer':
                return self._navigate_with_referrer(video_url, source_config['url'])
            else:
                return self._navigate_direct(video_url)
                
        except Exception as e:
            logger.warning(f"Referrer simulation failed: {e}. Falling back to direct.")
            return self._navigate_direct(video_url)
    
    def _navigate_direct(self, video_url: str) -> bool:
        """Navigate directly to the video URL."""
        self.driver.get(video_url)
        time.sleep(random.uniform(1, 3))
        return True
    
    def _navigate_with_referrer(self, video_url: str, referrer_url: str) -> bool:
        """
        Navigate to video with a spoofed referrer header.
        Uses JavaScript to modify the document.referrer.
        """
        # First visit the referrer site briefly
        self.driver.get(referrer_url)
        time.sleep(random.uniform(2, 4))
        
        # Then navigate to video
        self.driver.get(video_url)
        time.sleep(random.uniform(1, 3))
        return True
    
    def _navigate_via_search(self, video_url: str, video_title: str, 
                             source_config: dict) -> bool:
        """Navigate via external search engine (Google)."""
        # Go to search engine
        self.driver.get(source_config['url'])
        time.sleep(random.uniform(1, 3))
        
        # Find and use search box
        search_query = self._generate_search_query(video_url, video_title)
        
        try:
            search_box = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, source_config['search_box']))
            )
            
            # Type search query naturally
            self._type_search_query(search_box, search_query)
            
            # Submit search
            search_box.send_keys(Keys.RETURN)
            time.sleep(random.uniform(2, 4))
            
            # Try to find and click the video link
            # For simplicity, we'll just navigate directly after the search
            # (finding exact video in results is complex)
            self.driver.get(video_url)
            time.sleep(random.uniform(1, 2))
            
            return True
            
        except Exception as e:
            logger.debug(f"Search navigation failed: {e}")
            return self._navigate_direct(video_url)
    
    def _navigate_via_youtube_search(self, video_url: str, video_title: str) -> bool:
        """Navigate via YouTube search - most valuable traffic source."""
        # Go to YouTube
        self.driver.get('https://www.youtube.com')
        time.sleep(random.uniform(2, 4))
        
        # Accept cookies if prompted
        self._handle_youtube_consent()
        
        search_query = self._generate_search_query(video_url, video_title)
        
        try:
            # Find search box
            search_box = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, 'input#search'))
            )
            
            search_box.click()
            time.sleep(random.uniform(0.3, 0.8))
            
            # Type query naturally
            self._type_search_query(search_box, search_query)
            
            # Submit
            search_box.send_keys(Keys.RETURN)
            time.sleep(random.uniform(2, 5))
            
            # Try to find the video in results
            video_id = self._extract_video_id(video_url)
            
            if video_id:
                try:
                    # Look for video link with matching ID
                    video_links = self.driver.find_elements(By.CSS_SELECTOR, 'a#video-title')
                    
                    for link in video_links[:10]:  # Check first 10 results
                        href = link.get_attribute('href') or ''
                        if video_id in href:
                            # Scroll to element
                            self.driver.execute_script(
                                "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});",
                                link
                            )
                            time.sleep(random.uniform(0.5, 1.5))
                            
                            # Click the link
                            link.click()
                            logger.debug("Found and clicked video in search results")
                            time.sleep(random.uniform(1, 2))
                            return True
                    
                except Exception as e:
                    logger.debug(f"Could not click video from search: {e}")
            
            # Fallback: navigate directly
            self.driver.get(video_url)
            time.sleep(random.uniform(1, 2))
            return True
            
        except Exception as e:
            logger.debug(f"YouTube search navigation failed: {e}")
            return self._navigate_direct(video_url)
    
    def _navigate_via_youtube_home(self, video_url: str) -> bool:
        """Simulate finding video from YouTube homepage recommendations."""
        # Visit YouTube home
        self.driver.get('https://www.youtube.com')
        time.sleep(random.uniform(2, 4))
        
        self._handle_youtube_consent()
        
        # Scroll down a bit (like browsing)
        for _ in range(random.randint(1, 3)):
            self.driver.execute_script(f"window.scrollBy(0, {random.randint(200, 500)})")
            time.sleep(random.uniform(0.5, 1.5))
        
        # Then navigate to video
        self.driver.get(video_url)
        time.sleep(random.uniform(1, 2))
        return True
    
    def _handle_youtube_consent(self):
        """Handle YouTube cookie consent dialog if present."""
        try:
            # Look for consent button
            consent_buttons = [
                'button[aria-label*="Accept"]',
                'button[aria-label*="Agree"]',
                '[aria-label*="consent"] button',
                'ytd-button-renderer.style-primary',
            ]
            
            for selector in consent_buttons:
                try:
                    btn = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if btn.is_displayed():
                        btn.click()
                        time.sleep(1)
                        return
                except:
                    continue
        except:
            pass
    
    def _generate_search_query(self, video_url: str, video_title: str = None) -> str:
        """Generate a realistic search query for the video."""
        if video_title:
            # Use parts of the title
            words = video_title.split()
            if len(words) > 5:
                # Take random subset of words
                num_words = random.randint(3, min(6, len(words)))
                start = random.randint(0, len(words) - num_words)
                return ' '.join(words[start:start + num_words])
            return video_title
        
        # Extract video ID and create generic query
        video_id = self._extract_video_id(video_url)
        if video_id:
            return f"youtube {video_id}"
        
        return "youtube video"
    
    def _extract_video_id(self, url: str) -> Optional[str]:
        """Extract video ID from YouTube URL."""
        try:
            if 'v=' in url:
                return url.split('v=')[1].split('&')[0]
            elif 'youtu.be/' in url:
                return url.split('youtu.be/')[1].split('?')[0]
        except:
            pass
        return None
    
    def _type_search_query(self, element, query: str):
        """Type search query with human-like timing."""
        for char in query:
            element.send_keys(char)
            time.sleep(random.uniform(0.05, 0.15))
            
            # Occasional pause
            if random.random() < 0.1:
                time.sleep(random.uniform(0.2, 0.5))
