"""
Command Processor - Parse and execute voice commands
"""
import re
import logging
from typing import Tuple, Callable, List
from dataclasses import dataclass

from ..core.config import ASSISTANT_NAME, VOLUME_STEP, BRIGHTNESS_STEP
from ..core.events import event_bus, EventType
from ..skills import ShortcutsSkill

logger = logging.getLogger(__name__)


@dataclass
class CommandResult:
    """Result of command execution"""
    success: bool
    response: str
    action: str = ""


class CommandProcessor:
    """Process voice commands"""
    
    def __init__(self, assistant):
        self.assistant = assistant
        self.shortcuts = ShortcutsSkill()
        self.patterns = self._build_patterns()
    
    def _build_patterns(self) -> List[Tuple]:
        """Build command patterns"""
        return [
            # Keyboard-shortcut question (high priority so it isn't shadowed by
            # the user-defined "create shortcut" pattern further down).
            (r'\b(what(?:\'s| is)?\s+(?:the\s+)?(?:keyboard\s+)?shortcut|'
             r'which\s+keys?|what\s+keys?\s+(?:do\s+i|to)|'
             r'shortcut\s+(?:for|to))\b', self._shortcut_question),

            # Greetings
            (r'\b(hello|hi|hey)\b', self._greeting),
            (r'\bhow are you\b', self._how_are_you),
            (r'\bwhat.*(your name|who are you)\b', self._who_are_you),
            (r'\bthank(s| you)\b', self._thanks),
            
            # Time & Date
            (r'\b(what time|current time|what\'s the time)\b', self._time),
            (r'\b(what date|current date|today\'s date|what day)\b', self._date),
            
            # Volume
            (r'\b(increase|raise|up|turn up).*volume\b', self._volume_up),
            (r'\bvolume.*(increase|raise|up|turn up)\b', self._volume_up),
            (r'\b(decrease|lower|down|turn down|reduce).*volume\b', self._volume_down),
            (r'\bvolume.*(decrease|lower|down|turn down|reduce)\b', self._volume_down),
            (r'\b(set volume|volume)\s*(to\s*)?(\d+)\b', self._set_volume),
            (r'\bmute\b', self._mute),
            (r'\bunmute\b', self._unmute),
            (r'\b(what|current|check).*volume\b', self._get_volume),
            
            # Brightness
            (r'\b(increase|raise|up|turn up).*brightness\b', self._brightness_up),
            (r'\bbrightness.*(increase|raise|up|turn up)\b', self._brightness_up),
            (r'\b(decrease|lower|down|turn down|reduce).*brightness\b', self._brightness_down),
            (r'\bbrightness.*(decrease|lower|down|turn down|reduce)\b', self._brightness_down),
            (r'\b(set brightness|brightness)\s*(to\s*)?(\d+)\b', self._set_brightness),
            
            # Windows
            (r'\bminimize\s*(this|current|the)?\s*(window)?\b', self._minimize),
            (r'\bmaximize\s*(this|current|the)?\s*(window)?\b', self._maximize),
            (r'\brestore\s*(this|current|the)?\s*(window)?\b', self._restore),
            (r'\bclose\s*(this|current|the)?\s*(window)?\b', self._close_window),
            (r'\b(minimize all|show desktop|desktop)\b', self._show_desktop),
            (r'\b(switch window|alt tab|next window)\b', self._switch_window),
            (r'\b(snap|move|set).*window.*(to\s*)?left\b', self._snap_left),
            (r'\b(snap|move|set).*window.*(to\s*)?right\b', self._snap_right),
            (r'\b(snap|move|set).*window.*(to\s*)?(up|top)\b', self._snap_up),
            (r'\b(snap|move|set).*window.*(to\s*)?(down|bottom)\b', self._snap_down),
            
            # Virtual Desktops
            (r'\b(move|switch|go)\s*(to\s*)?(previous|left)\s*desktop\b', self._previous_desktop),
            (r'\b(move|switch|go)\s*(to\s*)?(next|right)\s*desktop\b', self._next_desktop),
            (r'\b(create|new)\s*(virtual\s*)?desktop\b', self._create_desktop),
            (r'\bclose\s*(this\s*)?(virtual\s*)?desktop\b', self._close_desktop),
            
            # Applications
            (r'\b(open|launch|start|run)\s+(.+)', self._open_app),
            (r'\bclose\s+(.+)', self._close_app),
            
            # Web
            (r'\bsearch\s+(google\s+)?(for\s+)?(.+)', self._web_search),
            (r'\b(search|find)\s+on\s+youtube\s+(.+)', self._youtube_search),
            (r'\bplay\s+(.+)\s+on\s+youtube\b', self._youtube_play),
            (r'\byoutube\s+(.+)', self._youtube_search),
            
            # Media
            (r'\b(play|pause|play pause|resume)\b', self._play_pause),
            (r'\b(next|next track|skip)\b', self._next_track),
            (r'\b(previous|previous track|go back)\b', self._prev_track),
            (r'\bstop\s*(music|media)?\b', self._stop_media),
            
            # System
            (r'\block\s*(screen|computer|pc)?\b', self._lock),
            (r'\b(shutdown|shut down)\b', self._shutdown),
            (r'\b(restart|reboot)\b', self._restart),
            (r'\bsleep\b', self._sleep),
            (r'\bcancel\s*(shutdown|restart)\b', self._cancel_shutdown),
            
            # System Info
            (r'\bbattery\b', self._battery),
            (r'\bcpu\b', self._cpu),
            (r'\b(memory|ram)\b', self._memory),
            (r'\b(disk|storage)\b', self._disk),
            (r'\bsystem\s*(info|status)\b', self._system_info),
            
            # Keyboard
            (r'\bscreenshot\b', self._screenshot),
            (r'\bcopy\b', self._copy),
            (r'\bpaste\b', self._paste),
            (r'\bundo\b', self._undo),
            (r'\bredo\b', self._redo),
            (r'\bselect all\b', self._select_all),
            (r'\bsave\b', self._save),
            (r'\bnew tab\b', self._new_tab),
            (r'\bclose tab\b', self._close_tab),
            (r'\b(start menu|open start)\b', self._start_menu),
            (r'\b(file explorer|explorer|my computer)\b', self._file_explorer),
            
            # New Windows shortcuts (MUST be before generic "settings" and "task view")
            (r'\bshow\s*(my\s*)?(clipboard|copied)\s*(history|items?)\b', self._clipboard_history),
            (r'\b(show|enable)\s*(voice dictation|voice to text)\s*(feature)?\b', self._voice_dictation),
            (r'\b(show\s*(run dialog|run)|click\s*(on\s*)?(windows|win)\s*(plus|\+)\s*r)\b', self._run_dialog),
            (r'\bquick\s*settings\b', self._quick_settings),
            (r'\b(show\s*)?task\s*view\b', self._task_view),
            
            # Generic settings and task (after specific shortcuts)
            (r'\b(open\s+)?settings\b', self._settings),
            (r'\btask\s*manager\b', self._task_manager),
            
            # Scrolling
            (r'\bscroll\s*(up|down)(?:\s*(\d+))?\b', self._scroll),
            (r'\bpage\s*(up|down)\b', self._page),
            (r'\b(go to|scroll to)\s*(top|bottom)\b', self._scroll_to),
            
            # Utilities
            (r'\bweather\b(?:\s+in\s+(.+))?', self._weather),
            (r'\b(wikipedia|wiki|tell me about)\s+(.+)', self._wikipedia),
            (r'\b(calculate|what is|what\'s)\s+(\d+[\d\s\+\-\*\/\.\(\)\^x×÷]+)', self._calculate),
            (r'\b(joke|tell me a joke)\b', self._joke),
            (r'\b(quote|motivate|inspiration)\b', self._quote),
            (r'\b(ip|my ip|ip address)\b', self._ip),
            
            # Notes & Reminders
            (r'\b(take|make|create)\s*(a\s*)?note\s*(.+)?', self._create_note),
            (r'\b(list|show)\s*(my\s*)?notes\b', self._list_notes),
            (r'\bremind\s*(me)?\s*(to\s+)?(.+)', self._add_reminder),
            (r'\b(list|show)\s*(my\s*)?reminders\b', self._list_reminders),
            
            # News
            (r'\b(news|headlines)\b(?:\s+(.+))?', self._news),
            (r'\b(latest|today\'s)\s*news\b', self._news),
            (r'\b(tech|technology|science|sports|business|health|world)\s*news\b', self._news),
            (r'\bnews\s*about\s+(.+)', self._search_news),
            
            # Language
            (r'\b(change|set|switch)\s*(the\s*)?(language|lang)\s*(to\s+)?(.+)?', self._change_language),
            (r'\bspeak\s+(in\s+)?(.+)', self._change_language),
            (r'\bwhat languages\b', self._change_language),
            
            # Memory & Learning
            (r'\b(my name is|call me|i am)\s+(.+)', self._remember_name),
            (r'\bwhen i say\s+.+', self._add_shortcut),
            (r'\b(create|add)\s+(a\s+)?shortcut\b', self._add_shortcut),
            (r'\b(my|show)\s*(usage\s*)?(stats|statistics)\b', self._show_stats),
            (r'\b(frequent|common)\s*commands\b', self._frequent_commands),
            
            # Assistant
            (r'\b(stop|quit|exit|goodbye|bye)\b', self._exit),
            (r'\b(help|what can you do|commands)\b', self._help),
            (r'\b(clear|empty)\s*(the\s*)?recycle\s*bin\b', self._empty_recycle),
        ]
    
    def process(self, command: str) -> CommandResult:
        """Process a command"""
        if not command:
            return CommandResult(False, "")
        
        command = command.lower().strip()
        logger.info(f"Processing: {command}")
        event_bus.emit_simple(EventType.COMMAND_RECEIVED, command)
        
        for pattern, handler in self.patterns:
            match = re.search(pattern, command, re.IGNORECASE)
            if match:
                try:
                    result = handler(command, match)
                    event_bus.emit_simple(EventType.COMMAND_EXECUTED, result.response)
                    return result
                except Exception as e:
                    logger.error(f"Command error: {e}")
                    return CommandResult(False, "Something went wrong.")
        
        # Shortcuts fallback: no dedicated pattern matched, but the utterance may
        # name one of the ~280 keyboard shortcuts. This runs AFTER the specific
        # handlers so "copy"/"lock screen" keep their dedicated behavior, and
        # only fires on executable + safe combos (denylist enforced in the skill).
        try:
            entry = self.shortcuts.match_executable(command)
            if entry:
                if self.assistant.system.keyboard.send_combo(entry["combo"]):
                    return CommandResult(True, entry["function"], "shortcut")
                return CommandResult(False, "Couldn't perform that shortcut", "shortcut")
            # Recognised but intentionally not auto-executed (unsafe / hardware).
            blocked = self.shortcuts.is_known_but_blocked(command)
            if blocked:
                return CommandResult(True, blocked, "shortcut")
        except Exception as e:
            logger.error(f"Shortcut fallback error: {e}")

        # No local pattern matched. Return unsuccessful so the assistant can
        # route this to the Gemini agent (single orchestration point lives in
        # AtlasAssistant.process_command, which has the conversation context).
        return CommandResult(False, "I'm not sure how to help with that. Say 'help' for commands.")
    
    # ============ Handlers ============
    
    def _greeting(self, cmd, match) -> CommandResult:
        greeting = self.assistant.utilities.time.get_greeting()
        return CommandResult(True, f"{greeting}! How can I help you?", "greeting")
    
    def _how_are_you(self, cmd, match) -> CommandResult:
        return CommandResult(True, "I'm doing great! How can I help?", "greeting")
    
    def _who_are_you(self, cmd, match) -> CommandResult:
        return CommandResult(True, f"I'm {ASSISTANT_NAME}, your desktop assistant!", "info")
    
    def _thanks(self, cmd, match) -> CommandResult:
        return CommandResult(True, "You're welcome!", "greeting")
    
    def _time(self, cmd, match) -> CommandResult:
        time = self.assistant.utilities.time.get_time()
        return CommandResult(True, f"It's {time}", "time")
    
    def _date(self, cmd, match) -> CommandResult:
        date = self.assistant.utilities.time.get_date()
        return CommandResult(True, f"Today is {date}", "date")
    
    def _volume_up(self, cmd, match) -> CommandResult:
        level = self.assistant.system.volume.increase()
        if level >= 0:
            return CommandResult(True, f"Volume increased to {level}%", "volume")
        return CommandResult(False, "Couldn't adjust volume", "volume")
    
    def _volume_down(self, cmd, match) -> CommandResult:
        level = self.assistant.system.volume.decrease()
        if level >= 0:
            return CommandResult(True, f"Volume decreased to {level}%", "volume")
        return CommandResult(False, "Couldn't adjust volume", "volume")
    
    def _set_volume(self, cmd, match) -> CommandResult:
        level = int(match.group(3))
        if self.assistant.system.volume.set_volume(level):
            return CommandResult(True, f"Volume set to {level}%", "volume")
        return CommandResult(False, "Couldn't set volume", "volume")
    
    def _mute(self, cmd, match) -> CommandResult:
        if self.assistant.system.volume.mute():
            return CommandResult(True, "Muted", "volume")
        return CommandResult(False, "Couldn't mute", "volume")
    
    def _unmute(self, cmd, match) -> CommandResult:
        if self.assistant.system.volume.unmute():
            return CommandResult(True, "Unmuted", "volume")
        return CommandResult(False, "Couldn't unmute", "volume")
    
    def _get_volume(self, cmd, match) -> CommandResult:
        vol = self.assistant.system.volume.get_volume()
        muted = " (muted)" if self.assistant.system.volume.is_muted() else ""
        return CommandResult(True, f"Volume is at {vol}%{muted}", "volume")
    
    def _brightness_up(self, cmd, match) -> CommandResult:
        level = self.assistant.system.brightness.increase()
        if level >= 0:
            return CommandResult(True, f"Brightness increased to {level}%", "brightness")
        return CommandResult(False, "Couldn't adjust brightness", "brightness")
    
    def _brightness_down(self, cmd, match) -> CommandResult:
        level = self.assistant.system.brightness.decrease()
        if level >= 0:
            return CommandResult(True, f"Brightness decreased to {level}%", "brightness")
        return CommandResult(False, "Couldn't adjust brightness", "brightness")
    
    def _set_brightness(self, cmd, match) -> CommandResult:
        level = int(match.group(3))
        if self.assistant.system.brightness.set_brightness(level):
            return CommandResult(True, f"Brightness set to {level}%", "brightness")
        return CommandResult(False, "Couldn't set brightness", "brightness")
    
    def _minimize(self, cmd, match) -> CommandResult:
        if self.assistant.system.window.minimize():
            return CommandResult(True, "Window minimized", "window")
        return CommandResult(False, "Couldn't minimize", "window")
    
    def _maximize(self, cmd, match) -> CommandResult:
        if self.assistant.system.window.maximize():
            return CommandResult(True, "Window maximized", "window")
        return CommandResult(False, "Couldn't maximize", "window")
    
    def _restore(self, cmd, match) -> CommandResult:
        if self.assistant.system.window.restore():
            return CommandResult(True, "Window restored", "window")
        return CommandResult(False, "Couldn't restore", "window")
    
    def _close_window(self, cmd, match) -> CommandResult:
        if self.assistant.system.window.close():
            return CommandResult(True, "Window closed", "window")
        return CommandResult(False, "Couldn't close window", "window")
    
    def _show_desktop(self, cmd, match) -> CommandResult:
        if self.assistant.system.window.minimize_all():
            return CommandResult(True, "Showing desktop", "window")
        return CommandResult(False, "Couldn't show desktop", "window")
    
    def _switch_window(self, cmd, match) -> CommandResult:
        if self.assistant.system.window.switch_window():
            return CommandResult(True, "Switching window", "window")
        return CommandResult(False, "Couldn't switch", "window")
    
    def _snap_left(self, cmd, match) -> CommandResult:
        if self.assistant.system.keyboard.snap_window_left():
            return CommandResult(True, "Snapped window to left", "window")
        return CommandResult(False, "Couldn't snap window", "window")
    
    def _snap_right(self, cmd, match) -> CommandResult:
        if self.assistant.system.keyboard.snap_window_right():
            return CommandResult(True, "Snapped window to right", "window")
        return CommandResult(False, "Couldn't snap window", "window")
    
    def _snap_up(self, cmd, match) -> CommandResult:
        if self.assistant.system.keyboard.snap_window_up():
            return CommandResult(True, "Snapped window up", "window")
        return CommandResult(False, "Couldn't snap window", "window")
    
    def _snap_down(self, cmd, match) -> CommandResult:
        if self.assistant.system.keyboard.snap_window_down():
            return CommandResult(True, "Snapped window down", "window")
        return CommandResult(False, "Couldn't snap window", "window")
    
    def _previous_desktop(self, cmd, match) -> CommandResult:
        if self.assistant.system.keyboard.previous_desktop():
            return CommandResult(True, "Moved to previous desktop", "desktop")
        return CommandResult(False, "Couldn't switch desktop", "desktop")
    
    def _next_desktop(self, cmd, match) -> CommandResult:
        if self.assistant.system.keyboard.next_desktop():
            return CommandResult(True, "Moved to next desktop", "desktop")
        return CommandResult(False, "Couldn't switch desktop", "desktop")
    
    def _create_desktop(self, cmd, match) -> CommandResult:
        if self.assistant.system.keyboard.create_desktop():
            return CommandResult(True, "Created new desktop", "desktop")
        return CommandResult(False, "Couldn't create desktop", "desktop")
    
    def _close_desktop(self, cmd, match) -> CommandResult:
        if self.assistant.system.keyboard.close_desktop():
            return CommandResult(True, "Closed this desktop", "desktop")
        return CommandResult(False, "Couldn't close desktop", "desktop")
    
    def _open_app(self, cmd, match) -> CommandResult:
        app = match.group(2).strip()
        # Always use Windows Search to open apps
        success, msg = self.assistant.launcher.open_app(app)
        return CommandResult(success, msg, "app")
    
    def _close_app(self, cmd, match) -> CommandResult:
        app = match.group(1).strip()
        if app in ['window', 'this window', 'the window']:
            return self._close_window(cmd, match)
        success, msg = self.assistant.launcher.close_app(app)
        return CommandResult(success, msg, "app")
    
    def _web_search(self, cmd, match) -> CommandResult:
        query = match.group(3).strip()
        success, msg = self.assistant.launcher.search_web(query)
        return CommandResult(success, msg, "web")
    
    def _youtube_search(self, cmd, match) -> CommandResult:
        query = match.group(2) if match.lastindex >= 2 else match.group(1)
        success, msg = self.assistant.launcher.search_youtube(query.strip())
        return CommandResult(success, msg, "web")
    
    def _youtube_play(self, cmd, match) -> CommandResult:
        query = match.group(1).strip()
        success, msg = self.assistant.launcher.play_youtube(query)
        return CommandResult(success, msg, "web")
    
    def _play_pause(self, cmd, match) -> CommandResult:
        if self.assistant.system.media.play_pause():
            return CommandResult(True, "Toggling playback", "media")
        return CommandResult(False, "Couldn't control media", "media")
    
    def _next_track(self, cmd, match) -> CommandResult:
        if self.assistant.system.media.next_track():
            return CommandResult(True, "Next track", "media")
        return CommandResult(False, "Couldn't skip", "media")
    
    def _prev_track(self, cmd, match) -> CommandResult:
        if self.assistant.system.media.previous_track():
            return CommandResult(True, "Previous track", "media")
        return CommandResult(False, "Couldn't go back", "media")
    
    def _stop_media(self, cmd, match) -> CommandResult:
        if self.assistant.system.media.stop():
            return CommandResult(True, "Media stopped", "media")
        return CommandResult(False, "Couldn't stop", "media")
    
    def _lock(self, cmd, match) -> CommandResult:
        if self.assistant.system.system.lock_screen():
            return CommandResult(True, "Locking screen", "system")
        return CommandResult(False, "Couldn't lock", "system")
    
    def _shutdown(self, cmd, match) -> CommandResult:
        if self.assistant.system.system.shutdown(60):
            return CommandResult(True, "Shutting down in 60 seconds. Say 'cancel shutdown' to stop.", "system")
        return CommandResult(False, "Couldn't initiate shutdown", "system")
    
    def _restart(self, cmd, match) -> CommandResult:
        if self.assistant.system.system.restart(60):
            return CommandResult(True, "Restarting in 60 seconds. Say 'cancel shutdown' to stop.", "system")
        return CommandResult(False, "Couldn't initiate restart", "system")
    
    def _sleep(self, cmd, match) -> CommandResult:
        self.assistant.system.system.sleep()
        return CommandResult(True, "Going to sleep", "system")
    
    def _cancel_shutdown(self, cmd, match) -> CommandResult:
        if self.assistant.system.system.cancel_shutdown():
            return CommandResult(True, "Shutdown cancelled", "system")
        return CommandResult(False, "No shutdown to cancel", "system")
    
    def _battery(self, cmd, match) -> CommandResult:
        status = self.assistant.system.system.get_battery()
        if status:
            plugged = "plugged in" if status['plugged'] else "not plugged in"
            return CommandResult(True, f"Battery at {status['percent']}%, {plugged}", "info")
        return CommandResult(False, "Battery info unavailable", "info")
    
    def _cpu(self, cmd, match) -> CommandResult:
        usage = self.assistant.system.system.get_cpu_usage()
        return CommandResult(True, f"CPU usage: {usage}%", "info")
    
    def _memory(self, cmd, match) -> CommandResult:
        mem = self.assistant.system.system.get_memory()
        if mem:
            return CommandResult(True, f"Memory: {mem['percent']}% used ({mem['used_gb']}GB of {mem['total_gb']}GB)", "info")
        return CommandResult(False, "Memory info unavailable", "info")
    
    def _disk(self, cmd, match) -> CommandResult:
        disk = self.assistant.system.system.get_disk()
        if disk:
            return CommandResult(True, f"Disk: {disk['percent']}% used, {disk['free_gb']}GB free", "info")
        return CommandResult(False, "Disk info unavailable", "info")
    
    def _system_info(self, cmd, match) -> CommandResult:
        cpu = self.assistant.system.system.get_cpu_usage()
        mem = self.assistant.system.system.get_memory()
        parts = [f"CPU: {cpu}%"]
        if mem:
            parts.append(f"Memory: {mem['percent']}%")
        battery = self.assistant.system.system.get_battery()
        if battery:
            parts.append(f"Battery: {battery['percent']}%")
        return CommandResult(True, "System status: " + ", ".join(parts), "info")
    
    def _screenshot(self, cmd, match) -> CommandResult:
        if self.assistant.system.keyboard.screenshot():
            return CommandResult(True, "Opening screenshot tool", "keyboard")
        return CommandResult(False, "Couldn't take screenshot", "keyboard")
    
    def _copy(self, cmd, match) -> CommandResult:
        self.assistant.system.keyboard.copy()
        return CommandResult(True, "Copied", "keyboard")
    
    def _paste(self, cmd, match) -> CommandResult:
        self.assistant.system.keyboard.paste()
        return CommandResult(True, "Pasted", "keyboard")
    
    def _undo(self, cmd, match) -> CommandResult:
        self.assistant.system.keyboard.undo()
        return CommandResult(True, "Undone", "keyboard")
    
    def _redo(self, cmd, match) -> CommandResult:
        self.assistant.system.keyboard.redo()
        return CommandResult(True, "Redone", "keyboard")
    
    def _select_all(self, cmd, match) -> CommandResult:
        self.assistant.system.keyboard.select_all()
        return CommandResult(True, "Selected all", "keyboard")
    
    def _save(self, cmd, match) -> CommandResult:
        self.assistant.system.keyboard.save()
        return CommandResult(True, "Saved", "keyboard")
    
    def _new_tab(self, cmd, match) -> CommandResult:
        self.assistant.system.keyboard.new_tab()
        return CommandResult(True, "New tab opened", "keyboard")
    
    def _close_tab(self, cmd, match) -> CommandResult:
        self.assistant.system.keyboard.close_tab()
        return CommandResult(True, "Tab closed", "keyboard")
    
    def _start_menu(self, cmd, match) -> CommandResult:
        self.assistant.system.keyboard.start_menu()
        return CommandResult(True, "Opening start menu", "keyboard")
    
    def _file_explorer(self, cmd, match) -> CommandResult:
        self.assistant.system.keyboard.file_explorer()
        return CommandResult(True, "Opening file explorer", "keyboard")
    
    def _settings(self, cmd, match) -> CommandResult:
        self.assistant.system.keyboard.settings()
        return CommandResult(True, "Opening settings", "keyboard")
    
    def _task_manager(self, cmd, match) -> CommandResult:
        self.assistant.system.keyboard.task_manager()
        return CommandResult(True, "Opening Task Manager", "keyboard")
    
    def _clipboard_history(self, cmd, match) -> CommandResult:
        """Show clipboard history (Win+V)"""
        self.assistant.system.keyboard.clipboard_history()
        return CommandResult(True, "Showing clipboard history", "keyboard")
    
    def _voice_dictation(self, cmd, match) -> CommandResult:
        """Open voice dictation (Win+H)"""
        self.assistant.system.keyboard.voice_dictation()
        return CommandResult(True, "Opening Voice Dictation", "keyboard")
    
    def _run_dialog(self, cmd, match) -> CommandResult:
        """Open run dialog (Win+R)"""
        self.assistant.system.keyboard.run_dialog()
        return CommandResult(True, "Opening Run Dialog", "keyboard")
    
    def _quick_settings(self, cmd, match) -> CommandResult:
        """Open quick settings (Win+A)"""
        self.assistant.system.keyboard.quick_settings()
        return CommandResult(True, "Opening Quick Settings", "keyboard")
    
    def _task_view(self, cmd, match) -> CommandResult:
        """Open task view (Win+Tab)"""
        self.assistant.system.keyboard.task_view()
        return CommandResult(True, "Opening Task View", "keyboard")
    
    def _scroll(self, cmd, match) -> CommandResult:
        """Handle scroll up/down commands"""
        direction = match.group(1).lower()
        amount = int(match.group(2)) if match.group(2) else 1  # Default to 1 press
        
        if direction == 'up':
            self.assistant.system.keyboard.scroll_up(amount)
            return CommandResult(True, f"Scrolling up", "scroll")
        else:
            self.assistant.system.keyboard.scroll_down(amount)
            return CommandResult(True, f"Scrolling down", "scroll")
    
    def _page(self, cmd, match) -> CommandResult:
        """Handle page up/down commands"""
        direction = match.group(1).lower()
        
        if direction == 'up':
            self.assistant.system.keyboard.page_up()
            return CommandResult(True, "Page up", "scroll")
        else:
            self.assistant.system.keyboard.page_down()
            return CommandResult(True, "Page down", "scroll")
    
    def _scroll_to(self, cmd, match) -> CommandResult:
        """Handle scroll to top/bottom commands"""
        position = match.group(2).lower()
        
        if position == 'top':
            self.assistant.system.keyboard.scroll_to_top()
            return CommandResult(True, "Scrolled to top", "scroll")
        else:
            self.assistant.system.keyboard.scroll_to_bottom()
            return CommandResult(True, "Scrolled to bottom", "scroll")
    
    def _weather(self, cmd, match) -> CommandResult:
        city = match.group(1).strip() if match.group(1) else "auto"
        data = self.assistant.utilities.weather.get_weather(city)
        msg = self.assistant.utilities.weather.format_weather(data)
        return CommandResult(data.get('success', False), msg, "weather")
    
    def _wikipedia(self, cmd, match) -> CommandResult:
        query = match.group(2).strip()
        result = self.assistant.utilities.wikipedia.search(query)
        return CommandResult(True, result, "wikipedia")
    
    def _calculate(self, cmd, match) -> CommandResult:
        expr = match.group(2).strip()
        success, result = self.assistant.utilities.math.calculate(expr)
        if success:
            return CommandResult(True, f"The answer is {result}", "math")
        return CommandResult(False, result, "math")
    
    def _joke(self, cmd, match) -> CommandResult:
        joke = self.assistant.utilities.fun.get_joke()
        return CommandResult(True, joke, "fun")
    
    def _quote(self, cmd, match) -> CommandResult:
        quote = self.assistant.utilities.fun.get_quote()
        return CommandResult(True, quote, "fun")
    
    def _ip(self, cmd, match) -> CommandResult:
        ip = self.assistant.utilities.ip.get_public_ip()
        return CommandResult(True, f"Your IP is {ip}", "info")
    
    def _create_note(self, cmd, match) -> CommandResult:
        content = match.group(3)
        if content:
            success, msg = self.assistant.utilities.notes.create_note(content.strip())
            return CommandResult(success, msg, "note")
        return CommandResult(False, "What should I note down?", "note")
    
    def _list_notes(self, cmd, match) -> CommandResult:
        notes = self.assistant.utilities.notes.list_notes()
        if notes:
            return CommandResult(True, f"You have {len(notes)} notes: " + ", ".join(notes[:5]), "note")
        return CommandResult(True, "No notes yet", "note")
    
    def _add_reminder(self, cmd, match) -> CommandResult:
        text = match.group(3)
        if text:
            success, msg = self.assistant.utilities.reminders.add(text.strip())
            return CommandResult(success, msg, "reminder")
        return CommandResult(False, "What should I remind you about?", "reminder")
    
    def _list_reminders(self, cmd, match) -> CommandResult:
        reminders = self.assistant.utilities.reminders.list_all()
        if reminders:
            texts = [r['text'] for r in reminders[:5]]
            return CommandResult(True, "Reminders: " + "; ".join(texts), "reminder")
        return CommandResult(True, "No reminders", "reminder")
    
    # ============ News ============
    
    def _news(self, cmd, match) -> CommandResult:
        category = match.group(1) if match.groups() else 'general'
        if not category:
            category = 'general'
        
        # Check for category keywords
        if 'tech' in cmd:
            category = 'technology'
        elif 'sport' in cmd:
            category = 'sports'
        elif 'business' in cmd or 'finance' in cmd:
            category = 'business'
        elif 'science' in cmd:
            category = 'science'
        elif 'health' in cmd:
            category = 'health'
        elif 'world' in cmd or 'international' in cmd:
            category = 'world'
        
        if hasattr(self.assistant, 'news'):
            summary = self.assistant.news.get_news_summary(category)
            return CommandResult(True, summary, "news")
        return CommandResult(False, "News service not available", "news")
    
    def _search_news(self, cmd, match) -> CommandResult:
        query = match.group(1) if match.groups() else None
        if query and hasattr(self.assistant, 'news'):
            results = self.assistant.news.search_news(query, 5)
            if results:
                headlines = [r['title'] for r in results[:5]]
                return CommandResult(True, f"News about {query}: " + "; ".join(headlines), "news")
            return CommandResult(False, f"No news found for {query}", "news")
        return CommandResult(False, "What news topic?", "news")
    
    # ============ Language ============
    
    def _change_language(self, cmd, match) -> CommandResult:
        lang_match = re.search(r'\b(english|hindi|spanish|french|german|en|hi|es|fr|de)\b', cmd, re.IGNORECASE)
        lang = lang_match.group(1).lower() if lang_match else None

        if lang and hasattr(self.assistant, 'language'):
            # Map common language names to codes
            lang_map = {
                'english': 'en', 'hindi': 'hi', 'spanish': 'es',
                'french': 'fr', 'german': 'de',
            }
            lang_code = lang_map.get(lang, lang)

            if hasattr(self.assistant, 'set_language') and self.assistant.set_language(lang_code):
                name = self.assistant.language.get_language().name
                greeting = self.assistant.language.get_greeting()
                return CommandResult(True, f"Language changed to {name}. {greeting}!", "settings")

            return CommandResult(False, f"Language '{lang}' not supported", "settings")
        
        # List available languages
        if hasattr(self.assistant, 'language'):
            langs = self.assistant.language.get_available_languages()
            return CommandResult(True, f"Available languages: {', '.join(langs.values())}", "settings")
        return CommandResult(False, "Language service not available", "settings")
    
    # ============ Memory/Learning ============
    
    def _remember_name(self, cmd, match) -> CommandResult:
        # group(1) = "my name is" / "call me" / "i am"
        # group(2) = the actual name
        name = match.group(2) if match.lastindex >= 2 else None
        if name and hasattr(self.assistant, 'memory'):
            name = name.strip()
            self.assistant.memory.set_user_name(name)
            return CommandResult(True, f"Nice to meet you, {name}! I'll remember your name.", "memory")
        return CommandResult(False, "What should I call you?", "memory")
    
    def _add_shortcut(self, cmd, match) -> CommandResult:
        # Extract shortcut and command
        shortcut_match = re.search(r'when i say ["\']?(.+?)["\']?\s*(?:then|,)?\s*(?:do|run|execute)?\s*["\']?(.+)["\']?', cmd, re.IGNORECASE)
        if shortcut_match and hasattr(self.assistant, 'memory'):
            shortcut = shortcut_match.group(1).strip()
            full_cmd = shortcut_match.group(2).strip()
            self.assistant.memory.add_shortcut(shortcut, full_cmd)
            return CommandResult(True, f"Got it! When you say '{shortcut}', I'll do '{full_cmd}'", "memory")
        return CommandResult(False, "Say: when I say 'shortcut' then do 'command'", "memory")
    
    def _show_stats(self, cmd, match) -> CommandResult:
        if hasattr(self.assistant, 'memory'):
            stats = self.assistant.memory.get_stats()
            return CommandResult(True, 
                f"Total commands: {stats.get('total_commands', 0)}, "
                f"Sessions: {stats.get('session_count', 0)}",
                "stats")
        return CommandResult(False, "Stats not available", "stats")
    
    def _frequent_commands(self, cmd, match) -> CommandResult:
        if hasattr(self.assistant, 'memory'):
            cmds = self.assistant.memory.get_frequent_commands(5)
            if cmds:
                return CommandResult(True, f"Your frequent commands: {', '.join(cmds)}", "stats")
        return CommandResult(True, "No command history yet", "stats")
    
    def _exit(self, cmd, match) -> CommandResult:
        self.assistant.stop()
        return CommandResult(True, "Goodbye!", "exit")
    
    def _help(self, cmd, match) -> CommandResult:
        return CommandResult(True, (
            "I can help with: "
            "Volume (increase, decrease, mute), "
            "Brightness, "
            "Windows (minimize, maximize, snap), "
            "Apps (open Chrome, close Notepad), "
            "Web (search Google, play YouTube), "
            "Media (play, pause, next), "
            "System (lock, shutdown, battery), "
            "News (tell me the news, tech news), "
            "Language (change language to Hindi), "
            "And more! Just ask naturally."
        ), "help")
    
    def _empty_recycle(self, cmd, match) -> CommandResult:
        if self.assistant.system.system.empty_recycle_bin():
            return CommandResult(True, "Recycle bin emptied", "system")
        return CommandResult(False, "Couldn't empty recycle bin", "system")

    def _shortcut_question(self, cmd, match) -> CommandResult:
        """Answer 'what's the shortcut for X' from the shortcuts dataset."""
        answer = self.shortcuts.find_for_question(cmd)
        if answer:
            return CommandResult(True, answer, "shortcut_info")
        return CommandResult(False, "I don't know that shortcut. Try naming the action.", "shortcut_info")
