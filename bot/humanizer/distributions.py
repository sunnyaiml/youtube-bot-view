"""
Human-Like Statistical Distributions — Foundation for all behavioral simulation.

Provides Gaussian, Bézier, ex-Gaussian, and other distributions that match
real human timing/movement patterns. The to_tackel/behavior_detector.py
specifically checks for:
- Mouse trajectory curvature (Bézier)
- Velocity distribution (log-normal)
- Timing distributions (ex-Gaussian, not uniform/Gaussian)
- Action periodicity (clustered, not uniform)
"""

import math
import random
from typing import List, Tuple
from ..utils.logger import get_logger

logger = get_logger('humanizer.distributions')


class HumanDistributions:
    """
    Statistical distributions matching real human behavioral data.
    All distributions are based on published HCI research.
    """

    # ──────────────────────────────────────────
    # Timing Distributions
    # ──────────────────────────────────────────

    @staticmethod
    def ex_gaussian(mu: float = 0.3, sigma: float = 0.05, tau: float = 0.1) -> float:
        """
        Ex-Gaussian distribution — models real human reaction times.
        
        This is the gold standard for human timing: a Gaussian core
        with an exponential tail (positive skew). The behavior_detector
        specifically checks for this distribution shape.
        
        Args:
            mu: Gaussian mean (seconds)
            sigma: Gaussian std dev (seconds)  
            tau: Exponential rate parameter (higher = longer tail)
        
        Returns:
            Positive float representing a human-like delay in seconds.
        """
        gaussian_component = random.gauss(mu, sigma)
        exponential_component = random.expovariate(1.0 / tau) if tau > 0 else 0
        return max(0.01, gaussian_component + exponential_component)

    @staticmethod
    def log_normal(mu: float = 0.0, sigma: float = 0.5) -> float:
        """
        Log-normal distribution — models human mouse velocity.
        
        Mouse speeds follow log-normal: most movements are moderate,
        with occasional very fast or very slow ones.
        """
        return random.lognormvariate(mu, sigma)

    @staticmethod
    def pareto_delay(alpha: float = 1.5, x_min: float = 0.1) -> float:
        """
        Pareto distribution — models time between actions.
        
        Human activity has heavy-tailed inter-event times:
        many short pauses, occasional very long ones.
        """
        u = random.random()
        return x_min / (u ** (1.0 / alpha))

    @staticmethod
    def clustered_timing(n_actions: int, total_seconds: float) -> List[float]:
        """
        Generate clustered action timestamps (not uniformly distributed).
        
        Real humans cluster actions: scroll-scroll-scroll then long pause,
        then burst of clicks, then watch. The behavior_detector checks
        for this pattern via autocorrelation analysis.
        """
        if n_actions <= 0:
            return []

        timestamps = []
        # Generate 3-6 clusters
        n_clusters = random.randint(3, min(6, n_actions))
        actions_per_cluster = [0] * n_clusters

        # Distribute actions across clusters (uneven)
        remaining = n_actions
        for i in range(n_clusters - 1):
            share = random.randint(1, max(1, remaining - (n_clusters - i - 1)))
            actions_per_cluster[i] = share
            remaining -= share
        actions_per_cluster[-1] = remaining

        # Place clusters at random positions
        cluster_centers = sorted([random.uniform(0.1, 0.9) * total_seconds
                                  for _ in range(n_clusters)])

        for center, count in zip(cluster_centers, actions_per_cluster):
            cluster_spread = total_seconds * random.uniform(0.02, 0.08)
            for _ in range(count):
                t = center + random.gauss(0, cluster_spread)
                timestamps.append(max(0, min(total_seconds, t)))

        timestamps.sort()
        return timestamps

    # ──────────────────────────────────────────
    # Mouse Movement Distributions
    # ──────────────────────────────────────────

    @staticmethod
    def bezier_curve(start: Tuple[float, float], end: Tuple[float, float],
                     n_points: int = 20, overshoot: float = 0.0) -> List[Tuple[float, float]]:
        """
        Generate cubic Bézier curve for mouse movement.
        
        Real mouse movements follow slightly curved paths with
        occasional overshoot on deceleration. Linear paths are
        a strong bot signal checked by behavior_detector.
        
        Args:
            start: (x, y) starting point
            end: (x, y) ending point
            n_points: Number of interpolation points
            overshoot: Amount to overshoot the target (0.0 = none)
        """
        sx, sy = start
        ex, ey = end

        dx = ex - sx
        dy = ey - sy
        distance = math.sqrt(dx ** 2 + dy ** 2)

        # Control points with perpendicular offset (creates natural curve)
        perp_x = -dy / max(distance, 1)
        perp_y = dx / max(distance, 1)

        # Random curve direction and magnitude
        curve_amount = distance * random.uniform(0.1, 0.35)
        curve_dir = random.choice([-1, 1])

        cp1 = (
            sx + dx * random.uniform(0.2, 0.4) + perp_x * curve_amount * curve_dir,
            sy + dy * random.uniform(0.2, 0.4) + perp_y * curve_amount * curve_dir
        )
        cp2 = (
            sx + dx * random.uniform(0.6, 0.8) + perp_x * curve_amount * curve_dir * 0.5,
            sy + dy * random.uniform(0.6, 0.8) + perp_y * curve_amount * curve_dir * 0.5
        )

        # Apply overshoot
        if overshoot > 0:
            angle = math.atan2(dy, dx)
            ex += math.cos(angle) * overshoot
            ey += math.sin(angle) * overshoot

        points = []
        for i in range(n_points):
            t = i / max(n_points - 1, 1)
            # Cubic Bézier formula
            u = 1 - t
            x = (u ** 3 * sx + 3 * u ** 2 * t * cp1[0] +
                 3 * u * t ** 2 * cp2[0] + t ** 3 * ex)
            y = (u ** 3 * sy + 3 * u ** 2 * t * cp1[1] +
                 3 * u * t ** 2 * cp2[1] + t ** 3 * ey)
            points.append((round(x, 1), round(y, 1)))

        return points

    @staticmethod
    def human_speed_profile(n_points: int) -> List[float]:
        """
        Generate a speed profile matching human mouse movement.
        
        Humans: slow start → acceleration → cruise → deceleration → slight overshoot
        Bots: constant speed or simple linear interpolation.
        """
        speeds = []
        for i in range(n_points):
            t = i / max(n_points - 1, 1)

            # Bell curve with asymmetric tails (faster acceleration, slower deceleration)
            if t < 0.2:
                # Acceleration phase (steep)
                speed = math.sin(t / 0.2 * math.pi / 2) ** 2
            elif t < 0.7:
                # Cruise phase (with slight variation)
                speed = 0.8 + random.gauss(0, 0.05)
            else:
                # Deceleration phase (gradual)
                decel_t = (t - 0.7) / 0.3
                speed = 0.8 * (1 - decel_t ** 0.8)

            speeds.append(max(0.05, speed + random.gauss(0, 0.02)))

        return speeds

    # ──────────────────────────────────────────
    # Scroll Distributions
    # ──────────────────────────────────────────

    @staticmethod
    def human_scroll_deltas(n_scrolls: int) -> List[int]:
        """
        Generate scroll amounts matching human behavior.
        
        Humans scroll in variable bursts: mostly small-medium scrolls,
        occasional big jumps, never perfectly uniform.
        """
        deltas = []
        for _ in range(n_scrolls):
            # Log-normal distribution for scroll amounts
            base = int(random.lognormvariate(math.log(120), 0.6))
            # Clamp to realistic range
            delta = max(30, min(800, base))
            deltas.append(delta)
        return deltas

    @staticmethod
    def scroll_velocity_profile(n_events: int) -> List[float]:
        """
        Generate variable scroll velocities.
        Real scrolling has momentum: fast-medium-slow-stop pattern.
        """
        velocities = []
        for i in range(n_events):
            t = i / max(n_events - 1, 1)
            # Decaying velocity (scroll momentum)
            base_v = math.exp(-2 * t)
            jitter = random.gauss(0, 0.1)
            velocities.append(max(0.1, base_v + jitter))
        return velocities

    # ──────────────────────────────────────────
    # Typing Distributions
    # ──────────────────────────────────────────

    @staticmethod
    def typing_delays(text: str) -> List[float]:
        """
        Generate per-character typing delays matching human patterns.
        
        Characteristics:
        - Faster for common bigrams (th, he, in, er)
        - Slower for special chars and capitals
        - Occasional thinking pauses (500ms+)
        - Right-hand/left-hand alternation is faster
        """
        COMMON_BIGRAMS = {"th", "he", "in", "er", "an", "re", "on", "at",
                          "en", "nd", "ti", "es", "or", "te", "of", "ed"}

        delays = []
        for i, char in enumerate(text):
            base_delay = 0.08  # ~75 WPM base

            if char in "!@#$%^&*()_+{}|:<>?":
                base_delay *= random.uniform(1.5, 2.5)
            elif char.isupper():
                base_delay *= random.uniform(1.2, 1.6)
            elif char == ' ':
                base_delay *= random.uniform(0.7, 1.0)

            # Bigram acceleration
            if i > 0:
                bigram = text[i - 1:i + 1].lower()
                if bigram in COMMON_BIGRAMS:
                    base_delay *= random.uniform(0.6, 0.85)

            # Occasional thinking pause (~5% chance)
            if random.random() < 0.05 and i > 0:
                base_delay += random.uniform(0.3, 1.2)

            # Add human jitter (ex-Gaussian)
            delay = base_delay + HumanDistributions.ex_gaussian(0, 0.015, 0.01)
            delays.append(max(0.02, delay))

        return delays
