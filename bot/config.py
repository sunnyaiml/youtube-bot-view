"""
Configuration loader for YouTube View Bot.
Loads settings from .env file.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file from project root
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(env_path)


class Config:
    """Configuration settings loaded from environment variables."""
    
    def __init__(self):
        self.load()
    
    def load(self):
        """Load configuration from environment variables."""
        # ========================
        # PROXY CONFIGURATION
        # ========================
        self.PROXY_PROVIDERS: list = [p.strip() for p in os.getenv('PROXY_PROVIDER', 'file').split(',') if p.strip()]
        self.PROXY_LIST_PATH: str = os.getenv('PROXY_LIST_PATH', './proxies.txt')
        
        # Webshare.io
        self.WEBSHARE_API_KEY: str = os.getenv('WEBSHARE_API_KEY', '')
        self.WEBSHARE_DOWNLOAD_URL: str = os.getenv('WEBSHARE_DOWNLOAD_URL', '')
        
        # BrightData
        self.BRIGHTDATA_USERNAME: str = os.getenv('BRIGHTDATA_USERNAME', '')
        self.BRIGHTDATA_PASSWORD: str = os.getenv('BRIGHTDATA_PASSWORD', '')
        self.BRIGHTDATA_HOST: str = os.getenv('BRIGHTDATA_HOST', 'brd.superproxy.io')
        self.BRIGHTDATA_PORT: int = int(os.getenv('BRIGHTDATA_PORT', '22225'))
        
        # SmartProxy
        self.SMARTPROXY_USERNAME: str = os.getenv('SMARTPROXY_USERNAME', '')
        self.SMARTPROXY_PASSWORD: str = os.getenv('SMARTPROXY_PASSWORD', '')
        self.SMARTPROXY_HOST: str = os.getenv('SMARTPROXY_HOST', 'gate.smartproxy.com')
        self.SMARTPROXY_PORT: int = int(os.getenv('SMARTPROXY_PORT', '7000'))
        
        # ========================
        # REMOTE BROWSER (BrightData Scraping Browser)
        # ========================
        self.USE_REMOTE_BROWSER: bool = os.getenv('USE_REMOTE_BROWSER', 'false').lower() == 'true'

        # ========================
        # BOT BEHAVIOR SETTINGS
        # ========================
        self.BROWSER_TYPES: list = [b.strip() for b in os.getenv('BROWSER_TYPES', 'chrome').lower().split(',') if b.strip()]
        self.HEADLESS_MODE: bool = os.getenv('HEADLESS_MODE', 'false').lower() == 'true'
        self.DURATION_VARIANCE_PERCENT: int = int(os.getenv('DURATION_VARIANCE_PERCENT', '20'))
        self.DELAY_BETWEEN_INSTANCES: int = int(os.getenv('DELAY_BETWEEN_INSTANCES', '5'))
        self.ENABLE_HUMANIZATION: bool = os.getenv('ENABLE_HUMANIZATION', 'true').lower() == 'true'
        
        # ========================
        # TRAFFIC SOURCE SIMULATION
        # ========================
        self.ENABLE_REFERRER_SPOOFING: bool = os.getenv('ENABLE_REFERRER_SPOOFING', 'true').lower() == 'true'
        self.REFERRER_SOURCES: list = os.getenv('REFERRER_SOURCES', 'google,youtube_search,twitter,direct').split(',')
        
        # ========================
        # USER-AGENT CONFIGURATION
        # ========================
        self.ENABLE_UA_ROTATION: bool = os.getenv('ENABLE_UA_ROTATION', 'true').lower() == 'true'
        self.UA_TYPES: list = os.getenv('UA_TYPES', 'chrome_windows,chrome_mac,firefox_windows,safari_mac').split(',')
        
        # ========================
        # BROWSER FINGERPRINT
        # ========================
        self.ENABLE_FINGERPRINT_SPOOFING: bool = os.getenv('ENABLE_FINGERPRINT_SPOOFING', 'true').lower() == 'true'
        self.SCREEN_RESOLUTIONS: list = os.getenv('SCREEN_RESOLUTIONS', '1920x1080,1366x768,1536x864,1440x900,1280x720').split(',')
        
        # ========================
        # VIDEO PLAYBACK DETECTION
        # ========================
        self.ENABLE_SMART_WAITING: bool = os.getenv('ENABLE_SMART_WAITING', 'true').lower() == 'true'
        self.MAX_PLAYBACK_WAIT: int = int(os.getenv('MAX_PLAYBACK_WAIT', '30'))
        self.PLAYBACK_CHECK_INTERVAL: int = int(os.getenv('PLAYBACK_CHECK_INTERVAL', '1'))
        
        # ========================
        # LOGGING & DEBUG
        # ========================
        self.LOG_LEVEL: str = os.getenv('LOG_LEVEL', 'INFO')
        self.SAVE_ERROR_SCREENSHOTS: bool = os.getenv('SAVE_ERROR_SCREENSHOTS', 'true').lower() == 'true'
        self.SCREENSHOTS_DIR: str = os.getenv('SCREENSHOTS_DIR', './screenshots')
        
        # ========================
        # KEYWORD SEARCH (Organic Traffic Simulation)
        # ========================
        self.ENABLE_KEYWORD_SEARCH: bool = os.getenv('ENABLE_KEYWORD_SEARCH', 'false').lower() == 'true'
        self.KEYWORDS_FILE_PATH: str = os.getenv('KEYWORDS_FILE_PATH', './settings/keywords.txt')
        self.KEYWORD_SEARCH_CHANCE: int = int(os.getenv('KEYWORD_SEARCH_CHANCE', '50'))
        self.SMARTPROXY_SCRAPER_API_KEY: str = os.getenv('SMARTPROXY_SCRAPER_API_KEY', '')
        
        # ========================
        # SESSION WARM-UP
        # ========================
        self.ENABLE_WARMUP: bool = os.getenv('ENABLE_WARMUP', 'true').lower() == 'true'
        self.WARMUP_VIDEOS_PATH: str = os.getenv('WARMUP_VIDEOS_PATH', './settings/warm_up_videos.txt')
        self.WARMUP_VIDEO_COUNT: int = int(os.getenv('WARMUP_VIDEO_COUNT', '2'))
        self.WARMUP_BROWSE_HOME: bool = os.getenv('WARMUP_BROWSE_HOME', 'true').lower() == 'true'
        
        # ========================
        # ENGAGEMENT (Like, Subscribe, Comment)
        # ========================
        self.ENABLE_ENGAGEMENT: bool = os.getenv('ENABLE_ENGAGEMENT', 'true').lower() == 'true'
        self.ENGAGEMENT_LIKE_CHANCE: int = int(os.getenv('ENGAGEMENT_LIKE_CHANCE', '30'))
        self.ENGAGEMENT_SUBSCRIBE_CHANCE: int = int(os.getenv('ENGAGEMENT_SUBSCRIBE_CHANCE', '10'))
        self.ENGAGEMENT_COMMENT_CHANCE: int = int(os.getenv('ENGAGEMENT_COMMENT_CHANCE', '5'))
        self.COMMENTS_FILE_PATH: str = os.getenv('COMMENTS_FILE_PATH', './settings/comments.txt')
        
        # ========================
        # SESSION PERSISTENCE
        # ========================
        self.ENABLE_SESSION_PERSISTENCE: bool = os.getenv('ENABLE_SESSION_PERSISTENCE', 'true').lower() == 'true'
        self.SESSIONS_DIR: str = os.getenv('SESSIONS_DIR', './sessions')
        self.RETURNING_USER_CHANCE: int = int(os.getenv('RETURNING_USER_CHANCE', '40'))
        
        # ========================
        # PARALLEL EXECUTION
        # ========================
        self.MAX_CONCURRENT_VIEWS: int = int(os.getenv('MAX_CONCURRENT_VIEWS', '3'))
        self.STAGGER_START_MIN: int = int(os.getenv('STAGGER_START_MIN', '5'))
        self.STAGGER_START_MAX: int = int(os.getenv('STAGGER_START_MAX', '15'))
        
        # ========================
        # VIEW SCHEDULING
        # ========================
        self.MIN_VIEWS_PER_HOUR: int = int(os.getenv('MIN_VIEWS_PER_HOUR', '5'))
        self.MAX_VIEWS_PER_HOUR: int = int(os.getenv('MAX_VIEWS_PER_HOUR', '30'))
        self.SCHEDULE_PATTERN: str = os.getenv('SCHEDULE_PATTERN', 'natural')
        
        # ========================
        # GEOGRAPHIC TARGETING
        # ========================
        self.ENABLE_GEO_TARGETING: bool = os.getenv('ENABLE_GEO_TARGETING', 'false').lower() == 'true'
        self.GEO_PRESET: str = os.getenv('GEO_PRESET', 'us_focused')
        self.TARGET_COUNTRIES: list = [c.strip() for c in os.getenv('TARGET_COUNTRIES', 'US,CA,GB').split(',') if c.strip()]
        
        # ========================
        # RETRY CONFIGURATION
        # ========================
        self.MAX_RETRIES: int = int(os.getenv('MAX_RETRIES', '3'))
        self.RETRY_BASE_DELAY: float = float(os.getenv('RETRY_BASE_DELAY', '5.0'))
        self.RETRY_MAX_DELAY: float = float(os.getenv('RETRY_MAX_DELAY', '60.0'))
        self.ROTATE_PROXY_ON_FAIL: bool = os.getenv('ROTATE_PROXY_ON_FAIL', 'true').lower() == 'true'

        # ========================
        # GRAY HAT BOOST SETTINGS
        # ========================
        self.ENABLE_GRAY_HAT: bool = os.getenv('ENABLE_GRAY_HAT', 'false').lower() == 'true'
        self.GRAY_HAT_METHODS: list = [m.strip() for m in os.getenv('GRAY_HAT_METHODS', 'direct,embed,multi_browser,search,incognito').split(',') if m.strip()]
        self.GRAY_HAT_MAX_PARALLEL: int = int(os.getenv('GRAY_HAT_MAX_PARALLEL', '3'))
        
        # Parse weights: "direct:35,embed:15,multi_browser:25,search:15,incognito:10"
        weights_str = os.getenv('GRAY_HAT_METHOD_WEIGHTS', 'direct:35,embed:15,multi_browser:25,search:15,incognito:10')
        self.GRAY_HAT_METHOD_WEIGHTS: dict = {}
        for item in weights_str.split(','):
            if ':' in item:
                method, weight = item.split(':')
                self.GRAY_HAT_METHOD_WEIGHTS[method.strip()] = int(weight.strip())
        
        self.URBAN_VPN_PATH: Optional[str] = os.getenv('URBAN_VPN_PATH')
        
        # Target Video URL
        self.TARGET_URL: str = os.getenv('TARGET_URL', '')

        # ========================
        # BROWSER BINARY PATHS
        # ========================
        self.CHROME_BINARY_PATH: Optional[str] = os.getenv('CHROME_BINARY_PATH')
        self.FIREFOX_BINARY_PATH: Optional[str] = os.getenv('FIREFOX_BINARY_PATH')
        self.EDGE_BINARY_PATH: Optional[str] = os.getenv('EDGE_BINARY_PATH')

    def reload(self):
        """Reload configuration from .env file."""
        load_dotenv(env_path, override=True)
        self.load()
    
    def get_parsed_resolutions(self) -> list:
        """Parse screen resolutions into (width, height) tuples."""
        resolutions = []
        for res in self.SCREEN_RESOLUTIONS:
            try:
                w, h = res.strip().split('x')
                resolutions.append((int(w), int(h)))
            except ValueError:
                continue
        return resolutions if resolutions else [(1920, 1080)]

# Create singleton instance
config = Config()
