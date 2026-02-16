"""
Human-Like Typing Simulation — Realistic keyboard input for comments/search.

Generates character-by-character typing with:
- Variable inter-key delays (ex-Gaussian distribution)
- Common bigram acceleration
- Occasional typos with backspace correction
- Thinking pauses at word/sentence boundaries
"""

import random
import time
from typing import List, Tuple, Optional

from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.common.keys import Keys

from .distributions import HumanDistributions
from ..utils.logger import get_logger

logger = get_logger('humanizer.typing')


class HumanTypist:
    """
    Simulates realistic human typing behavior in browser elements.
    """

    # Common typo pairs (fat-finger errors)
    TYPO_MAP = {
        'a': ['s', 'q', 'z'],
        'b': ['v', 'n', 'g'],
        'c': ['x', 'v', 'd'],
        'd': ['s', 'f', 'e'],
        'e': ['w', 'r', 'd'],
        'f': ['d', 'g', 'r'],
        'g': ['f', 'h', 't'],
        'h': ['g', 'j', 'y'],
        'i': ['u', 'o', 'k'],
        'j': ['h', 'k', 'u'],
        'k': ['j', 'l', 'i'],
        'l': ['k', 'o', 'p'],
        'm': ['n', 'j'],
        'n': ['b', 'm', 'h'],
        'o': ['i', 'p', 'l'],
        'p': ['o', 'l'],
        'q': ['w', 'a'],
        'r': ['e', 't', 'f'],
        's': ['a', 'd', 'w'],
        't': ['r', 'y', 'g'],
        'u': ['y', 'i', 'j'],
        'v': ['c', 'b', 'f'],
        'w': ['q', 'e', 's'],
        'x': ['z', 'c', 's'],
        'y': ['t', 'u', 'h'],
        'z': ['a', 'x'],
    }

    def __init__(self, typo_rate: float = 0.03, wpm_range: Tuple[int, int] = (40, 85)):
        """
        Args:
            typo_rate: Probability of a typo per character (default 3%)
            wpm_range: Words per minute range (min, max)
        """
        self.typo_rate = typo_rate
        self.wpm_range = wpm_range

    def type_text(self, driver: WebDriver, element, text: str,
                  clear_first: bool = False) -> float:
        """
        Type text into a web element with human-like timing.
        
        Args:
            driver: Selenium WebDriver
            element: WebElement to type into
            text: Text to type
            clear_first: Whether to clear the element first
            
        Returns:
            Total time spent typing (seconds)
        """
        if clear_first:
            element.clear()
            time.sleep(random.uniform(0.1, 0.3))

        delays = HumanDistributions.typing_delays(text)
        total_time = 0

        for i, char in enumerate(text):
            # Possible typo
            if random.random() < self.typo_rate and char.lower() in self.TYPO_MAP:
                # Type wrong char
                wrong_char = random.choice(self.TYPO_MAP[char.lower()])
                element.send_keys(wrong_char)
                time.sleep(random.uniform(0.05, 0.15))

                # Notice the error (brief pause)
                time.sleep(random.uniform(0.15, 0.5))

                # Backspace
                element.send_keys(Keys.BACKSPACE)
                time.sleep(random.uniform(0.05, 0.1))

                total_time += 0.4  # approximate

            # Type the correct character
            element.send_keys(char)
            delay = delays[i] if i < len(delays) else 0.08
            time.sleep(delay)
            total_time += delay

            # Thinking pause at sentence boundaries
            if char in '.!?' and i < len(text) - 1:
                pause = random.uniform(0.3, 1.5)
                time.sleep(pause)
                total_time += pause

        logger.debug("Typed %d chars in %.1fs (%.0f WPM)",
                     len(text), total_time,
                     (len(text) / 5) / max(total_time / 60, 0.001))
        return total_time

    def type_search_query(self, driver: WebDriver, element, query: str) -> float:
        """
        Type a search query with realistic search behavior.
        Adds pauses between words as a user would think about what to search.
        """
        words = query.split()
        total_time = 0

        for i, word in enumerate(words):
            total_time += self.type_text(driver, element, word)

            if i < len(words) - 1:
                # Inter-word pause (shorter for search queries)
                pause = HumanDistributions.ex_gaussian(0.15, 0.05, 0.08)
                time.sleep(pause)
                total_time += pause

                # Type space
                element.send_keys(' ')
                time.sleep(random.uniform(0.03, 0.08))
                total_time += 0.05

        return total_time
