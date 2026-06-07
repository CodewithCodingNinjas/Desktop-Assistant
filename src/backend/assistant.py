"""
Atlas Assistant - Core Engine
"""
import threading
import time
import logging
from typing import Optional

from .core.config import (
    ASSISTANT_NAME, WAKE_WORD, USER_NAME,
    REQUIRE_CONFIRMATION, CONFIRMATION_TTL_SECONDS,
)
from .core.events import event_bus, EventType
from .core.context import ConversationContext
from .core.safety import ConfirmationGuard
from .services import (
    SpeechService, SystemService, AppLauncher,
    UtilityService, CommandProcessor,
    NewsService, LanguageService, MemoryService, NLPService,
    AgentService
)
from .learning import LearningService

logger = logging.getLogger(__name__)


class AtlasAssistant:
    """Main Assistant Engine"""
    
    def __init__(self):
        self.running = False
        self._initialized = False
        self.speech: Optional[SpeechService] = None
        self.system: Optional[SystemService] = None
        self.launcher: Optional[AppLauncher] = None
        self.utilities: Optional[UtilityService] = None
        self.processor: Optional[CommandProcessor] = None
        # New services
        self.news: Optional[NewsService] = None
        self.language: Optional[LanguageService] = None
        self.memory: Optional[MemoryService] = None
        self.nlp: Optional[NLPService] = None
        self.agent: Optional[AgentService] = None
        self.learning: Optional[LearningService] = None
        self.context: Optional[ConversationContext] = None
        self.safety: Optional[ConfirmationGuard] = None
        # Live routing telemetry — complements the offline eval/benchmark.py.
        # Lets you report at runtime what fraction of commands were served
        # on-device (regex + local model) vs. sent to the cloud LLM.
        self.route_stats = {"regex": 0, "local_model": 0,
                            "gemini": 0, "unhandled": 0, "total": 0}
    
    def initialize(self, callback=None):
        """Initialize all services"""
        def _init():
            try:
                if callback:
                    callback("Loading memory...", 5)
                self.memory = MemoryService()
                self.memory.new_session()

                # Conversational context for follow-ups ("more", "close it").
                # No external deps, so create it up front.
                self.context = ConversationContext()

                # Destructive-action confirmation gate (shutdown/restart/empty
                # recycle bin). Pure stdlib, so also created up front.
                self.safety = ConfirmationGuard(
                    require_confirmation=REQUIRE_CONFIRMATION,
                    ttl_seconds=CONFIRMATION_TTL_SECONDS,
                )
                
                if callback:
                    callback("Initializing language service...", 10)
                self.language = LanguageService()
                
                # Read persisted language; speech config is applied after speech initializes.
                saved_lang = self.memory.get_setting('language', 'en')
                self.language.set_language(saved_lang)
                
                if callback:
                    callback("Initializing speech engine...", 20)
                self.speech = SpeechService()

                # Apply language-specific STT/TTS runtime settings.
                self.set_language(saved_lang, persist=False)
                
                if callback:
                    callback("Initializing NLP engine...", 30)
                self.nlp = NLPService()

                if callback:
                    callback("Initializing learning model...", 35)
                self.learning = LearningService()
                self.learning.initialize()
                
                if callback:
                    callback("Initializing system controls...", 40)
                self.system = SystemService()
                
                if callback:
                    callback("Initializing app launcher...", 55)
                self.launcher = AppLauncher()
                
                if callback:
                    callback("Initializing utilities...", 70)
                self.utilities = UtilityService()
                
                if callback:
                    callback("Initializing news service...", 80)
                self.news = NewsService()
                
                if callback:
                    callback("Initializing AI agent...", 92)
                self.agent = AgentService()
                self.agent.initialize(assistant=self)
                
                if callback:
                    callback("Initializing command processor...", 96)
                self.processor = CommandProcessor(self)
                
                self._initialized = True
                self.running = True
                
                if callback:
                    callback("Ready!", 100)
                
                event_bus.emit_simple(EventType.ASSISTANT_READY)
                logger.info("Atlas Assistant initialized")
                
            except Exception as e:
                logger.error(f"Initialization error: {e}")
                import traceback
                traceback.print_exc()
                event_bus.emit_simple(EventType.ERROR, str(e))
        
        # Run initialization in background
        threading.Thread(target=_init, daemon=True).start()
    
    def greet(self):
        """Greet the user"""
        greeting = self.utilities.time.get_greeting()
        
        # Use name from memory if available
        user_name = USER_NAME
        if self.memory:
            saved_name = self.memory.get_user_name()
            if saved_name:
                user_name = saved_name
        
        # Use language-appropriate greeting
        if self.language:
            lang_greeting = self.language.get_greeting()
            message = f"{lang_greeting}! {greeting}, {user_name}! I'm {ASSISTANT_NAME}. How can I help you?"
        else:
            message = f"{greeting}, {user_name}! I'm {ASSISTANT_NAME}. How can I help you?"
        
        self.speak(message)
        return message
    
    def speak(self, text: str, wait: bool = False):
        """Speak text"""
        if self.speech:
            self.speech.speak(text, wait)
    
    def listen(self) -> str:
        """Listen for command"""
        if self.speech:
            return self.speech.listen()
        return ""

    @staticmethod
    def is_recognition_unavailable(text: str) -> bool:
        """True if listen() returned the 'recognition engine unavailable' sentinel."""
        return text == SpeechService.RECOGNITION_UNAVAILABLE

    def _get_recognition_language_order(self, lang_code: str) -> list[str]:
        """Build STT fallback order so Hindi/English both stay usable."""
        fallback_map = {
            'en': ['en-IN', 'en-US', 'hi-IN'],
            'hi': ['hi-IN', 'en-IN', 'en-US'],
            'es': ['es-ES', 'en-US'],
            'fr': ['fr-FR', 'en-US'],
            'de': ['de-DE', 'en-US'],
        }

        ordered = fallback_map.get(lang_code, ['en-US'])
        if self.language:
            sr_code = self.language.get_sr_language()
            if sr_code and sr_code not in ordered:
                ordered.insert(0, sr_code)

        unique = []
        seen = set()
        for code in ordered:
            if code and code not in seen:
                seen.add(code)
                unique.append(code)
        return unique

    def set_language(self, lang_code: str, persist: bool = True) -> bool:
        """Set language and apply TTS/STT runtime configuration."""
        if not self.language:
            return False

        if not self.language.set_language(lang_code):
            return False

        if self.speech:
            recognition_order = self._get_recognition_language_order(lang_code)
            self.speech.set_recognition_languages(recognition_order)

            preferred_voice = self.language.get_tts_voice()
            if preferred_voice:
                self.speech.set_tts_voice_by_name(preferred_voice)

        if persist and self.memory:
            self.memory.set_setting('language', lang_code)

        return True
    
    def process_command(self, command: str) -> str:
        """Process a command and return response"""
        if not command or not self.processor:
            return ""

        t0 = time.perf_counter()

        # Remove wake word if present
        if WAKE_WORD.lower() in command.lower():
            command = command.lower().replace(WAKE_WORD.lower(), "").strip()

        if not command:
            return "Yes? How can I help?"

        # Apply learned shortcuts/corrections
        if self.memory:
            command = self.memory.apply_learning(command)

        # Translate if not English
        if self.language and self.language.current_language != 'en':
            command = self.language.translate_command(command)

        # ---- Conversational context: resolve follow-ups before routing ----
        if self.context:
            # "stop"/"never mind" clears context (and is otherwise harmless).
            if self.context.is_clear_phrase(command):
                self.context.clear()
            elif self.context.is_fresh():
                rewritten = self.context.resolve(command)
                if rewritten:
                    logger.info(f"[context] '{command}' -> '{rewritten}'")
                    command = rewritten

        # ---- Safety gate: stage destructive actions for explicit confirmation ----
        # Runs before any tier so shutdown/restart/empty-recycle cannot fire from a
        # single (possibly misheard) utterance. A confirmed action falls through to
        # Tier 1 via its canonical phrase, so execution still uses one code path.
        if self.safety:
            decision = self.safety.evaluate(command)
            if decision.kind == "respond":
                return decision.response  # prompt / cancellation / expiry
            if decision.kind == "execute":
                logger.info(f"[safety] confirmed -> {decision.label}")
                command = decision.command

        # ---- Tier 1: fast, offline, deterministic regex processor ----
        # (volume, brightness, open app, lock, etc.) — no API latency.
        result = self.processor.process(command)
        if result.success:
            self._tally("regex")
            logger.info(f"[route] regex -> {result.action} "
                        f"[timing] {(time.perf_counter()-t0)*1000:.0f}ms")
            # Bookkeeping (context/memory) runs off the hot path so the response
            # is returned/spoken immediately.
            self._post_process(command, action=result.action,
                               response=result.response)
            return result.response

        # ---- Tier 2: local learned classifier (skips the API entirely) ----
        # Only reached when the regex layer missed. If the model is confident the
        # command maps to a known intent, replay its canonical phrase through the
        # regex processor so execution reuses the existing handlers.
        if self.learning and self.learning.is_ready:
            label, confidence = self.learning.classify(command)
            if label and confidence >= self.learning.confidence_threshold:
                canonical = self.learning.canonical_for(label)
                if canonical:
                    retry = self.processor.process(canonical)
                    if retry.success:
                        self._tally("local_model")
                        logger.info(
                            f"[route] local-model -> {label} ({confidence:.2f}) "
                            f"via '{canonical}' [timing] {(time.perf_counter()-t0)*1000:.0f}ms"
                        )
                        self._post_process(command, action=retry.action,
                                           response=retry.response, intent=label)
                        return retry.response
                # Arg-bearing intent (open_app/web_search/...): we recognised the
                # intent but can't reconstruct the argument, so fall through to
                # Gemini, which can extract it.

        # ---- Tier 3: Gemini agent fallback (only for genuinely novel input) ----
        if self.agent and self.agent.is_ready:
            try:
                agent_response = self.agent.chat(command, use_tools=True)
                if agent_response.content:
                    self._tally("gemini")
                    logger.info(f"[route] gemini "
                                f"[timing] {(time.perf_counter()-t0)*1000:.0f}ms")
                    # Learn the phrasing + bookkeeping off the hot path so the
                    # spoken reply isn't delayed by the (slow) retrain/save.
                    learned_label = self._label_from_agent_response(agent_response)
                    self._post_process(command, action=learned_label or "",
                                       response=agent_response.content,
                                       intent=learned_label or "",
                                       learn_label=learned_label)
                    return agent_response.content
            except Exception as e:
                logger.warning(f"Agent fallback failed: {e}")

        # Nothing handled it.
        self._tally("unhandled")
        if self.memory:
            self.memory.record_command(command, result.success)

        return result.response

    def _tally(self, tier: str):
        """Increment live routing telemetry for a resolved tier."""
        self.route_stats[tier] = self.route_stats.get(tier, 0) + 1
        self.route_stats["total"] = self.route_stats.get("total", 0) + 1

    def routing_summary(self) -> dict:
        """Snapshot of how commands were served this session, including the
        on-device (offline) rate = (regex + local_model) / total."""
        total = self.route_stats.get("total", 0) or 1
        offline = self.route_stats.get("regex", 0) + self.route_stats.get("local_model", 0)
        return {
            **self.route_stats,
            "offline_rate": round(offline / total, 4),
        }

    def _post_process(self, command: str, action: str = "", response: str = "",
                      intent: str = "", learn_label: Optional[str] = None):
        """Run context/memory/learn updates OFF the response hot path.

        These are bookkeeping side-effects, not needed to answer the user, so we
        do them in a daemon thread to keep perceived latency low.
        """
        def _work():
            try:
                entity = self._extract_entity(command)
                if self.context:
                    self.context.update(command, action, response,
                                        intent=intent, entity=entity)
                if learn_label and self.learning:
                    self.learning.learn(command, learn_label)
                if self.memory:
                    self.memory.record_command(command, True)
            except Exception as e:
                logger.debug(f"post-process error: {e}")

        threading.Thread(target=_work, daemon=True).start()

    def _extract_entity(self, command: str) -> str:
        """Best-effort entity (e.g. app name) for context follow-ups like
        "close it". Reuses NLPService entity extraction, falling back to a
        simple open/close/launch <name> regex."""
        try:
            if self.nlp:
                entities = self.nlp.parse(command).entities
                app = entities.get('app_name')
                if app:
                    return app.strip()
        except Exception:
            pass
        import re as _re
        m = _re.search(r'\b(?:open|close|launch|start|quit|exit)\s+(.+)',
                       command, _re.IGNORECASE)
        if m:
            # strip trailing filler so "open chrome please" -> "chrome"
            return _re.sub(r'\s+(please|now|for me)$', '', m.group(1).strip(),
                           flags=_re.IGNORECASE)
        return ""

    # Map Gemini tool-call function names -> our local intent labels, so the
    # classifier can learn phrasings that Gemini resolved via tools.
    _AGENT_TOOL_TO_LABEL = {
        "open_application": "open_app",
        "search_web": "web_search",
        "control_media": "media_play",
        "get_news": "news",
        "get_weather": "weather",
        "create_note": "create_note",
        "tell_joke": "joke",
    }

    def _label_from_agent_response(self, agent_response) -> Optional[str]:
        """Best-effort intent label from a Gemini response's tool calls.

        Only returns a label for unambiguous, no-extra-arg mappings so we don't
        poison the classifier. Volume/brightness/window/system tools are skipped
        because their action depends on an argument (increase vs decrease, etc.).
        """
        tool_calls = getattr(agent_response, "tool_calls", None)
        if not tool_calls:
            return None
        try:
            name = tool_calls[0].get("name")
        except (AttributeError, IndexError, TypeError):
            return None
        return self._AGENT_TOOL_TO_LABEL.get(name)
    
    def chat_with_agent(self, message: str) -> str:
        """Chat directly with the LLM agent for conversational responses"""
        if not self.agent or not self.agent.is_ready:
            return "My AI brain isn't ready yet. Try basic commands like 'help'."
        
        try:
            response = self.agent.chat(message, use_tools=True)
            return response.content
        except Exception as e:
            logger.error(f"Agent chat error: {e}")
            return "I'm having trouble thinking right now. Please try again."
    
    def stream_chat(self, message: str):
        """Stream a response from the LLM agent"""
        if not self.agent or not self.agent.is_ready:
            yield "My AI brain isn't ready yet."
            return
        
        try:
            for chunk in self.agent.chat_stream(message):
                yield chunk
        except Exception as e:
            logger.error(f"Agent stream error: {e}")
            yield "I'm having trouble thinking right now."
    
    def reset_conversation(self):
        """Reset the agent conversation history"""
        if self.agent:
            self.agent.reset_conversation()
    
    def execute(self, command: str) -> str:
        """Execute a command (process + speak response)"""
        response = self.process_command(command)
        if response:
            self.speak(response)
        return response
    
    def listen_and_execute(self) -> str:
        """Listen for command and execute"""
        command = self.listen()
        if command:
            return self.execute(command)
        return ""
    
    def stop(self):
        """Stop the assistant"""
        self.running = False
        if self.speech:
            self.speech.shutdown()
        if self.agent:
            self.agent.shutdown()
        logger.info("Atlas Assistant stopped")
    
    def is_speaking(self) -> bool:
        """Check if speaking"""
        return self.speech.is_speaking() if self.speech else False
    
    def is_listening(self) -> bool:
        """Check if listening"""
        return self.speech.is_listening() if self.speech else False
    
    def stop_speaking(self):
        """Stop current speech"""
        if self.speech:
            self.speech.stop_speaking()
    
    @property
    def is_ready(self) -> bool:
        """Check if initialized"""
        return self._initialized
