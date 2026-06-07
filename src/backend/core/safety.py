"""
safety.py — Destructive-action confirmation gate (defence-grade HMI safety).

Atlas can shut down, restart, or empty the Recycle Bin from a single spoken
phrase. In an operational / unattended setting, a single ASR misfire ("...shut
down..." overheard from ambient speech) must NOT silently trigger an
irreversible action. This module enforces an explicit two-step protocol in front
of that destructive subset:

    user: "shutdown"
    atlas: "Please confirm: shut down the computer? Say 'yes' to proceed."
    user: "yes"            -> action runs
    user: anything else    -> action is discarded

A staged action also expires after `ttl_seconds`, so a forgotten confirmation
can never fire later.

Design:
- Pure standard library — no Windows / sklearn imports — so it is fully unit
  testable on CI and on any OS.
- `clock` is injectable for deterministic tests of TTL expiry.
- Thread-safe: the assistant updates this from voice, text, and tray threads.
- Stateless w.r.t. execution: it never runs anything. It only decides whether a
  command should PASS through, be STAGED (ask first), or be EXECUTED (a staged
  command was just confirmed). The existing CommandProcessor remains the single
  execution path.
"""
import re
import time
import threading
from dataclasses import dataclass
from typing import Callable, Dict, Optional, Pattern


# Canonical label -> phrase replayed through CommandProcessor on confirmation.
# The phrase must match an existing regex handler so execution reuses the one
# code path (no duplicated shutdown/restart logic).
DESTRUCTIVE_CANONICAL: Dict[str, str] = {
    "shutdown": "shutdown",
    "restart": "restart",
    "empty_recycle": "empty recycle bin",
}

# Human-readable confirmation prompts.
_PROMPTS: Dict[str, str] = {
    "shutdown": "Please confirm: shut down the computer? Say 'yes' to proceed or 'no' to cancel.",
    "restart": "Please confirm: restart the computer? Say 'yes' to proceed or 'no' to cancel.",
    "empty_recycle": "Please confirm: permanently empty the Recycle Bin? Say 'yes' to proceed or 'no' to cancel.",
}


@dataclass
class SafetyDecision:
    """Outcome of ConfirmationGuard.evaluate().

    kind:
      "pass"     -> not destructive (or guard disabled); route normally.
      "respond"  -> return `response` to the user now; nothing was executed
                    (a confirmation prompt, a cancellation, or an expiry note).
      "execute"  -> a staged action was just confirmed; route `command`
                    (a canonical destructive phrase) through the normal pipeline.
    """
    kind: str
    response: str = ""
    command: str = ""
    label: str = ""


class ConfirmationGuard:
    """Stages destructive commands and requires an explicit second confirmation."""

    # Match destructive intents at the (already lower-cased) text level. Kept
    # deliberately tight so non-destructive commands are never gated.
    DESTRUCTIVE: Dict[str, Pattern] = {
        "shutdown": re.compile(
            r"\b(shut\s*down|shutdown|power\s*off|turn\s*off\s*(the\s*)?(pc|computer|system))\b"),
        "restart": re.compile(r"\b(restart|reboot)\b"),
        "empty_recycle": re.compile(r"\b(empty|clear)\s*(the\s*)?recycle\s*bin\b"),
    }

    _CONFIRM = re.compile(
        r"^(yes|yeah|yep|yup|confirm|confirmed|do it|go ahead|proceed|affirmative|"
        r"sure|ok|okay|yes please)\b")
    _DENY = re.compile(
        r"^(no|nope|nah|cancel|abort|stop|don'?t|do not|never\s*mind|negative)\b")

    def __init__(self, require_confirmation: bool = True,
                 ttl_seconds: float = 30.0,
                 clock: Callable[[], float] = time.time):
        self.require_confirmation = require_confirmation
        self.ttl_seconds = ttl_seconds
        self._clock = clock
        self._lock = threading.Lock()
        self._pending_label: Optional[str] = None
        self._pending_command: Optional[str] = None
        self._staged_at: float = 0.0

    # ----- introspection (telemetry / tests) -----

    def is_pending(self) -> bool:
        with self._lock:
            return self._pending_label is not None and self._fresh_locked()

    def pending_label(self) -> Optional[str]:
        with self._lock:
            return self._pending_label if self._fresh_locked() else None

    def _fresh_locked(self) -> bool:
        return self._staged_at > 0 and (self._clock() - self._staged_at) <= self.ttl_seconds

    def _clear_locked(self):
        self._pending_label = None
        self._pending_command = None
        self._staged_at = 0.0

    def clear(self):
        with self._lock:
            self._clear_locked()

    # ----- classification -----

    def classify_destructive(self, command: str) -> Optional[str]:
        """Return the destructive label for a command, or None."""
        text = (command or "").lower().strip()
        if not text:
            return None
        # "cancel shutdown" / "cancel restart" must NOT be treated as destructive.
        if re.match(r"^\s*cancel\b", text):
            return None
        for label, pattern in self.DESTRUCTIVE.items():
            if pattern.search(text):
                return label
        return None

    # ----- main entry point -----

    def evaluate(self, command: str) -> SafetyDecision:
        """Decide how a command should be handled w.r.t. destructive safety.

        Called once at the top of the routing pipeline, after wake-word/
        translation/context preprocessing.
        """
        text = (command or "").lower().strip()

        with self._lock:
            # 1) A staged action is awaiting confirmation.
            if self._pending_label is not None:
                if not self._fresh_locked():
                    self._clear_locked()  # expired; fall through to treat as new
                elif self._CONFIRM.match(text):
                    label = self._pending_label
                    canonical = self._pending_command
                    self._clear_locked()
                    return SafetyDecision(kind="execute", command=canonical, label=label)
                elif self._DENY.match(text):
                    label = self._pending_label
                    self._clear_locked()
                    return SafetyDecision(
                        kind="respond",
                        response=f"Cancelled. I will not {label.replace('_', ' ')}.",
                        label=label)
                else:
                    # Neither yes nor no while pending: drop the stale stage and
                    # let the new utterance be handled normally below.
                    self._clear_locked()

            # 2) New command: stage it if destructive and confirmation is required.
            label = self.classify_destructive(text)
            if label and self.require_confirmation:
                self._pending_label = label
                self._pending_command = DESTRUCTIVE_CANONICAL[label]
                self._staged_at = self._clock()
                return SafetyDecision(
                    kind="respond", response=_PROMPTS[label], label=label)

        # 3) Not destructive (or confirmation disabled): route normally.
        return SafetyDecision(kind="pass", command=command)

    def stage_from_tool(self, label: str) -> str:
        """Stage a destructive action requested by the LLM tool path and return
        the confirmation prompt. The user's next 'yes' is caught by evaluate()."""
        if label not in DESTRUCTIVE_CANONICAL:
            return ""
        with self._lock:
            self._pending_label = label
            self._pending_command = DESTRUCTIVE_CANONICAL[label]
            self._staged_at = self._clock()
        return _PROMPTS[label]
