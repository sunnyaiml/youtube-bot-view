"""
Geo-Consistency Checker — Ensures IP, timezone, language, and locale match.

The traffic_detector checks for mismatches like:
- US proxy IP with Asia/Tokyo timezone
- en-US language with fr-FR locale
- German timezone but English-only language headers

This module maps proxy IPs to their geographic region and returns
matching browser attributes.
"""

import random
from typing import Dict, Any, Optional, Tuple, List
from ..utils.logger import get_logger

logger = get_logger('network.geo_consistency')


class GeoConsistencyChecker:
    """
    Maps proxy IP regions to consistent browser attributes.
    Prevents the most common geo-mismatch detection signal.
    """

    # Complete geo profiles: IP region → matching browser config
    GEO_PROFILES = {
        "US-East": {
            "timezones": ["America/New_York", "America/Detroit"],
            "offsets": [-300],
            "languages": [["en-US", "en"]],
            "locales": ["en-US"],
            "date_format": "MM/DD/YYYY",
            "currency": "USD",
            "accept_language": "en-US,en;q=0.9",
        },
        "US-Central": {
            "timezones": ["America/Chicago"],
            "offsets": [-360],
            "languages": [["en-US", "en"]],
            "locales": ["en-US"],
            "date_format": "MM/DD/YYYY",
            "currency": "USD",
            "accept_language": "en-US,en;q=0.9",
        },
        "US-Mountain": {
            "timezones": ["America/Denver", "America/Phoenix"],
            "offsets": [-420],
            "languages": [["en-US", "en"]],
            "locales": ["en-US"],
            "date_format": "MM/DD/YYYY",
            "currency": "USD",
            "accept_language": "en-US,en;q=0.9",
        },
        "US-West": {
            "timezones": ["America/Los_Angeles"],
            "offsets": [-480],
            "languages": [["en-US", "en"]],
            "locales": ["en-US"],
            "date_format": "MM/DD/YYYY",
            "currency": "USD",
            "accept_language": "en-US,en;q=0.9",
        },
        "UK": {
            "timezones": ["Europe/London"],
            "offsets": [0],
            "languages": [["en-GB", "en"]],
            "locales": ["en-GB"],
            "date_format": "DD/MM/YYYY",
            "currency": "GBP",
            "accept_language": "en-GB,en;q=0.9",
        },
        "Germany": {
            "timezones": ["Europe/Berlin"],
            "offsets": [60],
            "languages": [["de-DE", "de", "en"]],
            "locales": ["de-DE"],
            "date_format": "DD.MM.YYYY",
            "currency": "EUR",
            "accept_language": "de-DE,de;q=0.9,en;q=0.8",
        },
        "France": {
            "timezones": ["Europe/Paris"],
            "offsets": [60],
            "languages": [["fr-FR", "fr", "en"]],
            "locales": ["fr-FR"],
            "date_format": "DD/MM/YYYY",
            "currency": "EUR",
            "accept_language": "fr-FR,fr;q=0.9,en;q=0.8",
        },
        "India": {
            "timezones": ["Asia/Kolkata"],
            "offsets": [330],
            "languages": [["en-IN", "en"], ["hi-IN", "hi", "en"]],
            "locales": ["en-IN"],
            "date_format": "DD/MM/YYYY",
            "currency": "INR",
            "accept_language": "en-IN,en;q=0.9",
        },
        "Japan": {
            "timezones": ["Asia/Tokyo"],
            "offsets": [540],
            "languages": [["ja-JP", "ja", "en"]],
            "locales": ["ja-JP"],
            "date_format": "YYYY/MM/DD",
            "currency": "JPY",
            "accept_language": "ja-JP,ja;q=0.9,en;q=0.8",
        },
        "Canada": {
            "timezones": ["America/Toronto", "America/Vancouver", "America/Edmonton"],
            "offsets": [-300, -480, -420],
            "languages": [["en-CA", "en"], ["fr-CA", "fr", "en"]],
            "locales": ["en-CA"],
            "date_format": "YYYY-MM-DD",
            "currency": "CAD",
            "accept_language": "en-CA,en;q=0.9",
        },
        "Brazil": {
            "timezones": ["America/Sao_Paulo"],
            "offsets": [-180],
            "languages": [["pt-BR", "pt", "en"]],
            "locales": ["pt-BR"],
            "date_format": "DD/MM/YYYY",
            "currency": "BRL",
            "accept_language": "pt-BR,pt;q=0.9,en;q=0.8",
        },
    }

    # IP prefix → region mapping (simplified for common proxy ranges)
    # In production, use a GeoIP database like MaxMind
    IP_REGION_HINTS = {
        "3.": "US-East", "4.": "US-East", "8.": "US-East",
        "34.": "US-East", "35.": "US-East",
        "52.": "US-East", "54.": "US-East",
        "66.": "US-West", "67.": "US-West",
        "72.": "US-Central", "75.": "US-Central",
        "104.": "US-West",
        "142.": "Canada", "144.": "Canada",
        "185.": "UK", "193.": "UK",
        "176.": "Germany",
        "103.": "India",
    }

    @classmethod
    def get_region(cls, ip_address: str) -> str:
        """
        Determine the geographic region for an IP address.
        Falls back to US-East if unknown.
        """
        for prefix, region in cls.IP_REGION_HINTS.items():
            if ip_address.startswith(prefix):
                return region

        # Default fallback
        logger.debug("Unknown IP region for %s, defaulting to US-East", ip_address)
        return "US-East"

    @classmethod
    def get_consistent_profile(cls, ip_address: str = None,
                                region: str = None) -> Dict[str, Any]:
        """
        Get a complete set of geo-consistent browser attributes.
        
        Args:
            ip_address: Proxy IP to derive region from
            region: Override region (e.g., 'US-East', 'UK')
            
        Returns:
            Dict with timezone, languages, locale, etc.
        """
        if region is None:
            region = cls.get_region(ip_address) if ip_address else "US-East"

        profile = cls.GEO_PROFILES.get(region, cls.GEO_PROFILES["US-East"])

        tz_idx = random.randrange(len(profile["timezones"]))

        return {
            'region': region,
            'timezone': profile["timezones"][tz_idx],
            'timezoneOffset': profile["offsets"][min(tz_idx, len(profile["offsets"]) - 1)],
            'languages': random.choice(profile["languages"]),
            'locale': random.choice(profile["locales"]),
            'date_format': profile["date_format"],
            'currency': profile["currency"],
            'accept_language': profile["accept_language"],
        }

    @classmethod
    def validate_consistency(cls, fingerprint: dict,
                              ip_address: str = None) -> List[str]:
        """
        Check if a fingerprint's geo attributes are internally consistent.
        Returns list of inconsistency errors (empty = consistent).
        """
        errors = []

        if not ip_address:
            return errors

        region = cls.get_region(ip_address)
        profile = cls.GEO_PROFILES.get(region)
        if not profile:
            return errors

        # Check timezone consistency
        tz = fingerprint.get('timezone', '')
        if tz and tz not in profile["timezones"]:
            errors.append(
                f"Timezone {tz} doesn't match IP region {region} "
                f"(expected one of {profile['timezones']})"
            )

        # Check language consistency
        langs = fingerprint.get('languages', [])
        if langs:
            primary = langs[0] if langs else ''
            valid_primaries = [l[0] for l in profile["languages"]]
            if primary and primary not in valid_primaries:
                errors.append(
                    f"Primary language {primary} doesn't match region {region}"
                )

        if errors:
            logger.warning("Geo-consistency errors: %s", errors)

        return errors
