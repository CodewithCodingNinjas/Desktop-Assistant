"""
Configuration settings for Atlas Desktop Assistant
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Base Paths
BASE_DIR = Path(__file__).parent.parent.parent
ASSETS_DIR = BASE_DIR / "assets"
ICONS_DIR = ASSETS_DIR / "icons"
SOUNDS_DIR = ASSETS_DIR / "sounds"

# Application Info
APP_NAME = "Atlas"
APP_VERSION = "2.0.0"
APP_AUTHOR = "Desktop Assistant"

# Assistant Settings
ASSISTANT_NAME = "Atlas"
WAKE_WORD = "hey atlas"
USER_NAME = "User"

# Gemini Settings
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
# Gemini exposes an OpenAI-compatible endpoint, so the existing OpenAI client works as-is.
GEMINI_BASE_URL = os.getenv(
    "GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/"
)


def _parse_gemini_keys() -> list:
    """Collect Gemini API keys from GEMINI_API_KEYS (comma-separated) and the
    single GEMINI_API_KEY, de-duplicated and order-preserving. Each key from a
    *different* Google project has its own 5 RPM free-tier quota, so rotating
    across them raises effective throughput."""
    raw = os.getenv("GEMINI_API_KEYS", "")
    keys = [k.strip() for k in raw.split(",") if k.strip()]
    if GEMINI_API_KEY and GEMINI_API_KEY not in keys:
        keys.insert(0, GEMINI_API_KEY)
    # de-dupe, preserve order
    seen, unique = set(), []
    for k in keys:
        if k not in seen:
            seen.add(k)
            unique.append(k)
    return unique


GEMINI_API_KEYS = _parse_gemini_keys()

# AgentRouter Settings (LLM Agent)
AGENTROUTER_API_KEY = os.getenv("AGENTROUTER_API_KEY", "")
AGENTROUTER_BASE_URL = os.getenv("AGENTROUTER_BASE_URL", "https://agentrouter.org/v1")
AGENTROUTER_MODEL = os.getenv("AGENTROUTER_MODEL", "deepseek-v4-pro")

# Offline / Air-gapped LLM (local OpenAI-compatible server, e.g. Ollama, llama.cpp,
# vLLM, LM Studio). When set, this is preferred over the cloud providers so the
# "intelligent" tier keeps working with NO data leaving the machine — the posture
# a defence deployment requires. Example for Ollama:
#   LOCAL_LLM_BASE_URL=http://localhost:11434/v1
#   LOCAL_LLM_MODEL=qwen2.5:7b-instruct
LOCAL_LLM_BASE_URL = os.getenv("LOCAL_LLM_BASE_URL", "")
LOCAL_LLM_MODEL = os.getenv("LOCAL_LLM_MODEL", "")
# "auto"  -> prefer local if configured, else cloud (default)
# "local" -> local only; never call the cloud (hard air-gap)
# "cloud" -> cloud only; ignore any local server
LLM_PROVIDER_MODE = os.getenv("LLM_PROVIDER_MODE", "auto").lower()

# Safety: destructive actions (shutdown / restart / empty recycle bin) require an
# explicit spoken confirmation before they run. Set REQUIRE_CONFIRMATION=0 in the
# environment only for trusted, attended demos.
REQUIRE_CONFIRMATION = os.getenv("REQUIRE_CONFIRMATION", "1") not in ("0", "false", "False", "")
CONFIRMATION_TTL_SECONDS = int(os.getenv("CONFIRMATION_TTL_SECONDS", "30"))

# Speech Recognition Settings
SPEECH_RECOGNITION_TIMEOUT = 5
SPEECH_RECOGNITION_PHRASE_LIMIT = 10
MICROPHONE_INDEX = None

# Text-to-Speech Settings
TTS_RATE = 175
TTS_VOLUME = 1.0
TTS_VOICE_INDEX = 0

# System Control Settings
VOLUME_STEP = 10
BRIGHTNESS_STEP = 10

# On-device intent classifier (Tier-2) feature analyzer.
#   "word" -> TF-IDF word (1,2)-grams  (default; reproduces the shipped model)
#   "char" -> TF-IDF char_wb (3,5)-grams (eval/benchmark.py: +5pt LOO accuracy,
#             more robust to ASR typos; ~2.5x slower retrain). Switching analyzers
#             requires a one-time retrain (delete the persisted model.joblib).
INTENT_ANALYZER = os.getenv("INTENT_ANALYZER", "word").lower()

# UI Settings
WINDOW_WIDTH = 800
WINDOW_HEIGHT = 600
MIN_WIDTH = 600
MIN_HEIGHT = 450

# Theme Colors
COLORS = {
    "primary": "#6366f1",       # Indigo
    "primary_hover": "#4f46e5",
    "secondary": "#22d3ee",     # Cyan
    "success": "#22c55e",       # Green
    "warning": "#f59e0b",       # Amber
    "danger": "#ef4444",        # Red
    "dark": "#1e1e2e",          # Dark background
    "darker": "#181825",        # Darker background
    "card": "#313244",          # Card background
    "text": "#cdd6f4",          # Light text
    "text_secondary": "#a6adc8", # Secondary text
    "border": "#45475a",        # Border color
}

# Application Paths (customize for your system)
APPLICATIONS = {
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "firefox": r"C:\Program Files\Mozilla Firefox\firefox.exe",
    "edge": r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "word": r"C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE",
    "excel": r"C:\Program Files\Microsoft Office\root\Office16\EXCEL.EXE",
    "powerpoint": r"C:\Program Files\Microsoft Office\root\Office16\POWERPNT.EXE",
    "file explorer": "explorer.exe",
    "explorer": "explorer.exe",
    "command prompt": "cmd.exe",
    "cmd": "cmd.exe",
    "terminal": "wt.exe",
    "powershell": "powershell.exe",
    "spotify": r"C:\Users\%USERNAME%\AppData\Roaming\Spotify\Spotify.exe",
    "vlc": r"C:\Program Files\VideoLAN\VLC\vlc.exe",
    "vscode": r"C:\Users\%USERNAME%\AppData\Local\Programs\Microsoft VS Code\Code.exe",
    "visual studio code": r"C:\Users\%USERNAME%\AppData\Local\Programs\Microsoft VS Code\Code.exe",
    "task manager": "taskmgr.exe",
    "control panel": "control.exe",
    "settings": "ms-settings:",
    "paint": "mspaint.exe",
    "snipping tool": "snippingtool.exe",
}

# Website shortcuts
WEBSITES = {
    "google": "https://www.google.com",
    "youtube": "https://www.youtube.com",
    "gmail": "https://mail.google.com",
    "github": "https://www.github.com",
    "twitter": "https://www.twitter.com",
    "facebook": "https://www.facebook.com",
    "instagram": "https://www.instagram.com",
    "linkedin": "https://www.linkedin.com",
    "reddit": "https://www.reddit.com",
    "amazon": "https://www.amazon.com",
    "netflix": "https://www.netflix.com",
    "whatsapp": "https://web.whatsapp.com",
}

# Hotkeys
GLOBAL_HOTKEY = "ctrl+shift+a"  # Activate assistant
PUSH_TO_TALK_KEY = "ctrl+space"  # Push to talk
