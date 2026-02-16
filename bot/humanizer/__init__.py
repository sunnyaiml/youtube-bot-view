"""Humanizer modules for natural bot behavior."""

from .timing import RandomTimer
from .behavior import HumanBehavior
from .referrer import ReferrerSimulator
from .distributions import HumanDistributions
from .typing import HumanTypist
from .attention import AttentionSimulator
from .idle import IdleSimulator

__all__ = [
    'RandomTimer', 'HumanBehavior', 'ReferrerSimulator',
    'HumanDistributions', 'HumanTypist', 'AttentionSimulator', 'IdleSimulator',
]

