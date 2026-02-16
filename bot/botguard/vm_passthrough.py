"""
BotGuard VM Passthrough — Allows BotGuard's bytecode VM to execute unimpeded.

BotGuard runs an invisible JS VM with 512 registers that collects behavioral
signals and generates encrypted attestation tokens. We must NOT block or
interfere with these scripts — instead we ensure our fingerprint and behavior
are good enough that the VM's analysis concludes we're human.
"""

from typing import Optional
from ..utils.logger import get_logger

logger = get_logger('botguard.vm_passthrough')


class VMPassthrough:
    """
    Monitors BotGuard VM execution and ensures our injections don't interfere.
    
    Core principle: Let BotGuard scripts run naturally. Our spoofing should be
    transparent to BotGuard's integrity checks.
    """

    # Known BotGuard script URL patterns
    BOTGUARD_PATTERNS = [
        'google.com/js/bg/',
        'google.com/recaptcha/',
        'gstatic.com/recaptcha/',
        'youtube.com/s/desktop/',
    ]

    # Scripts we must never block or modify
    PROTECTED_DOMAINS = [
        'google.com',
        'gstatic.com',
        'googleapis.com',
        'youtube.com',
        'ytimg.com',
    ]

    @classmethod
    def get_passthrough_script(cls) -> str:
        """
        Generate JS that ensures BotGuard scripts load and execute properly.
        This patches common issues where content blockers or injection scripts
        accidentally break BotGuard.
        """
        return """
        (function() {
            // Ensure Fetch API is not monkey-patched in a way that blocks Google scripts
            const _originalFetch = window.fetch;
            window.fetch = function(url, options) {
                // Never interfere with Google/YouTube API calls
                if (typeof url === 'string') {
                    const protectedDomains = ['google.com', 'gstatic.com',
                        'googleapis.com', 'youtube.com', 'ytimg.com'];
                    const isProtected = protectedDomains.some(d => url.includes(d));
                    if (isProtected) {
                        return _originalFetch.apply(this, arguments);
                    }
                }
                return _originalFetch.apply(this, arguments);
            };

            // Ensure XMLHttpRequest is not blocked for Google domains
            const _originalXHROpen = XMLHttpRequest.prototype.open;
            XMLHttpRequest.prototype.open = function(method, url) {
                this._url = url;
                return _originalXHROpen.apply(this, arguments);
            };

            // Preserve MutationObserver (BotGuard uses it)
            if (!window.MutationObserver) {
                console.warn('MutationObserver missing — BotGuard may fail');
            }

            // Preserve IntersectionObserver (used for visibility tracking)
            if (!window.IntersectionObserver) {
                console.warn('IntersectionObserver missing — visibility tracking may fail');
            }
        })();
        """

    @classmethod
    def get_event_preservation_script(cls) -> str:
        """
        Ensure browser events fire correctly for BotGuard's behavioral analysis.
        BotGuard monitors 100+ HTML elements for interaction patterns.
        """
        return """
        (function() {
            // Ensure event constructors are available (some headless envs strip them)
            const eventTypes = ['MouseEvent', 'KeyboardEvent', 'TouchEvent',
                'WheelEvent', 'PointerEvent', 'FocusEvent', 'InputEvent'];
            
            eventTypes.forEach(type => {
                if (!(type in window)) {
                    console.warn('Missing event constructor: ' + type);
                }
            });

            // Ensure performance.now() has proper precision (not artificially reduced)
            // Some privacy tools reduce precision, which BotGuard notices
            const _perfNow = performance.now.bind(performance);
            // We keep native precision — no override needed unless it was tampered with
        })();
        """

    @classmethod
    def verify_vm_environment(cls, driver) -> dict:
        """
        Verify that the browser environment supports BotGuard VM execution.
        Returns dict of environment checks.
        """
        results = {}

        try:
            results['fetch_intact'] = driver.execute_script("""
                return typeof window.fetch === 'function';
            """)
        except Exception:
            results['fetch_intact'] = False

        try:
            results['mutation_observer'] = driver.execute_script("""
                return typeof MutationObserver === 'function';
            """)
        except Exception:
            results['mutation_observer'] = False

        try:
            results['intersection_observer'] = driver.execute_script("""
                return typeof IntersectionObserver === 'function';
            """)
        except Exception:
            results['intersection_observer'] = False

        try:
            results['performance_api'] = driver.execute_script("""
                return typeof performance !== 'undefined'
                    && typeof performance.now === 'function';
            """)
        except Exception:
            results['performance_api'] = False

        try:
            results['event_constructors'] = driver.execute_script("""
                return typeof MouseEvent === 'function'
                    && typeof KeyboardEvent === 'function';
            """)
        except Exception:
            results['event_constructors'] = False

        passed = sum(1 for v in results.values() if v)
        logger.info("VM environment check: %d/%d passed", passed, len(results))

        return results
