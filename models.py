"""
YouTube Shield - Data Models
Defines the core data structures for session analysis and threat scoring.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
from datetime import datetime


class ThreatLevel(Enum):
    CLEAN = "clean"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class DetectionCategory(Enum):
    FINGERPRINT = "fingerprint_spoofing"
    BEHAVIOR = "bot_behavior"
    TRAFFIC = "traffic_source"
    ENGAGEMENT = "engagement_fraud"


@dataclass
class MouseEvent:
    x: float
    y: float
    timestamp: float
    event_type: str  # "move", "click", "scroll"
    velocity: float = 0.0
    acceleration: float = 0.0


@dataclass
class ScrollEvent:
    direction: str  # "up" or "down"
    delta: float
    timestamp: float
    viewport_position: float  # 0.0 to 1.0


@dataclass
class PlaybackEvent:
    video_time: float
    wall_time: float
    state: str  # "playing", "paused", "buffering", "seeking"
    is_ad: bool = False


@dataclass
class EngagementEvent:
    action: str  # "like", "subscribe", "comment"
    timestamp: float
    video_watch_percent: float
    time_since_page_load: float


@dataclass
class FingerprintData:
    """Browser fingerprint collected from the client."""
    user_agent: str = ""
    platform: str = ""
    hardware_concurrency: int = 0
    device_memory: float = 0.0
    languages: list = field(default_factory=list)
    screen_width: int = 0
    screen_height: int = 0
    avail_width: int = 0
    avail_height: int = 0
    color_depth: int = 0
    webgl_vendor: str = ""
    webgl_renderer: str = ""
    canvas_hash: str = ""
    audio_hash: str = ""
    timezone: str = ""
    do_not_track: Optional[str] = None
    plugins_count: int = 0
    webdriver_flag: Optional[bool] = None
    automation_flags: dict = field(default_factory=dict)


@dataclass
class TrafficSource:
    referrer: str = ""
    utm_source: str = ""
    utm_medium: str = ""
    utm_campaign: str = ""
    landing_url: str = ""
    entry_timestamp: float = 0.0


@dataclass
class SessionData:
    """Complete session data for a single viewer session."""
    session_id: str = ""
    video_id: str = ""
    timestamp: datetime = field(default_factory=datetime.now)
    ip_address: str = ""
    fingerprint: FingerprintData = field(default_factory=FingerprintData)
    traffic_source: TrafficSource = field(default_factory=TrafficSource)
    mouse_events: list[MouseEvent] = field(default_factory=list)
    scroll_events: list[ScrollEvent] = field(default_factory=list)
    playback_events: list[PlaybackEvent] = field(default_factory=list)
    engagement_events: list[EngagementEvent] = field(default_factory=list)
    cookies_present: bool = False
    session_duration: float = 0.0
    page_load_time: float = 0.0


@dataclass
class DetectionSignal:
    """A single detection signal from any detector."""
    category: DetectionCategory
    signal_name: str
    confidence: float  # 0.0 to 1.0
    severity: float    # 0.0 to 1.0
    description: str
    evidence: dict = field(default_factory=dict)


@dataclass
class ThreatReport:
    """Aggregated threat assessment for a session."""
    session_id: str
    timestamp: datetime
    threat_level: ThreatLevel
    composite_score: float  # 0.0 to 1.0
    signals: list[DetectionSignal] = field(default_factory=list)
    category_scores: dict = field(default_factory=dict)
    recommendation: str = ""

    @property
    def is_bot(self) -> bool:
        return self.threat_level in (ThreatLevel.HIGH, ThreatLevel.CRITICAL)
