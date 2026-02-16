"""
Session Persistence Module
Handles browser cookie and profile management for returning user simulation.
"""

from .persistence import SessionPersistence
from .profile_manager import ProfileManager

__all__ = ['SessionPersistence', 'ProfileManager']

