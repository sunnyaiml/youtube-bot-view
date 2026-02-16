"""
Geographic IP Targeting - Selects proxies based on target regions.

This module provides:
1. Country/region-based proxy selection
2. Geo-distribution of views
3. Location-weighted traffic patterns
"""

import random
from dataclasses import dataclass
from typing import Optional, List, Dict, Any
from enum import Enum

from ..config import config
from ..utils.logger import get_logger
from ..proxy.manager import ProxyManager, Proxy

logger = get_logger('geo_targeting')


class GeoLocation(Enum):
    """Common geographic regions for targeting."""
    # North America
    US = "United States"
    CA = "Canada"
    MX = "Mexico"
    
    # Europe
    GB = "United Kingdom"
    DE = "Germany"
    FR = "France"
    IT = "Italy"
    ES = "Spain"
    NL = "Netherlands"
    
    # Asia
    IN = "India"
    JP = "Japan"
    KR = "South Korea"
    SG = "Singapore"
    PH = "Philippines"
    ID = "Indonesia"
    
    # Oceania
    AU = "Australia"
    NZ = "New Zealand"
    
    # South America
    BR = "Brazil"
    AR = "Argentina"
    
    # Middle East
    AE = "UAE"
    SA = "Saudi Arabia"


@dataclass
class GeoConfig:
    """Configuration for geographic proxy selection."""
    location: GeoLocation
    weight: int = 1  # Higher weight = more likely to be selected
    
    @property
    def country_code(self) -> str:
        return self.location.name


class GeoTargeting:
    """
    Manages geographic proxy selection and distribution.
    
    Features:
    - Country-based proxy filtering
    - Weighted location distribution
    - Integration with major proxy providers
    """
    
    # BrightData location format
    BRIGHTDATA_LOCATIONS = {
        GeoLocation.US: "us",
        GeoLocation.CA: "ca",
        GeoLocation.GB: "gb",
        GeoLocation.DE: "de",
        GeoLocation.FR: "fr",
        GeoLocation.IN: "in",
        GeoLocation.JP: "jp",
        GeoLocation.AU: "au",
        GeoLocation.BR: "br",
        GeoLocation.ES: "es",
        GeoLocation.IT: "it",
        GeoLocation.NL: "nl",
        GeoLocation.SG: "sg",
    }
    
    # SmartProxy location format
    SMARTPROXY_LOCATIONS = {
        GeoLocation.US: "us",
        GeoLocation.CA: "ca",
        GeoLocation.GB: "gb",
        GeoLocation.DE: "de",
        GeoLocation.FR: "fr",
        GeoLocation.IN: "in",
        GeoLocation.JP: "jp",
        GeoLocation.AU: "au",
        GeoLocation.BR: "br",
    }
    
    def __init__(self, target_locations: List[GeoConfig] = None):
        """
        Initialize geo targeting.
        
        Args:
            target_locations: List of target locations with weights
        """
        self.target_locations = target_locations or []
        self._location_pool: List[GeoLocation] = []
        
        self._build_location_pool()
        
        logger.info(f"Geo targeting initialized with {len(self.target_locations)} locations")
    
    def _build_location_pool(self) -> None:
        """Build weighted location pool for random selection."""
        self._location_pool = []
        
        for geo_config in self.target_locations:
            # Add location multiple times based on weight
            self._location_pool.extend([geo_config.location] * geo_config.weight)
        
        if not self._location_pool:
            # Default to US if no targets specified
            self._location_pool = [GeoLocation.US]
    
    def add_target_location(self, location: GeoLocation, weight: int = 1) -> None:
        """
        Add a target location.
        
        Args:
            location: Geographic location
            weight: Selection weight
        """
        self.target_locations.append(GeoConfig(location=location, weight=weight))
        self._build_location_pool()
        
        logger.info(f"Added target location: {location.value} (weight={weight})")
    
    def set_target_locations(self, locations: List[GeoConfig]) -> None:
        """
        Set all target locations.
        
        Args:
            locations: List of GeoConfig objects
        """
        self.target_locations = locations
        self._build_location_pool()
    
    def get_random_location(self) -> GeoLocation:
        """Get a random location based on weights."""
        return random.choice(self._location_pool)
    
    def get_brightdata_proxy(self, location: GeoLocation = None) -> Optional[Proxy]:
        """
        Get a BrightData proxy for specific location.
        
        Args:
            location: Target location (random if None)
            
        Returns:
            Configured Proxy object
        """
        location = location or self.get_random_location()
        
        if location not in self.BRIGHTDATA_LOCATIONS:
            logger.warning(f"Location {location.value} not supported by BrightData")
            return None
        
        country_code = self.BRIGHTDATA_LOCATIONS[location]
        
        # Construct BrightData proxy with location
        username = config.BRIGHTDATA_USERNAME
        password = config.BRIGHTDATA_PASSWORD
        host = config.BRIGHTDATA_HOST
        port = config.BRIGHTDATA_PORT
        
        if not all([username, password, host]):
            logger.warning("BrightData credentials not configured")
            return None
        
        # Add country to username (BrightData format)
        geo_username = f"{username}-country-{country_code}"
        
        proxy = Proxy(
            host=host,
            port=port,
            username=geo_username,
            password=password,
            protocol='http',
            provider=f'brightdata-{country_code}'
        )
        
        logger.debug(f"Created BrightData proxy for {location.value}")
        return proxy
    
    def get_smartproxy_proxy(self, location: GeoLocation = None) -> Optional[Proxy]:
        """
        Get a SmartProxy proxy for specific location.
        
        Args:
            location: Target location (random if None)
            
        Returns:
            Configured Proxy object
        """
        location = location or self.get_random_location()
        
        if location not in self.SMARTPROXY_LOCATIONS:
            logger.warning(f"Location {location.value} not supported by SmartProxy")
            return None
        
        country_code = self.SMARTPROXY_LOCATIONS[location]
        
        username = config.SMARTPROXY_USERNAME
        password = config.SMARTPROXY_PASSWORD
        host = config.SMARTPROXY_HOST
        port = config.SMARTPROXY_PORT
        
        if not all([username, password, host]):
            logger.warning("SmartProxy credentials not configured")
            return None
        
        # SmartProxy geo format: user-country-XX
        geo_username = f"{username}-country-{country_code}"
        
        proxy = Proxy(
            host=host,
            port=port,
            username=geo_username,
            password=password,
            protocol='http',
            provider=f'smartproxy-{country_code}'
        )
        
        logger.debug(f"Created SmartProxy proxy for {location.value}")
        return proxy
    
    def get_geo_proxy(self, location: GeoLocation = None, 
                      provider: str = None) -> Optional[Proxy]:
        """
        Get a geo-targeted proxy from any available provider.
        
        Args:
            location: Target location (random if None)
            provider: Specific provider ('brightdata', 'smartproxy', or None for auto)
            
        Returns:
            Configured Proxy object
        """
        location = location or self.get_random_location()
        
        if provider == 'brightdata' or (provider is None and 'brightdata' in config.PROXY_PROVIDERS):
            proxy = self.get_brightdata_proxy(location)
            if proxy:
                return proxy
        
        if provider == 'smartproxy' or (provider is None and 'smartproxy' in config.PROXY_PROVIDERS):
            proxy = self.get_smartproxy_proxy(location)
            if proxy:
                return proxy
        
        logger.warning(f"No geo proxy available for {location.value}")
        return None
    
    def get_distribution(self) -> Dict[str, int]:
        """Get current location distribution based on weights."""
        distribution = {}
        
        for geo_config in self.target_locations:
            country = geo_config.location.value
            distribution[country] = geo_config.weight
        
        return distribution
    
    def create_geo_distributed_proxies(self, count: int) -> List[Proxy]:
        """
        Create a list of geo-distributed proxies.
        
        Args:
            count: Number of proxies to create
            
        Returns:
            List of Proxy objects with geographic distribution
        """
        proxies = []
        
        for _ in range(count):
            location = self.get_random_location()
            proxy = self.get_geo_proxy(location)
            
            if proxy:
                proxies.append(proxy)
            else:
                # Fallback to regular proxy if geo not available
                logger.debug(f"Geo proxy unavailable, using regular proxy")
        
        logger.info(f"Created {len(proxies)} geo-distributed proxies")
        return proxies


# Common preset configurations
class GeoPresets:
    """Preset geographic targeting configurations."""
    
    @staticmethod
    def us_focused() -> List[GeoConfig]:
        """US-focused with some international traffic."""
        return [
            GeoConfig(GeoLocation.US, weight=7),
            GeoConfig(GeoLocation.CA, weight=1),
            GeoConfig(GeoLocation.GB, weight=1),
            GeoConfig(GeoLocation.AU, weight=1),
        ]
    
    @staticmethod
    def global_english() -> List[GeoConfig]:
        """Global English-speaking regions."""
        return [
            GeoConfig(GeoLocation.US, weight=4),
            GeoConfig(GeoLocation.GB, weight=2),
            GeoConfig(GeoLocation.CA, weight=2),
            GeoConfig(GeoLocation.AU, weight=1),
            GeoConfig(GeoLocation.IN, weight=1),
        ]
    
    @staticmethod
    def europe_focused() -> List[GeoConfig]:
        """European market focus."""
        return [
            GeoConfig(GeoLocation.GB, weight=3),
            GeoConfig(GeoLocation.DE, weight=3),
            GeoConfig(GeoLocation.FR, weight=2),
            GeoConfig(GeoLocation.ES, weight=1),
            GeoConfig(GeoLocation.IT, weight=1),
        ]
    
    @staticmethod
    def asia_focused() -> List[GeoConfig]:
        """Asian market focus."""
        return [
            GeoConfig(GeoLocation.IN, weight=4),
            GeoConfig(GeoLocation.JP, weight=2),
            GeoConfig(GeoLocation.SG, weight=2),
            GeoConfig(GeoLocation.PH, weight=1),
            GeoConfig(GeoLocation.ID, weight=1),
        ]
    
    @staticmethod
    def worldwide() -> List[GeoConfig]:
        """Worldwide distribution."""
        return [
            GeoConfig(GeoLocation.US, weight=3),
            GeoConfig(GeoLocation.GB, weight=2),
            GeoConfig(GeoLocation.DE, weight=2),
            GeoConfig(GeoLocation.IN, weight=2),
            GeoConfig(GeoLocation.BR, weight=1),
            GeoConfig(GeoLocation.JP, weight=1),
            GeoConfig(GeoLocation.AU, weight=1),
            GeoConfig(GeoLocation.CA, weight=1),
        ]


def create_geo_targeting(preset: str = 'us_focused') -> GeoTargeting:
    """
    Create GeoTargeting with a preset configuration.
    
    Args:
        preset: Preset name ('us_focused', 'global_english', 'europe_focused', 
                'asia_focused', 'worldwide')
                
    Returns:
        Configured GeoTargeting instance
    """
    presets = {
        'us_focused': GeoPresets.us_focused,
        'global_english': GeoPresets.global_english,
        'europe_focused': GeoPresets.europe_focused,
        'asia_focused': GeoPresets.asia_focused,
        'worldwide': GeoPresets.worldwide,
    }
    
    preset_func = presets.get(preset, GeoPresets.us_focused)
    locations = preset_func()
    
    return GeoTargeting(target_locations=locations)
