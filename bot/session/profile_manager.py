"""
Session Profile Manager — Multi-profile lifecycle management.

Manages persistent browser session profiles to simulate returning users.
Each profile has a unique identity (cookies, fingerprint, browsing history)
that ages naturally over time.
"""

import json
import os
import time
import random
import hashlib
from pathlib import Path
from typing import Dict, Any, Optional, List
from ..utils.logger import get_logger

logger = get_logger('session.profile_manager')


class SessionProfile:
    """Represents a single persistent session profile."""

    def __init__(self, profile_id: str, data: dict = None):
        self.profile_id = profile_id
        self.data = data or {}
        self.data.setdefault('created_at', time.time())
        self.data.setdefault('last_used', time.time())
        self.data.setdefault('use_count', 0)
        self.data.setdefault('videos_watched', [])
        self.data.setdefault('channels_visited', [])
        self.data.setdefault('fingerprint_seed', random.random())
        self.data.setdefault('platform', random.choice(['Win32', 'MacIntel', 'Linux x86_64']))

    @property
    def age_hours(self) -> float:
        """Profile age in hours."""
        return (time.time() - self.data['created_at']) / 3600

    @property
    def age_days(self) -> float:
        """Profile age in days."""
        return self.age_hours / 24

    @property
    def is_warm(self) -> bool:
        """Whether this profile has enough history to look natural."""
        return self.data['use_count'] >= 3 and self.age_hours >= 12

    def record_usage(self, video_id: str = None, channel_id: str = None):
        """Record a session usage."""
        self.data['last_used'] = time.time()
        self.data['use_count'] += 1
        if video_id and video_id not in self.data['videos_watched'][-20:]:
            self.data['videos_watched'].append(video_id)
            # Keep only last 100
            self.data['videos_watched'] = self.data['videos_watched'][-100:]
        if channel_id and channel_id not in self.data['channels_visited'][-10:]:
            self.data['channels_visited'].append(channel_id)
            self.data['channels_visited'] = self.data['channels_visited'][-50:]

    def to_dict(self) -> dict:
        return self.data.copy()


class ProfileManager:
    """
    Manages a pool of session profiles for realistic returning-user simulation.
    
    Profiles are created, aged, used for sessions, and eventually retired.
    This prevents the engagement_detector from flagging all sessions as
    new/first-time viewers.
    """

    def __init__(self, storage_dir: str = None, max_profiles: int = 50):
        """
        Args:
            storage_dir: Directory to persist profiles
            max_profiles: Maximum number of active profiles
        """
        self.storage_dir = Path(storage_dir or 'sessions/profiles')
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.max_profiles = max_profiles
        self._profiles: Dict[str, SessionProfile] = {}
        self._load_profiles()

    def _load_profiles(self):
        """Load existing profiles from disk."""
        if not self.storage_dir.exists():
            return

        for f in self.storage_dir.glob('*.json'):
            try:
                with open(f, 'r') as fh:
                    data = json.load(fh)
                    pid = f.stem
                    self._profiles[pid] = SessionProfile(pid, data)
            except Exception as e:
                logger.debug("Failed to load profile %s: %s", f, e)

        logger.info("Loaded %d session profiles", len(self._profiles))

    def _save_profile(self, profile: SessionProfile):
        """Persist a profile to disk."""
        path = self.storage_dir / f"{profile.profile_id}.json"
        try:
            with open(path, 'w') as f:
                json.dump(profile.to_dict(), f, indent=2)
        except Exception as e:
            logger.error("Failed to save profile %s: %s", profile.profile_id, e)

    def get_profile(self, prefer_warm: bool = True) -> SessionProfile:
        """
        Get a profile for a new session.
        
        Args:
            prefer_warm: Prefer profiles with existing history
            
        Returns:
            SessionProfile ready for use
        """
        if prefer_warm:
            warm = [p for p in self._profiles.values() if p.is_warm]
            if warm:
                # Prefer profiles not used recently (3+ hours ago)
                cold_warm = [p for p in warm
                             if time.time() - p.data['last_used'] > 10800]
                if cold_warm:
                    return random.choice(cold_warm)
                return random.choice(warm)

        # Use any existing profile or create new
        if self._profiles and random.random() < 0.7:
            return random.choice(list(self._profiles.values()))

        return self.create_profile()

    def create_profile(self) -> SessionProfile:
        """Create a new session profile."""
        # Retire old profiles if at capacity
        if len(self._profiles) >= self.max_profiles:
            self._retire_oldest()

        pid = hashlib.md5(f"{time.time()}{random.random()}".encode()).hexdigest()[:12]
        profile = SessionProfile(pid)
        self._profiles[pid] = profile
        self._save_profile(profile)

        logger.info("Created new profile %s (total: %d)", pid, len(self._profiles))
        return profile

    def _retire_oldest(self):
        """Remove the oldest/least-used profiles."""
        if not self._profiles:
            return

        # Sort by last used (oldest first)
        sorted_profiles = sorted(
            self._profiles.items(),
            key=lambda x: x[1].data['last_used']
        )

        # Remove bottom 20%
        to_remove = max(1, len(sorted_profiles) // 5)
        for pid, profile in sorted_profiles[:to_remove]:
            path = self.storage_dir / f"{pid}.json"
            try:
                path.unlink(missing_ok=True)
            except Exception:
                pass
            del self._profiles[pid]
            logger.debug("Retired profile %s", pid)

    def record_session(self, profile: SessionProfile,
                       video_id: str = None, channel_id: str = None):
        """Record that a profile was used for a session."""
        profile.record_usage(video_id, channel_id)
        self._save_profile(profile)

    def get_stats(self) -> dict:
        """Return profile manager statistics."""
        profiles = list(self._profiles.values())
        warm = [p for p in profiles if p.is_warm]

        return {
            'total_profiles': len(profiles),
            'warm_profiles': len(warm),
            'avg_age_hours': round(
                sum(p.age_hours for p in profiles) / max(len(profiles), 1), 1
            ),
            'avg_use_count': round(
                sum(p.data['use_count'] for p in profiles) / max(len(profiles), 1), 1
            ),
        }
