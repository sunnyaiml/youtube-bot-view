"""
Proxy Manager - Handles proxy rotation and selection.
"""

import random
from typing import Optional, List, Dict
from dataclasses import dataclass

from ..config import config
from ..utils.logger import get_logger

logger = get_logger('proxy_manager')


@dataclass
class Proxy:
    """Represents a proxy server."""
    host: str
    port: int
    username: Optional[str] = None
    password: Optional[str] = None
    protocol: str = 'http'
    provider: str = 'unknown'
    
    @property
    def url(self) -> str:
        """Get proxy URL for Selenium."""
        if self.username and self.password:
            return f"{self.protocol}://{self.username}:{self.password}@{self.host}:{self.port}"
        return f"{self.protocol}://{self.host}:{self.port}"
    
    @property
    def chrome_proxy_string(self) -> str:
        """Get proxy string for Chrome options."""
        return f"{self.host}:{self.port}"
    
    def __str__(self) -> str:
        return f"{self.host}:{self.port}"


class ProxyManager:
    """
    Manages a pool of proxies with rotation capabilities.
    
    Supports multiple proxy sources:
    - Local file (proxies.txt)
    - Webshare.io API
    - BrightData (Luminati)
    - SmartProxy
    """
    
    def get_proxy_count(self) -> int:
        """Get the total number of proxies currently loaded."""
        return len(self.proxies)

    def __init__(self):
        self.proxies: List[Proxy] = []
        self.manual_proxies: List[Proxy] = []
        self.current_index: int = 0
        self.failed_proxies: set = set()
        self._load_proxies()
    
    def add_proxies(self, proxy_list: List[str], provider: str = 'manual'):
        """Add proxies manually from a list of strings."""
        count = 0
        for line in proxy_list:
            proxy = self._parse_proxy_line(line)
            if proxy:
                proxy.provider = provider
                # Check for duplicates
                if not any(p.host == proxy.host and p.port == proxy.port for p in self.proxies):
                    self.proxies.append(proxy)
                    self.manual_proxies.append(proxy)
                    count += 1
        logger.info(f"Added {count} manual proxies")
        return count

    def clear_proxies(self, provider: str = None):
        """Clear proxies, optionally filtered by provider."""
        if provider:
            self.proxies = [p for p in self.proxies if p.provider != provider]
            if provider == 'manual':
                self.manual_proxies = []
        else:
            self.proxies = []
            self.manual_proxies = []
        logger.info(f"Cleared proxies (provider={provider})")
    
    def _load_proxies(self):
        """Load proxies from all configured providers with fallback."""
        providers = config.PROXY_PROVIDERS
        if not providers:
            logger.warning("⚠️ No proxy providers configured. Running without proxies.")
            return

        provider_status = {}  # Track success/failure for each provider
        
        for provider in providers:
            provider = provider.lower()
            logger.info(f"🔄 Loading proxies from provider: {provider.upper()}")
            
            initial_count = len(self.proxies)
            
            try:
                if provider == 'file':
                    self._load_from_file()
                elif provider == 'webshare':
                    self._load_from_webshare()
                elif provider == 'brightdata':
                    self._configure_brightdata()
                elif provider == 'smartproxy':
                    self._configure_smartproxy()
                else:
                    logger.warning(f"⚠️ Unknown proxy provider: {provider}")
                    provider_status[provider] = ('unknown', 0)
                    continue
                
                added = len(self.proxies) - initial_count
                if added > 0:
                    logger.info(f"✅ {provider.upper()}: Successfully loaded {added} proxies")
                    provider_status[provider] = ('success', added)
                else:
                    logger.warning(f"⚠️ {provider.upper()}: No proxies loaded (check credentials/config)")
                    provider_status[provider] = ('empty', 0)
            except Exception as e:
                logger.error(f"❌ {provider.upper()}: Failed to load - {e}")
                provider_status[provider] = ('failed', 0)
        
        # Summary
        logger.info("=" * 50)
        logger.info("📊 PROXY PROVIDERS SUMMARY:")
        for provider, (status, count) in provider_status.items():
            if status == 'success':
                logger.info(f"   ✅ {provider.upper()}: {count} proxies ready")
            elif status == 'empty':
                logger.warning(f"   ⚠️ {provider.upper()}: No proxies (config issue?)")
            elif status == 'failed':
                logger.error(f"   ❌ {provider.upper()}: Failed to connect")
            else:
                logger.warning(f"   ❓ {provider.upper()}: Unknown provider")
        
        if self.proxies:
            # Identify the primary provider (first one with proxies)
            primary_provider = self.proxies[0].provider if self.proxies else 'none'
            logger.info(f"🎯 Primary proxy provider: {primary_provider.upper()}")
            logger.info(f"📦 Total proxies available: {len(self.proxies)}")
        else:
            logger.error("❌ No proxies loaded from any provider! Views will run without proxy.")
        logger.info("=" * 50)
    
    def _load_from_file(self):
        """Load proxies from local text file."""
        try:
            with open(config.PROXY_LIST_PATH, 'r') as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith('#'):
                        continue
                    
                    proxy = self._parse_proxy_line(line)
                    if proxy:
                        self.proxies.append(proxy)
            
            logger.info(f"Loaded {len(self.proxies)} proxies from file")
        except FileNotFoundError:
            logger.warning(f"Proxy file not found: {config.PROXY_LIST_PATH}")
        except Exception as e:
            logger.error(f"Error loading proxies from file: {e}")
    
    def _parse_proxy_line(self, line: str) -> Optional[Proxy]:
        """
        Parse a proxy line in various formats:
        - ip:port
        - ip:port:username:password
        - username:password@ip:port
        - protocol://ip:port
        """
        try:
            # Handle protocol prefix
            protocol = 'http'
            if '://' in line:
                protocol, line = line.split('://', 1)
            
            # Handle user:pass@host:port format
            if '@' in line:
                auth, hostport = line.rsplit('@', 1)
                username, password = auth.split(':', 1)
                host, port = hostport.rsplit(':', 1)
                return Proxy(host, int(port), username, password, protocol)
            
            parts = line.split(':')
            if len(parts) == 2:
                # ip:port
                return Proxy(parts[0], int(parts[1]), protocol=protocol, provider='file')
            elif len(parts) == 4:
                # ip:port:username:password
                return Proxy(parts[0], int(parts[1]), parts[2], parts[3], protocol, provider='file')
            else:
                logger.warning(f"Invalid proxy format: {line}")
                return None
                
        except Exception as e:
            logger.warning(f"Failed to parse proxy line '{line}': {e}")
            return None
    
    def _load_from_webshare(self):
        """Load proxies from Webshare.io (API or Download URL)."""
        import requests
        
        # Priority 1: Download URL (Preferred/Simpler)
        if config.WEBSHARE_DOWNLOAD_URL:
            try:
                logger.info("Fetching proxies from Webshare Download URL...")
                response = requests.get(config.WEBSHARE_DOWNLOAD_URL, timeout=10)
                response.raise_for_status()
                
                # Parse text format (ip:port:user:pass or similar)
                count = 0
                for line in response.text.splitlines():
                    line = line.strip()
                    if not line: 
                        continue
                    
                    # Webshare export format usually matches 
                    proxy = self._parse_proxy_line(line)
                    if proxy:
                        proxy.provider = 'webshare'
                        self.proxies.append(proxy)
                        count += 1
                
                logger.info(f"Loaded {count} proxies from Webshare URL")
                return
            except requests.exceptions.HTTPError as e:
                logger.warning(f"Webshare URL returned error (will try API or skip): {e}")
                # Don't return, fallthrough to API method
            except requests.exceptions.Timeout:
                logger.warning("Webshare URL timeout - skipping")
            except Exception as e:
                logger.warning(f"Failed to download proxies from Webshare URL: {e}")

        # Priority 2: API Key
        api_key = config.WEBSHARE_API_KEY
        if not api_key:
            logger.error("Webshare configuration missing (No Download URL or API Key)")
            return
        
        try:
            logger.info("Fetching proxies from Webshare API...")
            response = requests.get(
                "https://proxy.webshare.io/api/v2/proxy/list/",
                headers={"Authorization": f"Token {api_key}"},
                params={"mode": "direct", "page": 1, "page_size": 100} # Added mode param
            )
            response.raise_for_status()
            
            data = response.json()
            for proxy_data in data.get('results', []):
                proxy = Proxy(
                    host=proxy_data['proxy_address'],
                    port=proxy_data['port'],
                    username=proxy_data.get('username'),
                    password=proxy_data.get('password'),
                    provider='webshare'
                )
                self.proxies.append(proxy)
            
            logger.info(f"Loaded {len(self.proxies)} proxies from Webshare API")
        except Exception as e:
            logger.error(f"Failed to load proxies from Webshare API: {e}")
    
    def _configure_brightdata(self):
        """Configure BrightData rotating proxy."""
        # BrightData uses a single endpoint that rotates automatically
        if config.BRIGHTDATA_USERNAME and config.BRIGHTDATA_PASSWORD:
            proxy = Proxy(
                host=config.BRIGHTDATA_HOST,
                port=config.BRIGHTDATA_PORT,
                username=config.BRIGHTDATA_USERNAME,
                password=config.BRIGHTDATA_PASSWORD,
                provider='brightdata'
            )
            self.proxies.append(proxy)
            logger.info("Configured BrightData rotating proxy")
        else:
            logger.error("BrightData credentials not configured")
    
    def _configure_smartproxy(self):
        """Configure SmartProxy rotating proxy."""
        if config.SMARTPROXY_USERNAME and config.SMARTPROXY_PASSWORD:
            proxy = Proxy(
                host=config.SMARTPROXY_HOST,
                port=config.SMARTPROXY_PORT,
                username=config.SMARTPROXY_USERNAME,
                password=config.SMARTPROXY_PASSWORD,
                provider='smartproxy'
            )
            self.proxies.append(proxy)
            logger.info("Configured SmartProxy rotating proxy")
        else:
            logger.error("SmartProxy credentials not configured")
    
    def get_next(self) -> Optional[Proxy]:
        """Get next proxy in rotation (round-robin)."""
        if not self.proxies:
            return None
        
        # Skip failed proxies
        attempts = 0
        while attempts < len(self.proxies):
            proxy = self.proxies[self.current_index]
            self.current_index = (self.current_index + 1) % len(self.proxies)
            
            if str(proxy) not in self.failed_proxies:
                logger.debug(f"Using proxy: {proxy}")
                return proxy
            
            attempts += 1
        
        # All proxies failed, reset and try again
        logger.warning("All proxies marked as failed. Resetting failed list.")
        self.failed_proxies.clear()
        return self.proxies[0] if self.proxies else None
    
    def get_random(self) -> Optional[Proxy]:
        """Get a random proxy from the pool."""
        available = [p for p in self.proxies if str(p) not in self.failed_proxies]
        if not available:
            self.failed_proxies.clear()
            available = self.proxies
        
        return random.choice(available) if available else None
    
    def mark_failed(self, proxy: Proxy):
        """Mark a proxy as failed."""
        self.failed_proxies.add(str(proxy))
        logger.warning(f"Marked proxy as failed: {proxy}")
    
    def mark_success(self, proxy: Proxy):
        """Mark a proxy as successful (remove from failed list)."""
        self.failed_proxies.discard(str(proxy))
    
    @property
    def available_count(self) -> int:
        """Get count of available (non-failed) proxies."""
        return len(self.proxies) - len(self.failed_proxies)
    
    @property
    def total_count(self) -> int:
        """Get total proxy count."""
        return len(self.proxies)
