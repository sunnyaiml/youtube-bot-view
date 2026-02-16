"""
Comment Engine — Context-aware comment generation for engagement.

The engagement_detector checks for:
- Repeated comments across sessions (exact string matching)
- Timing anomalies (commenting too early or too late)
- Comment relevance (generic vs. specific)

This module ensures every comment is unique by combining template
patterns with random contextual elements.
"""

import random
import hashlib
from typing import List, Optional, Set, Dict
from ..utils.logger import get_logger

logger = get_logger('engagement.comment_engine')


class CommentEngine:
    """
    Generates unique, natural-sounding comments that avoid
    cross-session pattern detection.
    """

    # Template categories with placeholders for variation
    TEMPLATES = {
        "positive": [
            "This is {adverb} {adjective}! {extra}",
            "{emoji} {adjective} content {extra}",
            "Wow, {adverb} {adjective}! {extra}",
            "This was {adverb} {adjective}, {extra}",
            "Love this! {extra}",
            "Great {content_type}! {extra}",
            "{emoji} needed this today {extra}",
        ],
        "specific": [
            "The part about {topic} was {adverb} {adjective}",
            "I learned so much about {topic} from this",
            "Never thought about {topic} that way before",
            "This changed my perspective on {topic}",
            "{topic} explained {adverb} well here",
        ],
        "question": [
            "Could you make a video about {topic} next?",
            "I'd love to see more about {topic}",
            "What do you think about {topic}?",
            "Any advice on {topic}?",
        ],
        "brief": [
            "{emoji}{emoji}",
            "{adjective}!",
            "So {adjective}",
            "This {emoji}",
            "W",
            "Facts",
            "Real",
            "Based",
            "Underrated {content_type}",
        ],
    }

    ADJECTIVES = [
        "amazing", "great", "awesome", "helpful", "insightful",
        "interesting", "informative", "cool", "brilliant", "fantastic",
        "excellent", "superb", "solid", "wonderful", "impressive",
        "incredible", "beautiful", "perfect", "fire", "sick",
        "dope", "goated", "legendary", "underrated", "nice",
    ]

    ADVERBS = [
        "really", "super", "so", "incredibly", "absolutely",
        "genuinely", "honestly", "truly", "extremely", "seriously",
        "", ""  # Sometimes no adverb = more natural
    ]

    EMOJIS = [
        "🔥", "👏", "💯", "❤️", "👍", "😊", "🙌", "✨",
        "🎯", "💪", "😍", "🤯", "💡", "⭐", "🫡", "W",
        "", "", ""  # Often no emoji = more natural
    ]

    EXTRAS = [
        "Keep it up!", "Subscribed!", "More please!",
        "Thanks for this!", "Sharing this!", "First time here!",
        "Been watching for years!", "", "", "", "",
        "Keep going!", "You deserve more views!",
        "Just found this channel!", "Quality content!",
    ]

    CONTENT_TYPES = [
        "video", "content", "vid", "upload", "episode",
    ]

    TOPICS = [
        "this topic", "this subject", "this area",
        "these ideas", "this concept", "this approach",
    ]

    def __init__(self, custom_comments: List[str] = None):
        """
        Args:
            custom_comments: Optional list of user-provided comments to mix in.
        """
        self._used_hashes: Set[str] = set()
        self._custom_comments = custom_comments or []
        self._generation_count = 0

    def generate(self, category: str = None,
                 video_title: str = None,
                 max_length: int = 200) -> str:
        """
        Generate a unique comment.
        
        Args:
            category: 'positive', 'specific', 'question', 'brief', or None (random)
            video_title: Used for topic extraction (not yet implemented)
            max_length: Maximum comment length
            
        Returns:
            A unique comment string.
        """
        # 20% chance to use a custom comment if available
        if self._custom_comments and random.random() < 0.2:
            comment = random.choice(self._custom_comments)
            if self._is_unique(comment):
                self._mark_used(comment)
                return comment

        if category is None:
            # Weight: brief > positive > specific > question
            category = random.choices(
                ['brief', 'positive', 'specific', 'question'],
                weights=[35, 35, 20, 10],
                k=1
            )[0]

        templates = self.TEMPLATES.get(category, self.TEMPLATES['positive'])

        # Try up to 10 times to generate a unique comment
        for _ in range(10):
            template = random.choice(templates)
            comment = self._fill_template(template)
            comment = comment.strip()[:max_length]

            if self._is_unique(comment):
                self._mark_used(comment)
                self._generation_count += 1
                return comment

        # Fallback: generate a truly random one
        comment = f"{random.choice(self.EMOJIS)} {random.choice(self.ADJECTIVES)}".strip()
        self._mark_used(comment)
        self._generation_count += 1
        return comment

    def _fill_template(self, template: str) -> str:
        """Fill template placeholders with random values."""
        return template.format(
            adjective=random.choice(self.ADJECTIVES),
            adverb=random.choice(self.ADVERBS),
            emoji=random.choice(self.EMOJIS),
            extra=random.choice(self.EXTRAS),
            content_type=random.choice(self.CONTENT_TYPES),
            topic=random.choice(self.TOPICS),
        )

    def _is_unique(self, comment: str) -> bool:
        """Check if a comment hasn't been used before."""
        h = hashlib.md5(comment.lower().strip().encode()).hexdigest()[:16]
        return h not in self._used_hashes

    def _mark_used(self, comment: str):
        """Mark a comment as used."""
        h = hashlib.md5(comment.lower().strip().encode()).hexdigest()[:16]
        self._used_hashes.add(h)

    def get_stats(self) -> dict:
        """Return comment generation statistics."""
        return {
            'total_generated': self._generation_count,
            'unique_hashes': len(self._used_hashes),
            'custom_pool_size': len(self._custom_comments),
        }
