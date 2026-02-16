"""Browser automation modules for YouTube View Bot."""

from .driver import create_stealth_driver, StealthDriver
from .fingerprint import FingerprintSpoofer
from .actions import HumanActions
from .consistency_checker import FingerprintConsistencyChecker

__all__ = [
    'create_stealth_driver', 'StealthDriver', 'FingerprintSpoofer',
    'HumanActions', 'FingerprintConsistencyChecker',
]
