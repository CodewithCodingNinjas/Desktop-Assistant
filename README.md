# Atlas Desktop Assistant

A voice-controlled desktop assistant for Windows that lets you control your PC with voice commands.

![Atlas](assets/icons/atlas.png)

> **Engineering highlights** — tiered offline-first routing (regex → on-device ML → LLM),
> on-device adaptive learning, a confirmation gate for destructive actions, an
> optional fully **offline / air-gapped** LLM mode, a measured evaluation harness,
> and a unit-test suite + CI.
>
> - Architecture & design rationale: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)
> - Defence-evaluation brief: [`docs/DRDO_BRIEF.md`](docs/DRDO_BRIEF.md)
> - Measured classifier metrics: [`eval/README.md`](eval/README.md) (`python eval/benchmark.py`)
> - Tests: `pytest tests/ -q` (20 passing)

## Features

- 🎤 **Voice Control** - Control your PC with natural voice commands
- 🌐 **Hindi + English Voice Input** - Better bilingual recognition with language fallback
- 🗣️ **Language-Aware Speech** - Runtime language switching for listening and responses
- 🔊 **Volume Control** - Increase, decrease, mute/unmute system volume
- ☀️ **Brightness Control** - Adjust screen brightness
- 📱 **App Launcher** - Open applications, websites, and files
- 🖥️ **Window Management** - Minimize, maximize, close windows
- ⏯️ **Media Control** - Play, pause, next, previous media
- 📸 **Screenshots** - Take screenshots with voice
- 🔒 **System Control** - Lock, sleep, shutdown, restart
- 🌤️ **Weather** - Get current weather information
- 🧮 **Calculator** - Do math calculations
- 📝 **Notes & Reminders** - Create notes and set reminders
- ⏰ **Time** - Get current time and date
- 🔍 **Web Search** - Search Google, YouTube, Wikipedia
- 💬 **Text Commands** - Type commands if voice isn't available

## Installation

### Prerequisites

- Windows 10/11
- Python 3.10 or higher
- Microphone for voice commands

### Setup

1. Clone or download this repository

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
   
   Note: If PyAudio fails to install, try:
   ```bash
   pip install pyaudio --only-binary :all:
   ```

3. Create environment file:
   ```bash
   copy .env.example .env
   ```

4. Add your Gemini API key in `.env`:
   ```env
   GEMINI_API_KEY=your_actual_key_here
   GEMINI_MODEL=gemini-2.5-flash
   ```

   Note: Core voice/system commands work without Gemini. Add the key now if you want Gemini-powered intent and response features in the next integration step.

5. Run the application:
   ```bash
   python main.py
   ```

## Hindi + English Usage Guide

Atlas is now set up for smoother bilingual use.

- You can speak in English or Hindi in the same session.
- Use the sidebar language dropdown to set your preferred language.
- You can also switch language using voice commands.
- Language changes are applied to both listening behavior and speaking voice at runtime.

### Recommended Commands

- English: "change language to hindi"
- English: "change language to english"
- Hindi: "भाषा हिंदी करो"
- Hindi: "भाषा अंग्रेज़ी करो"

### Example Bilingual Commands

- English: "increase volume"
- Hindi: "आवाज़ बढ़ाओ"
- English: "lock screen"
- Hindi: "स्क्रीन लॉक करो"
- English: "take screenshot"
- Hindi: "स्क्रीनशॉट लो"

## Building Executable (.exe)

To create a standalone executable:

1. Make sure all dependencies are installed:
   ```bash
   python build.py --install
   ```

2. Build the executable:
   ```bash
   python build.py --build
   ```
   
   Or use PyInstaller directly:
   ```bash
   pyinstaller atlas.spec
   ```

3. The executable will be in the `dist/` folder

## Voice Commands


### Volume
- "Set volume to 50"
- "Increase volume" / "Volume up"
- "Decrease volume" / "Volume down"
- "Mute" / "Unmute"
- "What is the current volume?"

### Brightness
- "Set brightness to 70"
- "Increase brightness" / "Brightness up"
- "Decrease brightness" / "Brightness down"
- "What is the current brightness?"

### Applications
- "Open Chrome" / "Open Notepad" / "Open Calculator"
- "Close Chrome"
- "Open Google" / "Open YouTube"
- "Open WhatsApp" / "Open Instagram"
- "Close WhatsApp" / "Close Instagram"

### Window Management
- "Minimize window"
- "Maximize window"
- "Restore window"
- "Close window"
- "Show desktop"
- "Switch window"
- "Snap window left" / "Set the window to left"
- "Snap window right" / "Set the window to right"
- "Snap window up" / "Set the window to up"
- "Snap window down" / "Set the window to down"
- "Snap window to corner"

### Virtual Desktops
- "View desktops" / "Show desktops"
- "Create new desktop"
- "Move to previous desktop"
- "Move to next desktop"
- "Close current desktop"

### File Explorer & System Shortcuts
- "Open file explorer"
- "Rename item"
- "Search files"
- "Create new folder"
- "Open properties"
- "Open admin menu"

### Media
- "Play" / "Pause" / "Play pause"
- "Next track" / "Previous track"
- "Stop"

### System
- "Lock screen" / "Lock computer"
- "Sleep"
- "Shutdown" / "Restart"
- "Screenshot" / "Take a screenshot"
- "Open task manager"

### Clipboard & Dictation
- "Show clipboard history"
- "Show voice dictation"

### Utilities
- "What time is it?" / "What's the date?"
- "Weather in London"
- "Search for Python tutorials"
- "Calculate 25 times 4"
- "Who is Albert Einstein?" (Wikipedia)
- "Tell me a joke"
- "Tell me a quote"

### Notes & Reminders
- "Take a note [content]"
- "Show my notes"
- "Remind me to [task]"
- "Show my reminders"

### Language & Personalization
- "Change language to Hindi"
- "Change language to English"
- "Speak in Hindi"
- "What languages do you support?"
- "My name is [your name]"

### Help & Info
- "What can you do?"
- "Show frequent commands"
- "Show my usage stats"

### Assistant Control
- "Stop" / "Quit" / "Exit"
- "Help"

## Architecture

```
atlas-desktop-assistant/
├── main.py                  # Application entry point
├── atlas.spec               # PyInstaller configuration
├── build.py                 # Build script
├── requirements.txt         # Python dependencies
├── assets/
│   ├── icons/              # Application icons
│   └── sounds/             # Sound effects
└── src/
    ├── backend/
    │   ├── core/           # Configuration, events
    │   ├── services/       # Speech, System, App, Utility services
    │   └── assistant.py    # Main assistant engine
    └── frontend/
        ├── views/          # Main window, views
        ├── components/     # Custom UI widgets
        ├── styles/         # Theme, colors
        └── tray.py         # System tray integration
```

## Configuration

You can customize the assistant by editing `src/backend/core/config.py`:

- `ASSISTANT_NAME` - Name of the assistant (default: "Atlas")
- `WAKE_WORD` - Wake word to activate (default: "hey atlas")
- `USER_NAME` - Your name for personalized greetings
- `GEMINI_API_KEY` - Loaded from `.env`
- `GEMINI_MODEL` - Loaded from `.env` (default: `gemini-2.5-flash`)

Environment file setup:

- `.env` is used for local secrets
- `.env.example` is a template you can share
- `.gitignore` excludes `.env` to avoid leaking keys

## Troubleshooting

### Microphone not working
- Check if microphone is connected and set as default
- Make sure microphone permissions are granted

### Voice recognition errors
- Speak clearly and at a normal pace
- Ensure there's minimal background noise
- Try using text input instead
- If using Hindi, switch language once from UI/voice and try again

### Gemini API key issues
- Confirm `.env` is in the project root (same folder as `main.py`)
- Ensure `GEMINI_API_KEY` has no extra spaces or quotes
- Restart the app after editing `.env`
- If key was exposed publicly, rotate it from Google AI Studio

### PyAudio installation fails
```bash
pip install pyaudio --only-binary :all:
```

### Missing modules
```bash
pip install -r requirements.txt
```

## License

MIT License - Feel free to use and modify.

## Credits

Built with:
- [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) - Modern UI
- [SpeechRecognition](https://pypi.org/project/SpeechRecognition/) - Voice recognition
- [pyttsx3](https://pypi.org/project/pyttsx3/) - Text-to-speech
- [pycaw](https://github.com/AndreMiras/pycaw) - Windows audio control
- [pyautogui](https://pypi.org/project/PyAutoGUI/) - GUI automation
