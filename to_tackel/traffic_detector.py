"""
YouTube Shield - Traffic Source Verification Detector
Validates referrer authenticity and detects spoofed traffic sources.
Directly counters techniques from bot/humanizer/referrer.py.
"""

import re
from urllib.parse import urlparse, parse_qs
from typing import Optional
from models import (
    SessionData, TrafficSource, DetectionSignal, DetectionCategory
)


# Known referrer patterns for real traffic
VALID_GOOGLE_REFERRERS = re.compile(
    r"^https?://(www\.)?google\.[a-z.]+/(search|url|webhp)"
)
VALID_FACEBOOK_REFERRERS = re.compile(
    r"^https?://(www\.|l\.|lm\.)?facebook\.com/"
)
VALID_TWITTER_REFERRERS = re.compile(
    r"^https?://(www\.)?(twitter\.com|t\.co|x\.com)/"
)
VALID_REDDIT_REFERRERS = re.compile(
    r"^https?://(www\.|old\.)?reddit\.com/"
)

# Google search referrers include specific parameters
GOOGLE_REQUIRED_PARAMS = {"q"}  # Real Google referrers have a query param

# Facebook click IDs
FACEBOOK_CLICK_PARAMS = {"fbclid"}

# Suspicious patterns
DIRECT_NAVIGATION_WITH_UTM = re.compile(r"utm_(source|medium|campaign)=")


class TrafficDetector:
    """
    Detects spoofed traffic sources by validating referrer headers,
    checking for impossible parameter combinations, and correlating
    traffic patterns.
    """

    def __init__(self, config: Optional[dict] = None):
        self.config = config or {}
        self.signals: list[DetectionSignal] = []

    def analyze(self, session: SessionData) -> list[DetectionSignal]:
        """Run all traffic source verification checks."""
        self.signals = []

        self._check_referrer_integrity(session.traffic_source)
        self._check_google_referrer(session.traffic_source)
        self._check_facebook_referrer(session.traffic_source)
        self._check_utm_consistency(session.traffic_source)
        self._check_timing_anomalies(session)
        self._check_referrer_header_vs_landing(session.traffic_source)
        self._check_navigation_pattern(session)

        return self.signals

    def _add_signal(self, name: str, confidence: float, severity: float,
                    description: str, evidence: dict = None):
        self.signals.append(DetectionSignal(
            category=DetectionCategory.TRAFFIC,
            signal_name=name,
            confidence=min(1.0, max(0.0, confidence)),
            severity=min(1.0, max(0.0, severity)),
            description=description,
            evidence=evidence or {}
        ))

    # ---------------------------------------------------------------
    # Detection 1: Referrer Header Basic Integrity
    # ---------------------------------------------------------------
    def _check_referrer_integrity(self, source: TrafficSource):
        """
        Bots set document.referrer via JS injection or header spoofing.
        Check for structurally invalid referrers.
        """
        ref = source.referrer
        if not ref:
            return  # Direct traffic is valid

        try:
            parsed = urlparse(ref)
        except Exception:
            self._add_signal(
                "referrer_malformed",
                confidence=0.9, severity=0.7,
                description="Referrer URL is structurally malformed",
                evidence={"referrer": ref[:200]}
            )
            return

        # Check for missing scheme
        if not parsed.scheme:
            self._add_signal(
                "referrer_no_scheme",
                confidence=0.7, severity=0.5,
                description="Referrer URL has no scheme (http/https)",
                evidence={"referrer": ref[:200]}
            )

        # Check for localhost or internal IPs in referrer
        if parsed.hostname in ("localhost", "127.0.0.1", "0.0.0.0"):
            self._add_signal(
                "referrer_localhost",
                confidence=0.95, severity=0.9,
                description="Referrer points to localhost — indicates local bot operation",
                evidence={"referrer": ref[:200]}
            )

        # Check for suspiciously long referrer (bots may inject junk params)
        if len(ref) > 2000:
            self._add_signal(
                "referrer_excessively_long",
                confidence=0.6, severity=0.4,
                description="Referrer URL is unusually long (>2000 chars)",
                evidence={"length": len(ref)}
            )

    # ---------------------------------------------------------------
    # Detection 2: Google Search Referrer Validation
    # Bot creates fake Google search referrers but may miss details.
    # ---------------------------------------------------------------
    def _check_google_referrer(self, source: TrafficSource):
        ref = source.referrer
        if not ref or "google" not in ref.lower():
            return

        parsed = urlparse(ref)
        params = parse_qs(parsed.query)

        # Real Google search referrers in 2024+ are heavily stripped
        # They typically only contain minimal params or no params at all
        # (Google stripped query params from referrers years ago)

        # If referrer claims to be Google search WITH full query params,
        # it's likely spoofed (Google hasn't passed these since ~2012)
        if VALID_GOOGLE_REFERRERS.match(ref):
            if "q" in params and len(params.get("q", [""])[0]) > 0:
                self._add_signal(
                    "google_referrer_has_query",
                    confidence=0.85, severity=0.8,
                    description=(
                        "Google search referrer contains query parameter 'q' — "
                        "Google stripped this from referrers years ago"
                    ),
                    evidence={
                        "referrer": ref[:200],
                        "query_param": params["q"][0][:50]
                    }
                )

        # Check for mismatched Google TLD and user's geo
        # e.g., google.co.jp referrer but user geo is Germany
        google_tld_match = re.search(r"google\.([a-z.]+)/", ref)
        if google_tld_match:
            tld = google_tld_match.group(1)
            # Store for cross-reference with IP geo (done in analyzer)
            if tld not in ("com", "com.au", "co.uk", "ca", "de", "fr", "co.jp"):
                # Unusual TLD — flag for geo correlation
                self._add_signal(
                    "google_unusual_tld",
                    confidence=0.3, severity=0.2,
                    description=f"Google referrer uses uncommon TLD: .{tld}",
                    evidence={"tld": tld, "referrer": ref[:200]}
                )

    # ---------------------------------------------------------------
    # Detection 3: Facebook Referrer Validation
    # Bot may fake Facebook referrers but miss l.facebook.com pattern.
    # ---------------------------------------------------------------
    def _check_facebook_referrer(self, source: TrafficSource):
        ref = source.referrer
        if not ref or "facebook" not in ref.lower():
            return

        parsed = urlparse(ref)
        params = parse_qs(parsed.query)

        # Real Facebook outbound clicks go through l.facebook.com or lm.facebook.com
        # Direct www.facebook.com referrers are unusual for outbound clicks
        if parsed.hostname == "www.facebook.com" and "/l.php" not in parsed.path:
            # Check if this looks like it should be an outbound click
            if not any(p in parsed.path for p in ["/watch", "/video", "/reel"]):
                self._add_signal(
                    "facebook_referrer_not_redirect",
                    confidence=0.5, severity=0.4,
                    description=(
                        "Facebook referrer uses www.facebook.com directly instead of "
                        "the expected l.facebook.com redirect pattern"
                    ),
                    evidence={"referrer": ref[:200]}
                )

        # Check for fbclid — real Facebook clicks include this
        landing_params = parse_qs(urlparse(source.landing_url).query) if source.landing_url else {}
        if "facebook" in ref.lower() and "fbclid" not in landing_params:
            self._add_signal(
                "facebook_missing_fbclid",
                confidence=0.6, severity=0.5,
                description="Traffic claims Facebook origin but landing URL lacks fbclid parameter",
                evidence={"referrer": ref[:200], "landing": source.landing_url[:200] if source.landing_url else ""}
            )

    # ---------------------------------------------------------------
    # Detection 4: UTM Parameter Consistency
    # Bots may add UTM params that conflict with the referrer.
    # ---------------------------------------------------------------
    def _check_utm_consistency(self, source: TrafficSource):
        ref = source.referrer

        # UTM source should match referrer
        if source.utm_source and ref:
            ref_domain = urlparse(ref).hostname or ""

            source_map = {
                "google": "google",
                "facebook": "facebook",
                "twitter": "twitter",
                "reddit": "reddit",
                "instagram": "instagram",
            }

            for utm_val, domain_part in source_map.items():
                if source.utm_source.lower() == utm_val and domain_part not in ref_domain.lower():
                    self._add_signal(
                        "utm_referrer_mismatch",
                        confidence=0.75, severity=0.65,
                        description=(
                            f"utm_source='{source.utm_source}' contradicts "
                            f"referrer domain '{ref_domain}'"
                        ),
                        evidence={
                            "utm_source": source.utm_source,
                            "referrer_domain": ref_domain
                        }
                    )
                    break

        # Direct navigation with UTM params is suspicious
        if not ref and source.utm_source:
            self._add_signal(
                "direct_with_utm",
                confidence=0.55, severity=0.45,
                description="Direct navigation (no referrer) but UTM parameters present",
                evidence={"utm_source": source.utm_source, "utm_medium": source.utm_medium}
            )

    # ---------------------------------------------------------------
    # Detection 5: Timing Anomalies
    # Time from referrer click to page load should be realistic.
    # ---------------------------------------------------------------
    def _check_timing_anomalies(self, session: SessionData):
        source = session.traffic_source
        if not source.referrer or not source.entry_timestamp:
            return

        # Page load time should be reasonable (0.5s - 30s)
        if session.page_load_time > 0:
            if session.page_load_time < 0.1:
                self._add_signal(
                    "page_load_too_fast",
                    confidence=0.7, severity=0.6,
                    description="Page load completed in <100ms — suggests pre-loaded or cached bot session",
                    evidence={"load_time_s": round(session.page_load_time, 3)}
                )

    # ---------------------------------------------------------------
    # Detection 6: Referrer Header vs. Landing URL
    # Spoofed referrers may not match what the landing URL expects.
    # ---------------------------------------------------------------
    def _check_referrer_header_vs_landing(self, source: TrafficSource):
        if not source.referrer or not source.landing_url:
            return

        # If landing URL has a 'ref' or 'source' param, it should
        # roughly match the referrer header
        landing_params = parse_qs(urlparse(source.landing_url).query)

        for param in ["ref", "source", "src"]:
            if param in landing_params:
                param_val = landing_params[param][0].lower()
                ref_domain = (urlparse(source.referrer).hostname or "").lower()
                if param_val and ref_domain and param_val not in ref_domain:
                    self._add_signal(
                        "landing_param_referrer_mismatch",
                        confidence=0.6, severity=0.5,
                        description=(
                            f"Landing URL param '{param}={landing_params[param][0]}' "
                            f"doesn't match referrer domain '{ref_domain}'"
                        ),
                        evidence={
                            "param": param,
                            "param_value": landing_params[param][0],
                            "referrer_domain": ref_domain
                        }
                    )

    # ---------------------------------------------------------------
    # Detection 7: Navigation Pattern (Warmup Detection)
    # Bot visits YouTube homepage first, watches warmup videos,
    # then navigates to target. Real users typically arrive directly.
    # ---------------------------------------------------------------
    def _check_navigation_pattern(self, session: SessionData):
        """
        Detect the warmup pattern: homepage → random videos → target.
        This is tracked via the session's playback events and page navigations.
        """
        events = session.playback_events
        if len(events) < 2:
            return

        # If session shows multiple different videos watched in quick
        # succession before the main video, it suggests warmup behavior.
        # This is detected via the engagement analyzer at the batch level.
        # Here we flag individual sessions with very short "warmup" views.
        video_segments = []
        current_segment_start = events[0].wall_time

        for i in range(1, len(events)):
            # Large jump in video time but small wall time = new video
            time_jump = abs(events[i].video_time - events[i-1].video_time)
            wall_gap = events[i].wall_time - events[i-1].wall_time

            if time_jump > 60 and wall_gap < 5:
                video_segments.append(events[i].wall_time - current_segment_start)
                current_segment_start = events[i].wall_time

        # Multiple very short segments before a long one = warmup pattern
        if len(video_segments) >= 2:
            short_segments = [s for s in video_segments[:-1] if s < 30]
            if len(short_segments) >= 2:
                self._add_signal(
                    "warmup_pattern_detected",
                    confidence=0.7, severity=0.65,
                    description=(
                        f"Session shows {len(short_segments)} short video views "
                        f"before the main content — consistent with bot warmup behavior"
                    ),
                    evidence={
                        "short_segments": len(short_segments),
                        "segment_durations": [round(s, 1) for s in video_segments]
                    }
                )
