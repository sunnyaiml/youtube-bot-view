"""
Credential Setup Wizard
Multi-step wizard for configuring proxy providers
"""

import customtkinter as ctk
from typing import Callable, Optional, Dict, Any
from .theme import AppTheme as Theme
from .components import (
    ModernCard, ModernEntry, ModernButton, 
    StatusBadge, SectionHeader, StepIndicator
)
from .env_manager import EnvManager


class ProviderSetupDialog(ctk.CTkToplevel):
    """Dialog for setting up a specific provider's credentials."""
    
    def __init__(
        self,
        master,
        provider: str,
        env_manager: EnvManager,
        on_save: Optional[Callable] = None,
        **kwargs
    ):
        super().__init__(master, **kwargs)
        
        self.provider = provider
        self.env_manager = env_manager
        self.on_save = on_save
        self.entries: Dict[str, ModernEntry] = {}
        
        # Window setup
        self.title(f"Configure {provider.title()}")
        self.geometry("500x600")
        self.configure(fg_color=Theme.BG_DARKER)
        
        # Make modal
        self.transient(master)
        self.grab_set()
        
        # Center on parent
        self.after(10, self._center_window)
        
        self._build_ui()
    
    def _center_window(self):
        """Center window on parent."""
        self.update_idletasks()
        parent = self.master
        
        px = parent.winfo_x()
        py = parent.winfo_y()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        
        w = self.winfo_width()
        h = self.winfo_height()
        
        x = px + (pw - w) // 2
        y = py + (ph - h) // 2
        
        self.geometry(f"+{x}+{y}")
    
    def _build_ui(self):
        """Build the dialog UI."""
        provider_info = self.env_manager.CREDENTIAL_FIELDS.get(self.provider, {})
        
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=Theme.PAD_XL, pady=Theme.PAD_XL)
        
        icon = provider_info.get('icon', '🔧')
        ctk.CTkLabel(
            header,
            text=f"{icon} {provider_info.get('label', self.provider.title())}",
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_XXL, "bold"),
            text_color=Theme.TEXT_PRIMARY
        ).pack(anchor="w")
        
        ctk.CTkLabel(
            header,
            text="Enter your credentials below. Required fields are marked with *",
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_SM),
            text_color=Theme.TEXT_MUTED
        ).pack(anchor="w", pady=(Theme.PAD_SM, 0))
        
        # Scrollable form area
        form_container = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            scrollbar_fg_color=Theme.BG_ELEVATED
        )
        form_container.pack(fill="both", expand=True, padx=Theme.PAD_XL)
        
        # Create entry for each field
        fields = provider_info.get('fields', [])
        for field_key, field_label, field_hint, is_required in fields:
            label_text = f"{field_label} *" if is_required else field_label
            is_password = 'password' in field_key.lower() or 'api_key' in field_key.lower()
            
            entry = ModernEntry(
                form_container,
                label=label_text,
                placeholder=field_hint,
                is_password=is_password,
                show_toggle=is_password,
                width=400
            )
            entry.pack(fill="x", pady=Theme.PAD_SM)
            
            # Load existing value
            existing_value = self.env_manager.get(field_key, '')
            if existing_value:
                entry.set(existing_value)
            
            self.entries[field_key] = entry
        
        # Help text
        help_frame = ctk.CTkFrame(form_container, fg_color=Theme.BG_CARD, corner_radius=Theme.RADIUS_MD)
        help_frame.pack(fill="x", pady=Theme.PAD_LG)
        
        ctk.CTkLabel(
            help_frame,
            text="💡 Tip",
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_SM, "bold"),
            text_color=Theme.ACCENT_BLUE
        ).pack(anchor="w", padx=Theme.PAD_MD, pady=(Theme.PAD_SM, 0))
        
        help_text = self._get_provider_help()
        ctk.CTkLabel(
            help_frame,
            text=help_text,
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_SM),
            text_color=Theme.TEXT_SECONDARY,
            wraplength=380,
            justify="left"
        ).pack(anchor="w", padx=Theme.PAD_MD, pady=Theme.PAD_SM)
        
        # Button row
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=Theme.PAD_XL, pady=Theme.PAD_XL)
        
        ModernButton(
            btn_frame,
            text="Cancel",
            style="ghost",
            command=self.destroy
        ).pack(side="left")
        
        ModernButton(
            btn_frame,
            text="Save Credentials",
            style="success",
            icon="💾",
            command=self._save
        ).pack(side="right")
    
    def _get_provider_help(self) -> str:
        """Get help text for provider."""
        help_texts = {
            'webshare': "Get your API key from webshare.io dashboard. The download URL can be found in the Proxy List section.",
            'brightdata': "Find your zone credentials in the BrightData dashboard under Proxy Infrastructure > Zones.",
            'smartproxy': "Get credentials from SmartProxy dashboard. Use residential proxies for best results."
        }
        return help_texts.get(self.provider, "Enter your provider credentials.")
    
    def _save(self):
        """Save credentials to env manager."""
        provider_info = self.env_manager.CREDENTIAL_FIELDS.get(self.provider, {})
        fields = provider_info.get('fields', [])
        
        # Validate required fields
        has_errors = False
        for field_key, field_label, _, is_required in fields:
            entry = self.entries.get(field_key)
            if entry:
                value = entry.get().strip()
                if is_required and not value:
                    entry.set_error(True)
                    has_errors = True
                else:
                    entry.set_error(False)
                    self.env_manager.set(field_key, value)
        
        if has_errors:
            return
        
        # Save to file
        if self.env_manager.save():
            if self.on_save:
                self.on_save(self.provider)
            self.destroy()


class WelcomeWizard(ctk.CTkToplevel):
    """Welcome wizard for first-time setup."""
    
    def __init__(
        self,
        master,
        env_manager: EnvManager,
        on_complete: Optional[Callable] = None,
        **kwargs
    ):
        super().__init__(master, **kwargs)
        
        self.env_manager = env_manager
        self.on_complete = on_complete
        self.current_step = 0
        self.selected_mode = None  # 'local' or 'proxy'
        self.selected_providers = []
        
        # Window setup
        self.title("YouTube View Bot - Setup Wizard")
        self.geometry("700x550")
        self.configure(fg_color=Theme.BG_DARKEST)
        self.resizable(False, False)
        
        # Make modal
        self.transient(master)
        self.grab_set()
        
        # Center on screen
        self.after(10, self._center_on_screen)
        
        # Container for step content
        self.content_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.content_frame.pack(fill="both", expand=True)
        
        self._show_welcome_step()
    
    def _center_on_screen(self):
        """Center window on screen."""
        self.update_idletasks()
        w = self.winfo_width()
        h = self.winfo_height()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.geometry(f"+{x}+{y}")
    
    def _clear_content(self):
        """Clear current content."""
        for widget in self.content_frame.winfo_children():
            widget.destroy()
    
    def _show_welcome_step(self):
        """Show welcome/mode selection step."""
        self._clear_content()
        self.current_step = 0
        
        # Hero section
        hero = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        hero.pack(expand=True, fill="both", padx=Theme.PAD_XXL, pady=Theme.PAD_XXL)
        
        # Logo/Title
        ctk.CTkLabel(
            hero,
            text="🎬",
            font=(Theme.FONT_FAMILY, 48)
        ).pack(pady=(Theme.PAD_XL, Theme.PAD_SM))
        
        ctk.CTkLabel(
            hero,
            text="YouTube View Bot",
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_HERO, "bold"),
            text_color=Theme.TEXT_PRIMARY
        ).pack()
        
        ctk.CTkLabel(
            hero,
            text="Professional view generation with advanced anti-detection",
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_MD),
            text_color=Theme.TEXT_MUTED
        ).pack(pady=(Theme.PAD_SM, Theme.PAD_XXL))
        
        # Mode selection cards
        ctk.CTkLabel(
            hero,
            text="How would you like to run the bot?",
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_LG, "bold"),
            text_color=Theme.TEXT_PRIMARY
        ).pack(pady=(0, Theme.PAD_LG))
        
        cards_frame = ctk.CTkFrame(hero, fg_color="transparent")
        cards_frame.pack(fill="x")
        
        # Local IP card
        local_card = self._create_mode_card(
            cards_frame,
            icon="🖥️",
            title="Quick Test Mode",
            description="Use your own IP address. Perfect for testing.\nNo proxy setup required.",
            tag="Free",
            tag_color=Theme.SUCCESS,
            mode="local"
        )
        local_card.pack(side="left", expand=True, fill="both", padx=(0, Theme.PAD_SM))
        
        # Proxy card
        proxy_card = self._create_mode_card(
            cards_frame,
            icon="🌐",
            title="Proxy Mode",
            description="Use rotating proxies for production.\nHigher success rate, better anonymity.",
            tag="Recommended",
            tag_color=Theme.ACCENT_BLUE,
            mode="proxy"
        )
        proxy_card.pack(side="left", expand=True, fill="both", padx=(Theme.PAD_SM, 0))
    
    def _create_mode_card(
        self,
        parent,
        icon: str,
        title: str,
        description: str,
        tag: str,
        tag_color: str,
        mode: str
    ) -> ctk.CTkFrame:
        """Create a mode selection card."""
        card = ctk.CTkFrame(
            parent,
            fg_color=Theme.BG_CARD,
            border_color=Theme.BORDER_DEFAULT,
            border_width=2,
            corner_radius=Theme.RADIUS_LG
        )
        
        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=Theme.PAD_LG, pady=Theme.PAD_LG)
        
        # Tag
        tag_frame = ctk.CTkFrame(content, fg_color=tag_color, corner_radius=Theme.RADIUS_SM)
        tag_frame.pack(anchor="e")
        ctk.CTkLabel(
            tag_frame,
            text=tag,
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_XS, "bold"),
            text_color=Theme.TEXT_PRIMARY
        ).pack(padx=Theme.PAD_SM, pady=2)
        
        # Icon
        ctk.CTkLabel(
            content,
            text=icon,
            font=(Theme.FONT_FAMILY, 32)
        ).pack(pady=Theme.PAD_SM)
        
        # Title
        ctk.CTkLabel(
            content,
            text=title,
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_LG, "bold"),
            text_color=Theme.TEXT_PRIMARY
        ).pack()
        
        # Description
        ctk.CTkLabel(
            content,
            text=description,
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_SM),
            text_color=Theme.TEXT_SECONDARY,
            justify="center"
        ).pack(pady=Theme.PAD_SM)
        
        # Select button
        ModernButton(
            content,
            text="Select",
            style="accent" if mode == "proxy" else "secondary",
            command=lambda: self._select_mode(mode, card)
        ).pack(pady=(Theme.PAD_MD, 0))
        
        return card
    
    def _select_mode(self, mode: str, card: ctk.CTkFrame):
        """Handle mode selection."""
        self.selected_mode = mode
        
        if mode == "local":
            self._finish_setup()
        else:
            self._show_provider_selection()
    
    def _show_provider_selection(self):
        """Show provider selection step."""
        self._clear_content()
        self.current_step = 1
        
        # Header
        header = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        header.pack(fill="x", padx=Theme.PAD_XXL, pady=Theme.PAD_XL)
        
        # Back button
        ModernButton(
            header,
            text="← Back",
            style="ghost",
            width=80,
            command=self._show_welcome_step
        ).pack(side="left")
        
        # Title
        ctk.CTkLabel(
            header,
            text="Select Proxy Providers",
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_XXL, "bold"),
            text_color=Theme.TEXT_PRIMARY
        ).pack(side="left", padx=Theme.PAD_LG)
        
        # Subtitle
        ctk.CTkLabel(
            self.content_frame,
            text="Choose which proxy providers you want to configure. You can use multiple providers.",
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_MD),
            text_color=Theme.TEXT_MUTED
        ).pack(padx=Theme.PAD_XXL, anchor="w")
        
        # Provider list
        providers_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        providers_frame.pack(fill="both", expand=True, padx=Theme.PAD_XXL, pady=Theme.PAD_LG)
        
        self.provider_vars = {}
        
        for provider, info in self.env_manager.CREDENTIAL_FIELDS.items():
            is_configured, _ = self.env_manager.get_provider_status(provider)
            
            prov_frame = ctk.CTkFrame(
                providers_frame,
                fg_color=Theme.BG_CARD,
                corner_radius=Theme.RADIUS_MD
            )
            prov_frame.pack(fill="x", pady=Theme.PAD_XS)
            
            content = ctk.CTkFrame(prov_frame, fg_color="transparent")
            content.pack(fill="x", padx=Theme.PAD_LG, pady=Theme.PAD_MD)
            
            # Checkbox
            var = ctk.BooleanVar(value=is_configured)
            self.provider_vars[provider] = var
            
            cb = ctk.CTkCheckBox(
                content,
                text="",
                variable=var,
                width=24,
                checkbox_width=24,
                checkbox_height=24,
                fg_color=Theme.get_provider_color(provider),
                hover_color=Theme.get_provider_color(provider)
            )
            cb.pack(side="left")
            
            # Info
            info_frame = ctk.CTkFrame(content, fg_color="transparent")
            info_frame.pack(side="left", fill="x", expand=True, padx=Theme.PAD_SM)
            
            ctk.CTkLabel(
                info_frame,
                text=f"{info['icon']} {info['label']}",
                font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_MD, "bold"),
                text_color=Theme.TEXT_PRIMARY
            ).pack(anchor="w")
            
            status_text = "✓ Configured" if is_configured else "Needs setup"
            status_color = Theme.SUCCESS if is_configured else Theme.TEXT_MUTED
            ctk.CTkLabel(
                info_frame,
                text=status_text,
                font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_SM),
                text_color=status_color
            ).pack(anchor="w")
        
        # Local proxy file option
        file_frame = ctk.CTkFrame(
            providers_frame,
            fg_color=Theme.BG_CARD,
            corner_radius=Theme.RADIUS_MD
        )
        file_frame.pack(fill="x", pady=Theme.PAD_XS)
        
        file_content = ctk.CTkFrame(file_frame, fg_color="transparent")
        file_content.pack(fill="x", padx=Theme.PAD_LG, pady=Theme.PAD_MD)
        
        has_file = self.env_manager.has_local_proxy_file()
        self.file_var = ctk.BooleanVar(value=has_file)
        
        ctk.CTkCheckBox(
            file_content,
            text="",
            variable=self.file_var,
            width=24,
            checkbox_width=24,
            checkbox_height=24,
            fg_color=Theme.TEXT_MUTED
        ).pack(side="left")
        
        ctk.CTkLabel(
            file_content,
            text="📁 Local Proxy File (proxies.txt)",
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_MD, "bold"),
            text_color=Theme.TEXT_PRIMARY
        ).pack(side="left", padx=Theme.PAD_SM)
        
        # Continue button
        btn_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        btn_frame.pack(fill="x", padx=Theme.PAD_XXL, pady=Theme.PAD_XL)
        
        ModernButton(
            btn_frame,
            text="Continue →",
            style="primary",
            width=160,
            command=self._process_provider_selection
        ).pack(side="right")
    
    def _process_provider_selection(self):
        """Process selected providers and configure them."""
        self.selected_providers = []
        
        for provider, var in self.provider_vars.items():
            if var.get():
                self.selected_providers.append(provider)
        
        if self.file_var.get():
            self.selected_providers.append('file')
        
        if not self.selected_providers:
            # Show error - at least one must be selected
            return
        
        # Check which providers need configuration
        providers_to_configure = []
        for provider in self.selected_providers:
            if provider != 'file':
                is_configured, _ = self.env_manager.get_provider_status(provider)
                if not is_configured:
                    providers_to_configure.append(provider)
        
        if providers_to_configure:
            self._configure_providers(providers_to_configure)
        else:
            self._finish_setup()
    
    def _configure_providers(self, providers: list, index: int = 0):
        """Configure providers one by one."""
        if index >= len(providers):
            self._finish_setup()
            return
        
        provider = providers[index]
        
        dialog = ProviderSetupDialog(
            self,
            provider,
            self.env_manager,
            on_save=lambda p: self._configure_providers(providers, index + 1)
        )
        
        # Handle dialog close without saving
        dialog.protocol("WM_DELETE_WINDOW", lambda: self._on_dialog_close(dialog, providers, index))
    
    def _on_dialog_close(self, dialog, providers, index):
        """Handle dialog close."""
        dialog.destroy()
        # Continue with next provider or finish
        self._configure_providers(providers, index + 1)
    
    def _finish_setup(self):
        """Finish setup and start the app."""
        # Update PROXY_PROVIDER in env
        if self.selected_mode == "local":
            self.env_manager.set('PROXY_PROVIDER', '')
        elif self.selected_providers:
            self.env_manager.set_active_providers(self.selected_providers)
        
        self.env_manager.save()
        
        if self.on_complete:
            self.on_complete()
        
        self.destroy()
