"""
Retry Handler - Automatic retry with proxy rotation on failure.

This module provides:
1. Configurable retry attempts
2. Automatic proxy switching on failure
3. Exponential backoff
4. Failure pattern detection
"""

import time
import random
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any, Callable, Set
from enum import Enum

from ..config import config
from ..utils.logger import get_logger
from ..proxy.manager import Proxy

logger = get_logger('retry_handler')


class FailureType(Enum):
    """Types of failures that can occur."""
    PROXY_ERROR = "proxy_error"
    TIMEOUT = "timeout"
    VIDEO_NOT_FOUND = "video_not_found"
    CAPTCHA = "captcha"
    RATE_LIMITED = "rate_limited"
    BROWSER_CRASH = "browser_crash"
    NETWORK_ERROR = "network_error"
    PLAYBACK_ERROR = "playback_error"
    UNKNOWN = "unknown"


@dataclass
class RetryConfig:
    """Configuration for retry behavior."""
    max_retries: int = 3
    base_delay: float = 5.0  # Base delay in seconds
    max_delay: float = 60.0  # Maximum delay
    exponential_base: float = 2.0  # Exponential backoff factor
    jitter: bool = True  # Add random jitter to delays
    rotate_proxy_on_fail: bool = True  # Switch proxy on failure
    skip_on_captcha: bool = True  # Skip video if captcha detected
    skip_on_not_found: bool = True  # Skip if video not found


@dataclass
class RetryState:
    """Tracks retry state for a single operation."""
    attempt: int = 0
    failed_proxies: Set[str] = field(default_factory=set)
    last_error: Optional[str] = None
    last_failure_type: Optional[FailureType] = None
    total_delay: float = 0.0
    success: bool = False


class RetryHandler:
    """
    Handles automatic retries with intelligent proxy rotation.
    
    Features:
    - Exponential backoff with jitter
    - Proxy rotation on failure
    - Failure type detection
    - Skip conditions for unrecoverable errors
    """
    
    # Error patterns for failure type detection
    ERROR_PATTERNS = {
        FailureType.PROXY_ERROR: [
            'proxy', 'connection refused', 'tunnel', 'auth',
            'proxy authentication', 'ERR_PROXY'
        ],
        FailureType.TIMEOUT: [
            'timeout', 'timed out', 'time out', 'deadline exceeded'
        ],
        FailureType.VIDEO_NOT_FOUND: [
            'video unavailable', 'video not found', 'private video',
            'removed', 'deleted', '404'
        ],
        FailureType.CAPTCHA: [
            'captcha', 'verify', 'robot', 'unusual traffic'
        ],
        FailureType.RATE_LIMITED: [
            'rate limit', 'too many requests', '429', 'quota'
        ],
        FailureType.BROWSER_CRASH: [
            'crash', 'session deleted', 'no such window',
            'browser not reachable', 'disconnected'
        ],
        FailureType.NETWORK_ERROR: [
            'network', 'dns', 'unreachable', 'connection reset'
        ],
        FailureType.PLAYBACK_ERROR: [
            'playback', 'video element', 'player not found'
        ],
    }
    
    def __init__(self, config: RetryConfig = None):
        """
        Initialize retry handler.
        
        Args:
            config: Retry configuration
        """
        self.config = config or RetryConfig()
        self._global_failed_proxies: Set[str] = set()
        self._failure_counts: Dict[FailureType, int] = {ft: 0 for ft in FailureType}
        
        logger.info(f"Retry handler initialized (max_retries={self.config.max_retries})")
    
    def detect_failure_type(self, error: str) -> FailureType:
        """
        Detect the type of failure from error message.
        
        Args:
            error: Error message string
            
        Returns:
            Detected FailureType
        """
        if not error:
            return FailureType.UNKNOWN
        
        error_lower = error.lower()
        
        for failure_type, patterns in self.ERROR_PATTERNS.items():
            for pattern in patterns:
                if pattern.lower() in error_lower:
                    return failure_type
        
        return FailureType.UNKNOWN
    
    def should_retry(self, state: RetryState) -> bool:
        """
        Determine if operation should be retried.
        
        Args:
            state: Current retry state
            
        Returns:
            True if should retry
        """
        # Check max retries
        if state.attempt >= self.config.max_retries:
            logger.info(f"Max retries ({self.config.max_retries}) reached")
            return False
        
        # Check for unrecoverable failures
        if state.last_failure_type == FailureType.VIDEO_NOT_FOUND:
            if self.config.skip_on_not_found:
                logger.info("Video not found - skipping retries")
                return False
        
        if state.last_failure_type == FailureType.CAPTCHA:
            if self.config.skip_on_captcha:
                logger.info("Captcha detected - skipping retries")
                return False
        
        return True
    
    def calculate_delay(self, attempt: int) -> float:
        """
        Calculate delay before next retry using exponential backoff.
        
        Args:
            attempt: Current attempt number (0-indexed)
            
        Returns:
            Delay in seconds
        """
        delay = self.config.base_delay * (self.config.exponential_base ** attempt)
        
        # Cap at max delay
        delay = min(delay, self.config.max_delay)
        
        # Add jitter if enabled
        if self.config.jitter:
            jitter_range = delay * 0.3
            delay += random.uniform(-jitter_range, jitter_range)
        
        return max(0, delay)
    
    def execute_with_retry(
        self,
        operation: Callable,
        get_new_proxy: Callable = None,
        on_retry: Callable = None,
        *args, **kwargs
    ) -> Dict[str, Any]:
        """
        Execute an operation with automatic retry logic.
        
        Args:
            operation: Function to execute (should return dict with 'success' and 'error' keys)
            get_new_proxy: Function to get a new proxy on failure
            on_retry: Callback before each retry (receives attempt number)
            *args, **kwargs: Arguments to pass to operation
            
        Returns:
            Result dictionary with success status and result/error
        """
        state = RetryState()
        result = None
        
        while True:
            state.attempt += 1
            logger.info(f"Attempt {state.attempt}/{self.config.max_retries + 1}")
            
            try:
                # Execute the operation
                result = operation(*args, **kwargs)
                
                if isinstance(result, dict):
                    if result.get('success'):
                        state.success = True
                        logger.info(f"Operation succeeded on attempt {state.attempt}")
                        return {
                            'success': True,
                            'result': result,
                            'attempts': state.attempt,
                            'total_delay': state.total_delay,
                        }
                    else:
                        state.last_error = result.get('error', 'Unknown error')
                else:
                    # Assume success if result is not a dict
                    state.success = True
                    return {
                        'success': True,
                        'result': result,
                        'attempts': state.attempt,
                        'total_delay': state.total_delay,
                    }
                    
            except Exception as e:
                state.last_error = str(e)
            
            # Detect failure type
            state.last_failure_type = self.detect_failure_type(state.last_error)
            self._failure_counts[state.last_failure_type] += 1
            
            logger.warning(f"Attempt {state.attempt} failed: {state.last_error} "
                          f"(type: {state.last_failure_type.value})")
            
            # Mark proxy as failed if applicable
            if (self.config.rotate_proxy_on_fail and 
                'proxy' in kwargs and kwargs['proxy']):
                proxy_str = str(kwargs['proxy'])
                state.failed_proxies.add(proxy_str)
                self._global_failed_proxies.add(proxy_str)
            
            # Check if should retry
            if not self.should_retry(state):
                break
            
            # Calculate and apply delay
            delay = self.calculate_delay(state.attempt - 1)
            state.total_delay += delay
            
            logger.info(f"Waiting {delay:.1f}s before retry...")
            time.sleep(delay)
            
            # Get new proxy if applicable
            if self.config.rotate_proxy_on_fail and get_new_proxy:
                try:
                    new_proxy = get_new_proxy(exclude=state.failed_proxies)
                    if new_proxy:
                        kwargs['proxy'] = new_proxy
                        logger.info(f"Switched to new proxy: {new_proxy}")
                except Exception as e:
                    logger.warning(f"Failed to get new proxy: {e}")
            
            # Retry callback
            if on_retry:
                try:
                    on_retry(state.attempt)
                except Exception as e:
                    logger.warning(f"Retry callback error: {e}")
        
        # All retries exhausted
        return {
            'success': False,
            'error': state.last_error,
            'failure_type': state.last_failure_type.value if state.last_failure_type else 'unknown',
            'attempts': state.attempt,
            'total_delay': state.total_delay,
            'failed_proxies': list(state.failed_proxies),
        }
    
    def wrap_view_operation(self, view_func: Callable) -> Callable:
        """
        Create a wrapper function that adds retry logic to a view operation.
        
        Args:
            view_func: View function to wrap
            
        Returns:
            Wrapped function with retry logic
        """
        def wrapped_view(*args, **kwargs):
            from ..proxy.manager import ProxyManager
            
            proxy_manager = ProxyManager()
            
            def get_fresh_proxy(exclude: Set[str] = None):
                exclude = exclude or set()
                for _ in range(10):  # Try up to 10 times
                    proxy = proxy_manager.get_random()
                    if proxy and str(proxy) not in exclude:
                        return proxy
                return None
            
            def operation():
                result = view_func(*args, **kwargs)
                # Convert ViewResult to dict if needed
                if hasattr(result, 'success'):
                    return {
                        'success': result.success,
                        'error': getattr(result, 'error', None),
                        'result': result,
                    }
                return result
            
            retry_result = self.execute_with_retry(
                operation=operation,
                get_new_proxy=get_fresh_proxy
            )
            
            if retry_result['success']:
                return retry_result.get('result', {}).get('result')
            else:
                # Return a failed result
                from ..engine import ViewResult
                return ViewResult(
                    success=False,
                    watch_time=0,
                    wall_time=0,
                    buffer_events=0,
                    proxy_used='None',
                    user_agent='Default',
                    traffic_source='direct',
                    error=retry_result.get('error')
                )
        
        return wrapped_view
    
    def get_failure_stats(self) -> Dict[str, int]:
        """Get statistics on failure types."""
        return {ft.value: count for ft, count in self._failure_counts.items() if count > 0}
    
    def get_failed_proxies(self) -> List[str]:
        """Get list of globally failed proxies."""
        return list(self._global_failed_proxies)
    
    def clear_failed_proxies(self) -> None:
        """Clear the list of failed proxies."""
        self._global_failed_proxies.clear()
        logger.info("Failed proxies list cleared")
    
    def reset_stats(self) -> None:
        """Reset all statistics."""
        self._failure_counts = {ft: 0 for ft in FailureType}
        self._global_failed_proxies.clear()
        logger.info("Retry handler stats reset")


# Convenience decorator
def with_retry(max_retries: int = 3, rotate_proxy: bool = True):
    """
    Decorator to add retry logic to a function.
    
    Args:
        max_retries: Maximum number of retries
        rotate_proxy: Whether to rotate proxy on failure
    """
    def decorator(func):
        handler = RetryHandler(RetryConfig(
            max_retries=max_retries,
            rotate_proxy_on_fail=rotate_proxy
        ))
        
        def wrapper(*args, **kwargs):
            def operation():
                return func(*args, **kwargs)
            
            result = handler.execute_with_retry(operation)
            
            if result['success']:
                return result.get('result', {}).get('result')
            else:
                raise Exception(result.get('error', 'Operation failed after retries'))
        
        return wrapper
    return decorator
