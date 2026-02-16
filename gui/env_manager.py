"""
Environment Configuration Manager
Handles reading, writing and validating .env credentials
"""

import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple


class EnvManager:
    """Manages .env file operations for YouTube View Bot."""
    
    # Define all credential fields with their categories
    CREDENTIAL_FIELDS = {
        'webshare': {
            'label': 'Webshare.io',
            'icon': '🌐',
            'fields': [
                ('WEBSHARE_API_KEY', 'API Key', 'Your Webshare API key', True),
                ('WEBSHARE_USERNAME', 'Username', 'Webshare username', False),
                ('WEBSHARE_PASSWORD', 'Password', 'Webshare password', False),
                ('WEBSHARE_DOWNLOAD_URL', 'Download URL', 'Proxy list download URL', False),
            ]
        },
        'brightdata': {
            'label': 'BrightData',
            'icon': '💡',
            'fields': [
                ('BRIGHTDATA_USERNAME', 'Username', 'Zone username (e.g., brd-customer-xxx-zone-xxx)', True),
                ('BRIGHTDATA_PASSWORD', 'Password', 'Zone password', True),
                ('BRIGHTDATA_HOST', 'Host', 'Proxy host (default: brd.superproxy.io)', False),
                ('BRIGHTDATA_PORT', 'Port', 'Proxy port (default: 22225)', False),
            ]
        },
        'smartproxy': {
            'label': 'SmartProxy',
            'icon': '🚀',
            'fields': [
                ('SMARTPROXY_USERNAME', 'Username', 'SmartProxy username', True),
                ('SMARTPROXY_PASSWORD', 'Password', 'SmartProxy password', True),
                ('SMARTPROXY_HOST', 'Host', 'Proxy host (default: gate.smartproxy.com)', False),
                ('SMARTPROXY_PORT', 'Port', 'Proxy port (default: 7000)', False),
                ('SMARTPROXY_SCRAPER_API_KEY', 'Scraper API Key', 'For advanced scraping features', False),
            ]
        }
    }
    
    # Bot settings with defaults
    BOT_SETTINGS = {
        'HEADLESS_MODE': ('false', 'Run browser in background'),
        'DURATION_VARIANCE_PERCENT': ('20', 'Watch duration variance %'),
        'DELAY_BETWEEN_INSTANCES': ('5', 'Delay between views (seconds)'),
        'ENABLE_HUMANIZATION': ('true', 'Enable human-like behavior'),
        'ENABLE_REFERRER_SPOOFING': ('true', 'Simulate traffic sources'),
        'ENABLE_UA_ROTATION': ('true', 'Rotate user agents'),
        'ENABLE_FINGERPRINT_SPOOFING': ('true', 'Spoof browser fingerprint'),
        'ENABLE_SMART_WAITING': ('true', 'Wait for video to load'),
        'ENABLE_KEYWORD_SEARCH': ('false', 'Simulate YouTube search'),
        'KEYWORD_SEARCH_CHANCE': ('50', 'Chance of keyword search %'),
        'USE_REMOTE_BROWSER': ('false', 'Use BrightData remote browser'),
        'ENABLE_GRAY_HAT_BOOST': ('false', 'Enable experimental gray hat boost'),
        'ENABLE_SESSION_WARMUP': ('true', 'Warm up sessions before viewing'),
        'ENABLE_ENGAGEMENT': ('true', 'Perform likes/subs/comments'),
        'ENABLE_SESSION_PERSISTENCE': ('true', 'Save/load browser sessions'),
        # Engagement settings
        'ENGAGEMENT_LIKE_CHANCE': ('30', 'Like chance percent'),
        'ENGAGEMENT_SUBSCRIBE_CHANCE': ('10', 'Subscribe chance percent'),
        'ENGAGEMENT_COMMENT_CHANCE': ('5', 'Comment chance percent'),
        # Warm-up settings
        'ENABLE_WARMUP': ('true', 'Watch random videos before target'),
        'WARMUP_VIDEO_COUNT': ('2', 'Number of warm-up videos'),
        'WARMUP_BROWSE_HOME': ('true', 'Browse YouTube home before watching'),
        # Geographic targeting
        'ENABLE_GEO_TARGETING': ('false', 'Enable geographic proxy filtering'),
        'GEO_PRESET': ('us_focused', 'Geographic preset'),
        'TARGET_COUNTRIES': ('US,CA,GB', 'Target countries'),
        # Parallel execution
        'MAX_CONCURRENT_VIEWS': ('3', 'Max parallel browsers'),
        'STAGGER_START_MIN': ('5', 'Min stagger delay seconds'),
        'STAGGER_START_MAX': ('15', 'Max stagger delay seconds'),
        # View scheduling
        'MIN_VIEWS_PER_HOUR': ('5', 'Min views per hour'),
        'MAX_VIEWS_PER_HOUR': ('30', 'Max views per hour'),
        'SCHEDULE_PATTERN': ('natural', 'View distribution pattern'),
        # Session persistence
        'RETURNING_USER_CHANCE': ('40', 'Returning user chance percent'),
    }
    
    def __init__(self, env_path: Optional[str] = None):
        """Initialize with path to .env file."""
        if env_path:
            self.env_path = Path(env_path)
        else:
            # Default to project root
            self.env_path = Path(__file__).parent.parent / '.env'
        
        self.env_example_path = self.env_path.parent / '.env.example'
        self._cache: Dict[str, str] = {}
        self._load_env()
    
    def _load_env(self):
        """Load current .env values into cache."""
        self._cache = {}
        if self.env_path.exists():
            with open(self.env_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, _, value = line.partition('=')
                        self._cache[key.strip()] = value.strip()
    
    def get(self, key: str, default: str = '') -> str:
        """Get environment variable value."""
        return self._cache.get(key, os.getenv(key, default))
    
    def set(self, key: str, value: str):
        """Set environment variable in cache."""
        self._cache[key] = value
    
    def save(self) -> bool:
        """Save cached values to .env file."""
        try:
            # Read existing file to preserve comments and structure
            existing_lines = []
            if self.env_path.exists():
                with open(self.env_path, 'r', encoding='utf-8') as f:
                    existing_lines = f.readlines()
            
            # Track which keys we've updated
            updated_keys = set()
            new_lines = []
            
            for line in existing_lines:
                stripped = line.strip()
                if stripped and not stripped.startswith('#') and '=' in stripped:
                    key = stripped.split('=')[0].strip()
                    if key in self._cache:
                        new_lines.append(f"{key}={self._cache[key]}\n")
                        updated_keys.add(key)
                    else:
                        new_lines.append(line)
                else:
                    new_lines.append(line)
            
            # Add any new keys that weren't in the original file
            for key, value in self._cache.items():
                if key not in updated_keys:
                    new_lines.append(f"{key}={value}\n")
            
            # Write to file
            with open(self.env_path, 'w', encoding='utf-8') as f:
                f.writelines(new_lines)
            
            return True
        except Exception as e:
            print(f"Error saving .env: {e}")
            return False
    
    def get_provider_status(self, provider: str) -> Tuple[bool, List[str]]:
        """
        Check if a provider has required credentials configured.
        Returns (is_configured, missing_fields)
        """
        if provider not in self.CREDENTIAL_FIELDS:
            return False, []
        
        missing = []
        provider_info = self.CREDENTIAL_FIELDS[provider]
        
        for field_key, field_label, _, is_required in provider_info['fields']:
            if is_required and not self.get(field_key):
                missing.append(field_label)
        
        return len(missing) == 0, missing
    
    def get_configured_providers(self) -> List[str]:
        """Get list of providers that are fully configured."""
        configured = []
        for provider in self.CREDENTIAL_FIELDS:
            is_ready, _ = self.get_provider_status(provider)
            if is_ready:
                configured.append(provider)
        return configured
    
    def has_any_proxy_configured(self) -> bool:
        """Check if at least one proxy provider is configured."""
        return len(self.get_configured_providers()) > 0
    
    def has_local_proxy_file(self) -> bool:
        """Check if local proxy file exists and has content."""
        proxy_path = self.get('PROXY_LIST_PATH', './proxies.txt')
        full_path = self.env_path.parent / proxy_path
        if full_path.exists():
            with open(full_path, 'r') as f:
                content = f.read().strip()
                return len(content) > 0
        return False
    
    def get_active_providers(self) -> List[str]:
        """Get list of active proxy providers from config."""
        providers = self.get('PROXY_PROVIDER', 'file')
        return [p.strip() for p in providers.split(',') if p.strip()]
    
    def set_active_providers(self, providers: List[str]):
        """Set active proxy providers."""
        self.set('PROXY_PROVIDER', ','.join(providers))
    
    def env_exists(self) -> bool:
        """Check if .env file exists."""
        return self.env_path.exists()
    
    def create_from_example(self) -> bool:
        """Create .env from .env.example if it doesn't exist."""
        if not self.env_exists() and self.env_example_path.exists():
            try:
                import shutil
                shutil.copy(self.env_example_path, self.env_path)
                self._load_env()
                return True
            except Exception as e:
                print(f"Error creating .env: {e}")
                return False
        return self.env_exists()
