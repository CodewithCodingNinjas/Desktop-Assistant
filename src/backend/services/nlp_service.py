"""
NLP Enhancement Service - Better natural language understanding
"""
import re
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class Intent(Enum):
    """Command intent types"""
    # System
    VOLUME_UP = "volume_up"
    VOLUME_DOWN = "volume_down"
    VOLUME_SET = "volume_set"
    VOLUME_MUTE = "volume_mute"
    BRIGHTNESS_UP = "brightness_up"
    BRIGHTNESS_DOWN = "brightness_down"
    BRIGHTNESS_SET = "brightness_set"
    
    # Apps
    OPEN_APP = "open_app"
    CLOSE_APP = "close_app"
    OPEN_WEBSITE = "open_website"
    WEB_SEARCH = "web_search"
    
    # Window
    MINIMIZE_WINDOW = "minimize_window"
    MAXIMIZE_WINDOW = "maximize_window"
    CLOSE_WINDOW = "close_window"
    SWITCH_WINDOW = "switch_window"
    SHOW_DESKTOP = "show_desktop"
    
    # Media
    MEDIA_PLAY = "media_play"
    MEDIA_PAUSE = "media_pause"
    MEDIA_NEXT = "media_next"
    MEDIA_PREVIOUS = "media_previous"
    MEDIA_STOP = "media_stop"
    
    # System Control
    SCREENSHOT = "screenshot"
    LOCK_SCREEN = "lock_screen"
    SLEEP = "sleep"
    SHUTDOWN = "shutdown"
    RESTART = "restart"
    
    # Utilities
    GET_TIME = "get_time"
    GET_DATE = "get_date"
    GET_WEATHER = "get_weather"
    GET_NEWS = "get_news"
    CALCULATE = "calculate"
    WIKIPEDIA = "wikipedia"
    
    # Notes & Reminders
    CREATE_NOTE = "create_note"
    READ_NOTES = "read_notes"
    SET_REMINDER = "set_reminder"
    
    # Conversation
    GREETING = "greeting"
    FAREWELL = "farewell"
    THANKS = "thanks"
    HELP = "help"
    JOKE = "joke"
    
    # Settings
    CHANGE_LANGUAGE = "change_language"
    CHANGE_VOICE = "change_voice"
    
    # Unknown
    UNKNOWN = "unknown"


@dataclass
class ParsedCommand:
    """Parsed command with intent and entities"""
    intent: Intent
    confidence: float
    entities: Dict[str, str]
    original: str


class NLPService:
    """Natural Language Processing for command understanding"""
    
    # Intent patterns with keywords and phrases
    INTENT_PATTERNS = {
        # Volume
        Intent.VOLUME_UP: [
            r'(increase|raise|up|turn up|louder|higher)\s*(the\s*)?(volume|sound|audio)',
            r'volume\s*(up|increase|raise|higher|louder)',
            r'make\s*it\s*louder',
        ],
        Intent.VOLUME_DOWN: [
            r'(decrease|lower|down|turn down|quieter|softer)\s*(the\s*)?(volume|sound|audio)',
            r'volume\s*(down|decrease|lower)',
            r'make\s*it\s*(quieter|softer)',
        ],
        Intent.VOLUME_SET: [
            r'set\s*(the\s*)?(volume|sound)\s*(to|at)\s*(\d+)',
            r'(volume|sound)\s*(to|at|=)\s*(\d+)',
            r'(\d+)\s*%?\s*(volume|sound)',
        ],
        Intent.VOLUME_MUTE: [
            r'\b(mute|unmute|silence|unsilence)\b',
            r'(turn|switch)\s*(off|on)\s*(the\s*)?(sound|volume|audio)',
        ],
        
        # Brightness
        Intent.BRIGHTNESS_UP: [
            r'(increase|raise|up|turn up|brighter)\s*(the\s*)?(brightness|screen)',
            r'brightness\s*(up|increase|raise|higher|brighter)',
            r'make\s*(it|screen)\s*brighter',
        ],
        Intent.BRIGHTNESS_DOWN: [
            r'(decrease|lower|down|turn down|dimmer|darker)\s*(the\s*)?(brightness|screen)',
            r'brightness\s*(down|decrease|lower)',
            r'make\s*(it|screen)\s*(dimmer|darker)',
        ],
        Intent.BRIGHTNESS_SET: [
            r'set\s*(the\s*)?brightness\s*(to|at)\s*(\d+)',
            r'brightness\s*(to|at|=)\s*(\d+)',
        ],
        
        # Apps
        Intent.OPEN_APP: [
            r'(open|launch|start|run)\s+(.+)',
            r'(can you\s*)?(please\s*)?(open|launch|start)\s+(.+)',
        ],
        Intent.CLOSE_APP: [
            r'(close|exit|quit|kill|stop|end)\s+(.+)',
            r'(shut\s*down|terminate)\s+(.+)',
        ],
        Intent.OPEN_WEBSITE: [
            r'(open|go to|visit|browse)\s+(https?://\S+|\S+\.(com|org|net|io|co))',
            r'(open|go to)\s+(\S+)\s+(website|site)',
        ],
        Intent.WEB_SEARCH: [
            r'(search|google|look up|find)\s*(for|about)?\s+(.+)',
            r'(what|who|where|when|why|how)\s+(is|are|was|were|do|does|did)\s+(.+)',
        ],
        
        # Window
        Intent.MINIMIZE_WINDOW: [
            r'(minimize|hide)\s*(the\s*)?(window|this|current)?',
        ],
        Intent.MAXIMIZE_WINDOW: [
            r'(maximize|fullscreen|full screen)\s*(the\s*)?(window|this|current)?',
        ],
        Intent.CLOSE_WINDOW: [
            r'close\s*(the\s*)?(window|this|current)',
            r'(alt\s*f4|close\s*this)',
        ],
        Intent.SWITCH_WINDOW: [
            r'(switch|alt tab|next)\s*window',
            r'switch\s*to\s+(.+)',
        ],
        Intent.SHOW_DESKTOP: [
            r'(show|go to|display)\s*(the\s*)?desktop',
            r'minimize\s*all',
        ],
        
        # Media
        Intent.MEDIA_PLAY: [
            r'\b(play|resume)\b',
            r'(start|continue)\s*(playing|music|video)',
        ],
        Intent.MEDIA_PAUSE: [
            r'\b(pause|stop playing)\b',
        ],
        Intent.MEDIA_NEXT: [
            r'(next|skip)\s*(track|song|video)?',
            r'play\s*next',
        ],
        Intent.MEDIA_PREVIOUS: [
            r'(previous|prev|back|last)\s*(track|song|video)?',
            r'play\s*(previous|last)',
        ],
        Intent.MEDIA_STOP: [
            r'\bstop\s*(playing|music|video)?\b',
        ],
        
        # System Control
        Intent.SCREENSHOT: [
            r'(take\s*)?screenshot',
            r'(capture|grab)\s*(the\s*)?(screen|display)',
            r'(print\s*screen|screen\s*capture)',
        ],
        Intent.LOCK_SCREEN: [
            r'lock\s*(the\s*)?(screen|computer|pc|system)',
        ],
        Intent.SLEEP: [
            r'(go to\s*)?sleep',
            r'(sleep|standby)\s*mode',
        ],
        Intent.SHUTDOWN: [
            r'(shut\s*down|power\s*off|turn\s*off)\s*(the\s*)?(computer|pc|system)?',
        ],
        Intent.RESTART: [
            r'(restart|reboot)\s*(the\s*)?(computer|pc|system)?',
        ],
        
        # Utilities
        Intent.GET_TIME: [
            r'(what|tell me)\s*(is\s*)?(the\s*)?(current\s*)?time',
            r"what's\s*the\s*time",
            r'time\s*(please|now|is\s*it)',
        ],
        Intent.GET_DATE: [
            r'(what|tell me)\s*(is\s*)?(the\s*)?(current\s*)?date',
            r"what's\s*(the\s*)?date\s*(today)?",
            r'(what|which)\s*day\s*(is\s*it|today)',
        ],
        Intent.GET_WEATHER: [
            r'(what|how)\s*(is\s*)?(the\s*)?weather',
            r'weather\s*(in|for|at)?\s*(.+)?',
            r"(what's|how's)\s*(the\s*)?weather",
            r'(is\s*it|will\s*it)\s*(rain|snow|sunny|cloudy)',
        ],
        Intent.GET_NEWS: [
            r'(what|tell me)\s*(is\s*)?(the\s*)?(latest\s*)?news',
            r'(news|headlines)\s*(today|now)?',
            r'(give|read|tell)\s*(me\s*)?(the\s*)?news',
            r'(technology|tech|sports|business|world)\s*news',
        ],
        Intent.CALCULATE: [
            r'(calculate|compute|solve|what is|what\'s)\s*(.+[\+\-\*\/\^].+)',
            r'(\d+)\s*(plus|minus|times|divided by|multiplied by)\s*(\d+)',
            r'(\d+)\s*[\+\-\*\/\^]\s*(\d+)',
        ],
        Intent.WIKIPEDIA: [
            r'(who|what)\s+(is|was|are|were)\s+(.+)',
            r'(tell\s*me\s*about|search\s*wikipedia\s*for)\s+(.+)',
            r'wikipedia\s+(.+)',
        ],
        
        # Notes & Reminders
        Intent.CREATE_NOTE: [
            r'(create|make|write|add|save)\s*(a\s*)?(new\s*)?note',
            r'note\s*(down|this)',
            r'(remember|save)\s*(.+)',
        ],
        Intent.READ_NOTES: [
            r'(read|show|display|list)\s*(my\s*)?(notes?)',
            r'(what|show)\s*(are\s*)?(my\s*)?notes',
        ],
        Intent.SET_REMINDER: [
            r'(set|create|add)\s*(a\s*)?reminder',
            r'remind\s*me\s*(to|about)\s*(.+)',
        ],
        
        # Conversation
        Intent.GREETING: [
            r'\b(hi|hello|hey|good morning|good afternoon|good evening|howdy)\b',
            r"(what's\s*up|how\s*are\s*you|how\s*do\s*you\s*do)",
        ],
        Intent.FAREWELL: [
            r'\b(bye|goodbye|see you|farewell|exit|quit)\b',
            r'(good\s*night|have\s*a\s*nice\s*day)',
        ],
        Intent.THANKS: [
            r'\b(thanks|thank you|cheers)\b',
            r'(appreciate|grateful)',
        ],
        Intent.HELP: [
            r'\b(help|assist|support)\b',
            r'(what\s*can\s*you\s*do|your\s*capabilities)',
            r'(how\s*do\s*I|how\s*to)',
        ],
        Intent.JOKE: [
            r'(tell\s*me\s*)?a?\s*joke',
            r'(make\s*me\s*laugh|something\s*funny)',
            r'(be\s*)?funny',
        ],
        
        # Settings
        Intent.CHANGE_LANGUAGE: [
            r'(change|set|switch)\s*(the\s*)?(language|lang)\s*(to\s*)?(.+)?',
            r'speak\s*(in\s*)?(.+)',
        ],
        Intent.CHANGE_VOICE: [
            r'(change|set|switch)\s*(your\s*)?(voice)',
        ],
    }
    
    # Entity extractors
    ENTITY_PATTERNS = {
        'number': r'(\d+)',
        'app_name': r'(chrome|firefox|notepad|calculator|spotify|discord|vscode|code|word|excel|powerpoint|outlook|teams|zoom|slack|terminal|cmd|powershell|explorer|settings)',
        'website': r'(google|youtube|facebook|twitter|instagram|reddit|github|stackoverflow|amazon|netflix|spotify)',
        'city': r'(?:in|for|at)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)',
        'language': r'(english|hindi|spanish|french|german|en|hi|es|fr|de)',
        'news_category': r'(technology|tech|sports|business|science|health|world|general)',
    }
    
    def __init__(self):
        self._compile_patterns()
    
    def _compile_patterns(self):
        """Compile regex patterns for faster matching"""
        self.compiled_intents = {}
        for intent, patterns in self.INTENT_PATTERNS.items():
            self.compiled_intents[intent] = [
                re.compile(p, re.IGNORECASE) for p in patterns
            ]
        
        self.compiled_entities = {
            name: re.compile(pattern, re.IGNORECASE)
            for name, pattern in self.ENTITY_PATTERNS.items()
        }
    
    def parse(self, text: str) -> ParsedCommand:
        """
        Parse natural language command
        
        Args:
            text: User input text
            
        Returns:
            ParsedCommand with intent and entities
        """
        text = text.strip()
        
        # Try to match intents
        best_intent = Intent.UNKNOWN
        best_confidence = 0.0
        best_match = None
        
        for intent, patterns in self.compiled_intents.items():
            for pattern in patterns:
                match = pattern.search(text)
                if match:
                    # Calculate confidence based on match coverage
                    match_len = match.end() - match.start()
                    confidence = match_len / len(text) if text else 0
                    
                    # Boost confidence for full match
                    if match.group() == text:
                        confidence = 1.0
                    
                    if confidence > best_confidence:
                        best_confidence = confidence
                        best_intent = intent
                        best_match = match
        
        # Extract entities
        entities = self._extract_entities(text, best_intent, best_match)
        
        return ParsedCommand(
            intent=best_intent,
            confidence=min(best_confidence + 0.3, 1.0),  # Base confidence boost
            entities=entities,
            original=text
        )
    
    def _extract_entities(self, text: str, intent: Intent, match: Optional[re.Match]) -> Dict[str, str]:
        """Extract relevant entities from text"""
        entities = {}
        
        # Extract numbers
        number_match = self.compiled_entities['number'].search(text)
        if number_match:
            entities['number'] = number_match.group(1)
        
        # Extract app name
        app_match = self.compiled_entities['app_name'].search(text)
        if app_match:
            entities['app_name'] = app_match.group(1)
        else:
            # Try to extract app name from patterns like "open X"
            open_match = re.search(r'(?:open|launch|start|close)\s+([a-zA-Z0-9\s]+)', text, re.IGNORECASE)
            if open_match:
                entities['app_name'] = open_match.group(1).strip()
        
        # Extract website
        website_match = self.compiled_entities['website'].search(text)
        if website_match:
            entities['website'] = website_match.group(1)
        
        # Extract city for weather
        city_match = self.compiled_entities['city'].search(text)
        if city_match:
            entities['city'] = city_match.group(1)
        
        # Extract language
        lang_match = self.compiled_entities['language'].search(text)
        if lang_match:
            entities['language'] = lang_match.group(1)
        
        # Extract news category
        news_match = self.compiled_entities['news_category'].search(text)
        if news_match:
            entities['news_category'] = news_match.group(1)
        
        # Extract search query
        if intent == Intent.WEB_SEARCH:
            search_match = re.search(r'(?:search|google|find|look up)\s+(?:for\s+)?(.+)', text, re.IGNORECASE)
            if search_match:
                entities['query'] = search_match.group(1).strip()
        
        # Extract Wikipedia topic
        if intent == Intent.WIKIPEDIA:
            wiki_match = re.search(r'(?:who|what)\s+(?:is|was|are|were)\s+(.+)', text, re.IGNORECASE)
            if wiki_match:
                entities['topic'] = wiki_match.group(1).strip()
        
        # Extract note content
        if intent == Intent.CREATE_NOTE:
            note_match = re.search(r'(?:note|remember|save)\s+(.+)', text, re.IGNORECASE)
            if note_match:
                entities['content'] = note_match.group(1).strip()
        
        # Extract reminder content
        if intent == Intent.SET_REMINDER:
            reminder_match = re.search(r'remind\s+me\s+(?:to|about)\s+(.+)', text, re.IGNORECASE)
            if reminder_match:
                entities['content'] = reminder_match.group(1).strip()
        
        return entities
    
    def get_intent_name(self, intent: Intent) -> str:
        """Get human-readable intent name"""
        return intent.value.replace('_', ' ').title()
    
    def suggest_similar(self, text: str) -> List[str]:
        """Suggest similar valid commands"""
        suggestions = []
        text_lower = text.lower()
        
        # Common command patterns
        common = [
            "open chrome",
            "increase volume",
            "decrease brightness",
            "what's the time",
            "weather in London",
            "tell me the news",
            "take a screenshot",
            "search for python tutorials",
            "tell me a joke",
        ]
        
        for cmd in common:
            if any(word in cmd for word in text_lower.split()):
                suggestions.append(cmd)
        
        return suggestions[:5]
