"""
Application Launcher Service - Open and close applications
"""
import subprocess
import os
import webbrowser
import logging
import psutil
import time
from typing import Tuple, List, Optional

try:
    import pyautogui
    import pyperclip
    PYAUTOGUI_AVAILABLE = True
except ImportError:
    PYAUTOGUI_AVAILABLE = False

from ..core.config import APPLICATIONS, WEBSITES
from ..core.events import event_bus, EventType

logger = logging.getLogger(__name__)


class AppLauncher:
    """Application launcher service using Windows Search"""
    
    def __init__(self):
        self.apps = {k: os.path.expandvars(v) for k, v in APPLICATIONS.items()}
        self.websites = WEBSITES.copy()
    
    def open_app(self, name: str) -> Tuple[bool, str]:
        """
        Open an application using Windows Search
        1. Press Windows key
        2. Paste app name (using clipboard)
        3. Press Enter
        """
        name = name.strip()
        
        if not PYAUTOGUI_AVAILABLE:
            return self._fallback_open(name)
        
        try:
            # Save current clipboard so we can restore it afterwards
            try:
                old_clipboard = pyperclip.paste()
            except Exception:
                old_clipboard = ""

            try:
                # Copy app name to clipboard
                pyperclip.copy(name)

                # Press Windows key to open Start/Search
                pyautogui.press('win')
                time.sleep(0.6)  # Wait for search to open

                # Paste the application name (Ctrl+V)
                pyautogui.hotkey('ctrl', 'v')
                time.sleep(1.0)  # Wait for search results

                # Press Enter to open the first result
                pyautogui.press('enter')
            finally:
                # Always restore the user's clipboard, even if the steps above fail
                try:
                    if old_clipboard:
                        pyperclip.copy(old_clipboard)
                except Exception:
                    pass

            event_bus.emit_simple(EventType.APP_OPENED, name)
            logger.info(f"Opened via Windows Search: {name}")
            return True, f"Opening {name}"
            
        except Exception as e:
            logger.error(f"Windows Search failed: {e}")
            # Fallback to direct launch
            return self._fallback_open(name)
    
    def _fallback_open(self, name: str) -> Tuple[bool, str]:
        """Fallback method if Windows Search fails"""
        name_lower = name.lower().strip()
        
        # Check known apps
        if name_lower in self.apps:
            return self._launch(self.apps[name_lower], name_lower)
        
        # Partial match
        for app_name, path in self.apps.items():
            if name_lower in app_name or app_name in name_lower:
                return self._launch(path, app_name)
        
        # Try as command. No shell=True: that would route the name through cmd.exe,
        # letting metacharacters in a spoken/typed app name (e.g. "x & rmdir ...")
        # execute as separate commands. Direct CreateProcess still resolves PATH.
        try:
            subprocess.Popen(name)
            event_bus.emit_simple(EventType.APP_OPENED, name)
            return True, f"Opening {name}"
        except Exception as e:
            logger.error(f"Failed to open {name}: {e}")
            return False, f"Couldn't find {name}"
    
    def _launch(self, path: str, name: str) -> Tuple[bool, str]:
        """Launch application from path"""
        try:
            if path.endswith(':') or '://' in path:
                os.startfile(path)
            else:
                # No shell=True: avoids cmd.exe interpreting metacharacters in the path
                subprocess.Popen(path)
            
            event_bus.emit_simple(EventType.APP_OPENED, name)
            logger.info(f"Opened: {name}")
            return True, f"Opening {name}"
        except Exception as e:
            logger.error(f"Launch error: {e}")
            return False, f"Failed to open {name}"
    
    def close_app(self, name: str) -> Tuple[bool, str]:
        """Close an application"""
        name_lower = name.lower().strip()
        closed = False
        closed_count = 0
        
        # Map common names to EXACT process names (more specific)
        process_aliases = {
            'whatsapp': ['whatsapp.exe'],
            'instagram': ['instagram.exe'],
            'chrome': ['chrome.exe'],
            'firefox': ['firefox.exe'],
            'edge': ['msedge.exe'],
            'notepad': ['notepad.exe'],
            'word': ['winword.exe'],
            'excel': ['excel.exe'],
            'powerpoint': ['powerpnt.exe'],
            'vscode': ['code.exe'],
            'vs code': ['code.exe'],
            'visual studio code': ['code.exe'],
            'spotify': ['spotify.exe'],
            'discord': ['discord.exe', 'update.exe'],
            'telegram': ['telegram.exe'],
            'slack': ['slack.exe'],
            'zoom': ['zoom.exe'],
            'teams': ['teams.exe', 'ms-teams.exe'],
            'vlc': ['vlc.exe'],
            'obs': ['obs64.exe', 'obs32.exe'],
        }
        
        # Get process names to search for
        search_names = process_aliases.get(name_lower, [f"{name_lower}.exe", name_lower])
        
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                proc_name = proc.info['name'].lower()
                
                # EXACT match only - process name must match one of our search terms exactly
                if proc_name in search_names:
                    proc.terminate()
                    closed = True
                    closed_count += 1
                    logger.info(f"Closed: {proc.info['name']}")
                    # Only close ONE instance to avoid closing multiple apps
                    break
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        
        if closed:
            event_bus.emit_simple(EventType.APP_CLOSED, name)
            return True, f"Closed {name}"
        return False, f"Couldn't find {name} running"
    
    def open_website(self, site: str) -> Tuple[bool, str]:
        """Open a website"""
        site_lower = site.lower().strip()
        
        # Check known sites
        if site_lower in self.websites:
            url = self.websites[site_lower]
        elif any(site_lower in name for name in self.websites):
            for name, url in self.websites.items():
                if site_lower in name:
                    break
        elif site_lower.startswith(('http://', 'https://')):
            url = site
        else:
            url = f"https://www.{site_lower}.com"
        
        try:
            webbrowser.open(url)
            logger.info(f"Opened: {url}")
            return True, f"Opening {site}"
        except Exception as e:
            logger.error(f"Website error: {e}")
            return False, f"Failed to open {site}"
    
    def search_web(self, query: str) -> Tuple[bool, str]:
        """Search Google"""
        try:
            url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
            webbrowser.open(url)
            return True, f"Searching for {query}"
        except:
            return False, "Search failed"
    
    def search_youtube(self, query: str) -> Tuple[bool, str]:
        """Search YouTube"""
        try:
            url = f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}"
            webbrowser.open(url)
            return True, f"Searching YouTube for {query}"
        except:
            return False, "YouTube search failed"
    
    def play_youtube(self, query: str) -> Tuple[bool, str]:
        """Play on YouTube"""
        return self.search_youtube(query)
    
    def get_running_apps(self) -> List[str]:
        """Get running applications"""
        apps = set()
        for proc in psutil.process_iter(['name']):
            try:
                name = proc.info['name']
                if not name.startswith('_'):
                    apps.add(name)
            except:
                continue
        return sorted(apps)
    
    def add_app(self, name: str, path: str):
        """Add custom application"""
        self.apps[name.lower()] = path
    
    def add_website(self, name: str, url: str):
        """Add custom website"""
        self.websites[name.lower()] = url
