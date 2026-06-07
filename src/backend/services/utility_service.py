"""
Utility Services - Time, Weather, Wikipedia, Notes, etc.
"""
import datetime
import requests
import logging
import os
from typing import Dict, Tuple, List
import random

logger = logging.getLogger(__name__)


class TimeService:
    """Time and date utilities"""
    
    @staticmethod
    def get_time() -> str:
        return datetime.datetime.now().strftime("%I:%M %p")
    
    @staticmethod
    def get_date() -> str:
        return datetime.datetime.now().strftime("%A, %B %d, %Y")
    
    @staticmethod
    def get_day() -> str:
        return datetime.datetime.now().strftime("%A")
    
    @staticmethod
    def get_greeting() -> str:
        hour = datetime.datetime.now().hour
        if hour < 12:
            return "Good morning"
        elif hour < 17:
            return "Good afternoon"
        elif hour < 21:
            return "Good evening"
        return "Good night"


class WeatherService:
    """Weather information"""
    
    @staticmethod
    def get_weather(city: str = "auto") -> Dict:
        try:
            url = "https://wttr.in/?format=j1" if city == "auto" else f"https://wttr.in/{city}?format=j1"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                current = data['current_condition'][0]
                location = data['nearest_area'][0]
                
                return {
                    'temp_c': current['temp_C'],
                    'temp_f': current['temp_F'],
                    'feels_like': current['FeelsLikeC'],
                    'humidity': current['humidity'],
                    'description': current['weatherDesc'][0]['value'],
                    'wind': current['windspeedKmph'],
                    'city': location['areaName'][0]['value'],
                    'success': True
                }
        except Exception as e:
            logger.error(f"Weather error: {e}")
        return {'success': False}
    
    @staticmethod
    def format_weather(data: Dict) -> str:
        if not data.get('success'):
            return "Couldn't get weather information."
        return (
            f"Weather in {data['city']}: {data['description']}. "
            f"Temperature is {data['temp_c']}°C, feels like {data['feels_like']}°C. "
            f"Humidity: {data['humidity']}%."
        )


class WikipediaService:
    """Wikipedia search"""
    
    @staticmethod
    def search(query: str, sentences: int = 2) -> str:
        try:
            import wikipedia
            wikipedia.set_lang("en")
            return wikipedia.summary(query, sentences=sentences)
        except Exception as e:
            logger.error(f"Wikipedia error: {e}")
            return f"Couldn't find information about {query}."


class NotesService:
    """Note taking"""
    
    NOTES_DIR = os.path.join(os.path.expanduser("~"), "Documents", "AtlasNotes")
    
    @classmethod
    def _ensure_dir(cls):
        if not os.path.exists(cls.NOTES_DIR):
            os.makedirs(cls.NOTES_DIR)
    
    @classmethod
    def create_note(cls, content: str, title: str = None) -> Tuple[bool, str]:
        try:
            cls._ensure_dir()
            if title is None:
                title = f"Note_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            filepath = os.path.join(cls.NOTES_DIR, f"{title}.txt")
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(f"Created: {datetime.datetime.now()}\n")
                f.write("-" * 40 + "\n")
                f.write(content)
            
            return True, f"Note saved as {title}"
        except Exception as e:
            logger.error(f"Note error: {e}")
            return False, "Failed to save note"
    
    @classmethod
    def list_notes(cls) -> List[str]:
        try:
            cls._ensure_dir()
            return [f.replace('.txt', '') for f in os.listdir(cls.NOTES_DIR) if f.endswith('.txt')]
        except:
            return []
    
    @classmethod
    def read_note(cls, title: str) -> str:
        try:
            filepath = os.path.join(cls.NOTES_DIR, f"{title}.txt")
            if os.path.exists(filepath):
                with open(filepath, 'r', encoding='utf-8') as f:
                    return f.read()
            return "Note not found"
        except:
            return "Error reading note"


class ReminderService:
    """Simple reminders"""
    
    reminders: List[Dict] = []
    
    @classmethod
    def add(cls, text: str) -> Tuple[bool, str]:
        cls.reminders.append({
            'text': text,
            'created': datetime.datetime.now()
        })
        return True, f"Reminder added: {text}"
    
    @classmethod
    def list_all(cls) -> List[Dict]:
        return cls.reminders
    
    @classmethod
    def clear(cls) -> Tuple[bool, str]:
        cls.reminders = []
        return True, "Reminders cleared"


class MathService:
    """Math calculations"""
    
    @staticmethod
    def calculate(expression: str) -> Tuple[bool, str]:
        try:
            expr = expression.replace('^', '**').replace('x', '*').replace('×', '*').replace('÷', '/')
            allowed = set('0123456789+-*/.() ')
            if not all(c in allowed for c in expr):
                return False, "Invalid expression"
            result = eval(expr)
            return True, str(result)
        except Exception as e:
            logger.error(f"Math error: {e}")
            return False, "Couldn't calculate that"


class FunService:
    """Jokes and quotes"""
    
    FALLBACK_JOKES = [
        "Why do programmers prefer dark mode? Because light attracts bugs!",
        "Why did the developer go broke? He used up all his cache!",
        "There are 10 types of people: those who understand binary and those who don't.",
        "A SQL query walks into a bar, approaches two tables and asks: Can I join you?",
        "Why do Java developers wear glasses? Because they can't C#!",
    ]
    
    FALLBACK_QUOTES = [
        "The only way to do great work is to love what you do. - Steve Jobs",
        "Innovation distinguishes between a leader and a follower. - Steve Jobs",
        "Stay hungry, stay foolish. - Steve Jobs",
        "The future belongs to those who believe in the beauty of their dreams. - Eleanor Roosevelt",
        "Success is not final, failure is not fatal: it is the courage to continue that counts. - Winston Churchill",
    ]
    
    @classmethod
    def get_joke(cls) -> str:
        try:
            response = requests.get('https://official-joke-api.appspot.com/random_joke', timeout=5)
            if response.status_code == 200:
                data = response.json()
                return f"{data['setup']} ... {data['punchline']}"
        except:
            pass
        return random.choice(cls.FALLBACK_JOKES)
    
    @classmethod
    def get_quote(cls) -> str:
        try:
            response = requests.get('https://api.quotable.io/random', timeout=5)
            if response.status_code == 200:
                data = response.json()
                return f"{data['content']} - {data['author']}"
        except:
            pass
        return random.choice(cls.FALLBACK_QUOTES)


class IPService:
    """Network utilities"""
    
    @staticmethod
    def get_public_ip() -> str:
        try:
            response = requests.get('https://api.ipify.org', timeout=5)
            return response.text
        except:
            return "Unable to get IP"


class UtilityService:
    """Combined utility service"""
    
    def __init__(self):
        self.time = TimeService()
        self.weather = WeatherService()
        self.wikipedia = WikipediaService()
        self.notes = NotesService()
        self.reminders = ReminderService()
        self.math = MathService()
        self.fun = FunService()
        self.ip = IPService()
