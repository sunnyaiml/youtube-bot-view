"""
Theme Configuration for YouTube View Bot GUI
Modern, premium design with high-contrast dark theme
"""


class AppTheme:
    """Professional dark theme configuration."""
    
    # ========================
    # COLOR PALETTE
    # ========================
    
    # Primary Colors (Vibrant, Modern)
    PRIMARY = "#FF3333"        # Vibrant Red
    PRIMARY_HOVER = "#D62828"  # Darker Red
    PRIMARY_LIGHT = "#FF6666"  # Light Red
    
    # Accent Colors
    ACCENT_BLUE = "#2196F3"    # Material Blue
    ACCENT_GREEN = "#00C853"   # Vivid Green
    ACCENT_ORANGE = "#FFAB00"  # Amber
    ACCENT_PURPLE = "#BB86FC"  # Soft Purple
    
    # Background Colors (Deep "Void" Dark Theme)
    BG_DARKEST = "#0A0A0A"     # Almost Black (Main Window)
    BG_DARKER = "#141414"      # Sidebar / Dark Sections
    BG_DARK = "#1F1F1F"        # Standard Background
    BG_CARD = "#252525"        # Cards / Surfaces
    BG_ELEVATED = "#333333"    # Inputs / elevated areas
    BG_HOVER = "#3E3E3E"       # Hover state
    
    # Text Colors
    TEXT_PRIMARY = "#FFFFFF"   # High Emphasis
    TEXT_SECONDARY = "#B0B0B0" # Medium Emphasis
    TEXT_MUTED = "#6E6E6E"     # Low Emphasis
    TEXT_DISABLED = "#404040"  # Disabled
    
    # Border Colors
    BORDER_DEFAULT = "#333333"
    BORDER_FOCUS = "#FF3333"   # Match Primary
    BORDER_ERROR = "#CF6679"
    
    # Status Colors
    SUCCESS = "#00E676"
    WARNING = "#FFC107"
    ERROR = "#FF5252"
    INFO = "#448AFF"
    
    # ========================
    # TYPOGRAPHY
    # ========================
    
    FONT_FAMILY = "Segoe UI"
    FONT_FAMILY_MONO = "Consolas"
    
    FONT_SIZE_XS = 11
    FONT_SIZE_SM = 12
    FONT_SIZE_MD = 13
    FONT_SIZE_LG = 15
    FONT_SIZE_XL = 18
    FONT_SIZE_XXL = 24
    FONT_SIZE_HERO = 32
    
    # ========================
    # SPACING
    # ========================
    
    PAD_XS = 5
    PAD_SM = 10
    PAD_MD = 15
    PAD_LG = 20
    PAD_XL = 30
    PAD_XXL = 40
    
    # ========================
    # BORDER RADIUS
    # ========================
    
    RADIUS_SM = 6
    RADIUS_MD = 10
    RADIUS_LG = 15
    RADIUS_XL = 20
    RADIUS_ROUND = 100
    
    # ========================
    # COMPONENT DIMENSIONS
    # ========================
    
    BUTTON_HEIGHT = 45  # Taller, more touch-friendly buttons
    INPUT_HEIGHT = 45
    CARD_MIN_WIDTH = 320
    SIDEBAR_WIDTH = 260
    
    # ========================
    # PROVIDER COLORS
    # ========================
    
    PROVIDER_COLORS = {
        'webshare': '#43A047',  # Green
        'brightdata': '#1976D2',  # Blue
        'smartproxy': '#F57C00',  # Orange
        'file': '#757575',      # Gray
        'none': '#E91E63',      # Pink
    }
    
    @classmethod
    def get_provider_color(cls, provider: str) -> str:
        """Get color for a specific provider."""
        return cls.PROVIDER_COLORS.get(provider.lower(), cls.ACCENT_PURPLE)
