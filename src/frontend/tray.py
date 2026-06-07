"""
System Tray Integration
"""
import threading
from typing import Callable, Optional
import os

try:
    from pystray import Icon, Menu, MenuItem
    PYSTRAY_AVAILABLE = True
except ImportError:
    PYSTRAY_AVAILABLE = False

try:
    from PIL import Image, ImageDraw
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


class SystemTray:
    """System tray icon and menu"""
    
    def __init__(
        self,
        name: str = "Atlas",
        on_show: Optional[Callable] = None,
        on_quit: Optional[Callable] = None,
        on_toggle_listen: Optional[Callable] = None
    ):
        self.name = name
        self.on_show = on_show
        self.on_quit = on_quit
        self.on_toggle_listen = on_toggle_listen
        self.icon = None
        self._running = False
    
    def start(self, icon_path: Optional[str] = None):
        """Start system tray icon"""
        if not PYSTRAY_AVAILABLE:
            print("pystray not available")
            return
        
        if not PIL_AVAILABLE:
            print("PIL not available for tray icon")
            return
        
        # Create or load icon
        image = self._create_icon(icon_path)
        
        # Create menu
        menu = Menu(
            MenuItem("Show", self._on_show, default=True),
            MenuItem("Start Listening", self._on_toggle_listen),
            Menu.SEPARATOR,
            MenuItem("Quit", self._on_quit)
        )
        
        # Create icon
        self.icon = Icon(self.name, image, self.name, menu)
        
        # Run in thread
        self._running = True
        thread = threading.Thread(target=self._run, daemon=True)
        thread.start()
    
    def stop(self):
        """Stop system tray icon"""
        self._running = False
        if self.icon:
            self.icon.stop()
    
    def _run(self):
        """Run the icon"""
        if self.icon:
            self.icon.run()
    
    def _create_icon(self, icon_path: Optional[str] = None):
        """Create icon image"""
        if not PIL_AVAILABLE:
            return None
            
        # Try to load from file
        if icon_path and os.path.exists(icon_path):
            return Image.open(icon_path)
        
        # Create a simple icon
        size = 64
        image = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        
        # Draw background circle
        padding = 4
        draw.ellipse(
            [padding, padding, size - padding, size - padding],
            fill='#8B5CF6'
        )
        
        # Draw robot face
        # Eyes
        eye_y = size // 3
        eye_size = 8
        draw.ellipse(
            [size // 3 - eye_size // 2, eye_y - eye_size // 2,
             size // 3 + eye_size // 2, eye_y + eye_size // 2],
            fill='white'
        )
        draw.ellipse(
            [2 * size // 3 - eye_size // 2, eye_y - eye_size // 2,
             2 * size // 3 + eye_size // 2, eye_y + eye_size // 2],
            fill='white'
        )
        
        # Smile
        smile_y = size // 2 + 5
        draw.arc(
            [size // 4, smile_y - 5, 3 * size // 4, smile_y + 10],
            start=0, end=180,
            fill='white', width=3
        )
        
        return image
    
    def _on_show(self, icon=None, item=None):
        """Show window callback"""
        if self.on_show:
            self.on_show()
    
    def _on_quit(self, icon=None, item=None):
        """Quit callback"""
        if self.on_quit:
            self.on_quit()
        self.stop()
    
    def _on_toggle_listen(self, icon=None, item=None):
        """Toggle listening callback"""
        if self.on_toggle_listen:
            self.on_toggle_listen()
    
    def update_menu(self, is_listening: bool = False):
        """Update menu items"""
        if self.icon:
            listen_text = "Stop Listening" if is_listening else "Start Listening"
            menu = Menu(
                MenuItem("Show", self._on_show, default=True),
                MenuItem(listen_text, self._on_toggle_listen),
                Menu.SEPARATOR,
                MenuItem("Quit", self._on_quit)
            )
            self.icon.menu = menu
    
    def notify(self, title: str, message: str):
        """Show notification"""
        if self.icon:
            self.icon.notify(message, title)
