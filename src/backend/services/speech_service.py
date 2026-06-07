"""
Speech Service - Handles speech recognition and text-to-speech
"""
import speech_recognition as sr
import pyttsx3
import threading
import queue
import logging
from typing import Optional, Callable, List

from ..core.config import (
    TTS_RATE, TTS_VOLUME, TTS_VOICE_INDEX,
    SPEECH_RECOGNITION_TIMEOUT, SPEECH_RECOGNITION_PHRASE_LIMIT,
    MICROPHONE_INDEX
)
from ..core.events import event_bus, EventType

logger = logging.getLogger(__name__)


class TextToSpeech:
    """Text-to-Speech engine with queue support"""
    
    def __init__(self, voice_name: Optional[str] = None):
        self.engine = None
        self.speech_queue = queue.Queue()
        self.is_speaking = False
        self._running = True
        self._lock = threading.Lock()
        self._voice_name = voice_name
        self._start_speech_thread()
    
    def _create_engine(self):
        """Create and configure a new TTS engine"""
        engine = pyttsx3.init()
        engine.setProperty('rate', TTS_RATE)
        engine.setProperty('volume', TTS_VOLUME)
        
        voices = engine.getProperty('voices')
        if self._voice_name and self._set_engine_voice_by_name(engine, self._voice_name):
            return engine

        if voices and len(voices) > TTS_VOICE_INDEX:
            engine.setProperty('voice', voices[TTS_VOICE_INDEX].id)
        return engine

    def _set_engine_voice_by_name(self, engine, voice_name: str) -> bool:
        """Try setting voice by matching voice name or id."""
        voices = engine.getProperty('voices') or []
        preferred = voice_name.lower().strip()
        for voice in voices:
            voice_name_lower = (voice.name or '').lower()
            voice_id_lower = (voice.id or '').lower()
            if preferred in voice_name_lower or preferred in voice_id_lower:
                engine.setProperty('voice', voice.id)
                return True
        return False
    
    def _start_speech_thread(self):
        """Start background thread for speech processing"""
        self.speech_thread = threading.Thread(target=self._process_queue, daemon=True)
        self.speech_thread.start()
    
    def _process_queue(self):
        """Process speech queue in background"""
        # Create engine in this thread (pyttsx3 works best when engine is created in the same thread that uses it)
        self.engine = self._create_engine()
        logger.info("TTS engine initialized in speech thread")
        
        while self._running:
            try:
                text = self.speech_queue.get(timeout=0.5)
                if text is None:
                    break
                    
                self.is_speaking = True
                event_bus.emit_simple(EventType.ASSISTANT_SPEAKING, text)
                
                try:
                    logger.debug(f"TTS processing: {text[:50]}...")
                    self.engine.say(text)
                    self.engine.runAndWait()
                    logger.debug("TTS finished speaking")
                except Exception as e:
                    logger.error(f"TTS Error: {e}")
                    # Reinitialize engine on error
                    try:
                        self.engine = self._create_engine()
                        logger.info("TTS engine reinitialized after error")
                    except Exception as e2:
                        logger.error(f"Failed to reinitialize TTS: {e2}")
                finally:
                    self.is_speaking = False
                    event_bus.emit_simple(EventType.ASSISTANT_DONE_SPEAKING)
                    self.speech_queue.task_done()
                    
            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"Speech thread error: {e}")
    
    def speak(self, text: str, wait: bool = False):
        """Convert text to speech"""
        # Prevent duplicate speech - skip if same text was just spoken
        import time
        current_time = time.time()
        
        # Skip if same text within 3 seconds
        if hasattr(self, '_last_spoken_text') and hasattr(self, '_last_spoken_time'):
            if (self._last_spoken_text == text and 
                current_time - self._last_spoken_time < 3.0):
                logger.debug(f"Skipping duplicate speech: {text[:30]}...")
                return
        
        self._last_spoken_text = text
        self._last_spoken_time = current_time
        
        logger.info(f"Speaking: {text}")
        
        if wait:
            # For synchronous speech, create a temporary engine
            with self._lock:
                temp_engine = self._create_engine()
                self.is_speaking = True
                event_bus.emit_simple(EventType.ASSISTANT_SPEAKING, text)
                try:
                    temp_engine.say(text)
                    temp_engine.runAndWait()
                finally:
                    self.is_speaking = False
                    event_bus.emit_simple(EventType.ASSISTANT_DONE_SPEAKING)
                    temp_engine.stop()
        else:
            self.speech_queue.put(text)
            logger.debug(f"Added to speech queue, size: {self.speech_queue.qsize()}")
    
    def stop(self):
        """Stop speaking"""
        try:
            self.engine.stop()
        except:
            pass
    
    def shutdown(self):
        """Shutdown the TTS engine"""
        self._running = False
        self.speech_queue.put(None)
        self.stop()
    
    def get_voices(self):
        """Get available voices"""
        return self.engine.getProperty('voices')
    
    def set_voice(self, index: int) -> bool:
        """Set voice by index"""
        voices = self.engine.getProperty('voices')
        if 0 <= index < len(voices):
            self.engine.setProperty('voice', voices[index].id)
            self._voice_name = voices[index].name
            return True
        return False

    def set_voice_by_name(self, voice_name: str) -> bool:
        """Set voice by preferred name/id match."""
        self._voice_name = voice_name
        if self.engine is None:
            return True
        return self._set_engine_voice_by_name(self.engine, voice_name)
    
    def set_rate(self, rate: int):
        """Set speech rate"""
        self.engine.setProperty('rate', rate)
    
    def set_volume(self, volume: float):
        """Set speech volume (0.0 to 1.0)"""
        self.engine.setProperty('volume', max(0.0, min(1.0, volume)))


class SpeechRecognizer:
    """Speech recognition service"""

    # Sentinel returned when recognition cannot run at all (e.g. FLAC encoder
    # missing). Distinct from "" which means "listened but heard nothing".
    RECOGNITION_UNAVAILABLE = "__recognition_unavailable__"

    def __init__(self, recognition_languages: Optional[List[str]] = None):
        self.recognizer = sr.Recognizer()
        self.microphone = None
        self.is_listening = False
        self.recognition_languages = recognition_languages or ['en-IN', 'hi-IN', 'en-US']
        self._initialize_microphone()

    def set_recognition_languages(self, languages: List[str]):
        """Set language fallback order for speech recognition."""
        cleaned = []
        seen = set()
        for lang in languages:
            if not lang:
                continue
            normalized = lang.strip()
            if not normalized or normalized in seen:
                continue
            seen.add(normalized)
            cleaned.append(normalized)
        if cleaned:
            self.recognition_languages = cleaned

    def _recognize_with_fallback(self, audio) -> str:
        """Try recognition in configured language order."""
        for lang in self.recognition_languages:
            try:
                text = self.recognizer.recognize_google(audio, language=lang)
                if text:
                    logger.info(f"Recognized ({lang}): {text}")
                    return text
            except sr.UnknownValueError:
                continue
        raise sr.UnknownValueError()
    
    def _initialize_microphone(self):
        """Initialize and calibrate microphone"""
        try:
            self.microphone = sr.Microphone(device_index=MICROPHONE_INDEX)
            self._calibrate()
            logger.info("Microphone initialized")
        except Exception as e:
            logger.error(f"Microphone error: {e}")
            event_bus.emit_simple(EventType.ERROR, f"Microphone error: {e}")
    
    def _calibrate(self):
        """Calibrate for ambient noise"""
        try:
            with self.microphone as source:
                logger.info("Calibrating microphone...")
                self.recognizer.adjust_for_ambient_noise(source, duration=1)
                logger.info("Microphone calibrated")
        except Exception as e:
            logger.error(f"Calibration error: {e}")
    
    def listen(self, timeout: int = None, phrase_limit: int = None) -> str:
        """Listen for speech and convert to text"""
        if self.microphone is None:
            return ""
        
        timeout = timeout or SPEECH_RECOGNITION_TIMEOUT
        phrase_limit = phrase_limit or SPEECH_RECOGNITION_PHRASE_LIMIT
        
        try:
            with self.microphone as source:
                self.is_listening = True
                event_bus.emit_simple(EventType.LISTENING_STARTED)
                
                audio = self.recognizer.listen(
                    source,
                    timeout=timeout,
                    phrase_time_limit=phrase_limit
                )
                
                self.is_listening = False
                event_bus.emit_simple(EventType.LISTENING_STOPPED)
                
                # Recognize speech
                text = self._recognize_with_fallback(audio)
                event_bus.emit_simple(EventType.SPEECH_RECOGNIZED, text)
                return text.lower()
                
        except sr.WaitTimeoutError:
            logger.debug("No speech detected")
            self.is_listening = False
            event_bus.emit_simple(EventType.LISTENING_STOPPED)
            return ""
        except sr.UnknownValueError:
            logger.debug("Could not understand audio")
            event_bus.emit_simple(EventType.SPEECH_ERROR, "Couldn't understand")
            self.is_listening = False
            event_bus.emit_simple(EventType.LISTENING_STOPPED)
            return ""
        except sr.RequestError as e:
            logger.error(f"Speech service error: {e}")
            event_bus.emit_simple(EventType.SPEECH_ERROR, "Service unavailable")
            self.is_listening = False
            event_bus.emit_simple(EventType.LISTENING_STOPPED)
            return ""
        except OSError as e:
            # Typically "[WinError 2]" when the bundled FLAC encoder is missing
            # (recognize_google converts audio to FLAC via flac.exe). Surface a
            # clear message instead of returning "" and silently re-looping.
            logger.error(f"Recognition setup error (likely missing FLAC encoder): {e}")
            event_bus.emit_simple(EventType.SPEECH_ERROR, "FLAC encoder missing")
            self.is_listening = False
            event_bus.emit_simple(EventType.LISTENING_STOPPED)
            return self.RECOGNITION_UNAVAILABLE
        except Exception as e:
            logger.error(f"Recognition error: {e}")
            self.is_listening = False
            event_bus.emit_simple(EventType.LISTENING_STOPPED)
            return ""
    
    def listen_in_background(self, callback: Callable):
        """Start background listening"""
        def bg_callback(recognizer, audio):
            try:
                text = self._recognize_with_fallback(audio)
                callback(text.lower())
            except:
                pass
        
        self.stop_listening = self.recognizer.listen_in_background(
            self.microphone, bg_callback
        )
    
    def stop_background_listening(self):
        """Stop background listening"""
        if hasattr(self, 'stop_listening'):
            self.stop_listening(wait_for_stop=False)
    
    @staticmethod
    def list_microphones():
        """List available microphones"""
        return sr.Microphone.list_microphone_names()


class SpeechService:
    """Combined speech service for the assistant"""

    # Re-exported so callers (assistant/UI) can compare without importing the
    # inner class directly.
    RECOGNITION_UNAVAILABLE = SpeechRecognizer.RECOGNITION_UNAVAILABLE

    def __init__(self, recognition_languages: Optional[List[str]] = None, tts_voice_name: Optional[str] = None):
        self.tts = TextToSpeech(voice_name=tts_voice_name)
        self.recognizer = SpeechRecognizer(recognition_languages=recognition_languages)
    
    def speak(self, text: str, wait: bool = False):
        """Speak text"""
        self.tts.speak(text, wait)
    
    def listen(self) -> str:
        """Listen for speech"""
        return self.recognizer.listen()

    def set_recognition_languages(self, languages: List[str]):
        """Update speech recognition language fallback order."""
        self.recognizer.set_recognition_languages(languages)

    def set_tts_voice_by_name(self, voice_name: str) -> bool:
        """Set TTS voice by language-specific voice name."""
        return self.tts.set_voice_by_name(voice_name)
    
    def is_speaking(self) -> bool:
        """Check if currently speaking"""
        return self.tts.is_speaking
    
    def is_listening(self) -> bool:
        """Check if currently listening"""
        return self.recognizer.is_listening
    
    def stop_speaking(self):
        """Stop current speech"""
        self.tts.stop()
    
    def shutdown(self):
        """Shutdown speech services"""
        self.tts.shutdown()
        self.recognizer.stop_background_listening()
