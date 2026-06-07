# Atlas Desktop Assistant — Complete Usage Guide

**Atlas** is a voice-controlled desktop assistant for Windows that lets you control your PC with natural voice commands. It supports bilingual Hindi + English input, has a futuristic JARVIS-style fullscreen UI, and an optional LLM-powered AI brain (Gemini / AgentRouter).

---

## Table of Contents

1. [Quick Start](#1-quick-start)
2. [User Interface](#2-user-interface)
3. [Interaction Modes](#3-interaction-modes)
4. [Voice Commands Reference](#4-voice-commands-reference)
5. [Text Commands](#5-text-commands)
6. [Wake Word System](#6-wake-word-system)
7. [Language & Bilingual Use](#7-language--bilingual-use)
8. [LLM / AI Agent](#8-llm--ai-agent)
9. [System Tray](#9-system-tray)
10. [Keyboard Shortcuts](#10-keyboard-shortcuts)
11. [Memory & Personalization](#11-memory--personalization)
12. [Configuration](#12-configuration)
13. [Building an .exe](#13-building-an-exe)
14. [Troubleshooting](#14-troubleshooting)
15. [Architecture Overview](#15-architecture-overview)

---

## 1. Quick Start

### Prerequisites
- **Windows 10 or 11**
- **Python 3.10+**
- A working **microphone**

### Installation

```bash
# 1. Install Python dependencies
pip install -r requirements.txt

# 2. Create your environment file
copy .env.example .env

# 3. (Optional) Add your Gemini API key in .env
#    GEMINI_API_KEY=your_actual_key_here
#    GEMINI_MODEL=gemini-2.5-flash

# 4. Run the assistant
python main.py
```

> **Note:** Core voice/system commands work without any API key. The Gemini/AgentRouter key only enables the LLM-powered conversational fallback.

### If PyAudio fails to install

```bash
pip install pyaudio --only-binary :all:
```

---

## 2. User Interface

Atlas ships with two UI modes, set in [`main.py`](main.py:18):

```python
UI_MODE = 'jarvis'   # Futuristic fullscreen HUD (default)
# UI_MODE = 'classic'  # Traditional windowed chat interface
```

### Jarvis Mode (default)

- **Fullscreen** dark background with animated cyan/orange HUD rings.
- **Center ring** pulses and rotates. The center symbol is `◎` (idle) or `◉` (listening).
- **Status indicator** above the rings shows: `STANDBY`, `LISTENING`, `PROCESSING`, or `ONLINE`.
- **Response text** below the rings shows what Atlas heard and its replies.
- **Live clock** and date displayed below.
- **System stats** (CPU %, RAM %) in the bottom corners.
- **Instructions bar** at the very bottom reminds you of controls.

### Classic Mode

A traditional windowed chat interface with message bubbles, a text input box, and a voice toggle button. (See [src/frontend/views/main_window.py](src/frontend/views/main_window.py).)

---

## 3. Interaction Modes

### Continuous Listening (ON by default)

In Jarvis mode, continuous listening is **on**. Atlas constantly listens in the background and waits for the wake word. You **must** say the wake word before each command.

- Press **C** to toggle continuous listening on/off.
- When OFF, press **SPACE** to manually trigger listening once.

### Push-to-Talk

Press `Ctrl+Space` globally (even when Atlas is minimized to tray) to trigger a single listen.

### Text Input

Press **Enter** (or start typing any letter except `C`) to reveal the text command entry bar at the bottom. Type your command and press Enter to execute it.

---

## 4. Voice Commands Reference

All commands can be spoken naturally. The examples below show common phrasings.

### 🔊 Volume

| Command | Action |
|---|---|
| "Increase volume" / "Volume up" | Raises volume by 10% |
| "Decrease volume" / "Volume down" | Lowers volume by 10% |
| "Set volume to 50" | Sets exact volume level |
| "Mute" | Mutes system audio |
| "Unmute" | Unmutes system audio |
| "What is the current volume?" | Reports current volume & mute status |

### ☀️ Brightness

| Command | Action |
|---|---|
| "Increase brightness" / "Brightness up" | Raises brightness by 10% |
| "Decrease brightness" / "Brightness down" | Lowers brightness by 10% |
| "Set brightness to 70" | Sets exact brightness level |

### 🖥️ Window Management

| Command | Action |
|---|---|
| "Minimize window" | Minimizes active window |
| "Maximize window" | Maximizes active window |
| "Restore window" | Restores window size |
| "Close window" | Closes active window |
| "Show desktop" / "Minimize all" | Minimizes all windows |
| "Switch window" / "Next window" | Alt+Tab |
| "Snap window left" / "Set window to left" | Win+Left |
| "Snap window right" / "Set window to right" | Win+Right |
| "Snap window up" / "Set window to top" | Win+Up |
| "Snap window down" / "Set window to bottom" | Win+Down |

### 🗂️ Virtual Desktops

| Command | Action |
|---|---|
| "Create new desktop" | Creates a new virtual desktop |
| "Move to previous desktop" / "Move to left desktop" | Switches to previous desktop |
| "Move to next desktop" / "Move to right desktop" | Switches to next desktop |
| "Close current desktop" | Closes current virtual desktop |

### 📱 Applications

| Command | Action |
|---|---|
| "Open Chrome" / "Open Notepad" / "Open Calculator" | Opens an application via Windows Search |
| "Close Chrome" / "Close WhatsApp" | Closes a running application |

Supported apps include: Notepad, Calculator, Chrome, Firefox, Edge, Word, Excel, PowerPoint, File Explorer, CMD, Terminal, PowerShell, Spotify, VLC, VS Code, Task Manager, Control Panel, Settings, Paint, Snipping Tool.

### 🌐 Web & Search

| Command | Action |
|---|---|
| "Search for Python tutorials" / "Search Google for weather" | Web search |
| "Search on YouTube music" / "YouTube lofi beats" | YouTube search |
| "Play despacito on YouTube" | Plays a YouTube video |
| "Open Google" / "Open YouTube" / "Open GitHub" | Opens website |

### ⏯️ Media Control

| Command | Action |
|---|---|
| "Play" / "Pause" / "Play pause" | Toggle play/pause |
| "Next track" / "Skip" | Next media track |
| "Previous track" / "Go back" | Previous media track |
| "Stop" / "Stop media" | Stop media playback |

### 🔒 System Control

| Command | Action |
|---|---|
| "Lock screen" / "Lock computer" | Locks Windows |
| "Sleep" | Puts PC to sleep |
| "Shutdown" | Shuts down in 60s (say "Cancel shutdown" to abort) |
| "Restart" / "Reboot" | Restarts in 60s (say "Cancel shutdown" to abort) |
| "Screenshot" / "Take a screenshot" | Opens Snipping Tool |

### 📊 System Info

| Command | Action |
|---|---|
| "Battery" | Shows battery % and charge status |
| "CPU" | Shows CPU usage % |
| "Memory" / "RAM" | Shows RAM usage in GB and % |
| "Disk" / "Storage" | Shows disk usage |
| "System info" / "System status" | Shows CPU + Memory + Battery summary |

### ⌨️ Keyboard Shortcuts

| Command | Action |
|---|---|
| "Copy" | Ctrl+C |
| "Paste" | Ctrl+V |
| "Undo" | Ctrl+Z |
| "Redo" | Ctrl+Y |
| "Select all" | Ctrl+A |
| "Save" | Ctrl+S |
| "New tab" | Ctrl+T |
| "Close tab" | Ctrl+W |
| "Start menu" / "Open start" | Win key |
| "File explorer" / "Explorer" | Opens File Explorer |
| "Settings" | Opens Windows Settings |
| "Task manager" | Opens Task Manager |
| "Show clipboard history" | Win+V |
| "Show voice dictation" | Win+H |
| "Run dialog" / "Show run" / "Win+R" | Win+R |
| "Quick settings" | Win+A |
| "Task view" | Win+Tab |

### 📜 Scrolling

| Command | Action |
|---|---|
| "Scroll up" / "Scroll down" | Scrolls one step |
| "Scroll up 5" / "Scroll down 3" | Scrolls N steps |
| "Page up" / "Page down" | Page up/down |
| "Go to top" / "Scroll to top" | Jumps to top |
| "Go to bottom" / "Scroll to bottom" | Jumps to bottom |

### 🌤️ Weather

| Command | Action |
|---|---|
| "Weather" | Weather for your current location |
| "Weather in London" | Weather for a specific city |
| "Weather in Mumbai" | Works for any city |

### 🧮 Utilities

| Command | Action |
|---|---|
| "What time is it?" | Current time |
| "What's the date?" / "What day is it?" | Today's date |
| "Calculate 25 times 4" / "What is 100 / 3" | Math calculation |
| "Who is Albert Einstein?" / "Tell me about Python" | Wikipedia summary |
| "Tell me a joke" | Random joke |
| "Tell me a quote" / "Motivate me" | Inspirational quote |
| "What's my IP?" | Public IP address |

### 📝 Notes & Reminders

| Command | Action |
|---|---|
| "Take a note buy groceries" | Creates a note |
| "Show my notes" / "List notes" | Lists existing notes |
| "Remind me to call John" | Adds a reminder |
| "Show my reminders" / "List reminders" | Lists reminders |

### 📰 News

| Command | Action |
|---|---|
| "News" / "Headlines" | General news headlines |
| "Tech news" / "Technology news" | Tech category |
| "Sports news" | Sports category |
| "Business news" | Business category |
| "Science news" | Science headlines |
| "News about AI" | Searches news for a topic |

### 👤 Personalization & Memory

| Command | Action |
|---|---|
| "My name is Rohan" / "Call me John" | Atlas remembers your name |
| "When I say 'lights out' then do 'shutdown'" | Creates a custom voice shortcut |
| "Show my usage stats" | Total commands and sessions |
| "Show frequent commands" | Your most-used commands |

### 🌐 Language

| Command | Action |
|---|---|
| "Change language to Hindi" / "Speak in Hindi" | Switches to Hindi |
| "Change language to English" | Switches to English |
| "What languages do you support?" | Lists available languages |

Supported: English, Hindi, Spanish, French, German.

### 🗑️ Other

| Command | Action |
|---|---|
| "Empty recycle bin" / "Clear recycle bin" | Empties the Recycle Bin |

### 🤖 Assistant Control

| Command | Action |
|---|---|
| "Help" / "What can you do?" / "Commands" | Lists capabilities |
| "Stop" / "Quit" / "Exit" / "Goodbye" / "Bye" | Stops the assistant |

---

## 5. Text Commands

If voice isn't available or you prefer typing:

1. In **Jarvis mode**: Press **Enter** (or type any letter except `C`) to reveal the text box at the bottom. Type and press Enter.
2. In **Classic mode**: Use the text input bar at the bottom of the chat window.

The same commands listed above work when typed. Text commands are processed by the same engine — there's no difference in behavior.

---

## 6. Wake Word System

When **continuous listening** is ON (default):

- You **must** say the wake word before each command.
- Default wake word: **"Hey Atlas"**
- You can also just say **"Atlas,"** or **"Atlas "** followed by your command.

**Examples:**
- `"Hey Atlas, increase volume"` ✓
- `"Atlas, what time is it?"` ✓
- `"increase volume"` ✗ (ignored in continuous mode without wake word)

When continuous listening is **OFF** (press `C` to toggle):
- No wake word is needed — press SPACE and speak your command directly.

### Customizing the Wake Word

Edit [`src/backend/core/config.py`](src/backend/core/config.py:23):
```python
WAKE_WORD = "hey atlas"  # Change to whatever you like
```

---

## 7. Language & Bilingual Use

Atlas supports bilingual Hindi + English operation out of the box.

### Switching Languages

- **Voice:** Say "Change language to Hindi" or "Speak in Hindi"
- **Voice (Hindi):** "भाषा हिंदी करो" or "भाषा अंग्रेज़ी करो"
- **UI:** Use the sidebar language dropdown (classic mode)

### What Changes When You Switch

- **Speech Recognition (STT):** The recognizer prioritizes the selected language but falls back to English. Hindi mode tries `hi-IN` first, then `en-IN`, then `en-US`.
- **Text-to-Speech (TTS):** Atlas tries to use a voice matching the selected language.
- **Greetings:** Language-appropriate greetings are used.

### Hindi Voice Commands

| English | Hindi |
|---|---|
| "Increase volume" | "आवाज़ बढ़ाओ" |
| "Lock screen" | "स्क्रीन लॉक करो" |
| "Take screenshot" | "स्क्रीनशॉट लो" |
| "What time is it?" | "समय क्या है?" |

---

## 8. LLM / AI Agent

Atlas has two layers of intelligence:

### Layer 1: Local Command Processor

A regex-based pattern matcher that handles all the commands listed in Section 4. This is **fast, offline, and always available** — no API key needed.

### Layer 2: LLM Agent (Fallback)

When the local processor can't match a command, Atlas falls back to an LLM:

#### Gemini (Google)

Set in [`.env`](.env):
```env
GEMINI_API_KEY=your_google_api_key
GEMINI_MODEL=gemini-2.5-flash
```

#### AgentRouter (Alternative)

Set in [`.env`](.env):
```env
AGENTROUTER_API_KEY=your_agentrouter_key
AGENTROUTER_BASE_URL=https://agentrouter.org/v1
AGENTROUTER_MODEL=deepseek-v4-pro
```

The LLM agent can:
- Answer general knowledge questions
- Carry on conversations
- Use tools (volume, brightness, etc.) via function calling
- Stream responses in real-time

If no API key is configured, the LLM fallback is skipped and Atlas says: *"I'm not sure how to help with that. Say 'help' for commands."*

---

## 9. System Tray

Atlas runs in the system tray so it's always available.

- **Close the window** (X button or Esc): Atlas hides to the system tray and continues running in the background.
- **Tray icon menu:**
  - **Show** — Restore the main window
  - **Toggle Listen** — Trigger voice recognition
  - **Quit** — Fully exit Atlas
- **Global hotkey:** `Ctrl+Shift+A` activates Atlas from anywhere.
- **Push-to-talk:** `Ctrl+Space` triggers listening from anywhere.

If the tray fails to initialize (e.g., on some Linux setups), Atlas will still work — it just won't minimize to tray.

---

## 10. Keyboard Shortcuts

### In Jarvis Mode (Fullscreen)

| Key | Action |
|---|---|
| `Space` | Start voice listening (when continuous mode is OFF) |
| `C` | Toggle continuous listening on/off |
| `Enter` | Show/hide the text command entry |
| `Any letter (except C)` | Open text entry with that letter pre-typed |
| `Esc` | Exit fullscreen / minimize to tray |
| `F11` | Toggle fullscreen |

### Global Shortcuts (work anywhere)

| Keys | Action |
|---|---|
| `Ctrl+Shift+A` | Bring Atlas to foreground |
| `Ctrl+Space` | Push-to-talk (trigger listening) |

---

## 11. Memory & Personalization

Atlas learns from your usage over time:

- **Name:** Say "My name is Rohan" and Atlas will greet you by name in future sessions.
- **Custom shortcuts:** Say "When I say 'lights out' then do 'shutdown'" to create a custom command mapping.
- **Command history:** Atlas tracks which commands you use most often. Say "Show frequent commands" to see them.
- **Usage stats:** Say "Show my usage stats" to see total commands and session count.
- **Language persistence:** Your preferred language is saved across sessions.
- **Command corrections:** Learned shortcuts are automatically applied to your commands.

All memory data is stored locally in the `src/` directory.

---

## 12. Configuration

All settings live in [`src/backend/core/config.py`](src/backend/core/config.py).

### Key Settings

| Setting | Default | Description |
|---|---|---|
| `ASSISTANT_NAME` | `"Atlas"` | Name the assistant responds to |
| `WAKE_WORD` | `"hey atlas"` | Phrase that activates listening |
| `USER_NAME` | `"User"` | Default name (overridden by memory) |
| `VOLUME_STEP` | `10` | % change per volume up/down |
| `BRIGHTNESS_STEP` | `10` | % change per brightness up/down |
| `SPEECH_RECOGNITION_TIMEOUT` | `5` | Seconds to listen before timing out |
| `TTS_RATE` | `175` | Speech rate (words per minute) |
| `TTS_VOLUME` | `1.0` | TTS volume (0.0 to 1.0) |

### Application Paths

The `APPLICATIONS` dictionary in [`config.py`](src/backend/core/config.py:72-96) maps app names to executable paths. If an app isn't launching, check that its path is correct for your system.

### Website Shortcuts

The `WEBSITES` dictionary in [`config.py`](src/backend/core/config.py:99-112) maps site names to URLs.

### Theme Colors

The `COLORS` dictionary in [`config.py`](src/backend/core/config.py:56-69) defines the UI color scheme (indigo/cyan/dark theme).

### UI Mode

Switch between Jarvis and Classic in [`main.py`](main.py:18):
```python
UI_MODE = 'jarvis'   # Fullscreen HUD
UI_MODE = 'classic'  # Windowed chat
```

---

## 13. Building an .exe

To distribute Atlas as a standalone Windows executable:

```bash
# Install build dependencies
python build.py --install

# Build the executable
python build.py --build

# Or use PyInstaller directly
pyinstaller atlas.spec
```

The output `.exe` will be in the `dist/` folder. No Python installation required for end users.

---

## 14. Troubleshooting

### Microphone Not Working
- Ensure your microphone is plugged in and set as the **default recording device** in Windows Sound Settings.
- Check that Windows privacy settings allow apps to access the microphone.
- Try running Windows Voice Recorder to verify the mic works.

### Voice Recognition Is Inaccurate
- Speak clearly at a normal pace with minimal background noise.
- If using Hindi, try switching language explicitly first: "Change language to Hindi."
- Use text input as a fallback (press Enter in Jarvis mode).

### Gemini API Key Issues
- Confirm `.env` is in the project root (same folder as `main.py`).
- Ensure `GEMINI_API_KEY` has no quotes, spaces, or extra characters.
- Restart Atlas after editing `.env`.
- If your key was exposed publicly, rotate it immediately from [Google AI Studio](https://aistudio.google.com/).

### PyAudio Installation Fails
```bash
pip install pyaudio --only-binary :all:
```
If that still fails, download a pre-built wheel from [Christoph Gohlke's site](https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio).

### Missing Modules After Git Clone
```bash
pip install -r requirements.txt
```

### App Won't Launch / Crashes on Startup
- Check `assistant.log` in the project root for error details.
- Ensure Python version is 3.10+ (`python --version`).
- Try running with `python main.py` directly (not the .exe) to see console errors.

### Window Disappears Instead of Closing
This is by design. Atlas minimizes to the system tray. Use the tray icon → Quit, or say "Exit" / "Stop" to fully close.

---

## 15. Architecture Overview

```
atlas-desktop-assistant/
├── main.py                         # Entry point, orchestrates UI + backend
├── atlas.spec                      # PyInstaller build config
├── build.py                        # Build automation script
├── requirements.txt                # Python dependencies
├── .env                            # API keys (gitignored)
├── .env.example                    # Template for .env
├── assets/
│   ├── icons/                      # App icons (.ico, .png)
│   └── sounds/                     # Sound effects
└── src/
    ├── backend/
    │   ├── assistant.py            # Core assistant engine (AtlasAssistant)
    │   ├── core/
    │   │   ├── config.py           # All settings, paths, API keys
    │   │   └── events.py           # Event bus for decoupled communication
    │   └── services/
    │       ├── speech_service.py   # STT (SpeechRecognition) + TTS (pyttsx3)
    │       ├── system_service.py   # Volume, brightness, window, media, keyboard
    │       ├── app_service.py      # App launching, web search, YouTube
    │       ├── command_service.py  # Regex-based command parser & handlers
    │       ├── utility_service.py  # Time, weather, math, jokes, notes, reminders
    │       ├── news_service.py     # News headlines & search
    │       ├── language_service.py # Multi-language support (en, hi, es, fr, de)
    │       ├── memory_service.py   # User name, shortcuts, stats, persistence
    │       ├── nlp_service.py      # NLP/text processing utilities
    │       └── agent_service.py    # LLM agent (Gemini/AgentRouter) with tools
    └── frontend/
        ├── tray.py                 # System tray icon & menu
        ├── views/
        │   ├── jarvis_window.py    # Fullscreen futuristic HUD
        │   └── main_window.py      # Classic windowed chat interface
        ├── components/
        │   └── widgets.py          # Custom UI widgets
        └── styles/
            └── theme.py            # Color themes & font definitions
```

### Data Flow

1. **Input** — Voice (microphone → STT) or Text (keyboard entry)
2. **Pre-processing** — Wake word removal, language translation, learned shortcut expansion
3. **Command Processing** — Regex pattern matching in [`command_service.py`](src/backend/services/command_service.py)
4. **LLM Fallback** — If no regex match, the command is sent to Gemini/AgentRouter with tool access
5. **Execution** — System commands (volume, window management, etc.) or utility responses (weather, jokes, etc.)
6. **Output** — Text response displayed on screen + spoken via TTS

---

## Quick Reference Card

```
┌─────────────────────────────────────────────────────┐
│                 ATLAS QUICK REFERENCE                │
├─────────────────────────────────────────────────────┤
│  Wake Word:    "Hey Atlas" or "Atlas,"              │
│  Start:        python main.py                       │
│  Listen:       SPACE (manual) or auto (continuous)  │
│  Text Input:   ENTER or type any key                │
│  Continuous:   Press C to toggle                    │
│  Exit:         ESC minimizes to tray                │
│  Quit:         Say "Exit" / "Stop" / "Quit"         │
│  Global:       Ctrl+Shift+A (show), Ctrl+Space (PTT)│
│  Fullscreen:   F11 to toggle                        │
│  Help:         Say "Help" or "What can you do?"     │
│  Language:     "Change language to Hindi"           │
│  API Key:      Edit .env file                       │
└─────────────────────────────────────────────────────┘