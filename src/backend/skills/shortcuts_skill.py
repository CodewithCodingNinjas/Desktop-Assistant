"""
ShortcutsSkill — answer "what's the shortcut for X" and recognise which
shortcut an utterance wants to execute, backed by the 280-entry dataset.

Execution itself happens in CommandProcessor via KeyboardController.send_combo;
this skill only does lookup/matching and enforces the safety rules:
  - executable=False entries (hardware Fn keys) are never offered for execution.
  - safe=False entries (Ctrl+Alt+Del, Alt+F4, permanent delete, ...) can be
    *answered* but are never returned for auto-execution.
"""
import re
import logging
from typing import Optional, Dict, List

from .shortcuts_data import SHORTCUTS

logger = logging.getLogger(__name__)

_STOPWORDS = {
    "the", "a", "an", "to", "for", "of", "my", "me", "please", "is", "what",
    "whats", "what's", "shortcut", "shortcuts", "key", "keys", "keyboard",
    "how", "do", "i", "press", "hit", "use", "which", "combination", "combo",
    "on", "in", "this", "that", "it",
}


def _tokens(text: str) -> List[str]:
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    return [w for w in words if w not in _STOPWORDS]


class ShortcutsSkill:
    """Lookup + matching over the keyboard-shortcuts dataset."""

    def __init__(self):
        # alias -> entry (exact-phrase execution lookup)
        self._alias_index: Dict[str, dict] = {}
        # keyword token-set per entry, for fuzzy question answering
        self._entries = SHORTCUTS
        for entry in self._entries:
            for alias in entry["aliases"]:
                self._alias_index[alias.lower().strip()] = entry
            # precompute a searchable token set: function + aliases
            tokenset = set(_tokens(entry["function"]))
            for alias in entry["aliases"]:
                tokenset.update(_tokens(alias))
            entry["_tokens"] = tokenset
        logger.info(f"ShortcutsSkill loaded {len(self._entries)} shortcuts")

    # ----- question answering -----

    def find_for_question(self, text: str) -> Optional[str]:
        """Answer 'what's the shortcut for X'. Returns a formatted answer or None."""
        query = _tokens(text)
        if not query:
            return None
        qset = set(query)

        best, best_score = None, 0
        for entry in self._entries:
            overlap = len(qset & entry["_tokens"])
            if not overlap:
                continue
            # prefer entries whose function is well-covered by the query
            score = overlap + (overlap / max(len(entry["_tokens"]), 1))
            if score > best_score:
                best, best_score = entry, score

        # require at least one solid keyword overlap
        if not best or best_score < 1.0:
            return None

        answer = f"{best['function']}: {best['keys']}"
        if not best["executable"]:
            answer += " (this is a hardware key — I can't press it for you)."
        elif not best["safe"]:
            answer += " (I won't press this one automatically for safety)."
        return answer

    # ----- execution matching -----

    def match_executable(self, text: str) -> Optional[dict]:
        """Return an entry to EXECUTE for this utterance, or None.

        Only returns entries that are both executable (synthesizable) and safe
        (not on the denylist). Uses exact alias match first, then a confident
        token-overlap fallback.
        """
        t = (text or "").lower().strip()
        if not t:
            return None

        # 1) exact alias match
        entry = self._alias_index.get(t)
        if entry and entry["executable"] and entry["safe"]:
            return entry

        # 2) confident fuzzy match: query tokens must fully cover an alias's tokens
        qset = set(_tokens(t))
        if not qset:
            return None
        best, best_score = None, 0.0
        for e in self._entries:
            if not (e["executable"] and e["safe"]):
                continue
            for alias in e["aliases"]:
                a = set(_tokens(alias))
                if not a:
                    continue
                # all alias tokens present in the utterance => strong signal
                if a.issubset(qset):
                    score = len(a) / max(len(qset), 1)
                    if score > best_score:
                        best, best_score = e, score
        # require the matched alias to be specific (>=2 meaningful tokens, or a
        # high coverage ratio) so single-word noise doesn't trigger keystrokes.
        if best and best_score >= 0.5:
            return best
        return None

    def is_known_but_blocked(self, text: str) -> Optional[str]:
        """If an utterance names a real shortcut we WON'T execute (unsafe or
        hardware), return an explanatory message; else None."""
        t = (text or "").lower().strip()
        entry = self._alias_index.get(t)
        if entry and not (entry["executable"] and entry["safe"]):
            if not entry["executable"]:
                return f"{entry['function']} is a hardware key ({entry['keys']}) — I can't press it."
            return f"I won't press {entry['keys']} automatically for safety, but it does: {entry['function']}."
        return None
