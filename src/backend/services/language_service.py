"""
Multi-Language Support Service
"""
import logging
from typing import Dict, Optional, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class LanguageConfig:
    """Configuration for a supported language"""
    code: str           # Language code (en, hi, es, etc.)
    name: str           # Display name
    tts_voice: str      # pyttsx3 voice name/id (Windows SAPI)
    sr_code: str        # Speech recognition language code
    greeting: str       # Greeting in that language
    responses: Dict[str, str]  # Common responses


class LanguageService:
    """Handle multi-language support for TTS and speech recognition"""
    
    # Supported languages with their configurations
    LANGUAGES = {
        'en': LanguageConfig(
            code='en',
            name='English',
            tts_voice='Microsoft David Desktop',  # Windows default
            sr_code='en-US',
            greeting='Hello',
            responses={
                'yes': 'Yes',
                'no': 'No',
                'ok': 'Okay',
                'sorry': "Sorry, I didn't understand that",
                'error': 'An error occurred',
                'not_found': "I couldn't find that",
                'done': 'Done',
                'opening': 'Opening',
                'closing': 'Closing',
                'setting': 'Setting',
                'volume': 'volume',
                'brightness': 'brightness',
                'increased': 'increased',
                'decreased': 'decreased',
                'muted': 'muted',
                'unmuted': 'unmuted',
            }
        ),
        'hi': LanguageConfig(
            code='hi',
            name='Hindi',
            tts_voice='Microsoft Hemant Desktop',  # Hindi voice
            sr_code='hi-IN',
            greeting='नमस्ते',
            responses={
                'yes': 'हां',
                'no': 'नहीं',
                'ok': 'ठीक है',
                'sorry': 'क्षमा करें, मुझे समझ नहीं आया',
                'error': 'एक त्रुटि हुई',
                'not_found': 'मुझे वह नहीं मिला',
                'done': 'हो गया',
                'opening': 'खोल रहा हूं',
                'closing': 'बंद कर रहा हूं',
                'setting': 'सेट कर रहा हूं',
                'volume': 'आवाज़',
                'brightness': 'चमक',
                'increased': 'बढ़ा दिया',
                'decreased': 'घटा दिया',
                'muted': 'म्यूट किया',
                'unmuted': 'अनम्यूट किया',
            }
        ),
        'es': LanguageConfig(
            code='es',
            name='Spanish',
            tts_voice='Microsoft Helena Desktop',  # Spanish voice
            sr_code='es-ES',
            greeting='Hola',
            responses={
                'yes': 'Sí',
                'no': 'No',
                'ok': 'Vale',
                'sorry': 'Lo siento, no entendí eso',
                'error': 'Ocurrió un error',
                'not_found': 'No pude encontrar eso',
                'done': 'Hecho',
                'opening': 'Abriendo',
                'closing': 'Cerrando',
                'setting': 'Configurando',
                'volume': 'volumen',
                'brightness': 'brillo',
                'increased': 'aumentado',
                'decreased': 'disminuido',
                'muted': 'silenciado',
                'unmuted': 'activado',
            }
        ),
        'fr': LanguageConfig(
            code='fr',
            name='French',
            tts_voice='Microsoft Hortense Desktop',  # French voice
            sr_code='fr-FR',
            greeting='Bonjour',
            responses={
                'yes': 'Oui',
                'no': 'Non',
                'ok': "D'accord",
                'sorry': "Désolé, je n'ai pas compris",
                'error': "Une erreur s'est produite",
                'not_found': "Je n'ai pas trouvé ça",
                'done': 'Terminé',
                'opening': 'Ouverture de',
                'closing': 'Fermeture de',
                'setting': 'Réglage de',
                'volume': 'volume',
                'brightness': 'luminosité',
                'increased': 'augmenté',
                'decreased': 'diminué',
                'muted': 'muet',
                'unmuted': 'son activé',
            }
        ),
        'de': LanguageConfig(
            code='de',
            name='German',
            tts_voice='Microsoft Hedda Desktop',  # German voice
            sr_code='de-DE',
            greeting='Hallo',
            responses={
                'yes': 'Ja',
                'no': 'Nein',
                'ok': 'Okay',
                'sorry': 'Entschuldigung, das habe ich nicht verstanden',
                'error': 'Ein Fehler ist aufgetreten',
                'not_found': 'Das konnte ich nicht finden',
                'done': 'Fertig',
                'opening': 'Öffne',
                'closing': 'Schließe',
                'setting': 'Stelle ein',
                'volume': 'Lautstärke',
                'brightness': 'Helligkeit',
                'increased': 'erhöht',
                'decreased': 'verringert',
                'muted': 'stummgeschaltet',
                'unmuted': 'Ton aktiviert',
            }
        ),
    }
    
    # Command translations for recognition
    COMMAND_TRANSLATIONS = {
        'hi': {
            'खोलो': 'open',
            'बंद करो': 'close',
            'आवाज़ बढ़ाओ': 'increase volume',
            'आवाज़ कम करो': 'decrease volume',
            'म्यूट करो': 'mute',
            'समय': 'time',
            'मौसम': 'weather',
            'स्क्रीनशॉट': 'screenshot',
            'बंद': 'shutdown',
        },
        'es': {
            'abrir': 'open',
            'cerrar': 'close',
            'subir volumen': 'increase volume',
            'bajar volumen': 'decrease volume',
            'silenciar': 'mute',
            'hora': 'time',
            'clima': 'weather',
            'captura': 'screenshot',
            'apagar': 'shutdown',
        },
        'fr': {
            'ouvrir': 'open',
            'fermer': 'close',
            'augmenter le volume': 'increase volume',
            'baisser le volume': 'decrease volume',
            'muet': 'mute',
            'heure': 'time',
            'météo': 'weather',
            'capture': 'screenshot',
            'éteindre': 'shutdown',
        },
        'de': {
            'öffnen': 'open',
            'schließen': 'close',
            'lauter': 'increase volume',
            'leiser': 'decrease volume',
            'stumm': 'mute',
            'zeit': 'time',
            'wetter': 'weather',
            'screenshot': 'screenshot',
            'herunterfahren': 'shutdown',
        },
    }
    
    def __init__(self):
        self.current_language = 'en'
        self._available_voices = []
        self._detect_available_voices()
    
    def _detect_available_voices(self):
        """Detect available TTS voices on system"""
        try:
            import pyttsx3
            engine = pyttsx3.init()
            voices = engine.getProperty('voices')
            self._available_voices = [v.name for v in voices]
            engine.stop()
            logger.info(f"Available voices: {self._available_voices}")
        except Exception as e:
            logger.error(f"Failed to detect voices: {e}")
    
    def set_language(self, lang_code: str) -> bool:
        """
        Set the current language
        
        Args:
            lang_code: Language code (en, hi, es, fr, de)
            
        Returns:
            True if language was set successfully
        """
        if lang_code in self.LANGUAGES:
            self.current_language = lang_code
            logger.info(f"Language set to: {self.LANGUAGES[lang_code].name}")
            return True
        return False
    
    def get_language(self) -> LanguageConfig:
        """Get current language configuration"""
        return self.LANGUAGES.get(self.current_language, self.LANGUAGES['en'])
    
    def get_response(self, key: str) -> str:
        """Get a response in current language"""
        lang = self.get_language()
        return lang.responses.get(key, key)
    
    def get_greeting(self) -> str:
        """Get greeting in current language"""
        return self.get_language().greeting
    
    def get_tts_voice(self) -> str:
        """Get TTS voice for current language"""
        lang = self.get_language()
        
        # Check if preferred voice is available
        if lang.tts_voice in self._available_voices:
            return lang.tts_voice
        
        # Try to find any voice for this language
        for voice in self._available_voices:
            if lang.code in voice.lower() or lang.name.lower() in voice.lower():
                return voice
        
        # Fallback to default
        return self._available_voices[0] if self._available_voices else None
    
    def get_sr_language(self) -> str:
        """Get speech recognition language code"""
        return self.get_language().sr_code
    
    def translate_command(self, command: str) -> str:
        """
        Translate command from current language to English
        
        Args:
            command: Command in current language
            
        Returns:
            Translated command in English
        """
        if self.current_language == 'en':
            return command
        
        translations = self.COMMAND_TRANSLATIONS.get(self.current_language, {})
        
        # Check for exact matches
        command_lower = command.lower()
        for native, english in translations.items():
            if native in command_lower:
                command_lower = command_lower.replace(native, english)
        
        return command_lower
    
    def get_available_languages(self) -> Dict[str, str]:
        """Get dictionary of available languages"""
        return {code: lang.name for code, lang in self.LANGUAGES.items()}
    
    def format_response(self, template: str, **kwargs) -> str:
        """
        Format a response with language-specific words
        
        Args:
            template: Response template
            **kwargs: Values to insert
            
        Returns:
            Formatted response
        """
        lang = self.get_language()
        
        # Replace common keys with translated versions
        for key, value in kwargs.items():
            if key in lang.responses:
                kwargs[key] = lang.responses[key]
        
        return template.format(**kwargs)
