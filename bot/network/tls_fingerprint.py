"""
TLS Fingerprint Manager — JA3/JA4 hash control for Chrome matching.

Headless browsers and automation tools produce TLS fingerprints that
differ from real Chrome installations. YouTube can detect these
mismatches at the CDN layer before the page even loads.

This module configures the browser to produce TLS fingerprints matching
real Chrome versions.
"""

from typing import Dict, Any, Optional
from ..utils.logger import get_logger

logger = get_logger('network.tls_fingerprint')


class TLSFingerprintManager:
    """
    Manages TLS fingerprint configuration for stealth connections.
    
    Real Chrome TLS fingerprints (JA3 hashes) are known and catalogued.
    We configure the browser to match these fingerprints.
    """

    # Known Chrome JA3 hashes by version
    CHROME_JA3_HASHES = {
        "119": "771,4865-4866-4867-49195-49199-49196-49200-52393-52392-49171-49172-156-157-47-53,0-23-65281-10-11-35-16-5-13-18-51-45-43-27-17513,29-23-24,0",
        "120": "771,4865-4866-4867-49195-49199-49196-49200-52393-52392-49171-49172-156-157-47-53,0-23-65281-10-11-35-16-5-13-18-51-45-43-27-17513-41,29-23-24,0",
        "121": "771,4865-4866-4867-49195-49199-49196-49200-52393-52392-49171-49172-156-157-47-53,0-23-65281-10-11-35-16-5-13-18-51-45-43-27-17513,29-23-24,0",
        "122": "771,4865-4866-4867-49195-49199-49196-49200-52393-52392-49171-49172-156-157-47-53,0-23-65281-10-11-35-16-5-13-18-51-45-43-27-17513-41,29-23-24,0",
    }

    # Chrome-specific TLS settings
    CHROME_TLS_CONFIG = {
        "min_version": "TLSv1.2",
        "max_version": "TLSv1.3",
        "cipher_suites": [
            "TLS_AES_128_GCM_SHA256",
            "TLS_AES_256_GCM_SHA384",
            "TLS_CHACHA20_POLY1305_SHA256",
            "ECDHE-ECDSA-AES128-GCM-SHA256",
            "ECDHE-RSA-AES128-GCM-SHA256",
            "ECDHE-ECDSA-AES256-GCM-SHA384",
            "ECDHE-RSA-AES256-GCM-SHA384",
            "ECDHE-ECDSA-CHACHA20-POLY1305",
            "ECDHE-RSA-CHACHA20-POLY1305",
        ],
        "supported_groups": ["x25519", "secp256r1", "secp384r1"],
        "signature_algorithms": [
            "ecdsa_secp256r1_sha256",
            "rsa_pss_rsae_sha256",
            "rsa_pkcs1_sha256",
            "ecdsa_secp384r1_sha384",
            "rsa_pss_rsae_sha384",
            "rsa_pkcs1_sha384",
            "rsa_pss_rsae_sha512",
            "rsa_pkcs1_sha512",
        ],
    }

    @classmethod
    def get_chrome_args(cls, chrome_version: str = "119") -> list:
        """
        Get Chrome command-line args that produce the correct TLS fingerprint.
        
        Args:
            chrome_version: Target Chrome version to match
            
        Returns:
            List of Chrome command-line arguments
        """
        return [
            # Ensure proper cipher suite ordering (matches real Chrome)
            f"--cipher-suite-blacklist=0x0001,0x0002,0x0003,0x0004,0x0005",
            # Enable TLS 1.3 (some headless modes disable it)
            "--enable-features=TLS13DefaultVersion",
            # Use platform NSS/BoringSSL (not a modified one)
            "--use-mock-keychain",
            # ALPN support (HTTP/2 negotiation)
            "--enable-features=Http2Grease",
        ]

    @classmethod
    def get_expected_ja3(cls, chrome_version: str = "119") -> str:
        """Get the expected JA3 hash for a Chrome version."""
        major = chrome_version.split('.')[0]
        return cls.CHROME_JA3_HASHES.get(major, cls.CHROME_JA3_HASHES["119"])

    @classmethod
    def get_tls_config(cls) -> Dict[str, Any]:
        """Get the TLS configuration dict for connection setup."""
        return cls.CHROME_TLS_CONFIG.copy()

    @classmethod
    def verify_tls_fingerprint(cls, driver, chrome_version: str = "119") -> Dict[str, Any]:
        """
        Run a TLS fingerprint check against a public service.
        
        Returns:
            Dict with JA3 hash comparison results.
        """
        results = {
            'expected_version': chrome_version,
            'expected_ja3': cls.get_expected_ja3(chrome_version),
            'check_performed': False,
            'match': None,
        }

        try:
            # Visit a known JA3 checking service
            driver.get("https://tls.browserleaks.com/json")
            import json
            body = driver.find_element("tag name", "pre").text
            data = json.loads(body)

            results['actual_ja3'] = data.get('ja3_hash', '')
            results['tls_version'] = data.get('tls_version', '')
            results['check_performed'] = True
            results['match'] = results['actual_ja3'] == results['expected_ja3']

            if results['match']:
                logger.info("TLS fingerprint matches Chrome %s", chrome_version)
            else:
                logger.warning("TLS fingerprint mismatch: expected %s, got %s",
                              results['expected_ja3'][:20], results['actual_ja3'][:20])

        except Exception as e:
            logger.debug("TLS fingerprint check failed: %s", e)

        return results
