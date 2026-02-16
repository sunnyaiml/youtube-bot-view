"""
Keyword Search Simulator - Simulates organic YouTube search traffic.
"""

import random
import time
from pathlib import Path
from typing import Optional, List

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from ..config import config
from ..utils.logger import get_logger

logger = get_logger('keyword_search')


class KeywordSearchSimulator:
    """
    Simulates organic YouTube traffic by:
    1. Loading keywords from a file
    2. Searching YouTube with a random keyword
    3. Scrolling through results (human-like)
    4. Optionally navigating to target video
    """
    
    YOUTUBE_URL = "https://www.youtube.com"
    YOUTUBE_SEARCH_URL = "https://www.youtube.com/results?search_query="
    
    def __init__(self):
        self.keywords: List[str] = []
        self._load_keywords()
    
    def _load_keywords(self):
        """Load keywords from configured file path."""
        keywords_path = Path(config.KEYWORDS_FILE_PATH)
        
        # Handle relative paths
        if not keywords_path.is_absolute():
            keywords_path = Path(__file__).parent.parent.parent / config.KEYWORDS_FILE_PATH
        
        try:
            with open(keywords_path, 'r', encoding='utf-8') as f:
                self.keywords = [line.strip() for line in f if line.strip()]
            logger.info(f"Loaded {len(self.keywords)} keywords from {keywords_path}")
        except FileNotFoundError:
            logger.warning(f"Keywords file not found: {keywords_path}")
            self.keywords = []
        except Exception as e:
            logger.error(f"Error loading keywords: {e}")
            self.keywords = []
    
    def get_random_keyword(self) -> Optional[str]:
        """Get a random keyword from the loaded list."""
        if not self.keywords:
            return None
        return random.choice(self.keywords)
    
    def should_perform_search(self) -> bool:
        """
        Determine if we should perform a keyword search based on configured chance.
        Returns True if random check passes against KEYWORD_SEARCH_CHANCE percentage.
        """
        if not config.ENABLE_KEYWORD_SEARCH:
            return False
        if not self.keywords:
            return False
        
        chance = config.KEYWORD_SEARCH_CHANCE
        return random.randint(1, 100) <= chance
    
    def perform_search(self, driver, keyword: str = None) -> bool:
        """
        Navigate to YouTube and perform a keyword search.
        
        Args:
            driver: Selenium WebDriver instance
            keyword: Optional specific keyword, or random if None
            
        Returns:
            True if search was successful
        """
        if keyword is None:
            keyword = self.get_random_keyword()
        
        if not keyword:
            logger.warning("No keyword available for search")
            return False
        
        logger.info(f"Performing YouTube search for: '{keyword}'")
        
        try:
            # Navigate to YouTube homepage first (more natural)
            driver.get(self.YOUTUBE_URL)
            time.sleep(random.uniform(1.5, 3.0))
            
            # Find search box
            search_box = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.NAME, "search_query"))
            )
            
            # Type keyword with human-like delays
            self._human_type(search_box, keyword)
            time.sleep(random.uniform(0.5, 1.0))
            
            # Submit search
            search_box.send_keys(Keys.RETURN)
            
            # Wait for results to load
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.ID, "contents"))
            )
            
            logger.info(f"Search completed for: '{keyword}'")
            return True
            
        except TimeoutException:
            logger.error("Timeout waiting for YouTube search elements")
            return False
        except Exception as e:
            logger.error(f"Error performing search: {e}")
            return False
    
    def browse_results(self, driver, min_scroll: int = 1, max_scroll: int = 3) -> None:
        """
        Scroll through search results to simulate browsing behavior.
        
        Args:
            driver: Selenium WebDriver instance
            min_scroll: Minimum number of scroll actions
            max_scroll: Maximum number of scroll actions
        """
        num_scrolls = random.randint(min_scroll, max_scroll)
        logger.debug(f"Browsing results with {num_scrolls} scrolls")
        
        for i in range(num_scrolls):
            # Random scroll amount
            scroll_amount = random.randint(200, 500)
            driver.execute_script(f"window.scrollBy(0, {scroll_amount});")
            
            # Random pause between scrolls
            time.sleep(random.uniform(0.8, 2.5))
            
            # Occasionally scroll up slightly (natural behavior)
            if random.random() < 0.2:
                up_scroll = random.randint(50, 150)
                driver.execute_script(f"window.scrollBy(0, -{up_scroll});")
                time.sleep(random.uniform(0.3, 0.8))
        
        logger.debug("Finished browsing results")
    
    def _human_type(self, element, text: str) -> None:
        """Type text with human-like delays between characters."""
        for char in text:
            element.send_keys(char)
            # Variable delay per character
            delay = random.uniform(0.05, 0.15)
            # Slightly longer delay after spaces
            if char == ' ':
                delay += random.uniform(0.05, 0.15)
            time.sleep(delay)
    
    def simulate_organic_traffic(self, driver, override_keywords: List[str] = None) -> str:
        """
        Full organic traffic simulation workflow.
        
        Args:
            driver: Selenium WebDriver instance
            override_keywords: Optional list of keywords to use instead of loaded file
            
        Returns:
            The keyword used for search (or empty string if skipped)
        """
        if not self.should_perform_search():
            logger.debug("Skipping keyword search (random chance)")
            return ""
        
        if override_keywords:
            keyword = random.choice(override_keywords)
        else:
            keyword = self.get_random_keyword()
            
        if not keyword:
            return ""
        
        # Perform the search
        if self.perform_search(driver, keyword):
            # Browse through results
            self.browse_results(driver)
            return keyword
        
        return ""
