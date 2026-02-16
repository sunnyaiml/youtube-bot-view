"""
YouTube View Bot - Advanced Anti-Detection Bot
With session warm-up, engagement, persistence, parallel execution, and more.
"""

__version__ = "3.0.0"

# Core engine
from .engine import YouTubeViewBot, ViewResult, run_single_view
from .enhanced_engine import EnhancedYouTubeViewBot, EnhancedViewResult, create_enhanced_bot

# Configuration
from .config import config

# Browser
from .browser.driver import StealthDriver, create_stealth_driver
from .browser.actions import HumanActions
from .browser.fingerprint import FingerprintSpoofer

# Proxy
from .proxy.manager import ProxyManager, Proxy

# Humanization
from .humanizer.behavior import HumanBehavior
from .humanizer.referrer import ReferrerSimulator
from .humanizer.timing import RandomTimer

# Playback
from .playback.detector import PlaybackDetector

# Traffic simulation
from .traffic.keyword_search import KeywordSearchSimulator

# New modules
from .warmup.session_warmer import SessionWarmer
from .engagement.interaction import EngagementManager
from .session.persistence import SessionPersistence
from .threading.parallel_runner import ParallelViewRunner, ViewTask
from .scheduler.distributor import ViewScheduler, DistributionPattern
from .geo.targeting import GeoTargeting, GeoLocation, GeoPresets
from .retry.retry_handler import RetryHandler, RetryConfig

__all__ = [
    # Version
    '__version__',
    
    # Core
    'YouTubeViewBot',
    'EnhancedYouTubeViewBot',
    'ViewResult',
    'EnhancedViewResult',
    'run_single_view',
    'create_enhanced_bot',
    
    # Config
    'config',
    
    # Browser
    'StealthDriver',
    'create_stealth_driver',
    'HumanActions',
    'FingerprintSpoofer',
    
    # Proxy
    'ProxyManager',
    'Proxy',
    
    # Humanization
    'HumanBehavior',
    'ReferrerSimulator',
    'RandomTimer',
    
    # Playback
    'PlaybackDetector',
    
    # Traffic
    'KeywordSearchSimulator',
    
    # Warmup
    'SessionWarmer',
    
    # Engagement
    'EngagementManager',
    
    # Session
    'SessionPersistence',
    
    # Threading
    'ParallelViewRunner',
    'ViewTask',
    
    # Scheduler
    'ViewScheduler',
    'DistributionPattern',
    
    # Geo
    'GeoTargeting',
    'GeoLocation',
    'GeoPresets',
    
    # Retry
    'RetryHandler',
    'RetryConfig',
]
