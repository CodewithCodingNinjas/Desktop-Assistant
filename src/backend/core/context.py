"""
Conversation context for follow-up / pronoun resolution.

Atlas otherwise treats every utterance as standalone. This small layer remembers
the *last* turn so natural follow-ups resolve into concrete commands:
    "increase volume" -> "more"      => "increase volume"
    "increase volume" -> "less"      => "decrease volume"
    "open chrome"      -> "close it" => "close chrome"

It is a thin pre-processor: resolve() rewrites a recognized follow-up into a full
command (which then runs through the normal regex/classifier/Gemini pipeline), or
returns None so the utterance passes through unchanged. Nothing here executes
commands — it only rewrites text.
"""
import re
import time
import threading
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class ConversationContext:
    """Remembers the last successful turn and resolves follow-up utterances."""

    TTL_SECONDS = 90  # context older than this is stale and ignored

    # Action categories (CommandResult.action) that a "more"/"again" can repeat.
    REPEATABLE_ACTIONS = {"volume", "brightness", "media", "scroll"}

    # Follow-up trigger phrases (whole-utterance, after lowering/stripping).
    _CONTINUE = re.compile(
        r'^(more|again|once more|keep going|continue|a (bit|little) more|'
        r'do it again|same again|repeat( that)?)$'
    )
    _OPPOSITE = re.compile(
        r'^(less|a (bit|little) less|the other way|reverse|opposite|'
        r'go back|other direction)$'
    )
    # "close it", "open it again", "mute it", "minimize it"
    _PRONOUN_VERB = re.compile(
        r'^(open|close|launch|start|quit|exit|minimize|maximize|restore|mute)'
        r'\s+(it|that|this)(\s+again)?$'
    )
    _CLEAR = re.compile(r'^(stop|never ?mind|forget it|cancel that|nothing)$')

    def __init__(self):
        self._lock = threading.Lock()
        self.last_command: str = ""
        self.last_action: str = ""
        self.last_intent: str = ""
        self.last_entity: str = ""
        self.last_response: str = ""
        self.updated_at: float = 0.0

    # ----- state -----

    def update(self, command: str, action: str = "", response: str = "",
               intent: str = "", entity: str = ""):
        with self._lock:
            self.last_command = command or ""
            self.last_action = action or ""
            self.last_response = response or ""
            if intent:
                self.last_intent = intent
            if entity:
                self.last_entity = entity
            self.updated_at = time.time()

    def is_fresh(self) -> bool:
        return self.updated_at > 0 and (time.time() - self.updated_at) <= self.TTL_SECONDS

    def clear(self):
        with self._lock:
            self.last_command = ""
            self.last_action = ""
            self.last_intent = ""
            self.last_entity = ""
            self.last_response = ""
            self.updated_at = 0.0

    # ----- resolution -----

    def is_clear_phrase(self, command: str) -> bool:
        return bool(self._CLEAR.match((command or "").lower().strip()))

    def resolve(self, command: str) -> Optional[str]:
        """Rewrite a follow-up utterance into a full command, or None."""
        if not command or not self.is_fresh():
            return None

        text = command.lower().strip()

        # "more" / "again" -> repeat last repeatable command verbatim.
        if self._CONTINUE.match(text):
            if self.last_action in self.REPEATABLE_ACTIONS and self.last_command:
                return self.last_command
            return None

        # "less" / "the other way" -> invert last volume/brightness direction.
        if self._OPPOSITE.match(text):
            return self._invert_last()

        # "close it" / "open it again" -> apply the verb to the last entity.
        m = self._PRONOUN_VERB.match(text)
        if m and self.last_entity:
            verb = m.group(1)
            return f"{verb} {self.last_entity}"

        return None

    def _invert_last(self) -> Optional[str]:
        """Map the last volume/brightness command to its opposite direction."""
        lc = self.last_command.lower()
        if self.last_action == "volume":
            if "increase" in lc or "up" in lc or "raise" in lc or "louder" in lc:
                return "decrease volume"
            if "decrease" in lc or "down" in lc or "lower" in lc or "quieter" in lc:
                return "increase volume"
        elif self.last_action == "brightness":
            if "increase" in lc or "up" in lc or "raise" in lc or "brighter" in lc:
                return "decrease brightness"
            if "decrease" in lc or "down" in lc or "lower" in lc or "dimmer" in lc:
                return "increase brightness"
        return None
