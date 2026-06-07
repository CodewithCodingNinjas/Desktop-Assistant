# Backend Services Package
from .speech_service import SpeechService, TextToSpeech, SpeechRecognizer
from .system_service import SystemService, VolumeController, BrightnessController, WindowController, SystemController, KeyboardController, MediaController
from .app_service import AppLauncher
from .utility_service import UtilityService, TimeService, WeatherService, WikipediaService, NotesService, ReminderService, MathService, FunService
from .command_service import CommandProcessor, CommandResult
from .news_service import NewsService
from .language_service import LanguageService, LanguageConfig
from .memory_service import MemoryService
from .nlp_service import NLPService, Intent, ParsedCommand
from .agent_service import AgentService, AgentResponse

