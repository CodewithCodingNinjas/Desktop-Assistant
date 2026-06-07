"""
Theme and styling for Atlas Assistant
"""

# Color Palette - Catppuccin Mocha inspired
COLORS = {
    # Base colors
    "bg_dark": "#1e1e2e",
    "bg_darker": "#181825",
    "bg_card": "#313244",
    "bg_hover": "#45475a",
    
    # Accent colors
    "primary": "#89b4fa",       # Blue
    "primary_hover": "#74a8fc",
    "secondary": "#a6e3a1",     # Green
    "accent": "#cba6f7",        # Mauve
    "warning": "#f9e2af",       # Yellow
    "error": "#f38ba8",         # Red
    "success": "#a6e3a1",       # Green
    
    # Text colors
    "text": "#cdd6f4",
    "text_secondary": "#a6adc8",
    "text_muted": "#6c7086",
    
    # Border
    "border": "#45475a",
    "border_light": "#585b70",
    
    # Status colors
    "listening": "#89b4fa",
    "speaking": "#a6e3a1",
    "thinking": "#f9e2af",
    "idle": "#6c7086",
}

# Font settings
FONTS = {
    "family": "Segoe UI",
    "title_size": 24,
    "heading_size": 16,
    "body_size": 13,
    "small_size": 11,
}

# Animation settings
ANIMATION = {
    "pulse_speed": 1000,  # ms
    "fade_speed": 200,    # ms
}
