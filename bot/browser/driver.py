"""
Stealth WebDriver - Creates browser instances with anti-detection features.
"""

import random
import os
from typing import Optional
from pathlib import Path

try:
    import undetected_chromedriver as uc
except ImportError:
    uc = None

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.firefox.service import Service as FirefoxService
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.webdriver.edge.service import Service as EdgeService
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.firefox import GeckoDriverManager
from webdriver_manager.microsoft import EdgeChromiumDriverManager

from ..config import config
from ..utils.logger import get_logger
from ..utils.user_agents import UserAgentRotator
from ..proxy.manager import ProxyManager, Proxy
from .fingerprint import FingerprintSpoofer

logger = get_logger('driver')


class StealthDriver:
    """
    Creates and manages stealth browser instances with:
    - Proxy rotation
    - User-agent rotation
    - Fingerprint spoofing
    - Anti-detection measures
    """
    
    def __init__(self):
        self.proxy_manager = ProxyManager()
        self.ua_rotator = UserAgentRotator(config.UA_TYPES if config.ENABLE_UA_ROTATION else None)
        self.fingerprint_spoofer = FingerprintSpoofer()
        self.driver = None
        self.current_proxy = None
        self.current_user_agent = None
        self.urban_vpn_path = getattr(config, 'URBAN_VPN_PATH', None)
    
    def create(self, use_proxy: bool = True, headless: bool = None, use_urban_vpn: bool = False) -> webdriver.Chrome:
        """
        Create a new stealth browser instance.
        
        Args:
            use_proxy: Whether to use proxy rotation
            headless: Override headless mode setting
            
        Returns:
            Configured Selenium WebDriver instance
        """
        # Determine settings
        headless_mode = headless if headless is not None else config.HEADLESS_MODE
        
        # Get user-agent
        if config.ENABLE_UA_ROTATION:
            self.current_user_agent = self.ua_rotator.get_random()
        else:
            self.current_user_agent = None
            
        # Get fingerprint for this session (aligned with UA)
        fingerprint = self.fingerprint_spoofer.generate(self.current_user_agent)
        window_size = self.fingerprint_spoofer.get_window_size(fingerprint)
        
        # Get proxy
        if use_proxy and self.proxy_manager.total_count > 0:
            self.current_proxy = self.proxy_manager.get_random()
        else:
            self.current_proxy = None
        
        # Determine if we should use Remote Browser (BrightData)
        is_remote_session = False
        if self.current_proxy and self.current_proxy.provider == 'brightdata':
             # Only use remote browser if configured to do so for BrightData
             # The brightdata proxy in this context is just a placeholder for credentials
             is_remote_session = True
        
        # Determine browser type for this session
        browser_type = 'chrome'
        if config.BROWSER_TYPES:
            logger.debug(f"Available browser types from config: {config.BROWSER_TYPES}")
            browser_type = random.choice(config.BROWSER_TYPES)
            
        logger.info(f"Selected browser: {browser_type}")

        # Create driver based on session type
        # Create driver based on session type with fallback
        # If specific browser fails, try others
        
        # Get list of available/configured browsers
        available_browsers = config.BROWSER_TYPES[:]
        
        # If a specific browser was requested, prioritize it but allow fallback if not strict
        # (Here we iterate through choices)
        
        exceptions = []
        
        while available_browsers:
            if browser_type in available_browsers:
                current_choice = browser_type
            else:
                current_choice = random.choice(available_browsers)
            
            logger.info(f"Attempting to launch browser: {current_choice}")
            
            try:
                if is_remote_session:
                    self.driver = self._create_remote_driver(headless_mode, window_size, fingerprint)
                elif current_choice == 'firefox':
                    self.driver = self._create_firefox_driver(headless_mode, window_size, fingerprint)
                elif current_choice == 'edge':
                    self.driver = self._create_edge_driver(headless_mode, window_size, fingerprint)
                elif uc is not None and current_choice == 'chrome':
                    self.driver = self._create_undetected_driver(
                        headless_mode, window_size, fingerprint
                    )
                else:
                    self.driver = self._create_regular_driver(
                        headless_mode, window_size, fingerprint
                    )
                
                # If successful, Apply fingerprint scripts (mainly for Chromium-based)
                if current_choice in ['chrome', 'edge'] or is_remote_session:
                    self._apply_fingerprint_scripts(fingerprint)
                
                logger.info(f"Created stealth driver ({current_choice}) - Proxy: {self.current_proxy or 'None'}, "
                        f"UA: {self.current_user_agent[:50] + '...' if self.current_user_agent else 'Default'}")
                
                return self.driver
                
            except Exception as e:
                logger.error(f"Failed to launch {current_choice}: {e}")
                exceptions.append(f"{current_choice}: {str(e)}")
                if current_choice in available_browsers:
                    available_browsers.remove(current_choice)
                
                # Pick a new one for next iteration
                if available_browsers:
                    browser_type = random.choice(available_browsers)
                    logger.info(f"Falling back to: {browser_type}")

        # If we get here, all browsers failed
        raise Exception(f"All configured browsers failed to launch. Errors: {'; '.join(exceptions)}")
    
    def _create_remote_driver(self, headless: bool, window_size: tuple, 
                               fingerprint: dict) -> webdriver.Chrome:
        """Create a Remote WebDriver instance (e.g., BrightData Scraping Browser)."""
        logger.info("Initializing Remote WebDriver (BrightData Scraping Browser)...")

        host = config.BRIGHTDATA_HOST
        port = config.BRIGHTDATA_PORT
        user = config.BRIGHTDATA_USERNAME
        password = config.BRIGHTDATA_PASSWORD
        
        if not (host and user and password):
            raise ValueError("BrightData credentials (Host, Username, Password) are required for Remote Browser.")

        # Construct connection URL
        # Format: https://user:pass@host:port
        remote_url = f"https://{user}:{password}@{host}:{port}"
        
        options = webdriver.ChromeOptions()
        
        # Basic options matching the requested config
        options.add_argument(f'--window-size={window_size[0]},{window_size[1]}')
        
        # Note: Headless mode and other flags are largely managed by the remote browser service
        # but passing them doesn't hurt.
        if headless:
            options.add_argument('--headless')

        # Connect to Remote WebDriver
        try:
            driver = webdriver.Remote(
                command_executor=remote_url,
                options=options
            )
            logger.info("Successfully connected to Remote WebDriver")
            return driver
        except Exception as e:
            logger.error(f"Failed to connect to Remote WebDriver: {e}")
            raise
    
    def _create_undetected_driver(self, headless: bool, window_size: tuple, 
                                   fingerprint: dict, use_urban_vpn: bool = False) -> webdriver.Chrome:
        """Create driver using undetected-chromedriver."""
        options = uc.ChromeOptions()
        
        # Set binary location if configured
        if config.CHROME_BINARY_PATH:
            options.binary_location = config.CHROME_BINARY_PATH
        
        # Basic options
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--no-sandbox')
        options.add_argument(f'--window-size={window_size[0]},{window_size[1]}')
        options.add_argument('--mute-audio')
        
        # Headless mode
        if headless:
            options.add_argument('--headless=new')
            options.add_argument('--disable-gpu')
        
        # User-agent
        if self.current_user_agent:
            options.add_argument(f'--user-agent={self.current_user_agent}')
        
        # Language
        lang = fingerprint.get('languages', ['en-US', 'en'])[0]
        options.add_argument(f'--lang={lang}')
        
        # Proxy (undetected-chromedriver handles auth differently)
        if self.current_proxy:
            if self.current_proxy.username and self.current_proxy.password:
                # For authenticated proxies with uc, use extension method
                proxy_extension = self._create_proxy_extension(self.current_proxy)
                if proxy_extension:
                    options.add_argument(f'--load-extension={proxy_extension}')
            else:
                options.add_argument(f'--proxy-server={self.current_proxy.chrome_proxy_string}')
        
        # Urban VPN Extension
        if use_urban_vpn and getattr(config, 'URBAN_VPN_PATH', None):
             uv_path = config.URBAN_VPN_PATH
             if os.path.exists(uv_path):
                 # Append to load-extension if already present
                 existing = [arg for arg in options.arguments if '--load-extension=' in arg]
                 if existing:
                     exts = existing[0].split('=')[1] + ',' + uv_path
                     options.arguments.remove(existing[0])
                     options.add_argument(f'--load-extension={exts}')
                 else:
                     options.add_argument(f'--load-extension={uv_path}')
                 logger.info(f"Loaded Urban VPN from {uv_path}")
        
        # Disable automation flags
        options.add_argument('--disable-automation')
        options.add_experimental_option('excludeSwitches', ['enable-automation'])
        options.add_experimental_option('useAutomationExtension', False)
        
        driver = uc.Chrome(options=options)
        return driver
    
    def _create_regular_driver(self, headless: bool, window_size: tuple,
                                fingerprint: dict, use_urban_vpn: bool = False) -> webdriver.Chrome:
        """Create driver using regular Selenium (fallback)."""
        options = Options()
        
        # Set binary location if configured
        if config.CHROME_BINARY_PATH:
            options.binary_location = config.CHROME_BINARY_PATH
        
        # Anti-detection
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_experimental_option('excludeSwitches', ['enable-automation'])
        options.add_experimental_option('useAutomationExtension', False)
        
        # Basic options
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--no-sandbox')
        options.add_argument(f'--window-size={window_size[0]},{window_size[1]}')
        options.add_argument('--mute-audio')
        
        # Headless mode
        if headless:
            options.add_argument('--headless=new')
            options.add_argument('--disable-gpu')
        
        # User-agent
        if self.current_user_agent:
            options.add_argument(f'--user-agent={self.current_user_agent}')
        
        # Proxy
        if self.current_proxy:
            if self.current_proxy.username and self.current_proxy.password:
                # For authenticated proxies, use extension method
                proxy_extension = self._create_proxy_extension(self.current_proxy)
                if proxy_extension:
                    options.add_argument(f'--load-extension={proxy_extension}')
            else:
                options.add_argument(f'--proxy-server={self.current_proxy.chrome_proxy_string}')
        
        # Urban VPN Extension
        if use_urban_vpn and getattr(config, 'URBAN_VPN_PATH', None):
             uv_path = config.URBAN_VPN_PATH
             if os.path.exists(uv_path):
                 existing = [arg for arg in options.arguments if '--load-extension=' in arg]
                 if existing:
                     exts = existing[0].split('=')[1] + ',' + uv_path
                     options.arguments.remove(existing[0])
                     options.add_argument(f'--load-extension={exts}')
                 else:
                     options.add_argument(f'--load-extension={uv_path}')
                 logger.info(f"Loaded Urban VPN from {uv_path}")
        
        # Install/use ChromeDriver
        service = ChromeService(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
        
        # Remove webdriver flag
        driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
            'source': 'Object.defineProperty(navigator, "webdriver", {get: () => undefined})'
        })
        
        return driver
    
    def _create_firefox_driver(self, headless: bool, window_size: tuple,
                                fingerprint: dict) -> webdriver.Firefox:
        """Create driver using Firefox."""
        options = FirefoxOptions()
        
        # Set binary location if configured
        if config.FIREFOX_BINARY_PATH:
            options.binary_location = config.FIREFOX_BINARY_PATH
        
        # Basic options
        options.set_preference("dom.webdriver.enabled", False)
        options.set_preference('useAutomationExtension', False)
        options.set_preference("media.volume_scale", "0.0")
        
        # Window size - Firefox handles this differently, usually need to set window_rect after creation
        # but we can try arguments
        options.add_argument(f'--width={window_size[0]}')
        options.add_argument(f'--height={window_size[1]}')
        
        # Headless mode
        if headless:
            options.add_argument('--headless')
        
        # User-agent
        if self.current_user_agent:
             options.set_preference("general.useragent.override", self.current_user_agent)
        
        # Proxy
        if self.current_proxy:
            options.set_preference("network.proxy.type", 1)
            
            # Host/Port
            options.set_preference("network.proxy.http", self.current_proxy.host)
            options.set_preference("network.proxy.http_port", self.current_proxy.port)
            options.set_preference("network.proxy.ssl", self.current_proxy.host)
            options.set_preference("network.proxy.ssl_port", self.current_proxy.port)
            
            # Auth is tricky in Firefox non-interactively without extensions, 
            # but usually Firefox prompts. For automation, better to use IP auth if possible
            # or an extension (proxy-auto-auth). Simple prefs don't support auth directly in standard way.
            # We will ignore auth for now in this simple implementation or rely on IP auth.
            
            options.set_preference("network.proxy.no_proxies_on", "localhost, 127.0.0.1")
        
        # Additional Fingerprint Prefs for Firefox
        options.set_preference("dom.webdriver.enabled", False)
        options.set_preference("useAutomationExtension", False)
        options.set_preference("intl.accept_languages", ",".join(fingerprint.get('languages', ['en-US', 'en'])))
        options.set_preference("dom.netfilter.enabled", True)
        options.set_preference("canvas.poke_allow", False) # Anti-fingerprinting
        options.set_preference("privacy.resistFingerprinting", False) # We want to spoof manually instead of using generic resist
        
        # Hardware spoofing (best effort for FF)
        options.set_preference("dom.maxHardwareConcurrency", fingerprint.get('hardwareConcurrency', 4))
        # timezone
        options.set_preference("privacy.resistFingerprinting.reduceTimerPrecision.microseconds", 100)

        # Install/use GeckoDriver
        service = FirefoxService(GeckoDriverManager().install())
        driver = webdriver.Firefox(service=service, options=options)
        
        # Set window size explicitly
        driver.set_window_size(window_size[0], window_size[1])
        
        return driver
    
    def _create_edge_driver(self, headless: bool, window_size: tuple,
                            fingerprint: dict, use_urban_vpn: bool = False) -> webdriver.Edge:
        """Create driver using Microsoft Edge."""
        options = EdgeOptions()
        
        # Set binary location if configured
        if config.EDGE_BINARY_PATH:
            options.binary_location = config.EDGE_BINARY_PATH
        
        # Anti-detection
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_experimental_option('excludeSwitches', ['enable-automation'])
        options.add_experimental_option('useAutomationExtension', False)
        
        # Basic options
        options.add_argument(f'--window-size={window_size[0]},{window_size[1]}')
        options.add_argument('--mute-audio')
        
        # Headless mode
        if headless:
            options.add_argument('--headless=new')
            options.add_argument('--disable-gpu')
        
        # User-agent
        if self.current_user_agent:
            options.add_argument(f'--user-agent={self.current_user_agent}')
            
        # Proxy
        if self.current_proxy:
            # Edge is Chromium-based, similar proxy setup to Chrome
            if self.current_proxy.username and self.current_proxy.password:
                proxy_extension = self._create_proxy_extension(self.current_proxy)
                if proxy_extension:
                    options.add_argument(f'--load-extension={proxy_extension}')
            else:
                options.add_argument(f'--proxy-server={self.current_proxy.chrome_proxy_string}')
        
        # Urban VPN Extension
        if use_urban_vpn and getattr(config, 'URBAN_VPN_PATH', None):
             uv_path = config.URBAN_VPN_PATH
             if os.path.exists(uv_path):
                 existing = [arg for arg in options.arguments if '--load-extension=' in arg]
                 if existing:
                     exts = existing[0].split('=')[1] + ',' + uv_path
                     options.arguments.remove(existing[0])
                     options.add_argument(f'--load-extension={exts}')
                 else:
                     options.add_argument(f'--load-extension={uv_path}')
                 logger.info(f"Loaded Urban VPN from {uv_path}")
        
        # Install/use EdgeDriver
        service = EdgeService(EdgeChromiumDriverManager().install())
        driver = webdriver.Edge(service=service, options=options)
        
        # Remove webdriver flag
        driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
            'source': 'Object.defineProperty(navigator, "webdriver", {get: () => undefined})'
        })
        
        return driver
    
    def _apply_fingerprint_scripts(self, fingerprint: dict):
        """Apply fingerprint spoofing scripts via CDP."""
        if not self.driver:
            return
        
        try:
            scripts = self.fingerprint_spoofer.get_cdp_scripts(fingerprint)
            self.driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
                'source': scripts
            })
            logger.debug("Applied fingerprint scripts")
        except Exception as e:
            logger.warning(f"Failed to apply fingerprint scripts: {e}")
    
    def _create_proxy_extension(self, proxy: Proxy) -> Optional[str]:
        """
        Create a Chrome extension for authenticated proxy.
        Returns path to the extension directory.
        """
        import tempfile
        import json
        import os
        
        ext_dir = tempfile.mkdtemp()
        
        # manifest.json
        manifest = {
            "version": "1.0.0",
            "manifest_version": 3,
            "name": "Proxy Auth Extension",
            "permissions": ["proxy", "webRequest", "webRequestAuthProvider"],
            "host_permissions": ["<all_urls>"],
            "background": {"service_worker": "background.js"}
        }
        
        # background.js
        background_js = f"""
        const config = {{
            mode: "fixed_servers",
            rules: {{
                singleProxy: {{
                    scheme: "{proxy.protocol}",
                    host: "{proxy.host}",
                    port: {proxy.port}
                }},
                bypassList: ["localhost"]
            }}
        }};
        
        chrome.proxy.settings.set({{value: config, scope: "regular"}}, function() {{}});
        
        chrome.webRequest.onAuthRequired.addListener(
            function(details) {{
                return {{
                    authCredentials: {{
                        username: "{proxy.username}",
                        password: "{proxy.password}"
                    }}
                }};
            }},
            {{urls: ["<all_urls>"]}},
            ['blocking']
        );
        """
        
        with open(os.path.join(ext_dir, 'manifest.json'), 'w') as f:
            json.dump(manifest, f)
        
        with open(os.path.join(ext_dir, 'background.js'), 'w') as f:
            f.write(background_js)
        
        return ext_dir
    
    def close(self):
        """Close the browser instance."""
        if self.driver:
            try:
                self.driver.quit()
                logger.debug("Driver closed")
            except Exception as e:
                logger.warning(f"Error closing driver: {e}")
            finally:
                self.driver = None
    
    def mark_proxy_failed(self):
        """Mark current proxy as failed."""
        if self.current_proxy:
            self.proxy_manager.mark_failed(self.current_proxy)
    
    def mark_proxy_success(self):
        """Mark current proxy as successful."""
        if self.current_proxy:
            self.proxy_manager.mark_success(self.current_proxy)


def create_stealth_driver(use_proxy: bool = True, headless: bool = None) -> tuple:
    """
    Convenience function to create a stealth driver.
    
    Returns:
        Tuple of (driver, stealth_driver_instance)
    """
    stealth = StealthDriver()
    driver = stealth.create(use_proxy=use_proxy, headless=headless)
    return driver, stealth
