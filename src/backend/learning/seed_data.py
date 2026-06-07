"""
Seed training data for the local learning intent classifier.

SEED_PHRASES maps example phrasings -> intent label. The labels are chosen so
each one has a known *canonical phrase* (INTENT_TO_CANONICAL) that the existing
regex CommandProcessor already understands. That lets the classifier add only
*recognition* — execution is replayed through CommandProcessor, so we never
duplicate the ~90 command handlers.

Includes Windows keyboard shortcuts (copy/paste/alt-tab/win+e/...) which map to
existing CommandProcessor handlers (_copy, _paste, _file_explorer, ...).

Argument-bearing intents (open_app, web_search, set_volume, ...) are deliberately
NOT given a canonical phrase (value None): the classifier can recognise the
intent, but execution still needs the existing regex handler to extract the
argument, so those fall through to the regex/Gemini path.
"""

# label -> phrase fed back into CommandProcessor.process(). None = needs an
# argument we can't reconstruct, so don't replay (fall through instead).
INTENT_TO_CANONICAL = {
    # Volume
    "volume_up": "increase volume",
    "volume_down": "decrease volume",
    "mute": "mute",
    "unmute": "unmute",
    "get_volume": "what is the volume",
    "set_volume": None,            # needs a number
    # Brightness
    "brightness_up": "increase brightness",
    "brightness_down": "decrease brightness",
    "set_brightness": None,        # needs a number
    # Windows
    "minimize_window": "minimize window",
    "maximize_window": "maximize window",
    "restore_window": "restore window",
    "close_window": "close window",
    "show_desktop": "show desktop",
    "switch_window": "switch window",
    # Media
    "media_play": "play",
    "media_next": "next track",
    "media_previous": "previous track",
    "media_stop": "stop media",
    # System
    "lock": "lock screen",
    "sleep": "sleep",
    "shutdown": "shutdown",
    "restart": "restart",
    # System info
    "battery": "battery",
    "cpu": "cpu",
    "memory": "memory",
    "disk": "disk",
    "system_info": "system info",
    # Keyboard / Windows shortcuts
    "screenshot": "screenshot",
    "copy": "copy",
    "paste": "paste",
    "undo": "undo",
    "redo": "redo",
    "select_all": "select all",
    "save": "save",
    "new_tab": "new tab",
    "close_tab": "close tab",
    "start_menu": "start menu",
    "file_explorer": "file explorer",
    "settings": "open settings",
    "task_manager": "task manager",
    "clipboard_history": "show clipboard history",
    "voice_dictation": "show voice dictation",
    "task_view": "task view",
    # Utilities (no-arg)
    "time": "what time is it",
    "date": "what is the date",
    "joke": "tell me a joke",
    "quote": "tell me a quote",
    "ip": "my ip address",
    # Utilities (arg-bearing) -> fall through to regex/Gemini for the argument
    "open_app": None,
    "close_app": None,
    "web_search": None,
    "weather": None,
    "wikipedia": None,
    "news": None,
    "create_note": None,
    "list_notes": "show my notes",
    "list_reminders": "show my reminders",
    # Conversation
    "greeting": "hello",
    "help": "help",
}


SEED_PHRASES = {
    # ---- Volume ----
    "volume_up": [
        "increase volume", "raise the volume", "turn up the volume", "louder",
        "volume up", "make it louder", "crank up the volume", "boost the sound",
        "pump up the volume", "higher volume",
    ],
    "volume_down": [
        "decrease volume", "lower the volume", "turn down the volume", "quieter",
        "volume down", "make it quieter", "reduce the volume", "softer",
        "turn the sound down", "lower sound",
    ],
    "mute": ["mute", "mute the sound", "silence", "mute audio", "turn off sound"],
    "unmute": ["unmute", "unmute the sound", "turn the sound back on", "unsilence"],
    "get_volume": ["what is the volume", "current volume", "check volume", "how loud is it"],
    "set_volume": [
        "set volume to 50", "set the volume to 30", "volume to 70",
        "put volume at 20", "change volume to 80",
    ],
    # ---- Brightness ----
    "brightness_up": [
        "increase brightness", "raise brightness", "turn up brightness", "brighter",
        "brightness up", "make the screen brighter", "boost brightness",
    ],
    "brightness_down": [
        "decrease brightness", "lower brightness", "turn down brightness", "dimmer",
        "brightness down", "make the screen dimmer", "dim the screen", "darker screen",
    ],
    "set_brightness": ["set brightness to 50", "brightness to 70", "set the brightness to 30"],
    # ---- Windows ----
    "minimize_window": ["minimize window", "minimize this window", "minimize", "hide the window"],
    "maximize_window": ["maximize window", "maximize this window", "maximize", "full screen the window"],
    "restore_window": ["restore window", "restore this window", "restore the window"],
    "close_window": ["close window", "close this window", "close the current window"],
    "show_desktop": ["show desktop", "minimize all windows", "go to desktop"],
    "switch_window": ["switch window", "next window", "alt tab", "switch to another window"],
    # ---- Media ----
    "media_play": ["play", "pause", "play pause", "resume", "play the music", "toggle playback"],
    "media_next": ["next track", "next song", "skip", "skip this song", "play next"],
    "media_previous": ["previous track", "previous song", "go back a song", "last track"],
    "media_stop": ["stop media", "stop the music", "stop playing"],
    # ---- System ----
    "lock": ["lock screen", "lock the computer", "lock my pc", "lock the system"],
    "sleep": ["sleep", "go to sleep", "put the computer to sleep", "sleep mode"],
    "shutdown": ["shutdown", "shut down the computer", "power off", "turn off the pc"],
    "restart": ["restart", "reboot", "restart the computer", "reboot the system"],
    # ---- System info ----
    "battery": ["battery", "battery status", "how much battery", "battery level"],
    "cpu": ["cpu", "cpu usage", "how much cpu", "processor usage"],
    "memory": ["memory", "ram usage", "how much memory", "memory usage"],
    "disk": ["disk", "disk space", "storage", "how much storage is left"],
    "system_info": ["system info", "system status", "show system stats"],
    # ---- Keyboard / Windows shortcuts ----
    "screenshot": ["screenshot", "take a screenshot", "capture the screen", "grab a screenshot"],
    "copy": ["copy", "copy this", "copy that"],
    "paste": ["paste", "paste this", "paste it here"],
    "undo": ["undo", "undo that", "undo the last action"],
    "redo": ["redo", "redo that", "redo the last action"],
    "select_all": ["select all", "select everything", "highlight all"],
    "save": ["save", "save this", "save the file"],
    "new_tab": ["new tab", "open a new tab"],
    "close_tab": ["close tab", "close this tab"],
    "start_menu": ["start menu", "open start menu", "open start"],
    "file_explorer": ["file explorer", "open file explorer", "open my computer", "open explorer"],
    "settings": ["open settings", "settings", "open windows settings"],
    "task_manager": ["task manager", "open task manager"],
    "clipboard_history": ["show clipboard history", "clipboard history", "show copied items"],
    "voice_dictation": ["show voice dictation", "voice to text", "enable voice dictation"],
    "task_view": ["task view", "show task view", "open task view"],
    # ---- Utilities (no-arg) ----
    "time": ["what time is it", "current time", "tell me the time", "what's the time"],
    "date": ["what is the date", "today's date", "what day is it", "what's the date"],
    "joke": ["tell me a joke", "joke", "make me laugh", "say something funny"],
    "quote": ["tell me a quote", "quote", "motivate me", "give me an inspiration"],
    "ip": ["my ip address", "what is my ip", "ip address", "show my ip"],
    # ---- Utilities (arg-bearing) ----
    "open_app": [
        "open chrome", "launch notepad", "start calculator", "open spotify",
        "run vscode", "fire up chrome", "open the calculator", "launch word",
    ],
    "close_app": ["close chrome", "quit spotify", "close notepad", "kill discord"],
    "web_search": [
        "search for python tutorials", "google the weather", "look up the news",
        "search how to cook pasta", "find images of cats",
    ],
    "weather": ["weather in london", "what's the weather", "weather forecast", "is it going to rain"],
    "wikipedia": ["who is albert einstein", "tell me about the moon", "wikipedia python", "what is gravity"],
    "news": ["news", "tell me the news", "latest headlines", "tech news", "sports news"],
    "create_note": ["take a note", "make a note", "write this down", "note this down"],
    "list_notes": ["show my notes", "list my notes", "read my notes"],
    "list_reminders": ["show my reminders", "list reminders", "what are my reminders"],
    # ---- Conversation ----
    "greeting": ["hello", "hi", "hey", "good morning", "good evening", "hey atlas"],
    "help": ["help", "what can you do", "show commands", "how do i use this"],
}
