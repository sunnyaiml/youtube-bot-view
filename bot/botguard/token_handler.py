"""
BotGuard Token Handler — Monitors attestation token flow.

BotGuard generates encrypted attestation tokens using ARX cipher cryptography.
These tokens are sent with YouTube API requests (view counts, engagement).
We don't forge tokens — we ensure the environment is set up so BotGuard
generates valid tokens naturally.
"""

import time
from typing import Optional, Dict, Any
from ..utils.logger import get_logger

logger = get_logger('botguard.token_handler')


class TokenHandler:
    """
    Monitors and validates BotGuard token generation.
    
    Strategy: Instead of trying to forge tokens (impossible due to ARX cipher),
    we ensure our browser environment passes all BotGuard checks so that
    valid tokens are generated naturally.
    """

    def __init__(self):
        self._last_token_check = 0
        self._token_generation_count = 0

    def get_monitor_script(self) -> str:
        """
        Inject a script that monitors BotGuard token generation.
        This helps us verify tokens are being generated (not blocked).
        """
        return """
        (function() {
            window.__botguard_monitor = {
                tokensSeen: 0,
                lastTokenTime: 0,
                errors: []
            };

            // Monitor XHR for attestation-related requests
            const _originalSend = XMLHttpRequest.prototype.send;
            XMLHttpRequest.prototype.send = function(body) {
                if (this._url && (
                    this._url.includes('/youtubei/') ||
                    this._url.includes('/api/stats/')
                )) {
                    // These requests typically carry BotGuard tokens
                    window.__botguard_monitor.tokensSeen++;
                    window.__botguard_monitor.lastTokenTime = Date.now();
                }
                return _originalSend.apply(this, arguments);
            };
        })();
        """

    def check_token_health(self, driver) -> Dict[str, Any]:
        """
        Check if BotGuard tokens are being generated properly.
        Returns health status dict.
        """
        try:
            monitor = driver.execute_script("""
                return window.__botguard_monitor || {tokensSeen: -1, lastTokenTime: 0};
            """)

            tokens_seen = monitor.get('tokensSeen', -1)
            last_token_time = monitor.get('lastTokenTime', 0)
            errors = monitor.get('errors', [])

            health = {
                'tokens_generated': tokens_seen > 0,
                'tokens_count': tokens_seen,
                'last_token_age_seconds': (time.time() * 1000 - last_token_time) / 1000 if last_token_time > 0 else -1,
                'errors': errors,
                'status': 'healthy' if tokens_seen > 0 else 'no_tokens'
            }

            if tokens_seen > 0:
                logger.debug("BotGuard tokens flowing: %d generated", tokens_seen)
            elif tokens_seen == 0:
                logger.warning("No BotGuard tokens generated yet")
            else:
                logger.debug("Token monitor not initialized")

            return health

        except Exception as e:
            logger.error("Failed to check token health: %s", e)
            return {
                'tokens_generated': False,
                'tokens_count': 0,
                'errors': [str(e)],
                'status': 'error'
            }

    def wait_for_token_generation(self, driver, timeout: int = 30) -> bool:
        """
        Wait until at least one BotGuard token has been generated.
        Returns True if token was generated within timeout.
        """
        start = time.time()
        while time.time() - start < timeout:
            health = self.check_token_health(driver)
            if health['tokens_generated']:
                logger.info("BotGuard token generated after %.1fs",
                           time.time() - start)
                return True
            time.sleep(2)

        logger.warning("No BotGuard token generated within %ds", timeout)
        return False
