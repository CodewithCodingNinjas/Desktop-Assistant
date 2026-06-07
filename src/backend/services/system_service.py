"""
System Control Service - Volume, Brightness, Windows, Keyboard, Media
"""
import subprocess
import os
import ctypes
import logging
from typing import Optional, List, Dict, Tuple
import pyautogui
import pygetwindow as gw
import psutil

from ..core.events import event_bus, EventType
from ..core.config import VOLUME_STEP, BRIGHTNESS_STEP

logger = logging.getLogger(__name__)

# Keep pyautogui fail-safe ON: slamming the mouse into a screen corner aborts
# any runaway automation. Important for a voice-driven app that sends keystrokes.
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.1


class VolumeController:
    """System volume control"""
    
    def __init__(self):
        self.volume_interface = None
        self.available = False
        self._initialize()
    
    def _initialize(self):
        """Initialize volume control"""
        try:
            from ctypes import cast, POINTER
            from comtypes import CLSCTX_ALL
            from pycaw.api.endpointvolume import IAudioEndpointVolume
            from pycaw.utils import AudioUtilities
            
            speakers = AudioUtilities.GetSpeakers()
            interface = speakers.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            self.volume_interface = cast(interface, POINTER(IAudioEndpointVolume))
            self.available = True
            logger.info("Volume controller initialized")
        except Exception as e:
            logger.error(f"Volume init error: {e}")
            self.available = False
    
    def get_volume(self) -> int:
        """Get current volume (0-100)"""
        if not self.available:
            return -1
        try:
            return int(self.volume_interface.GetMasterVolumeLevelScalar() * 100)
        except Exception as e:
            logger.error(f"Get volume error: {e}")
            return -1
    
    def set_volume(self, level: int) -> bool:
        """Set volume (0-100)"""
        if not self.available:
            return False
        try:
            level = max(0, min(100, level))
            self.volume_interface.SetMasterVolumeLevelScalar(level / 100, None)
            event_bus.emit_simple(EventType.VOLUME_CHANGED, f"{level}%", level)
            logger.info(f"Volume set to {level}%")
            return True
        except Exception as e:
            logger.error(f"Set volume error: {e}")
            return False
    
    def increase(self, step: int = None) -> int:
        """Increase volume"""
        step = step or VOLUME_STEP
        current = self.get_volume()
        if current >= 0:
            new_level = min(100, current + step)
            self.set_volume(new_level)
            return new_level
        return -1
    
    def decrease(self, step: int = None) -> int:
        """Decrease volume"""
        step = step or VOLUME_STEP
        current = self.get_volume()
        if current >= 0:
            new_level = max(0, current - step)
            self.set_volume(new_level)
            return new_level
        return -1
    
    def mute(self) -> bool:
        """Mute audio"""
        if not self.available:
            return False
        try:
            self.volume_interface.SetMute(1, None)
            event_bus.emit_simple(EventType.VOLUME_CHANGED, "Muted")
            return True
        except Exception as e:
            logger.error(f"Mute error: {e}")
            return False
    
    def unmute(self) -> bool:
        """Unmute audio"""
        if not self.available:
            return False
        try:
            self.volume_interface.SetMute(0, None)
            event_bus.emit_simple(EventType.VOLUME_CHANGED, "Unmuted")
            return True
        except Exception as e:
            logger.error(f"Unmute error: {e}")
            return False
    
    def is_muted(self) -> bool:
        """Check if muted"""
        if not self.available:
            return False
        try:
            return bool(self.volume_interface.GetMute())
        except:
            return False


class BrightnessController:
    """Screen brightness control"""
    
    def __init__(self):
        self.available = False
        self.sbc = None
        self._initialize()
    
    def _initialize(self):
        """Initialize brightness control"""
        try:
            import screen_brightness_control as sbc
            self.sbc = sbc
            sbc.get_brightness()  # Test
            self.available = True
            logger.info("Brightness controller initialized")
        except Exception as e:
            logger.warning(f"Brightness not available: {e}")
            self.available = False
    
    def get_brightness(self) -> int:
        """Get current brightness (0-100)"""
        if not self.available:
            return -1
        try:
            brightness = self.sbc.get_brightness()
            return brightness[0] if isinstance(brightness, list) else brightness
        except Exception as e:
            logger.error(f"Get brightness error: {e}")
            return -1
    
    def set_brightness(self, level: int) -> bool:
        """Set brightness (0-100)"""
        if not self.available:
            return False
        try:
            level = max(0, min(100, level))
            self.sbc.set_brightness(level)
            event_bus.emit_simple(EventType.BRIGHTNESS_CHANGED, f"{level}%", level)
            logger.info(f"Brightness set to {level}%")
            return True
        except Exception as e:
            logger.error(f"Set brightness error: {e}")
            return False
    
    def increase(self, step: int = None) -> int:
        """Increase brightness"""
        step = step or BRIGHTNESS_STEP
        current = self.get_brightness()
        if current >= 0:
            new_level = min(100, current + step)
            self.set_brightness(new_level)
            return new_level
        return -1
    
    def decrease(self, step: int = None) -> int:
        """Decrease brightness"""
        step = step or BRIGHTNESS_STEP
        current = self.get_brightness()
        if current >= 0:
            new_level = max(0, current - step)
            self.set_brightness(new_level)
            return new_level
        return -1


class WindowController:
    """Window management"""
    
    @staticmethod
    def get_active_window():
        """Get active window"""
        try:
            return gw.getActiveWindow()
        except:
            return None
    
    @staticmethod
    def get_all_windows() -> List:
        """Get all windows"""
        try:
            return [w for w in gw.getAllWindows() if w.title]
        except:
            return []
    
    @staticmethod
    def minimize(window=None) -> bool:
        """Minimize window"""
        try:
            window = window or gw.getActiveWindow()
            if window:
                window.minimize()
                event_bus.emit_simple(EventType.WINDOW_ACTION, "minimized")
                return True
        except Exception as e:
            logger.error(f"Minimize error: {e}")
        return False
    
    @staticmethod
    def maximize(window=None) -> bool:
        """Maximize window"""
        try:
            window = window or gw.getActiveWindow()
            if window:
                window.maximize()
                event_bus.emit_simple(EventType.WINDOW_ACTION, "maximized")
                return True
        except Exception as e:
            logger.error(f"Maximize error: {e}")
        return False
    
    @staticmethod
    def restore(window=None) -> bool:
        """Restore window"""
        try:
            window = window or gw.getActiveWindow()
            if window:
                window.restore()
                event_bus.emit_simple(EventType.WINDOW_ACTION, "restored")
                return True
        except Exception as e:
            logger.error(f"Restore error: {e}")
        return False
    
    @staticmethod
    def close(window=None) -> bool:
        """Close window"""
        try:
            window = window or gw.getActiveWindow()
            if window:
                window.close()
                event_bus.emit_simple(EventType.WINDOW_ACTION, "closed")
                return True
        except Exception as e:
            logger.error(f"Close error: {e}")
        return False
    
    @staticmethod
    def minimize_all() -> bool:
        """Show desktop"""
        try:
            pyautogui.hotkey('win', 'd')
            event_bus.emit_simple(EventType.WINDOW_ACTION, "show desktop")
            return True
        except Exception as e:
            logger.error(f"Minimize all error: {e}")
            return False
    
    @staticmethod
    def switch_window() -> bool:
        """Switch window (Alt+Tab)"""
        try:
            pyautogui.hotkey('alt', 'tab')
            return True
        except:
            return False
    
    @staticmethod
    def snap_left() -> bool:
        """Snap window left"""
        try:
            pyautogui.hotkey('win', 'left')
            return True
        except:
            return False
    
    @staticmethod
    def snap_right() -> bool:
        """Snap window right"""
        try:
            pyautogui.hotkey('win', 'right')
            return True
        except:
            return False
    
    @staticmethod
    def focus_window(title: str) -> bool:
        """Focus window by title"""
        try:
            windows = gw.getWindowsWithTitle(title)
            if windows:
                windows[0].activate()
                return True
        except:
            pass
        return False


class SystemController:
    """System-level controls"""
    
    @staticmethod
    def lock_screen() -> bool:
        """Lock computer"""
        try:
            ctypes.windll.user32.LockWorkStation()
            return True
        except:
            return False
    
    @staticmethod
    def shutdown(delay: int = 60) -> bool:
        """Shutdown computer"""
        try:
            os.system(f'shutdown /s /t {delay}')
            return True
        except:
            return False
    
    @staticmethod
    def cancel_shutdown() -> bool:
        """Cancel shutdown"""
        try:
            os.system('shutdown /a')
            return True
        except:
            return False
    
    @staticmethod
    def restart(delay: int = 60) -> bool:
        """Restart computer"""
        try:
            os.system(f'shutdown /r /t {delay}')
            return True
        except:
            return False
    
    @staticmethod
    def sleep() -> bool:
        """Sleep computer"""
        try:
            os.system('rundll32.exe powrprof.dll,SetSuspendState 0,1,0')
            return True
        except:
            return False
    
    @staticmethod
    def get_battery() -> Dict:
        """Get battery status"""
        try:
            battery = psutil.sensors_battery()
            if battery:
                return {
                    'percent': battery.percent,
                    'plugged': battery.power_plugged,
                    'time_left': battery.secsleft if battery.secsleft > 0 else None
                }
        except:
            pass
        return {}
    
    @staticmethod
    def get_cpu_usage() -> float:
        """Get CPU usage"""
        try:
            return psutil.cpu_percent(interval=1)
        except:
            return -1
    
    @staticmethod
    def get_memory() -> Dict:
        """Get memory usage"""
        try:
            mem = psutil.virtual_memory()
            return {
                'total_gb': round(mem.total / (1024**3), 1),
                'used_gb': round(mem.used / (1024**3), 1),
                'percent': mem.percent
            }
        except:
            return {}
    
    @staticmethod
    def get_disk() -> Dict:
        """Get disk usage"""
        try:
            disk = psutil.disk_usage('/')
            return {
                'total_gb': round(disk.total / (1024**3), 1),
                'used_gb': round(disk.used / (1024**3), 1),
                'free_gb': round(disk.free / (1024**3), 1),
                'percent': disk.percent
            }
        except:
            return {}
    
    @staticmethod
    def empty_recycle_bin() -> bool:
        """Empty recycle bin"""
        try:
            ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 0x0007)
            return True
        except:
            return False


class KeyboardController:
    """Keyboard shortcuts"""
    
    @staticmethod
    def press(key: str) -> bool:
        try:
            pyautogui.press(key)
            return True
        except:
            return False
    
    @staticmethod
    def hotkey(*keys) -> bool:
        try:
            pyautogui.hotkey(*keys)
            return True
        except:
            return False

    @staticmethod
    def send_combo(combo) -> bool:
        """Press an arbitrary normalized key combo, e.g. ['ctrl','shift','v'].

        Used by the shortcuts skill to execute any of the dataset's key
        combinations. Tokens must already be pyautogui-valid (the dataset
        normalizes them). A single-element combo is a plain key press.
        """
        if not combo:
            return False
        try:
            if len(combo) == 1:
                pyautogui.press(combo[0])
            else:
                pyautogui.hotkey(*combo)
            return True
        except Exception as e:
            logger.error(f"send_combo failed for {combo}: {e}")
            return False
    
    @staticmethod
    def type_text(text: str) -> bool:
        try:
            pyautogui.typewrite(text)
            return True
        except:
            return False
    
    # Common shortcuts
    @staticmethod
    def copy(): return KeyboardController.hotkey('ctrl', 'c')
    
    @staticmethod
    def paste(): return KeyboardController.hotkey('ctrl', 'v')
    
    @staticmethod
    def cut(): return KeyboardController.hotkey('ctrl', 'x')
    
    @staticmethod
    def undo(): return KeyboardController.hotkey('ctrl', 'z')
    
    @staticmethod
    def redo(): return KeyboardController.hotkey('ctrl', 'y')
    
    @staticmethod
    def select_all(): return KeyboardController.hotkey('ctrl', 'a')
    
    @staticmethod
    def save(): return KeyboardController.hotkey('ctrl', 's')
    
    @staticmethod
    def find(): return KeyboardController.hotkey('ctrl', 'f')
    
    @staticmethod
    def new_tab(): return KeyboardController.hotkey('ctrl', 't')
    
    @staticmethod
    def close_tab(): return KeyboardController.hotkey('ctrl', 'w')
    
    @staticmethod
    def screenshot(): return KeyboardController.hotkey('win', 'shift', 's')

    @staticmethod
    def start_menu(): return KeyboardController.press('win')
    
    @staticmethod
    def file_explorer(): return KeyboardController.hotkey('win', 'e')
    
    @staticmethod
    def settings(): return KeyboardController.hotkey('win', 'i')
    
    @staticmethod
    def run_dialog(): return KeyboardController.hotkey('win', 'r')
    
    @staticmethod
    def search(): return KeyboardController.hotkey('win', 's')
    
    @staticmethod
    def task_manager() -> bool:
        """Open task manager (Ctrl+Shift+Esc)"""
        return KeyboardController.hotkey('ctrl', 'shift', 'escape')
    
    @staticmethod
    def clipboard_history() -> bool:
        """Open clipboard history (Win+V)"""
        return KeyboardController.hotkey('win', 'v')
    
    @staticmethod
    def voice_dictation() -> bool:
        """Open voice dictation (Win+H)"""
        return KeyboardController.hotkey('win', 'h')
    
    @staticmethod
    def quick_settings() -> bool:
        """Open quick settings (Win+A)"""
        return KeyboardController.hotkey('win', 'a')
    
    @staticmethod
    def task_view() -> bool:
        """Open task view (Win+Tab)"""
        return KeyboardController.hotkey('win', 'tab')
    
    @staticmethod
    def scroll_up(amount: int = 1) -> bool:
        """Scroll up using mouse scroll"""
        try:
            # Use mouse scroll - positive = up, 3 clicks per command
            pyautogui.scroll(3 * amount)
            return True
        except:
            return False
    
    @staticmethod
    def scroll_down(amount: int = 1) -> bool:
        """Scroll down using mouse scroll"""
        try:
            # Use mouse scroll - negative = down, 3 clicks per command
            pyautogui.scroll(-3 * amount)
            return True
        except:
            return False
    
    @staticmethod
    def page_up() -> bool:
        """Page up"""
        return KeyboardController.press('pageup')
    
    @staticmethod
    def page_down() -> bool:
        """Page down"""
        return KeyboardController.press('pagedown')
    
    @staticmethod
    def scroll_to_top() -> bool:
        """Scroll to top (Ctrl+Home)"""
        return KeyboardController.hotkey('ctrl', 'home')
    
    @staticmethod
    def scroll_to_bottom() -> bool:
        """Scroll to bottom (Ctrl+End)"""
        return KeyboardController.hotkey('ctrl', 'end')
    
    @staticmethod
    def snap_window_left() -> bool:
        """Snap window to left half (Win+Left)"""
        return KeyboardController.hotkey('win', 'left')
    
    @staticmethod
    def snap_window_right() -> bool:
        """Snap window to right half (Win+Right)"""
        return KeyboardController.hotkey('win', 'right')
    
    @staticmethod
    def snap_window_up() -> bool:
        """Snap window up/maximize (Win+Up)"""
        return KeyboardController.hotkey('win', 'up')
    
    @staticmethod
    def snap_window_down() -> bool:
        """Snap window down/minimize (Win+Down)"""
        return KeyboardController.hotkey('win', 'down')
    
    @staticmethod
    def previous_desktop() -> bool:
        """Switch to previous virtual desktop (Win+Ctrl+Left)"""
        return KeyboardController.hotkey('win', 'ctrl', 'left')
    
    @staticmethod
    def next_desktop() -> bool:
        """Switch to next virtual desktop (Win+Ctrl+Right)"""
        return KeyboardController.hotkey('win', 'ctrl', 'right')
    
    @staticmethod
    def create_desktop() -> bool:
        """Create new virtual desktop (Win+Ctrl+D)"""
        return KeyboardController.hotkey('win', 'ctrl', 'd')
    
    @staticmethod
    def close_desktop() -> bool:
        """Close current virtual desktop (Win+Ctrl+F4)"""
        return KeyboardController.hotkey('win', 'ctrl', 'f4')


class MediaController:
    """Media playback controls"""
    
    @staticmethod
    def play_pause() -> bool:
        try:
            pyautogui.press('playpause')
            return True
        except:
            try:
                import keyboard
                keyboard.send('play/pause media')
                return True
            except:
                return False
    
    @staticmethod
    def next_track() -> bool:
        try:
            pyautogui.press('nexttrack')
            return True
        except:
            return False
    
    @staticmethod
    def previous_track() -> bool:
        try:
            pyautogui.press('prevtrack')
            return True
        except:
            return False
    
    @staticmethod
    def stop() -> bool:
        try:
            pyautogui.press('stop')
            return True
        except:
            return False


class SystemService:
    """Combined system control service"""
    
    def __init__(self):
        self.volume = VolumeController()
        self.brightness = BrightnessController()
        self.window = WindowController()
        self.system = SystemController()
        self.keyboard = KeyboardController()
        self.media = MediaController()
