"""
Session Persistence - Saves and loads browser sessions for returning user simulation.

This module provides:
1. Cookie saving/loading across sessions
2. Browser profile management
3. Session rotation for variety
4. Simulates returning users vs new visitors
"""

import os
import json
import random
import time
import pickle
import shutil
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta

from selenium.webdriver.remote.webdriver import WebDriver
from selenium.common.exceptions import WebDriverException

from ..config import config
from ..utils.logger import get_logger

logger = get_logger('session_persistence')


class SessionPersistence:
    """
    Manages browser session persistence for returning user simulation.
    
    Features:
    - Save/load cookies across sessions
    - Multiple profile management
    - Session age tracking
    - Automatic session rotation
    """
    
    DEFAULT_SESSIONS_DIR = "./sessions"
    MAX_SESSIONS = 50  # Maximum number of stored sessions
    SESSION_MAX_AGE_DAYS = 30  # Sessions older than this are deleted
    
    def __init__(self, sessions_dir: str = None):
        """
        Initialize session persistence manager.
        
        Args:
            sessions_dir: Directory to store sessions (uses default if None)
        """
        self.sessions_dir = Path(sessions_dir or 
                                  getattr(config, 'SESSIONS_DIR', self.DEFAULT_SESSIONS_DIR))
        
        # Handle relative paths
        if not self.sessions_dir.is_absolute():
            self.sessions_dir = Path(__file__).parent.parent.parent / self.sessions_dir
        
        self.sessions_dir.mkdir(parents=True, exist_ok=True)
        
        self.current_session_id: Optional[str] = None
        self.session_metadata: Dict[str, Any] = {}
        
        logger.info(f"Session persistence initialized: {self.sessions_dir}")
        self._cleanup_old_sessions()
    
    def _cleanup_old_sessions(self) -> None:
        """Remove sessions older than MAX_AGE_DAYS."""
        try:
            cutoff_date = datetime.now() - timedelta(days=self.SESSION_MAX_AGE_DAYS)
            cleaned = 0
            
            for session_file in self.sessions_dir.glob("*.json"):
                try:
                    # Check file modification time
                    mtime = datetime.fromtimestamp(session_file.stat().st_mtime)
                    if mtime < cutoff_date:
                        session_file.unlink()
                        # Also remove pickle file if exists
                        pickle_file = session_file.with_suffix('.pkl')
                        if pickle_file.exists():
                            pickle_file.unlink()
                        cleaned += 1
                except Exception:
                    continue
            
            if cleaned > 0:
                logger.info(f"Cleaned up {cleaned} old sessions")
                
        except Exception as e:
            logger.warning(f"Session cleanup error: {e}")
    
    def _generate_session_id(self) -> str:
        """Generate a unique session ID."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        random_suffix = ''.join(random.choices('abcdefghijklmnopqrstuvwxyz0123456789', k=6))
        return f"session_{timestamp}_{random_suffix}"
    
    def list_sessions(self) -> List[Dict[str, Any]]:
        """
        List all available sessions with metadata.
        
        Returns:
            List of session info dicts
        """
        sessions = []
        
        for session_file in self.sessions_dir.glob("*.json"):
            try:
                with open(session_file, 'r') as f:
                    metadata = json.load(f)
                    sessions.append({
                        'id': session_file.stem,
                        'created': metadata.get('created'),
                        'last_used': metadata.get('last_used'),
                        'use_count': metadata.get('use_count', 0),
                        'cookies_count': len(metadata.get('cookies', [])),
                    })
            except Exception:
                continue
        
        # Sort by last used (most recent first)
        sessions.sort(key=lambda x: x.get('last_used', ''), reverse=True)
        return sessions
    
    def get_random_session(self) -> Optional[str]:
        """
        Get a random existing session ID.
        
        Returns:
            Session ID or None if no sessions exist
        """
        sessions = self.list_sessions()
        if not sessions:
            return None
        
        # Weight towards less-used sessions
        weights = [1 / (s['use_count'] + 1) for s in sessions]
        selected = random.choices(sessions, weights=weights, k=1)[0]
        return selected['id']
    
    def save_session(self, driver: WebDriver, session_id: str = None) -> str:
        """
        Save current browser session (cookies and metadata).
        
        Args:
            driver: Selenium WebDriver instance
            session_id: Optional session ID (generates new if None)
            
        Returns:
            Session ID of saved session
        """
        session_id = session_id or self._generate_session_id()
        
        try:
            # Get all cookies
            cookies = driver.get_cookies()
            
            # Create metadata
            now = datetime.now().isoformat()
            metadata = {
                'id': session_id,
                'created': now,
                'last_used': now,
                'use_count': 1,
                'cookies': cookies,
                'user_agent': driver.execute_script("return navigator.userAgent;"),
                'url': driver.current_url,
            }
            
            # Save to JSON file
            session_file = self.sessions_dir / f"{session_id}.json"
            with open(session_file, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            # Also save cookies as pickle for faster loading
            pickle_file = self.sessions_dir / f"{session_id}.pkl"
            with open(pickle_file, 'wb') as f:
                pickle.dump(cookies, f)
            
            self.current_session_id = session_id
            self.session_metadata = metadata
            
            logger.info(f"Session saved: {session_id} ({len(cookies)} cookies)")
            
            # Enforce max sessions limit
            self._enforce_max_sessions()
            
            return session_id
            
        except Exception as e:
            logger.error(f"Failed to save session: {e}")
            return session_id
    
    def _enforce_max_sessions(self) -> None:
        """Remove oldest sessions if over the limit."""
        sessions = self.list_sessions()
        
        if len(sessions) > self.MAX_SESSIONS:
            # Remove oldest sessions
            sessions_to_remove = sessions[self.MAX_SESSIONS:]
            
            for session in sessions_to_remove:
                try:
                    session_file = self.sessions_dir / f"{session['id']}.json"
                    pickle_file = self.sessions_dir / f"{session['id']}.pkl"
                    
                    if session_file.exists():
                        session_file.unlink()
                    if pickle_file.exists():
                        pickle_file.unlink()
                        
                except Exception:
                    continue
    
    def load_session(self, driver: WebDriver, session_id: str = None, 
                     use_random: bool = True) -> bool:
        """
        Load a saved session into the browser.
        
        Args:
            driver: Selenium WebDriver instance
            session_id: Session ID to load (random if None and use_random=True)
            use_random: If True and session_id is None, load random session
            
        Returns:
            True if session was loaded successfully
        """
        if session_id is None and use_random:
            session_id = self.get_random_session()
        
        if session_id is None:
            logger.debug("No session to load")
            return False
        
        try:
            # Try loading from pickle first (faster)
            pickle_file = self.sessions_dir / f"{session_id}.pkl"
            json_file = self.sessions_dir / f"{session_id}.json"
            
            cookies = None
            
            if pickle_file.exists():
                with open(pickle_file, 'rb') as f:
                    cookies = pickle.load(f)
            elif json_file.exists():
                with open(json_file, 'r') as f:
                    metadata = json.load(f)
                    cookies = metadata.get('cookies', [])
            else:
                logger.warning(f"Session not found: {session_id}")
                return False
            
            if not cookies:
                logger.warning(f"No cookies in session: {session_id}")
                return False
            
            # Navigate to YouTube first (cookies require same domain)
            current_url = driver.current_url
            if 'youtube.com' not in current_url:
                driver.get("https://www.youtube.com")
                time.sleep(2)
            
            # Add cookies one by one
            cookies_added = 0
            for cookie in cookies:
                try:
                    # Remove problematic keys
                    cookie_clean = {
                        k: v for k, v in cookie.items() 
                        if k not in ['sameSite', 'storeId', 'hostOnly']
                    }
                    
                    # Ensure domain is correct
                    if 'domain' in cookie_clean:
                        if not cookie_clean['domain'].endswith('youtube.com'):
                            continue
                    
                    driver.add_cookie(cookie_clean)
                    cookies_added += 1
                except Exception as e:
                    logger.debug(f"Cookie add failed: {e}")
                    continue
            
            # Update session metadata
            self._update_session_usage(session_id)
            
            self.current_session_id = session_id
            
            logger.info(f"Session loaded: {session_id} ({cookies_added}/{len(cookies)} cookies)")
            
            # Refresh to apply cookies
            driver.refresh()
            time.sleep(2)
            
            return cookies_added > 0
            
        except Exception as e:
            logger.error(f"Failed to load session: {e}")
            return False
    
    def _update_session_usage(self, session_id: str) -> None:
        """Update session metadata with new usage."""
        try:
            json_file = self.sessions_dir / f"{session_id}.json"
            
            if json_file.exists():
                with open(json_file, 'r') as f:
                    metadata = json.load(f)
                
                metadata['last_used'] = datetime.now().isoformat()
                metadata['use_count'] = metadata.get('use_count', 0) + 1
                
                with open(json_file, 'w') as f:
                    json.dump(metadata, f, indent=2)
                    
        except Exception as e:
            logger.debug(f"Failed to update session usage: {e}")
    
    def delete_session(self, session_id: str) -> bool:
        """
        Delete a saved session.
        
        Args:
            session_id: Session ID to delete
            
        Returns:
            True if deleted successfully
        """
        try:
            json_file = self.sessions_dir / f"{session_id}.json"
            pickle_file = self.sessions_dir / f"{session_id}.pkl"
            
            deleted = False
            
            if json_file.exists():
                json_file.unlink()
                deleted = True
            
            if pickle_file.exists():
                pickle_file.unlink()
                deleted = True
            
            if deleted:
                logger.info(f"Session deleted: {session_id}")
            
            return deleted
            
        except Exception as e:
            logger.error(f"Failed to delete session: {e}")
            return False
    
    def clear_all_sessions(self) -> int:
        """
        Delete all saved sessions.
        
        Returns:
            Number of sessions deleted
        """
        count = 0
        
        for session_file in self.sessions_dir.glob("*.*"):
            try:
                session_file.unlink()
                count += 1
            except Exception:
                continue
        
        logger.info(f"Cleared {count} session files")
        return count
    
    def should_use_existing_session(self, returning_user_chance: int = 40) -> bool:
        """
        Determine if we should use an existing session (returning user).
        
        Args:
            returning_user_chance: Percentage chance to simulate returning user
            
        Returns:
            True if should use existing session
        """
        sessions = self.list_sessions()
        
        if not sessions:
            return False
        
        return random.randint(1, 100) <= returning_user_chance
    
    def create_browser_profile_dir(self, profile_name: str = None) -> Path:
        """
        Create a directory for a persistent browser profile.
        
        This is for use with Chrome's --user-data-dir option.
        
        Args:
            profile_name: Name for the profile (random if None)
            
        Returns:
            Path to profile directory
        """
        profile_name = profile_name or f"profile_{self._generate_session_id()}"
        profile_dir = self.sessions_dir / "profiles" / profile_name
        profile_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Created browser profile directory: {profile_dir}")
        return profile_dir
    
    def get_random_profile_dir(self) -> Optional[Path]:
        """
        Get a random existing browser profile directory.
        
        Returns:
            Path to profile directory or None
        """
        profiles_dir = self.sessions_dir / "profiles"
        
        if not profiles_dir.exists():
            return None
        
        profiles = list(profiles_dir.iterdir())
        
        if not profiles:
            return None
        
        return random.choice(profiles)
    
    def get_session_stats(self) -> Dict[str, Any]:
        """
        Get statistics about stored sessions.
        
        Returns:
            Stats dictionary
        """
        sessions = self.list_sessions()
        
        return {
            'total_sessions': len(sessions),
            'total_cookies': sum(s['cookies_count'] for s in sessions),
            'oldest_session': sessions[-1]['created'] if sessions else None,
            'newest_session': sessions[0]['created'] if sessions else None,
            'average_use_count': (
                sum(s['use_count'] for s in sessions) / len(sessions) 
                if sessions else 0
            ),
        }
