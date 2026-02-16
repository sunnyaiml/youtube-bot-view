"""
Multi-Browser Runner - Runs views on multiple browsers simultaneously.
"""

import random
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, List, Dict, Any, Callable
from datetime import datetime

from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.firefox.service import Service as FirefoxService
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.webdriver.edge.service import Service as EdgeService

try:
    from webdriver_manager.chrome import ChromeDriverManager
    from webdriver_manager.firefox import GeckoDriverManager
    from webdriver_manager.microsoft import EdgeChromiumDriverManager
except ImportError:
    ChromeDriverManager = None
    GeckoDriverManager = None
    EdgeChromiumDriverManager = None

try:
    import undetected_chromedriver as uc
except ImportError:
    uc = None

from ..config import config
from ..utils.logger import get_logger
from ..utils.user_agents import UserAgentRotator
from ..browser.fingerprint import FingerprintSpoofer

logger = get_logger('multi_browser')


class BrowserType(Enum):
    """Supported browser types."""
    CHROME = "chrome"
    CHROME_INCOGNITO = "chrome_incognito"
    FIREFOX = "firefox"
    FIREFOX_PRIVATE = "firefox_private"
    EDGE = "edge"
    EDGE_INPRIVATE = "edge_inprivate"


@dataclass
class BrowserInstance:
    """Represents a browser instance."""
    browser_type: BrowserType
    driver: Any = None
    user_agent: Optional[str] = None
    profile_path: Optional[str] = None
    is_active: bool = False
    view_count: int = 0
    last_used: Optional[datetime] = None


@dataclass
class MultiBrowserResult:
    """Result from multi-browser view execution."""
    browser_type: str
    success: bool
    watch_time: float = 0
    error: Optional[str] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    worker_id: str = "W0"
    status: str = "Idle"
    progress: float = 0


class MultiBrowserRunner:
    """Runs views across multiple browser types simultaneously."""
    
    def __init__(self, browsers: List[BrowserType] = None):
        self.browsers = browsers or self._detect_available_browsers()
        self.ua_rotator = UserAgentRotator()
        self.fingerprint_spoofer = FingerprintSpoofer()
        self._lock = threading.Lock()
        
        logger.info(f"MultiBrowserRunner initialized with: {[b.value for b in self.browsers]}")

    def _detect_available_browsers(self) -> List[BrowserType]:
        available = [BrowserType.CHROME, BrowserType.CHROME_INCOGNITO]
        import platform
        if platform.system() == 'Windows':
            available.extend([BrowserType.EDGE, BrowserType.EDGE_INPRIVATE])
        return available

    def run_parallel_views(
        self,
        video_url: str,
        watch_duration: int,
        browsers_to_use: List[BrowserType] = None,
        headless: bool = False,
        use_urban_vpn: bool = False,
        callback: Callable = None
    ) -> Dict[str, Any]:
        """Run views on multiple browsers in parallel."""
        browsers = browsers_to_use or self.browsers
        if not browsers:
            logger.error("No browsers available")
            return {'success': False, 'error': 'No browsers'}

        logger.info(f"🚀 Running {len(browsers)} browsers in parallel...")
        
        results = []
        with ThreadPoolExecutor(max_workers=len(browsers)) as executor:
            futures = []
            for i, b_type in enumerate(browsers):
                worker_id = f"W{i+1}"
                futures.append(executor.submit(
                    self._watch_video_worker,
                    video_url=video_url,
                    watch_duration=watch_duration,
                    browser_type=b_type,
                    headless=headless,
                    worker_id=worker_id,
                    use_urban_vpn=use_urban_vpn,
                    callback=callback
                ))
            
            for future in as_completed(futures):
                try:
                    res = future.result()
                    results.append(res)
                except Exception as e:
                    logger.error(f"Worker failed: {e}")

        successful = [r for r in results if r.get('success')]
        return {
            'total_browsers': len(browsers),
            'successful': len(successful),
            'failed': len(results) - len(successful),
            'total_watch_time': sum(r.get('watch_time', 0) for r in results),
            'browsers_used': [r.get('browser_type') for r in results],
            'results': results,
            'success': len(successful) > 0
        }

    def _watch_video_worker(
        self,
        video_url: str,
        watch_duration: int,
        browser_type: BrowserType,
        headless: bool = False,
        worker_id: str = "W0",
        use_urban_vpn: bool = False,
        callback: Callable = None
    ) -> Dict[str, Any]:
        """Worker function for a single browser instance."""
        from ..browser.driver import StealthDriver
        stealth_driver = StealthDriver()
        driver = None
        
        # Initial update
        if callback:
            callback({'worker_id': worker_id, 'status': 'Initializing', 'progress': 0.1}, 0, 1)

        result = {
            'worker_id': worker_id,
            'browser_type': browser_type.value,
            'success': False,
            'watch_time': 0,
            'status': 'Starting'
        }

        try:
            # Random delay to stagger startup
            time.sleep(random.uniform(1, 4))
            
            driver = stealth_driver.create(
                use_proxy=True,
                headless=headless,
                use_urban_vpn=use_urban_vpn
            )
            
            if not driver:
                raise Exception("Failed to create driver")

            if callback:
                callback({'worker_id': worker_id, 'status': 'Navigating', 'progress': 0.2}, 0, 1)

            driver.get(video_url)
            time.sleep(5)
            
            # Watch simulation
            actual_duration = watch_duration + random.randint(-5, 15)
            start_time = time.time()
            
            while (time.time() - start_time) < actual_duration:
                elapsed = time.time() - start_time
                progress = 0.2 + (elapsed / actual_duration) * 0.7
                
                if callback:
                    callback({
                        'worker_id': worker_id, 
                        'status': 'Watching', 
                        'progress': progress,
                        'watch_time': elapsed,
                        'success': True # Partial success for progress updates
                    }, 0, 1)
                
                time.sleep(3)
                # Random scroll
                if random.random() < 0.1:
                    driver.execute_script(f"window.scrollBy(0, {random.randint(-200, 200)});")

            result['success'] = True
            result['watch_time'] = time.time() - start_time
            result['status'] = 'Complete'

        except Exception as e:
            result['error'] = str(e)
            result['status'] = 'Error'
            logger.error(f"[{worker_id}] Error: {e}")
        finally:
            if driver:
                try:
                    driver.quit()
                except:
                    pass
            if callback:
                callback({'worker_id': worker_id, 'status': 'Finished', 'progress': 1.0}, 1, 1)
        
        return result
