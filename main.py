"""
Atlas Desktop Assistant
Main Application Entry Point
"""
import sys
import os
import threading
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.backend import AtlasAssistant
from src.frontend import SystemTray
from src.frontend.views import JarvisWindow, MainWindow

# Set UI mode: 'jarvis' for futuristic fullscreen, 'classic' for windowed
UI_MODE = 'jarvis'


class AtlasApp:
    """Main application class"""
    
    def __init__(self):
        self.assistant = None
        self.window = None
        self.tray = None
        self._running = False
    
    def start(self):
        """Start the application"""
        print("Starting Atlas Desktop Assistant...")
        
        # Initialize assistant in background
        self._init_assistant_async()
        
        # Create main window based on UI mode
        if UI_MODE == 'jarvis':
            self.window = JarvisWindow(assistant=None)
        else:
            self.window = MainWindow(assistant=None)
        
        self.window.protocol("WM_DELETE_WINDOW", self._on_close)
        
        # Create system tray
        self._init_tray()
        
        # Start main loop
        self._running = True
        self.window.mainloop()
    
    def _init_assistant_async(self):
        """Initialize assistant in background"""
        def init():
            try:
                self.assistant = AtlasAssistant()
                
                def on_progress(msg, pct):
                    if self.window and hasattr(self.window, 'set_status'):
                        if UI_MODE == 'jarvis':
                            self.window.after(0, lambda: self.window.set_status(msg.upper()))
                        else:
                            self.window.after(0, lambda: self.window.set_status("thinking", msg))
                
                self.assistant.initialize(callback=on_progress)
                
                # Wait for initialization
                import time
                for _ in range(50):  # Wait up to 5 seconds
                    if self.assistant.is_ready:
                        break
                    time.sleep(0.1)
                
                # Update window with assistant
                if self.window:
                    self.window.assistant = self.assistant
                    self.window.after(100, self.window.on_assistant_ready)
                
                print("Assistant initialized successfully")
            except Exception as e:
                print(f"Failed to initialize assistant: {e}")
                import traceback
                traceback.print_exc()
                if self.window:
                    if UI_MODE == 'jarvis':
                        self.window.after(100, lambda: self.window.set_response(
                            f"⚠️ Some features may not be available"
                        ))
                    else:
                        self.window.after(100, lambda: self.window.add_message(
                            f"⚠️ Some features may not be available: {str(e)[:100]}",
                            is_user=False
                        ))
        
        thread = threading.Thread(target=init, daemon=True)
        thread.start()
    
    def _init_tray(self):
        """Initialize system tray"""
        try:
            self.tray = SystemTray(
                name="Atlas",
                on_show=self._show_window,
                on_quit=self._quit,
                on_toggle_listen=self._toggle_listen
            )
            
            # Get icon path
            icon_path = Path(__file__).parent / 'assets' / 'icons' / 'atlas.ico'
            self.tray.start(str(icon_path) if icon_path.exists() else None)
        except Exception as e:
            print(f"System tray not available: {e}")
    
    def _show_window(self):
        """Show main window"""
        if self.window:
            self.window.deiconify()
            self.window.lift()
            self.window.focus_force()
    
    def _toggle_listen(self):
        """Toggle listening mode"""
        if self.window:
            self.window.after(0, self.window._on_voice_click)
    
    def _on_close(self):
        """Handle window close"""
        if self.window:
            self.window.withdraw()  # Hide window instead of closing
            
            if self.tray:
                self.tray.notify("Atlas", "Running in background. Click tray icon to show.")
    
    def _quit(self):
        """Quit the application"""
        self._running = False
        
        # Stop assistant
        if self.assistant:
            self.assistant.stop()
        
        # Stop tray
        if self.tray:
            self.tray.stop()
        
        # Destroy window
        if self.window:
            self.window.quit()
            self.window.destroy()
        
        sys.exit(0)


def main():
    """Main entry point"""
    try:
        app = AtlasApp()
        app.start()
    except KeyboardInterrupt:
        print("\nShutting down...")
    except Exception as e:
        print(f"Application error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
