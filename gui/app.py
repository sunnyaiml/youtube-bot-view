"""
Main Application - YouTube View Bot GUI
Premium dashboard for managing view campaigns
"""

import customtkinter as ctk
import threading
import queue
import random
from typing import Optional, Callable
from datetime import datetime

from .theme import AppTheme as Theme
from .components import (
    ModernCard, ModernEntry, ModernButton, StatusBadge,
    SectionHeader, ProviderCard, LoadingSpinner
)
from .workers_panel import WorkersPanel
from .env_manager import EnvManager
from .setup_wizard import WelcomeWizard, ProviderSetupDialog


# ═══════════════════════════════════════════════════════════
#  SETTINGS PANEL
# ═══════════════════════════════════════════════════════════

class SettingsPanel(ctk.CTkScrollableFrame):
    """Scrollable settings panel for bot configuration."""

    def __init__(self, master, env_manager: EnvManager, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)

        self.env_manager = env_manager
        self.switches = {}
        self.entries = {}
        self._file_editors = []

        self._build_ui()

    # ─── UI Builder ───────────────────────────────────────

    def _build_ui(self):
        """Build settings UI."""

        # ─── Top Save Button ───
        top_save = ctk.CTkFrame(self, fg_color="transparent")
        top_save.pack(fill="x", pady=(0, Theme.PAD_MD))
        
        ModernButton(
            top_save,
            text="SAVE ALL SETTINGS",
            style="primary",
            icon="💾",
            width=200,
            height=40,
            command=self._save_and_confirm
        ).pack(side="right")

        self.top_save_status = ctk.CTkLabel(
            top_save,
            text="",
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_SM),
            text_color=Theme.SUCCESS
        )
        self.top_save_status.pack(side="right", padx=Theme.PAD_MD)

        ctk.CTkLabel(
            top_save,
            text="Configure Bot Settings",
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_LG, "bold"),
            text_color=Theme.TEXT_PRIMARY
        ).pack(side="left", anchor="w")

        # ── Bot Behavior ──
        SectionHeader(
            self,
            title="🎭 Bot Behavior",
            subtitle="Core detection-avoidance and browsing settings"
        ).pack(fill="x", pady=(0, Theme.PAD_MD))

        behavior_card = ModernCard(self, show_border=True)
        behavior_card.pack(fill="x", pady=(0, Theme.PAD_LG))

        self._create_browser_selector(behavior_card.content)

        for key, label, desc in [
            ('HEADLESS_MODE',              '🖥️ Headless Mode',          'Run browser in background for stealth'),
            ('ENABLE_HUMANIZATION',        '🎭 Human-like Behavior',    'Simulate mouse movements, scrolling, pauses'),
            ('ENABLE_REFERRER_SPOOFING',   '🔗 Traffic Source Spoof',   'Fake referrer headers (Google, Twitter, etc.)'),
            ('ENABLE_UA_ROTATION',         '🔄 User-Agent Rotation',    'Randomize browser user-agent strings'),
            ('ENABLE_FINGERPRINT_SPOOFING','🕵️ Fingerprint Spoofing',  'Mask canvas/audio fingerprints'),
            ('ENABLE_SMART_WAITING',       '⏳ Smart Waiting',          'Wait for video elements to fully load'),
            ('ENABLE_KEYWORD_SEARCH',      '🔍 Keyword Search',         'Simulate YouTube search before watching'),
        ]:
            self._create_switch_row(behavior_card.content, key, label, desc)

        # ── Timing & Constants ──
        SectionHeader(
            self,
            title="⏱️ Timing & Constants",
            subtitle="Control delays and randomization"
        ).pack(fill="x", pady=(Theme.PAD_LG, Theme.PAD_MD))

        timing_card = ModernCard(self, show_border=True)
        timing_card.pack(fill="x", pady=(0, Theme.PAD_LG))

        for key, label, default in [
            ('DURATION_VARIANCE_PERCENT', 'Duration Variance (%)', '20'),
            ('DELAY_BETWEEN_INSTANCES',   'Delay Between Views (s)', '5'),
            ('KEYWORD_SEARCH_CHANCE',     'Keyword Search Chance (%)', '50'),
        ]:
            self._create_number_row(timing_card.content, key, label, default)

        # ── Keyword Editor ──
        self._create_file_editor(
            title="🔍 Search Keywords",
            subtitle="Keywords for organic search simulation (one per line)",
            file_path_key='KEYWORDS_FILE_PATH',
            default_path='./settings/keywords.txt',
            attr_name='keyword_text'
        )

        # ── Engagement & Warm-up ──
        SectionHeader(
            self,
            title="💬 Engagement & Warm-up",
            subtitle="Control likes, subscribes, comments and session warm-up"
        ).pack(fill="x", pady=(Theme.PAD_LG, Theme.PAD_MD))

        eng_card = ModernCard(self, show_border=True)
        eng_card.pack(fill="x", pady=(0, Theme.PAD_LG))

        self._create_switch_row(eng_card.content, 'ENABLE_ENGAGEMENT',
                                '💬 Enable Engagement',
                                'Perform likes, subscribes, comments on target videos')

        for key, label, default in [
            ('ENGAGEMENT_LIKE_CHANCE',      '👍 Like Chance (%)',      '30'),
            ('ENGAGEMENT_SUBSCRIBE_CHANCE', '🔔 Subscribe Chance (%)', '10'),
            ('ENGAGEMENT_COMMENT_CHANCE',   '💬 Comment Chance (%)',   '5'),
        ]:
            self._create_number_row(eng_card.content, key, label, default)

        # Comment editor
        self._create_file_editor(
            title="💬 Comment Templates",
            subtitle="Comments randomly posted on videos (one per line)",
            file_path_key='COMMENTS_FILE_PATH',
            default_path='./settings/comments.txt',
            attr_name='comment_text'
        )

        # Warm-up card
        warmup_card = ModernCard(self, show_border=True)
        warmup_card.pack(fill="x", pady=(0, Theme.PAD_LG))

        self._create_switch_row(warmup_card.content, 'ENABLE_WARMUP',
                                '🔥 Session Warm-up',
                                'Watch random videos before target to build session trust')
        self._create_switch_row(warmup_card.content, 'WARMUP_BROWSE_HOME',
                                '🏠 Browse YouTube Home',
                                'Visit the homepage first to appear more natural')

        self._create_number_row(warmup_card.content, 'WARMUP_VIDEO_COUNT',
                                'Warm-up Videos to Watch', '2')

        # Warm-up video editor
        self._create_file_editor(
            title="🔥 Warm-up Video URLs",
            subtitle="YouTube URLs for warm-up watching (one per line)",
            file_path_key='WARMUP_VIDEOS_PATH',
            default_path='./settings/warm_up_videos.txt',
            attr_name='warmup_text'
        )

        # ── Geographic Targeting ──
        SectionHeader(
            self,
            title="🌍 Geographic Targeting",
            subtitle="Route views through specific countries for regional relevance"
        ).pack(fill="x", pady=(Theme.PAD_LG, Theme.PAD_MD))

        geo_card = ModernCard(self, show_border=True)
        geo_card.pack(fill="x", pady=(0, Theme.PAD_LG))

        self._create_switch_row(geo_card.content, 'ENABLE_GEO_TARGETING',
                                '🌍 Enable Geo-Targeting',
                                'Filter proxies by country for location-specific views')

        self._create_dropdown_row(geo_card.content, 'GEO_PRESET', 'Region Preset',
                                  ['us_focused', 'global_english', 'europe_focused',
                                   'asia_focused', 'worldwide'], 'us_focused')

        self._create_text_row(geo_card.content, 'TARGET_COUNTRIES',
                              'Target Countries (codes)', 'US,CA,GB')

        # ── Parallel Execution & Scheduling ──
        SectionHeader(
            self,
            title="⚡ Parallel Execution & Scheduling",
            subtitle="Control concurrency and view distribution over time"
        ).pack(fill="x", pady=(Theme.PAD_LG, Theme.PAD_MD))

        par_card = ModernCard(self, show_border=True)
        par_card.pack(fill="x", pady=(0, Theme.PAD_LG))

        for key, label, default in [
            ('MAX_CONCURRENT_VIEWS',  '🖥️ Max Concurrent Browsers', '3'),
            ('STAGGER_START_MIN',     '⏱️ Stagger Start Min (s)',   '5'),
            ('STAGGER_START_MAX',     '⏱️ Stagger Start Max (s)',   '15'),
            ('MIN_VIEWS_PER_HOUR',    '📉 Min Views/Hour',          '5'),
            ('MAX_VIEWS_PER_HOUR',    '📈 Max Views/Hour',          '30'),
        ]:
            self._create_number_row(par_card.content, key, label, default)

        self._create_dropdown_row(par_card.content, 'SCHEDULE_PATTERN',
                                  'Schedule Pattern',
                                  ['uniform', 'natural', 'burst', 'gradual', 'random'],
                                  'natural')

        # ── Session Persistence ──
        SectionHeader(
            self,
            title="🗂️ Session Persistence",
            subtitle="Reuse browser profiles to simulate returning viewers"
        ).pack(fill="x", pady=(Theme.PAD_LG, Theme.PAD_MD))

        sess_card = ModernCard(self, show_border=True)
        sess_card.pack(fill="x", pady=(0, Theme.PAD_LG))

        self._create_switch_row(sess_card.content, 'ENABLE_SESSION_PERSISTENCE',
                                '🗂️ Enable Session Persistence',
                                'Save and reuse browser profiles across campaigns')

        self._create_number_row(sess_card.content, 'RETURNING_USER_CHANCE',
                                'Returning User Chance (%)', '40')

        # ── Gray Hat Boost ──
        SectionHeader(
            self,
            title="🔥 Gray Hat Boost",
            subtitle="Advanced techniques for aggressive view generation"
        ).pack(fill="x", pady=(Theme.PAD_LG, Theme.PAD_MD))

        gh_card = ModernCard(self, show_border=True)
        gh_card.pack(fill="x", pady=(0, Theme.PAD_LG))

        self._create_switch_row(gh_card.content, 'ENABLE_GRAY_HAT',
                                '🚀 Enable Gray Hat Booster',
                                'Activate advanced rotation and parallel methods')

        self._create_number_row(gh_card.content, 'GRAY_HAT_MAX_PARALLEL',
                                'Max Parallel Engines', '3')

        self._create_text_row(gh_card.content, 'GRAY_HAT_METHOD_WEIGHTS',
                              'Method Weights',
                              'direct:35,embed:15,multi_browser:25,search:15,incognito:10')

        # ── Save Button ──
        save_frame = ctk.CTkFrame(self, fg_color="transparent")
        save_frame.pack(fill="x", pady=(Theme.PAD_LG, Theme.PAD_XL))

        self.save_status = ctk.CTkLabel(
            save_frame,
            text="",
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_SM),
            text_color=Theme.SUCCESS
        )
        self.save_status.pack(side="left", padx=Theme.PAD_MD)

        ModernButton(
            save_frame,
            text="SAVE ALL SETTINGS",
            style="primary",
            icon="💾",
            width=250,
            command=self._save_and_confirm
        ).pack(side="right")

    # ─── Helper: Text Row ─────────────────────────────────

    def _create_text_row(self, parent, key: str, label: str, default: str):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=Theme.PAD_SM)

        ctk.CTkLabel(row, text=label,
                     font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_MD),
                     text_color=Theme.TEXT_PRIMARY).pack(side="left")

        current = self.env_manager.get(key, default)
        entry = ctk.CTkEntry(row, width=350, height=Theme.INPUT_HEIGHT,
                             fg_color=Theme.BG_ELEVATED,
                             border_color=Theme.BORDER_DEFAULT,
                             text_color=Theme.TEXT_PRIMARY,
                             corner_radius=Theme.RADIUS_SM)
        entry.insert(0, current)
        entry.pack(side="right")
        self.entries[key] = entry

    # ─── Helper: Switch Row ───────────────────────────────

    def _create_switch_row(self, parent, key: str, label: str, description: str):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=Theme.PAD_SM)

        left = ctk.CTkFrame(row, fg_color="transparent")
        left.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(left, text=label,
                     font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_MD, "bold"),
                     text_color=Theme.TEXT_PRIMARY).pack(anchor="w")

        ctk.CTkLabel(left, text=description,
                     font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_SM),
                     text_color=Theme.TEXT_MUTED).pack(anchor="w")

        current = self.env_manager.get(key, 'false').lower() == 'true'

        switch = ctk.CTkSwitch(row, text="", width=50,
                               progress_color=Theme.SUCCESS,
                               command=lambda k=key: self._on_switch_change(k))
        switch.pack(side="right")
        if current:
            switch.select()
        self.switches[key] = switch

    # ─── Helper: Number Row ───────────────────────────────

    def _create_number_row(self, parent, key: str, label: str, default: str):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=Theme.PAD_SM)

        ctk.CTkLabel(row, text=label,
                     font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_MD),
                     text_color=Theme.TEXT_PRIMARY).pack(side="left")

        current = self.env_manager.get(key, default)
        entry = ctk.CTkEntry(row, width=100, height=Theme.INPUT_HEIGHT,
                             fg_color=Theme.BG_ELEVATED,
                             border_color=Theme.BORDER_DEFAULT,
                             text_color=Theme.TEXT_PRIMARY,
                             corner_radius=Theme.RADIUS_SM)
        entry.insert(0, current)
        entry.pack(side="right")
        self.entries[key] = entry

    # ─── Helper: Dropdown Row ─────────────────────────────

    def _create_dropdown_row(self, parent, key: str, label: str,
                             options: list, default: str):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=Theme.PAD_SM)

        ctk.CTkLabel(row, text=label,
                     font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_MD),
                     text_color=Theme.TEXT_PRIMARY).pack(side="left")

        current = self.env_manager.get(key, default)
        if current not in options:
            current = default

        dropdown = ctk.CTkOptionMenu(
            row, values=options, width=200, height=Theme.INPUT_HEIGHT,
            fg_color=Theme.BG_ELEVATED,
            button_color=Theme.PRIMARY,
            button_hover_color=Theme.PRIMARY_HOVER,
            text_color=Theme.TEXT_PRIMARY,
            corner_radius=Theme.RADIUS_SM,
            command=lambda val, k=key: self.env_manager.set(k, val))
        dropdown.set(current)
        dropdown.pack(side="right")
        self.entries[key] = dropdown

    # ─── Helper: File Editor ──────────────────────────────

    def _create_file_editor(self, title, subtitle, file_path_key,
                            default_path, attr_name):
        card = ModernCard(self, title=title, subtitle=subtitle,
                          show_border=True)
        card.pack(fill="x", pady=(0, Theme.PAD_SM))

        file_path = self.env_manager.get(file_path_key, default_path)
        full_path = self.env_manager.env_path.parent / file_path

        initial = ""
        if full_path.exists():
            try:
                initial = full_path.read_text(encoding='utf-8')
            except Exception:
                pass

        text_box = ctk.CTkTextbox(
            card.content, height=120,
            fg_color=Theme.BG_ELEVATED,
            text_color=Theme.TEXT_SECONDARY,
            font=(Theme.FONT_FAMILY_MONO, Theme.FONT_SIZE_SM),
            corner_radius=Theme.RADIUS_SM,
            border_width=1, border_color=Theme.BORDER_DEFAULT)
        text_box.insert("1.0", initial)
        text_box.pack(fill="x", pady=Theme.PAD_SM)

        setattr(self, attr_name, text_box)
        setattr(self, f'{attr_name}_path_key', file_path_key)
        setattr(self, f'{attr_name}_default_path', default_path)
        self._file_editors.append(attr_name)

    # ─── Helper: Browser Selector ─────────────────────────

    def _create_browser_selector(self, parent):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=Theme.PAD_SM)

        left = ctk.CTkFrame(row, fg_color="transparent")
        left.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(left, text="Browser Engines",
                     font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_MD, "bold"),
                     text_color=Theme.TEXT_PRIMARY).pack(anchor="w")
        ctk.CTkLabel(left, text="Select allowed browsers (randomly chosen per view)",
                     font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_SM),
                     text_color=Theme.TEXT_MUTED).pack(anchor="w")

        current_browsers = self.env_manager.get('BROWSER_TYPES', 'chrome').lower().split(',')
        current_browsers = [b.strip() for b in current_browsers if b.strip()]

        check_frame = ctk.CTkFrame(row, fg_color="transparent")
        check_frame.pack(side="right")

        self.browser_vars = {}
        for label, value in [('Chrome', 'chrome'), ('Firefox', 'firefox'), ('Edge', 'edge')]:
            var = ctk.BooleanVar(value=value in current_browsers)
            self.browser_vars[value] = var
            ctk.CTkCheckBox(
                check_frame, text=label, variable=var,
                font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_SM),
                width=80, checkbox_width=20, checkbox_height=20,
                fg_color=Theme.PRIMARY, hover_color=Theme.PRIMARY_HOVER
            ).pack(side="left", padx=Theme.PAD_XS)

    # ─── Callbacks ────────────────────────────────────────

    def _on_switch_change(self, key: str):
        switch = self.switches.get(key)
        if switch:
            self.env_manager.set(key, 'true' if switch.get() else 'false')

    def _save_and_confirm(self):
        saved = self.save_settings()
        msg = "✅ Settings saved!" if saved else "❌ Save failed"
        color = Theme.SUCCESS if saved else Theme.ERROR
        
        if hasattr(self, 'save_status'):
            self.save_status.configure(text=msg, text_color=color)
            self.after(3000, lambda: self.save_status.configure(text=""))
            
        if hasattr(self, 'top_save_status'):
            self.top_save_status.configure(text=msg, text_color=color)
            self.after(3000, lambda: self.top_save_status.configure(text=""))

    def save_settings(self) -> bool:
        """Save all settings."""
        # Save entries (text fields, number fields, dropdowns)
        for key, entry in self.entries.items():
            if isinstance(entry, ctk.CTkOptionMenu):
                value = entry.get()
            else:
                value = entry.get().strip()
            if value:
                self.env_manager.set(key, value)

        # Save browser types
        if hasattr(self, 'browser_vars'):
            selected = [v for v, var in self.browser_vars.items() if var.get()]
            if not selected:
                selected = ['chrome']
            self.env_manager.set('BROWSER_TYPES', ','.join(selected))

        # Save all file editors
        for attr_name in self._file_editors:
            text_box = getattr(self, attr_name, None)
            if text_box:
                try:
                    content = text_box.get("1.0", "end-1c")
                    path_key = getattr(self, f'{attr_name}_path_key')
                    default = getattr(self, f'{attr_name}_default_path')
                    fp = self.env_manager.get(path_key, default)
                    full_path = self.env_manager.env_path.parent / fp
                    full_path.parent.mkdir(parents=True, exist_ok=True)
                    with open(full_path, 'w', encoding='utf-8') as f:
                        f.write(content)
                except Exception as e:
                    print(f"Error saving {attr_name}: {e}")
                    return False

        return self.env_manager.save()


# ═══════════════════════════════════════════════════════════
#  PROXY PANEL
# ═══════════════════════════════════════════════════════════

class ProxyPanel(ctk.CTkFrame):
    """Panel for managing proxy providers."""

    def __init__(self, master, env_manager: EnvManager, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)

        self.env_manager = env_manager
        self._build_ui()

    def _build_ui(self):
        SectionHeader(
            self, title="🌐 Proxy Management",
            subtitle="Configure proxy providers for view rotation"
        ).pack(fill="x", pady=(0, Theme.PAD_MD))

        # Proxy count card
        self.count_card = ModernCard(self, show_border=True)
        self.count_card.pack(fill="x", pady=(0, Theme.PAD_LG))

        self.proxy_count_label = ctk.CTkLabel(
            self.count_card.content,
            text="Loading proxy status...",
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_LG),
            text_color=Theme.TEXT_SECONDARY
        )
        self.proxy_count_label.pack(anchor="w")

        # Buttons row
        btn_row = ctk.CTkFrame(self.count_card.content, fg_color="transparent")
        btn_row.pack(fill="x", pady=(Theme.PAD_MD, 0))

        ModernButton(btn_row, text="Bulk Import", style="accent", icon="📥",
                     width=140, command=self._bulk_import_proxies
                     ).pack(side="left", padx=(0, Theme.PAD_SM))

        ModernButton(btn_row, text="Clear Manual", style="danger", icon="🗑",
                     width=140, command=self._clear_manual_proxies
                     ).pack(side="left", padx=Theme.PAD_SM)

        ModernButton(btn_row, text="Refresh", style="ghost", icon="🔄",
                     width=120, command=self._refresh_and_count
                     ).pack(side="right")

        # Provider cards
        self.providers_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.providers_frame.pack(fill="both", expand=True, pady=Theme.PAD_MD)

        self._refresh_providers()
        self.after(500, self._refresh_and_count)

    def _bulk_import_proxies(self):
        BulkProxyDialog(self, on_import=self._on_proxies_imported)

    def _on_proxies_imported(self, count):
        self.proxy_count_label.configure(text=f"✅ Imported {count} proxies!")

    def _clear_manual_proxies(self):
        from bot.proxy.manager import ProxyManager
        pm = ProxyManager()
        pm.clear_proxies(provider='manual')
        self._refresh_and_count()

    def _refresh_and_count(self):
        self._refresh_providers()

        def count_proxies():
            try:
                from bot.proxy.manager import ProxyManager
                pm = ProxyManager()
                count = pm.get_proxy_count()
                self.after(0, lambda c=count: self._safe_update_label(
                    f"📊 {c} proxies available"))
            except Exception as e:
                err_msg = str(e)[:50]
                self.after(0, lambda m=err_msg: self._safe_update_label(
                    f"⚠ {m}"))

        threading.Thread(target=count_proxies, daemon=True).start()

    def _safe_update_label(self, text: str):
        try:
            if self.proxy_count_label.winfo_exists():
                self.proxy_count_label.configure(text=text)
        except Exception:
            pass

    def _refresh_providers(self):
        for w in self.providers_frame.winfo_children():
            w.destroy()

        active_providers = self.env_manager.get_active_providers()

        providers = [
            ('webshare', '🌐', 'Webshare.io'),
            ('brightdata', '💡', 'BrightData'),
            ('smartproxy', '🚀', 'SmartProxy'),
        ]

        row = ctk.CTkFrame(self.providers_frame, fg_color="transparent")
        row.pack(fill="x")

        for provider_key, icon, name in providers:
            is_configured, _ = self.env_manager.get_provider_status(provider_key)
            is_active = provider_key in active_providers

            card = ProviderCard(
                row,
                provider_name=provider_key,
                provider_icon=icon,
                is_configured=is_configured,
                is_active=is_active,
                on_configure=lambda p=provider_key: self._configure_provider(p),
                on_toggle=self._on_provider_toggle,
            )
            card.pack(side="left", fill="both", expand=True,
                      padx=(0, Theme.PAD_SM), pady=Theme.PAD_SM)

    def _configure_provider(self, provider: str):
        ProviderSetupDialog(
            self, provider=provider,
            env_manager=self.env_manager,
            on_save=lambda: self._refresh_and_count()
        )

    def _on_provider_toggle(self, provider: str, is_active: bool):
        current = self.env_manager.get_active_providers()
        if is_active and provider not in current:
            current.append(provider)
        elif not is_active and provider in current:
            current.remove(provider)
        self.env_manager.set_active_providers(current)
        self.env_manager.save()


# ═══════════════════════════════════════════════════════════
#  LIVE PROGRESS PANEL
# ═══════════════════════════════════════════════════════════

class LiveProgressPanel(ctk.CTkFrame):
    """Panel for displaying live campaign progress."""

    def __init__(self, master, on_stop: Optional[Callable] = None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.on_stop = on_stop
        self._message_queue = queue.Queue()
        self._running = False
        self._build_ui()
        self._poll_messages()

    def _build_ui(self):
        SectionHeader(
            self, title="📊 Live Progress",
            subtitle="Real-time campaign monitoring"
        ).pack(fill="x", pady=(0, Theme.PAD_MD))

        # Stats row
        stats_row = ctk.CTkFrame(self, fg_color="transparent")
        stats_row.pack(fill="x", pady=(0, Theme.PAD_LG))

        for attr, label, icon in [
            ('_views_label',      'Views',       '👁'),
            ('_success_label',    'Success Rate', '✅'),
            ('_time_label',       'Elapsed',      '⏱'),
        ]:
            card = ModernCard(stats_row, show_border=True)
            card.pack(side="left", fill="both", expand=True, padx=(0, Theme.PAD_SM))

            ctk.CTkLabel(card.content, text=icon,
                         font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_XXL)
                         ).pack(anchor="w")
            ctk.CTkLabel(card.content, text=label,
                         font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_SM),
                         text_color=Theme.TEXT_MUTED).pack(anchor="w")
            lbl = ctk.CTkLabel(card.content, text="—",
                               font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_XL, "bold"),
                               text_color=Theme.TEXT_PRIMARY)
            lbl.pack(anchor="w")
            setattr(self, attr, lbl)

        # Progress bar
        self._progress = ctk.CTkProgressBar(
            self, height=8,
            progress_color=Theme.PRIMARY,
            fg_color=Theme.BG_ELEVATED)
        self._progress.pack(fill="x", pady=Theme.PAD_MD)
        self._progress.set(0)

        self._progress_text = ctk.CTkLabel(
            self, text="Waiting to start…",
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_SM),
            text_color=Theme.TEXT_MUTED)
        self._progress_text.pack(anchor="w")

        # Log area
        log_card = ModernCard(self, title="Activity Log", show_border=True)
        log_card.pack(fill="both", expand=True, pady=Theme.PAD_MD)

        self._log_text = ctk.CTkTextbox(
            log_card.content, height=200,
            fg_color=Theme.BG_ELEVATED,
            text_color=Theme.ACCENT_GREEN,
            font=(Theme.FONT_FAMILY_MONO, Theme.FONT_SIZE_SM),
            corner_radius=Theme.RADIUS_SM, state="disabled")
        self._log_text.pack(fill="both", expand=True)

        # Stop button
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", pady=(Theme.PAD_MD, 0))

        self.stop_btn = ModernButton(
            btn_row, text="STOP CAMPAIGN", style="danger",
            icon="⏹", width=200, command=self._on_stop_click)
        self.stop_btn.pack(side="right")
        self.stop_btn.configure(state="disabled")

    def _on_stop_click(self):
        if self.on_stop:
            self.on_stop()

    def set_running(self, running: bool):
        self._running = running
        self.stop_btn.configure(state="normal" if running else "disabled")
        if running:
            self._start_time = datetime.now()
            self._total = 0
            self._current = 0
            self._success_count = 0

    def _log(self, message: str):
        self._log_text.configure(state="normal")
        ts = datetime.now().strftime("%H:%M:%S")
        self._log_text.insert("end", f"[{ts}] {message}\n")
        self._log_text.see("end")
        self._log_text.configure(state="disabled")

    def queue_update(self, msg_type: str, data):
        self._message_queue.put((msg_type, data))

    def _poll_messages(self):
        try:
            while True:
                try:
                    msg_type, data = self._message_queue.get_nowait()

                    if msg_type == "log":
                        self._log(data)
                    elif msg_type == "progress":
                        current, total, msg = data
                        self._update_progress_ui(current, total, msg)
                except queue.Empty:
                    break
        except Exception:
            pass
        self.after(100, self._poll_messages)

    def _update_progress_ui(self, current: int, total: int, message: str = ""):
        self._current = current
        self._total = total

        pct = current / total if total > 0 else 0
        self._progress.set(pct)
        self._progress_text.configure(text=f"{current}/{total} views ({pct*100:.0f}%)")

        self._views_label.configure(text=f"{current} / {total}")

        if "✓" in message:
            self._success_count = getattr(self, '_success_count', 0) + 1
        rate = (self._success_count / current * 100) if current > 0 else 0
        self._success_label.configure(text=f"{rate:.0f}%")

        elapsed = (datetime.now() - self._start_time).seconds if hasattr(self, '_start_time') else 0
        mins, secs = divmod(elapsed, 60)
        self._time_label.configure(text=f"{mins}m {secs}s")

        if message:
            self._log(message)


# ═══════════════════════════════════════════════════════════
#  CAMPAIGN PANEL
# ═══════════════════════════════════════════════════════════

class CampaignPanel(ctk.CTkFrame):
    """Panel for configuring and launching campaigns."""

    def __init__(self, master, env_manager: EnvManager,
                 on_start: Optional[Callable] = None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)

        self.env_manager = env_manager
        self.on_start = on_start
        self.is_running = False
        self.stop_flag = threading.Event()
        self.message_queue = queue.Queue()
        self._active_booster = None
        self._build_ui()
        self.after(100, self._poll_messages)

    def _build_ui(self):
        SectionHeader(
            self, title="▶ Launch Campaign",
            subtitle="Configure and start a new view campaign"
        ).pack(fill="x", pady=(0, Theme.PAD_MD))

        # Main card
        main_card = ModernCard(self, show_border=True)
        main_card.pack(fill="x", pady=(0, Theme.PAD_LG))
        content = main_card.content

        # URL
        self.url_entry = ModernEntry(
            content, label="YouTube Video URL",
            placeholder="https://www.youtube.com/watch?v=...", width=600)
        self.url_entry.pack(fill="x", pady=(0, Theme.PAD_MD))
        saved_url = self.env_manager.get('CAMPAIGN_VIDEO_URL', '')
        if saved_url:
            self.url_entry.entry.insert(0, saved_url)

        # Views + Duration row
        metrics_row = ctk.CTkFrame(content, fg_color="transparent")
        metrics_row.pack(fill="x", pady=(0, Theme.PAD_MD))

        # Views
        views_frame = ctk.CTkFrame(metrics_row, fg_color="transparent")
        views_frame.pack(side="left", fill="x", expand=True, padx=(0, Theme.PAD_SM))

        self.views_entry = ModernEntry(
            views_frame, label="Target Views",
            placeholder="10", width=200)
        self.views_entry.pack(fill="x")
        saved_views = self.env_manager.get('CAMPAIGN_TARGET_VIEWS', '')
        if saved_views:
            self.views_entry.entry.insert(0, saved_views)

        # Duration
        dur_frame = ctk.CTkFrame(metrics_row, fg_color="transparent")
        dur_frame.pack(side="left", fill="x", expand=True, padx=Theme.PAD_SM)

        self.duration_min = ModernEntry(
            dur_frame, label="Watch Duration Min (s)",
            placeholder="30", width=150)
        self.duration_min.pack(fill="x")
        saved_min = self.env_manager.get('CAMPAIGN_DURATION_MIN', '')
        if saved_min:
            self.duration_min.entry.insert(0, saved_min)

        dur_max_frame = ctk.CTkFrame(metrics_row, fg_color="transparent")
        dur_max_frame.pack(side="left", fill="x", expand=True, padx=(Theme.PAD_SM, 0))

        self.duration_max = ModernEntry(
            dur_max_frame, label="Watch Duration Max (s)",
            placeholder="120", width=150)
        self.duration_max.pack(fill="x")
        saved_max = self.env_manager.get('CAMPAIGN_DURATION_MAX', '')
        if saved_max:
            self.duration_max.entry.insert(0, saved_max)

        # Keywords
        kw_row = ctk.CTkFrame(content, fg_color="transparent")
        kw_row.pack(fill="x", pady=(0, Theme.PAD_MD))

        self.campaign_keywords = ModernEntry(
            kw_row,
            label="Campaign-Specific Search Keywords (Optional)",
            placeholder="keyword1, keyword2, keyword3 (overrides global settings)",
            width=600)
        self.campaign_keywords.pack(fill="x")
        saved_kw = self.env_manager.get('CAMPAIGN_KEYWORDS', '')
        if saved_kw:
            self.campaign_keywords.entry.insert(0, saved_kw)

        # Toggle row
        opts_row = ctk.CTkFrame(content, fg_color="transparent")
        opts_row.pack(fill="x", pady=Theme.PAD_LG)

        self.headless_var = ctk.BooleanVar(
            value=self.env_manager.get('HEADLESS_MODE', 'false').lower() == 'true')
        ctk.CTkSwitch(opts_row, text="Headless Mode",
                       variable=self.headless_var,
                       progress_color=Theme.SUCCESS
                       ).pack(side="left", padx=(0, Theme.PAD_LG))

        self.urban_vpn_var = ctk.BooleanVar(value=False)
        ctk.CTkSwitch(opts_row, text="Use Urban VPN",
                       variable=self.urban_vpn_var,
                       progress_color=Theme.ACCENT_ORANGE
                       ).pack(side="left", padx=Theme.PAD_LG)

        self.gray_hat_var = ctk.BooleanVar(
            value=self.env_manager.get('ENABLE_GRAY_HAT', 'true').lower() == 'true')
        ctk.CTkSwitch(opts_row, text="Gray Hat Boost 🔥",
                       variable=self.gray_hat_var,
                       progress_color=Theme.PRIMARY
                       ).pack(side="left", padx=Theme.PAD_LG)

        # Buttons
        btn_row = ctk.CTkFrame(content, fg_color="transparent")
        btn_row.pack(fill="x", pady=(Theme.PAD_LG, 0))

        self.start_btn = ModernButton(
            btn_row, text="START CAMPAIGN", style="primary",
            icon="▶", width=200, command=self._start_campaign)
        self.start_btn.pack(side="left")

        self.stop_btn = ModernButton(
            btn_row, text="STOP", style="danger",
            icon="⏹", width=120, command=self._stop_campaign)
        self.stop_btn.pack(side="left", padx=Theme.PAD_SM)
        self.stop_btn.configure(state="disabled")

        ModernButton(
            btn_row, text="SAVE", style="accent",
            icon="💾", width=120, command=self._save_campaign
        ).pack(side="left", padx=Theme.PAD_SM)

        self.campaign_status = ctk.CTkLabel(
            btn_row, text="",
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_SM),
            text_color=Theme.SUCCESS)
        self.campaign_status.pack(side="left", padx=Theme.PAD_SM)

        self.status_badge = StatusBadge(btn_row, "READY TO START", "neutral")
        self.status_badge.pack(side="right")

    def _save_campaign(self):
        """Save campaign fields to .env for persistence."""
        self.env_manager.set('CAMPAIGN_VIDEO_URL', self.url_entry.get().strip())
        self.env_manager.set('CAMPAIGN_TARGET_VIEWS', self.views_entry.get().strip())
        self.env_manager.set('CAMPAIGN_DURATION_MIN', self.duration_min.get().strip())
        self.env_manager.set('CAMPAIGN_DURATION_MAX', self.duration_max.get().strip())
        self.env_manager.set('CAMPAIGN_KEYWORDS', self.campaign_keywords.get().strip())
        self.env_manager.set('HEADLESS_MODE', str(self.headless_var.get()).lower())
        self.env_manager.set('ENABLE_GRAY_HAT', str(self.gray_hat_var.get()).lower())
        self.env_manager.save()
        # Flash feedback
        self.campaign_status.configure(text="Saved ✓")
        self.after(3000, lambda: self.campaign_status.configure(text=""))

    def _start_campaign(self):
        if self.is_running:
            return

        # Auto-save before starting
        self._save_campaign()

        url = self.url_entry.get().strip()
        if not url:
            self.status_badge.update_status("Invalid URL", "error")
            return

        try:
            views = int(self.views_entry.get())
            duration_min = int(self.duration_min.get())
            duration_max_val = self.duration_max.get().strip()
            if duration_max_val:
                duration = (duration_min + int(duration_max_val)) // 2
            else:
                duration = duration_min
        except ValueError:
            self.status_badge.update_status("Invalid Numbers", "error")
            return

        keywords = None
        kw_text = self.campaign_keywords.get().strip()
        if kw_text:
            keywords = [k.strip() for k in kw_text.split(',') if k.strip()]

        self.is_running = True
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.status_badge.update_status("RUNNING", "success")

        app = self.winfo_toplevel()
        if hasattr(app, 'progress_panel'):
            app.progress_panel.set_running(True)
            app._show_progress()

        if self.on_start:
            self.on_start(
                video_url=url, duration=duration, views=views,
                headless=self.headless_var.get(), no_proxy=False,
                search_keywords=keywords,
                gray_hat=self.gray_hat_var.get(),
                use_urban_vpn=self.urban_vpn_var.get())

    def _stop_campaign(self):
        if not self.is_running:
            return
        self.stop_flag.set()
        self.status_badge.update_status("STOPPING...", "warning")
        self.stop_btn.configure(state="disabled")

        app = self.winfo_toplevel()
        if hasattr(app, 'progress_panel'):
            app.progress_panel.queue_update("log", "⛔ Stopping campaign...")

        if self._active_booster:
            try:
                self._active_booster.stop()
                self._active_booster.cleanup()
                self._active_booster = None
            except:
                pass

        # Kill leftover browser processes
        self._kill_stale_browsers()

        self.is_running = False
        self.start_btn.configure(state="normal")
        self.status_badge.update_status("STOPPED", "warning")

        if hasattr(app, 'progress_panel'):
            app.progress_panel.queue_update("log", "🧹 All browsers closed.")
            app.progress_panel.set_running(False)

    @staticmethod
    def _kill_stale_browsers():
        """Kill orphaned driver processes (but NOT browsers, to save user sessions)."""
        import subprocess
        driver_names = ['chromedriver', 'geckodriver', 'msedgedriver']
        # browser_names = ['chrome', 'firefox', 'msedge']  <-- STOP KILLING USER BROWSERS
        try:
            for name in driver_names:
                subprocess.run(
                    ['taskkill', '/F', '/IM', f'{name}.exe'],
                    capture_output=True, timeout=5)
            # We rely on driver.quit() to close the actual browser windows.
            # Killing chrome.exe/etc forcibly closes the USER's personal browsers too.
        except Exception:
            pass

    def _poll_messages(self):
        try:
            while True:
                try:
                    msg_type, data = self.message_queue.get_nowait()

                    app = self.winfo_toplevel()
                    progress_panel = getattr(app, 'progress_panel', None)

                    if msg_type == "error":
                        if progress_panel:
                            progress_panel.queue_update("log", f"❌ Error: {data}")
                            progress_panel.set_running(False)
                        self.is_running = False
                        self._kill_stale_browsers()
                        self.start_btn.configure(state="normal")
                        self.stop_btn.configure(state="disabled")
                        self.status_badge.update_status("Error", "error")

                    elif msg_type == "worker_update":
                        worker_id, info = data
                        if hasattr(app, 'workers_panel'):
                            app.workers_panel.update_worker(worker_id, **info)

                    elif msg_type == "complete":
                        stats = data
                        # Handle both dict and dataclass (BoostStats)
                        if isinstance(stats, dict):
                            ok = stats.get('successful_views', 0)
                            total = stats.get('total_views', stats.get('total_attempts', 0))
                        else:
                            ok = getattr(stats, 'successful_views', 0)
                            total = getattr(stats, 'total_attempts', getattr(stats, 'total_views', 0))
                        msg = f"✅ Campaign completed! {ok}/{total} views."
                        if progress_panel:
                            progress_panel.queue_update("log", msg)
                            progress_panel.set_running(False)
                        self.is_running = False
                        self.stop_flag.clear()
                        self._kill_stale_browsers()
                        self.start_btn.configure(state="normal")
                        self.stop_btn.configure(state="disabled")
                        self.status_badge.update_status(f"DONE — {ok}/{total}", "success")
                        if progress_panel:
                            progress_panel.queue_update("log", "🧹 All browsers closed.")

                    elif msg_type == "progress":
                        if progress_panel:
                            progress_panel.queue_update("progress", data)

                    elif msg_type == "log":
                        if progress_panel:
                            progress_panel.queue_update("log", data)

                except queue.Empty:
                    break
        except Exception:
            pass
        self.after(100, self._poll_messages)

    def queue_update(self, msg_type: str, data):
        self.message_queue.put((msg_type, data))


# ═══════════════════════════════════════════════════════════
#  BULK PROXY DIALOG
# ═══════════════════════════════════════════════════════════

class BulkProxyDialog(ctk.CTkToplevel):
    """Dialog for bulk proxy import."""

    def __init__(self, master, on_import: Callable, **kwargs):
        super().__init__(master, **kwargs)
        self.title("Bulk Proxy Import")
        self.geometry("600x500")
        self.on_import = on_import
        self.configure(fg_color=Theme.BG_DARKER)
        self.after(10, self._center)

        ctk.CTkLabel(
            self, text="Paste proxies below (one per line)\nFormat: ip:port or ip:port:user:pass",
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_MD, "bold")
        ).pack(pady=Theme.PAD_MD)

        self.text_area = ctk.CTkTextbox(
            self, width=550, height=300,
            fg_color=Theme.BG_ELEVATED,
            border_color=Theme.BORDER_DEFAULT, border_width=1)
        self.text_area.pack(pady=Theme.PAD_SM, padx=Theme.PAD_MD)

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", pady=Theme.PAD_MD, padx=Theme.PAD_MD)
        ModernButton(btn_row, text="Import", style="primary",
                     command=self._do_import).pack(side="right", padx=Theme.PAD_SM)
        ModernButton(btn_row, text="Cancel", style="ghost",
                     command=self.destroy).pack(side="right")

    def _center(self):
        self.grab_set()
        self.focus_set()

    def _do_import(self):
        text = self.text_area.get("1.0", "end").strip()
        if text:
            lines = [l.strip() for l in text.split("\n") if l.strip()]
            from bot.proxy.manager import ProxyManager
            pm = ProxyManager()
            count = pm.add_proxies(lines, provider='manual')
            if self.on_import:
                self.on_import(count)
        self.destroy()


# ═══════════════════════════════════════════════════════════
#  MAIN APPLICATION
# ═══════════════════════════════════════════════════════════

class MainApplication(ctk.CTk):
    """Main application window."""

    def __init__(self):
        super().__init__()

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")

        self.title("YT Scinor Bot — Ultimate Edition")
        self.geometry("1280x850")
        self.minsize(1100, 750)
        self.configure(fg_color=Theme.BG_DARKEST)

        self.env_manager = EnvManager()
        if not self.env_manager.env_exists():
            self.env_manager.create_from_example()

        self._build_ui()
        self.after(100, self._check_first_run)

    def _build_ui(self):
        # ── Sidebar ──
        self.sidebar = ctk.CTkFrame(
            self, fg_color=Theme.BG_DARKER,
            width=Theme.SIDEBAR_WIDTH, corner_radius=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # Brand
        brand = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        brand.pack(fill="x", padx=Theme.PAD_LG, pady=Theme.PAD_XL)

        ctk.CTkLabel(brand, text="🎬 YT SCINOR BOT",
                     font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_XL, "bold"),
                     text_color=Theme.PRIMARY).pack(anchor="w")
        ctk.CTkLabel(brand, text="Ultimate Edition",
                     font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_XS),
                     text_color=Theme.TEXT_MUTED).pack(anchor="w")

        # Navigation
        self.nav_buttons = {}
        nav_items = [
            ("campaign", "▶ Campaign",  self._show_campaign),
            ("progress", "📊 Progress", self._show_progress),
            ("workers",  "👷 Workers",  self._show_workers),
            ("proxies",  "🌐 Proxies",  self._show_proxies),
            ("settings", "⚙ Settings",  self._show_settings),
        ]

        nav_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        nav_frame.pack(fill="x", padx=Theme.PAD_MD, pady=Theme.PAD_MD)

        for key, text, command in nav_items:
            btn = ctk.CTkButton(
                nav_frame, text=text,
                font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_MD, "bold"),
                fg_color="transparent", hover_color=Theme.BG_HOVER,
                text_color=Theme.TEXT_SECONDARY, anchor="w",
                height=45, corner_radius=Theme.RADIUS_MD,
                command=command)
            btn.pack(fill="x", pady=4)
            self.nav_buttons[key] = btn

        # Status section at bottom
        status_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        status_frame.pack(side="bottom", fill="x",
                          padx=Theme.PAD_LG, pady=Theme.PAD_LG)
        self._update_status_indicators(status_frame)

        # ── Content Area ──
        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.pack(side="right", fill="both", expand=True,
                          padx=Theme.PAD_LG, pady=Theme.PAD_LG)

        # Create panels
        self.campaign_panel = CampaignPanel(
            self.content, self.env_manager,
            on_start=self._run_campaign)

        self.progress_panel = LiveProgressPanel(
            self.content,
            on_stop=lambda: self.campaign_panel._stop_campaign())

        self.proxy_panel = ProxyPanel(self.content, self.env_manager)
        self.workers_panel = WorkersPanel(self.content)
        self.settings_panel = SettingsPanel(self.content, self.env_manager)

        self._show_campaign()

    def _update_status_indicators(self, parent):
        for widget in parent.winfo_children():
            widget.destroy()

        ctk.CTkLabel(parent, text="SYSTEM STATUS",
                     font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_XS, "bold"),
                     text_color=Theme.TEXT_MUTED).pack(anchor="w", pady=(0, 5))

        configured = self.env_manager.get_configured_providers()
        if configured:
            status = f"✓ {len(configured)} Providers"
            color = Theme.SUCCESS
        elif self.env_manager.has_local_proxy_file():
            status = "✓ Proxy File"
            color = Theme.SUCCESS
        else:
            status = "⚠ No Proxies"
            color = Theme.WARNING

        ctk.CTkLabel(parent, text=status,
                     font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_SM),
                     text_color=color).pack(anchor="w")

        ModernButton(parent, text="Setup Wizard", style="ghost",
                     width=150, height=32,
                     command=self._show_setup_wizard
                     ).pack(anchor="w", pady=(Theme.PAD_MD, 0))

    # ── Navigation ──

    def _switch_panel(self, active_key: str):
        self.campaign_panel.pack_forget()
        self.progress_panel.pack_forget()
        self.proxy_panel.pack_forget()
        self.workers_panel.pack_forget()
        self.settings_panel.pack_forget()

        for key, btn in self.nav_buttons.items():
            if key == active_key:
                btn.configure(fg_color=Theme.BG_ELEVATED, text_color=Theme.PRIMARY)
            else:
                btn.configure(fg_color="transparent", text_color=Theme.TEXT_SECONDARY)

    def _show_campaign(self):
        self._switch_panel("campaign")
        self.campaign_panel.pack(fill="both", expand=True)

    def _show_progress(self):
        self._switch_panel("progress")
        self.progress_panel.pack(fill="both", expand=True)

    def _show_workers(self):
        self._switch_panel("workers")
        self.workers_panel.pack(fill="both", expand=True)

    def _show_proxies(self):
        self._switch_panel("proxies")
        self.proxy_panel.pack(fill="both", expand=True)

    def _show_settings(self):
        self._switch_panel("settings")
        self.settings_panel.pack(fill="both", expand=True)

    # ── First Run & Wizard ──

    def _check_first_run(self):
        if not self.env_manager.has_any_proxy_configured() and \
           not self.env_manager.has_local_proxy_file():
            self._show_setup_wizard()

    def _show_setup_wizard(self):
        WelcomeWizard(self, self.env_manager,
                      on_complete=self._on_wizard_complete)

    def _on_wizard_complete(self):
        self.env_manager._load_env()
        self.proxy_panel._refresh_providers()

    # ── Campaign Runner ──

    def _run_campaign(self, video_url: str, duration: int, views: int,
                      headless: bool, no_proxy: bool,
                      search_keywords: list = None,
                      gray_hat: bool = False,
                      use_urban_vpn: bool = False):
        self.campaign_panel.stop_flag.clear()

        def campaign_thread():
            campaign_panel = self.campaign_panel
            stop_flag = campaign_panel.stop_flag

            # ─── REAL-TIME LOGGING SETUP ──────────────────────
            import logging
            class QueueHandler(logging.Handler):
                def __init__(self, queue):
                    super().__init__()
                    self.queue = queue
                def emit(self, record):
                    try:
                        if stop_flag.is_set(): return
                        msg = self.format(record)
                        self.queue.put(("log", msg))
                    except: self.handleError(record)

            log_queue = campaign_panel.message_queue
            queue_handler = QueueHandler(log_queue)
            queue_handler.setFormatter(logging.Formatter(
                '[%(asctime)s] %(message)s', datefmt='%H:%M:%S'))
            
            # Attach to root logger to capture ALL backend logs
            root_logger = logging.getLogger()
            root_logger.addHandler(queue_handler)
            # ──────────────────────────────────────────────────

            def update_callback(result, current, total):
                if stop_flag.is_set(): return

                # Calculate progress
                progress = current / total if total > 0 else 0
                
                # Determine status text
                status = "Running..."
                is_dict = isinstance(result, dict)
                success = result.get('success', False) if is_dict else getattr(result, 'success', False)
                watch_time = result.get('watch_time', 0) if is_dict else getattr(result, 'watch_time', 0)
                method = result.get('method', 'direct') if is_dict else 'direct'
                
                if success:
                    status = f"Watched ({watch_time:.0f}s)"
                else:
                    status = "Failed"

                msg = f"{'✓' if success else '✗'} View {current}/{total} [{method}]"
                campaign_panel.queue_update("progress", (current, total, msg, progress))
                
                # Worker updates for visualization
                if is_dict and 'worker_id' in result:
                    campaign_panel.queue_update("worker_update", (result['worker_id'], {
                        'status': result.get('status', 'Watching'),
                        'url': video_url,
                        'progress': result.get('progress', 0.5)
                    }))

            try:
                from bot.config import config
                config.reload()
                
                # Force settings
                config.HEADLESS_MODE = headless
                config.USE_URBAN_VPN = use_urban_vpn
                
                stats = None
                
                if gray_hat:
                    from bot.grayhat.booster import GrayHatViewBooster
                    campaign_panel.queue_update("log", "🔥 Starting Gray Hat Boost...")
                    booster = GrayHatViewBooster()
                    campaign_panel._active_booster = booster
                    
                    stats = booster.boost_campaign(
                        video_url=video_url,
                        target_views=views,
                        watch_duration=duration,
                        headless=headless,
                        use_proxy=not no_proxy,
                        search_keywords=search_keywords,
                        use_urban_vpn=use_urban_vpn,
                        callback=update_callback
                    )
                else:
                    from bot.enhanced_engine import EnhancedYouTubeViewBot
                    campaign_panel.queue_update("log", "🚀 Starting Enhanced Engine...")
                    bot = EnhancedYouTubeViewBot()
                    campaign_panel._active_booster = bot
                    
                    stats = bot.run_enhanced_campaign(
                        video_url=video_url,
                        num_views=views,
                        watch_duration=duration,
                        headless=headless,
                        use_proxy=not no_proxy,
                        search_keywords=search_keywords,
                        use_urban_vpn=use_urban_vpn,
                        callback=update_callback
                    )

                if stop_flag.is_set():
                    campaign_panel.queue_update("log", "🛑 Campaign stopped.")
                else:
                    campaign_panel.message_queue.put(("complete", stats))

            except Exception as e:
                import traceback
                traceback.print_exc()
                campaign_panel.queue_update("error",str(e))
                
            finally:
                # Remove log handler to stop capturing logs
                root_logger.removeHandler(queue_handler)
                campaign_panel._active_booster = None

        threading.Thread(target=campaign_thread, daemon=True).start()


def run_app():
    """Run the application."""
    app = MainApplication()
    app.mainloop()

if __name__ == "__main__":
    run_app()
