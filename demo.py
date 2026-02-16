"""
YouTube Shield - Demo Runner
Demonstrates the detection system with simulated bot vs. human sessions.
"""

import random
import math
import json
import sys
import os
from datetime import datetime, timedelta

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import (
    SessionData, FingerprintData, TrafficSource, MouseEvent,
    ScrollEvent, PlaybackEvent, EngagementEvent
)
from analyzers.threat_analyzer import ThreatAnalyzer


def generate_bot_session() -> SessionData:
    """
    Generate a session that mimics the YoutubeBot's behavior patterns.
    Uses the exact techniques described in the bot's architecture.
    """
    session = SessionData(
        session_id=f"bot-{random.randint(1000, 9999)}",
        video_id="dQw4w9WgXcQ",
        timestamp=datetime.now(),
        ip_address=f"185.{random.randint(1,255)}.{random.randint(1,255)}.{random.randint(1,255)}",
        session_duration=random.uniform(120, 300),
        page_load_time=0.05,  # Bot pre-loads
    )

    # --- Spoofed Fingerprint (mimicking fingerprint.py) ---
    # Bug: Apple GPU on Windows platform (bot randomizes independently)
    session.fingerprint = FingerprintData(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0",
        platform="Win32",
        hardware_concurrency=8,
        device_memory=16,
        languages=["en"],  # Too generic — missing locale
        screen_width=1920,
        screen_height=1080,
        avail_width=1920,  # No taskbar offset
        avail_height=1080,
        color_depth=24,
        webgl_vendor="Apple",
        webgl_renderer="Apple M1",  # BUG: Apple GPU on Windows!
        canvas_hash="a1b2c3d4",  # Low entropy
        audio_hash="x1y2z3",
        timezone="America/New_York",
        plugins_count=0,  # Headless Chrome
        webdriver_flag=False,
        automation_flags={"cdc_adoQpoasnfa76pfcZLmcfl_": True}
    )

    # --- Spoofed Traffic (mimicking referrer.py) ---
    session.traffic_source = TrafficSource(
        referrer="https://www.google.com/search?q=cool+video+youtube",  # Has query param!
        utm_source="",
        landing_url=f"https://www.youtube.com/watch?v={session.video_id}",
        entry_timestamp=session.timestamp.timestamp()
    )

    # --- Bot Mouse Movements (Bézier curves from behavior.py) ---
    # Generate smooth Bézier-like movements
    t_offset = 0
    for _ in range(50):
        start_x, start_y = random.uniform(100, 1800), random.uniform(100, 900)
        end_x, end_y = random.uniform(100, 1800), random.uniform(100, 900)

        # Bézier interpolation (very smooth, low angular deviation)
        for step in range(10):
            t = step / 10
            x = start_x + (end_x - start_x) * t
            y = start_y + (end_y - start_y) * t
            t_offset += random.uniform(0.05, 0.08)  # Very uniform timing

            session.mouse_events.append(MouseEvent(
                x=x, y=y, timestamp=t_offset,
                event_type="move",
                velocity=200 + random.uniform(-10, 10)  # Low variance!
            ))

    # Add clicks with uniform intervals
    for i in range(8):
        session.mouse_events.append(MouseEvent(
            x=random.uniform(400, 800), y=random.uniform(500, 700),
            timestamp=30 + i * random.uniform(12, 14),  # Very regular
            event_type="click",
            velocity=0
        ))

    # --- Bot Scrolling (fixed deltas from behavior.py) ---
    for i in range(20):
        session.scroll_events.append(ScrollEvent(
            direction="down" if i < 15 else "up",
            delta=300,  # Fixed delta!
            timestamp=random.uniform(10, session.session_duration),
            viewport_position=i / 20
        ))

    # --- Playback (regular polling from detector.py) ---
    for i in range(100):
        t = i * 2.0  # Exactly 2-second intervals
        session.playback_events.append(PlaybackEvent(
            video_time=t,
            wall_time=t + 5,
            state="playing"
        ))

    # --- Engagement (probability-based from interaction.py) ---
    # Bot: scroll to button → hover → click (with regular timing)
    session.engagement_events = [
        EngagementEvent(
            action="like",
            timestamp=90,
            video_watch_percent=0.30,  # Exactly 30%!
            time_since_page_load=90
        ),
        EngagementEvent(
            action="subscribe",
            timestamp=95,  # 5s after like (regular gap)
            video_watch_percent=0.32,
            time_since_page_load=95
        ),
    ]

    return session


def generate_human_session() -> SessionData:
    """
    Generate a realistic human viewing session for comparison.
    """
    session = SessionData(
        session_id=f"human-{random.randint(1000, 9999)}",
        video_id="dQw4w9WgXcQ",
        timestamp=datetime.now(),
        ip_address=f"72.{random.randint(1,255)}.{random.randint(1,255)}.{random.randint(1,255)}",
        session_duration=random.uniform(180, 600),
        page_load_time=random.uniform(1.2, 4.5),
    )

    # --- Real Fingerprint ---
    session.fingerprint = FingerprintData(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0",
        platform="Win32",
        hardware_concurrency=12,
        device_memory=16,
        languages=["en-US", "en"],
        screen_width=2560,
        screen_height=1440,
        avail_width=2560,
        avail_height=1400,  # Taskbar offset!
        color_depth=24,
        webgl_vendor="Google Inc. (NVIDIA)",
        webgl_renderer="ANGLE (NVIDIA, NVIDIA GeForce RTX 3070 Direct3D11 vs_5_0 ps_5_0)",
        canvas_hash="f7a2b9c4e1d8f3a6b2c5d9e4f1a7b3c8",  # Higher entropy
        audio_hash="a8b3c7d2e6f1a9b4c8d3e7f2a6b1c5d9",
        timezone="America/New_York",
        plugins_count=4,
        webdriver_flag=False,
        automation_flags={}
    )

    # --- Real Traffic Source ---
    session.traffic_source = TrafficSource(
        referrer="https://www.google.com/",  # No query param (correct!)
        landing_url=f"https://www.youtube.com/watch?v={session.video_id}",
        entry_timestamp=session.timestamp.timestamp()
    )

    # --- Human Mouse Movements (noisy, variable) ---
    t_offset = 0
    for _ in range(40):
        # Humans make many micro-corrections
        for step in range(random.randint(3, 15)):
            angle = random.gauss(0, 0.5)  # Variable direction
            speed = max(10, random.gauss(300, 150))  # High variance
            t_offset += random.expovariate(1 / 0.1)  # Exponential timing

            session.mouse_events.append(MouseEvent(
                x=random.uniform(0, 2560),
                y=random.uniform(0, 1440),
                timestamp=t_offset,
                event_type="move",
                velocity=speed
            ))

    # Clicks with human-like irregular intervals
    click_time = random.uniform(10, 30)
    for _ in range(random.randint(3, 12)):
        click_time += random.expovariate(1 / 20)  # Exponential gaps
        session.mouse_events.append(MouseEvent(
            x=random.uniform(200, 1200), y=random.uniform(300, 800),
            timestamp=click_time,
            event_type="click",
            velocity=0
        ))

    # --- Human Scrolling (variable deltas) ---
    for i in range(random.randint(5, 25)):
        session.scroll_events.append(ScrollEvent(
            direction=random.choice(["down", "down", "down", "up"]),
            delta=random.choice([100, 120, 150, 200, 250, 300, 53, 67, 180]),
            timestamp=random.uniform(10, session.session_duration),
            viewport_position=random.uniform(0, 1)
        ))

    # --- Playback (event-driven, irregular intervals) ---
    t = 0
    while t < session.session_duration:
        state = random.choices(
            ["playing", "playing", "playing", "buffering", "paused"],
            weights=[0.7, 0.7, 0.7, 0.1, 0.05]
        )[0]
        session.playback_events.append(PlaybackEvent(
            video_time=t,
            wall_time=t + random.uniform(3, 8),
            state=state
        ))
        t += random.expovariate(1 / 3)  # Variable intervals

    # --- Human Engagement (at content-driven moments) ---
    # Humans like at the end or after a great moment
    if random.random() < 0.15:  # Natural like rate ~15%
        session.engagement_events.append(EngagementEvent(
            action="like",
            timestamp=session.session_duration * random.gauss(0.85, 0.1),
            video_watch_percent=random.gauss(0.85, 0.1),
            time_since_page_load=session.session_duration * 0.85
        ))

    return session


def print_report(report):
    """Pretty-print a ThreatReport."""
    threat_colors = {
        "clean": "\033[92m",
        "low": "\033[93m",
        "medium": "\033[33m",
        "high": "\033[91m",
        "critical": "\033[95m",
    }
    reset = "\033[0m"
    color = threat_colors.get(report.threat_level.value, "")

    print(f"\n{'='*70}")
    print(f"  Session: {report.session_id}")
    print(f"  Threat Level: {color}{report.threat_level.value.upper()}{reset}")
    print(f"  Composite Score: {report.composite_score:.2%}")
    print(f"{'='*70}")

    print(f"\n  Category Scores:")
    for cat, score in report.category_scores.items():
        bar_len = int(score * 30)
        bar = "█" * bar_len + "░" * (30 - bar_len)
        print(f"    {cat:30s} [{bar}] {score:.1%}")

    if report.signals:
        print(f"\n  Top Signals ({len(report.signals)} total):")
        sorted_signals = sorted(
            report.signals,
            key=lambda s: s.confidence * s.severity,
            reverse=True
        )[:8]
        for s in sorted_signals:
            strength = s.confidence * s.severity
            print(f"    • [{s.category.value:20s}] {s.signal_name}")
            print(f"      Confidence: {s.confidence:.0%} | Severity: {s.severity:.0%} | Strength: {strength:.0%}")
            print(f"      {s.description}")

    print(f"\n  Recommendation: {report.recommendation}")
    print()


def main():
    print("\n" + "=" * 70)
    print("  YouTube Shield — Bot Detection System Demo")
    print("=" * 70)

    analyzer = ThreatAnalyzer()

    # --- Analyze a bot session ---
    print("\n📡 Generating bot session (mimicking YoutubeBot patterns)...")
    bot_session = generate_bot_session()
    bot_report = analyzer.analyze_session(bot_session)
    print_report(bot_report)

    # --- Analyze a human session ---
    print("\n👤 Generating human session (natural browsing patterns)...")
    human_session = generate_human_session()
    human_report = analyzer.analyze_session(human_session)
    print_report(human_report)

    # --- Batch analysis ---
    print("\n📊 Running batch analysis (20 bot + 10 human sessions)...")
    all_sessions = (
        [generate_bot_session() for _ in range(20)]
        + [generate_human_session() for _ in range(10)]
    )
    batch_result = analyzer.analyze_batch(all_sessions)

    summary = batch_result["summary"]
    print(f"\n  Batch Summary:")
    print(f"    Total sessions analyzed: {summary['total_sessions']}")
    print(f"    Bot sessions detected:   {summary['bot_sessions']}")
    print(f"    Bot rate:                {summary['bot_rate']:.1%}")
    print(f"    Mean threat score:       {summary['mean_threat_score']:.2%}")
    print(f"    Max threat score:        {summary['max_threat_score']:.2%}")
    print(f"\n  Threat Distribution:")
    for level, count in summary["threat_distribution"].items():
        bar = "█" * (count * 2)
        print(f"    {level:10s}: {bar} ({count})")

    if batch_result["batch_signals"]:
        print(f"\n  Cross-Session Signals:")
        for s in batch_result["batch_signals"]:
            print(f"    • {s.signal_name}: {s.description}")

    print()


if __name__ == "__main__":
    main()
