"""
Engagement Module
Handles video interactions: likes, subscribes, comments.
"""

from .interaction import EngagementManager
from .comment_engine import CommentEngine

__all__ = ['EngagementManager', 'CommentEngine']

