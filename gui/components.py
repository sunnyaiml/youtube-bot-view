"""
Custom UI Components for YouTube View Bot
Premium, reusable widgets using CustomTkinter
"""

import customtkinter as ctk
from typing import Callable, Optional, Tuple, Any
from .theme import AppTheme as Theme


class ModernCard(ctk.CTkFrame):
    """Modern card component with optional title and icon."""
    
    def __init__(
        self, 
        master, 
        title: str = "",
        subtitle: str = "",
        icon: str = "",
        show_border: bool = True,
        **kwargs
    ):
        fg_color = kwargs.pop('fg_color', Theme.BG_CARD)
        border_color = kwargs.pop('border_color', Theme.BORDER_DEFAULT if show_border else "transparent")
        border_width = kwargs.pop('border_width', 1 if show_border else 0)
        corner_radius = kwargs.pop('corner_radius', Theme.RADIUS_LG)
        
        super().__init__(
            master, 
            fg_color=fg_color,
            border_color=border_color,
            border_width=border_width,
            corner_radius=corner_radius,
            **kwargs
        )
        
        # Header Section
        if title or icon:
            self.header = ctk.CTkFrame(self, fg_color="transparent")
            self.header.pack(fill="x", padx=Theme.PAD_LG, pady=(Theme.PAD_LG, Theme.PAD_SM))
            
            if icon:
                self.icon_label = ctk.CTkLabel(
                    self.header,
                    text=icon,
                    font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_XXL)
                )
                self.icon_label.pack(side="left", padx=(0, Theme.PAD_SM))
            
            self.title_frame = ctk.CTkFrame(self.header, fg_color="transparent")
            self.title_frame.pack(side="left", fill="x", expand=True)
            
            if title:
                self.title_label = ctk.CTkLabel(
                    self.title_frame,
                    text=title,
                    font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_LG, "bold"),
                    text_color=Theme.TEXT_PRIMARY
                )
                self.title_label.pack(anchor="w")
            
            if subtitle:
                self.subtitle_label = ctk.CTkLabel(
                    self.title_frame,
                    text=subtitle,
                    font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_SM),
                    text_color=Theme.TEXT_MUTED
                )
                self.subtitle_label.pack(anchor="w")
        
        # Content area
        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.pack(fill="both", expand=True, padx=Theme.PAD_LG, pady=Theme.PAD_LG)


class StatusBadge(ctk.CTkFrame):
    """Small status badge component."""
    
    STATUS_COLORS = {
        'success': (Theme.SUCCESS, Theme.BG_DARKEST),
        'warning': (Theme.WARNING, Theme.BG_DARKEST),
        'error': (Theme.ERROR, Theme.BG_DARKEST),
        'info': (Theme.INFO, Theme.BG_DARKEST),
        'neutral': (Theme.BG_ELEVATED, Theme.TEXT_SECONDARY),
    }
    
    def __init__(
        self, 
        master, 
        text: str, 
        status: str = "neutral",
        **kwargs
    ):
        bg_color, text_color = self.STATUS_COLORS.get(status, self.STATUS_COLORS['neutral'])
        
        super().__init__(
            master,
            fg_color=bg_color,
            corner_radius=Theme.RADIUS_SM,
            **kwargs
        )
        
        self.label = ctk.CTkLabel(
            self,
            text=text.upper(),
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_XS, "bold"),
            text_color=text_color
        )
        self.label.pack(padx=Theme.PAD_SM, pady=2)
    
    def update_status(self, text: str, status: str):
        """Update badge text and status."""
        bg_color, text_color = self.STATUS_COLORS.get(status, self.STATUS_COLORS['neutral'])
        self.configure(fg_color=bg_color)
        self.label.configure(text=text.upper(), text_color=text_color)


class ModernEntry(ctk.CTkFrame):
    """Modern entry field with label and validation."""
    
    def __init__(
        self,
        master,
        label: str = "",
        placeholder: str = "",
        is_password: bool = False,
        show_toggle: bool = True,
        helper_text: str = "",
        width: int = 300,
        **kwargs
    ):
        super().__init__(master, fg_color="transparent", **kwargs)
        
        self.is_password = is_password
        self.is_hidden = is_password
        
        # Label row
        if label:
            self.label_frame = ctk.CTkFrame(self, fg_color="transparent")
            self.label_frame.pack(fill="x", pady=(0, 4))
            
            self.label = ctk.CTkLabel(
                self.label_frame,
                text=label,
                font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_SM, "bold"),
                text_color=Theme.TEXT_SECONDARY
            )
            self.label.pack(side="left")
        
        # Entry row
        self.entry_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.entry_frame.pack(fill="x")
        
        self.entry = ctk.CTkEntry(
            self.entry_frame,
            placeholder_text=placeholder,
            width=width,
            height=Theme.INPUT_HEIGHT,
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_MD),
            fg_color=Theme.BG_ELEVATED,
            border_color=Theme.BORDER_DEFAULT,
            text_color=Theme.TEXT_PRIMARY,
            placeholder_text_color=Theme.TEXT_MUTED,
            corner_radius=Theme.RADIUS_MD,
            show="•" if is_password else ""
        )
        self.entry.pack(side="left", fill="x", expand=True)
        
        # Password toggle
        if is_password and show_toggle:
            self.toggle_btn = ctk.CTkButton(
                self.entry_frame,
                text="👁",
                width=40,
                height=Theme.INPUT_HEIGHT,
                fg_color=Theme.BG_ELEVATED,
                hover_color=Theme.BG_HOVER,
                corner_radius=Theme.RADIUS_MD,
                command=self._toggle_password
            )
            self.toggle_btn.pack(side="left", padx=(Theme.PAD_XS, 0))
        
        # Helper text
        if helper_text:
            self.helper = ctk.CTkLabel(
                self,
                text=helper_text,
                font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_XS),
                text_color=Theme.TEXT_MUTED
            )
            self.helper.pack(anchor="w", pady=(2, 0))
    
    def _toggle_password(self):
        """Toggle password visibility."""
        self.is_hidden = not self.is_hidden
        self.entry.configure(show="•" if self.is_hidden else "")
        self.toggle_btn.configure(text="👁" if self.is_hidden else "🔒")
    
    def get(self) -> str:
        return self.entry.get()
    
    def set(self, value: str):
        self.entry.delete(0, "end")
        self.entry.insert(0, value)
    
    def set_error(self, is_error: bool = True):
        color = Theme.BORDER_ERROR if is_error else Theme.BORDER_DEFAULT
        self.entry.configure(border_color=color)


class ModernButton(ctk.CTkButton):
    """Modern button with preset styles."""
    
    STYLES = {
        'primary': {
            'fg_color': Theme.PRIMARY,
            'hover_color': Theme.PRIMARY_HOVER,
            'text_color': Theme.TEXT_PRIMARY,
        },
        'secondary': {
            'fg_color': Theme.BG_ELEVATED,
            'hover_color': Theme.BG_HOVER,
            'text_color': Theme.TEXT_PRIMARY,
        },
        'success': {
            'fg_color': Theme.SUCCESS,
            'hover_color': "#00BFA5",
            'text_color': Theme.BG_DARKEST,
        },
        'danger': {
            'fg_color': Theme.ERROR,
            'hover_color': "#D32F2F",
            'text_color': Theme.TEXT_PRIMARY,
        },
        'ghost': {
            'fg_color': "transparent",
            'hover_color': Theme.BG_HOVER,
            'text_color': Theme.TEXT_SECONDARY,
        },
        'accent': {
            'fg_color': Theme.ACCENT_BLUE,
            'hover_color': "#1976D2",
            'text_color': Theme.TEXT_PRIMARY,
        }
    }
    
    def __init__(
        self,
        master,
        text: str = "",
        style: str = "primary",
        icon: str = "",
        width: int = 140,
        height: int = None,
        **kwargs
    ):
        style_config = self.STYLES.get(style, self.STYLES['primary'])
        height = height or Theme.BUTTON_HEIGHT
        
        display_text = f"{icon}  {text}" if icon else text
        
        # Handle font argument to avoid multiple values error
        font = kwargs.pop('font', (Theme.FONT_FAMILY, Theme.FONT_SIZE_MD, "bold"))
        
        super().__init__(
            master,
            text=display_text,
            width=width,
            height=height,
            font=font,
            corner_radius=Theme.RADIUS_MD,
            **style_config,
            **kwargs
        )


class ProviderCard(ctk.CTkFrame):
    """Card for displaying proxy provider status and actions."""
    
    def __init__(
        self,
        master,
        provider_name: str,
        provider_icon: str,
        is_configured: bool = False,
        is_active: bool = False,
        on_configure: Optional[Callable] = None,
        on_toggle: Optional[Callable] = None,
        **kwargs
    ):
        super().__init__(
            master,
            fg_color=Theme.BG_CARD,
            border_color=Theme.get_provider_color(provider_name) if is_active else Theme.BORDER_DEFAULT,
            border_width=2 if is_active else 1,
            corner_radius=Theme.RADIUS_LG,
            **kwargs
        )
        
        self.provider_name = provider_name
        self.is_active = is_active
        self.on_toggle = on_toggle
        
        # Main content
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=Theme.PAD_LG, pady=Theme.PAD_MD)
        
        # Header row
        header = ctk.CTkFrame(content, fg_color="transparent")
        header.pack(fill="x")
        
        # Icon and name
        ctk.CTkLabel(
            header,
            text=provider_icon,
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_XXL)
        ).pack(side="left")
        
        name_frame = ctk.CTkFrame(header, fg_color="transparent")
        name_frame.pack(side="left", padx=Theme.PAD_SM)
        
        ctk.CTkLabel(
            name_frame,
            text=provider_name.title(),
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_LG, "bold"),
            text_color=Theme.TEXT_PRIMARY
        ).pack(anchor="w")
        
        # Status badge
        status = "success" if is_configured else "warning"
        status_text = "READY" if is_configured else "SETUP"
        self.status_badge = StatusBadge(header, status_text, status)
        self.status_badge.pack(side="right")
        
        # Toggle switch (if configured)
        if is_configured:
            self.switch = ctk.CTkSwitch(
                content,
                text="Enabled",
                font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_SM),
                text_color=Theme.TEXT_SECONDARY,
                progress_color=Theme.get_provider_color(provider_name),
                command=self._on_toggle,
                switch_height=20,
                switch_width=40
            )
            self.switch.pack(anchor="w", pady=(Theme.PAD_MD, 0))
            if is_active:
                self.switch.select()
        
        # Configure button
        btn_text = "Settings" if is_configured else "Configure"
        btn_style = "ghost" if is_configured else "accent"
        
        ModernButton(
            content,
            text=btn_text,
            style=btn_style,
            width=120,
            height=32,
            command=on_configure,
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_SM)
        ).pack(anchor="w", pady=(Theme.PAD_SM, 0))
    
    def _on_toggle(self):
        """Handle toggle switch."""
        if self.on_toggle:
            self.on_toggle(self.provider_name, self.switch.get())


class StepIndicator(ctk.CTkFrame):
    """Step indicator for multi-step wizards."""
    
    def __init__(
        self,
        master,
        steps: list,
        current_step: int = 0,
        **kwargs
    ):
        super().__init__(master, fg_color="transparent", **kwargs)
        
        self.steps = steps
        self.current_step = current_step
        self.step_items = []
        
        for i, step_name in enumerate(steps):
            is_current = i == current_step
            is_complete = i < current_step
            
            step_frame = ctk.CTkFrame(self, fg_color="transparent")
            step_frame.pack(side="left", padx=Theme.PAD_SM)
            
            # Circle indicator
            if is_complete:
                circle_color = Theme.SUCCESS
                circle_text = "✓"
            elif is_current:
                circle_color = Theme.ACCENT_BLUE
                circle_text = str(i + 1)
            else:
                circle_color = Theme.BG_ELEVATED
                circle_text = str(i + 1)
            
            circle = ctk.CTkLabel(
                step_frame,
                text=circle_text,
                width=28,
                height=28,
                fg_color=circle_color,
                corner_radius=14,
                font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_SM, "bold"),
                text_color=Theme.TEXT_PRIMARY
            )
            circle.pack()
            
            # Step name
            text_color = Theme.TEXT_PRIMARY if is_current or is_complete else Theme.TEXT_MUTED
            ctk.CTkLabel(
                step_frame,
                text=step_name,
                font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_XS),
                text_color=text_color
            ).pack(pady=(Theme.PAD_XS, 0))
            
            # Connector line
            if i < len(steps) - 1:
                connector = ctk.CTkFrame(
                    self,
                    fg_color=Theme.SUCCESS if is_complete else Theme.BG_ELEVATED,
                    height=2,
                    width=30
                )
                connector.pack(side="left", pady=(0, 20))
            
            self.step_items.append(step_frame)



class SectionHeader(ctk.CTkFrame):
    """Section header with title and optional action button."""
    
    def __init__(
        self,
        master,
        title: str,
        subtitle: str = "",
        action_text: str = "",
        action_command: Optional[Callable] = None,
        **kwargs
    ):
        super().__init__(master, fg_color="transparent", **kwargs)
        
        # Left side - titles
        left = ctk.CTkFrame(self, fg_color="transparent")
        left.pack(side="left", fill="x", expand=True)
        
        ctk.CTkLabel(
            left,
            text=title,
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_XL, "bold"),
            text_color=Theme.TEXT_PRIMARY
        ).pack(anchor="w")
        
        if subtitle:
            ctk.CTkLabel(
                left,
                text=subtitle,
                font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_SM),
                text_color=Theme.TEXT_MUTED
            ).pack(anchor="w")
        
        # Right side - action button
        if action_text and action_command:
            ModernButton(
                self,
                text=action_text,
                style="ghost",
                width=100,
                height=32,
                command=action_command
            ).pack(side="right")


class LoadingSpinner(ctk.CTkFrame):
    """Simple loading indicator."""
    
    def __init__(self, master, text: str = "Loading...", **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        
        self.label = ctk.CTkLabel(
            self,
            text=f"⟳ {text}",
            font=(Theme.FONT_FAMILY, Theme.FONT_SIZE_MD),
            text_color=Theme.TEXT_SECONDARY
        )
        self.label.pack()
        
        self._spinning = False
    
    def start(self):
        self._spinning = True
        self._animate()
    
    def stop(self):
        self._spinning = False
    
    def _animate(self):
        if self._spinning:
            current = self.label.cget("text")
            chars = "⟳⟲"
            idx = chars.find(current[0]) if current else 0
            new_char = chars[(idx + 1) % len(chars)]
            self.label.configure(text=f"{new_char} {current[2:]}")
            self.after(200, self._animate)
