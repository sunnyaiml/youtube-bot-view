"""
Shared test fixtures for the YoutubeBot test suite.
"""

import pytest
import sys
import os

# Ensure the bot package is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))


@pytest.fixture
def sample_fingerprint():
    """A complete, consistent fingerprint for testing."""
    return {
        'platform': 'Win32',
        'userAgent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.6045.105 Safari/537.36',
        'languages': ['en-US', 'en'],
        'hardwareConcurrency': 8,
        'deviceMemory': 16,
        'screen': {
            'width': 1920,
            'height': 1080,
            'availWidth': 1920,
            'availHeight': 1040,
            'colorDepth': 24,
            'pixelDepth': 24,
        },
        'webgl': {
            'vendor': 'Google Inc. (NVIDIA)',
            'renderer': 'ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 Direct3D11 vs_5_0 ps_5_0, D3D11)',
        },
        'timezone': 'America/New_York',
        'timezoneOffset': -300,
    }


@pytest.fixture
def sample_session_data():
    """A session data dict for testing scorers."""
    return {
        'watch_duration_seconds': 195,
        'video_length_seconds': 300,
        'actions': [10, 35, 40, 90, 95, 100, 180, 185, 250],
        'mouse_movements': 45,
        'scroll_count': 8,
        'comments': [],
        'was_focused': 0.88,
        'fingerprint_consistency': True,
    }
