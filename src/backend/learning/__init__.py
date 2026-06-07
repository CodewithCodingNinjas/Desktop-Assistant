"""
Learning package — local, on-device intent learning to reduce Gemini API usage.

LearningService is the thin façade the assistant holds. It wraps IntentClassifier
and the seed data, and exposes a tiny API the routing layer uses:
    classify(text) -> (label, confidence)
    canonical_for(label) -> Optional[str]
    learn(text, label)
"""
import logging
from typing import Optional, Tuple

from .intent_classifier import IntentClassifier
from .seed_data import SEED_PHRASES, INTENT_TO_CANONICAL

logger = logging.getLogger(__name__)


class LearningService:
    """On-device intent classifier façade."""

    def __init__(self):
        # Analyzer is config-driven (evidence: eval/benchmark.py). Falls back to
        # the shipped "word" model if config can't be imported (e.g. isolated test).
        try:
            from ..core.config import INTENT_ANALYZER
            analyzer = INTENT_ANALYZER
        except Exception:
            analyzer = "word"
        self.classifier = IntentClassifier(analyzer=analyzer)
        self._ready = False

    def initialize(self) -> bool:
        """Load a persisted model, or train from seed on first run."""
        try:
            if not self.classifier.load():
                self.classifier.train_initial(SEED_PHRASES)
            self._ready = self.classifier.is_ready
            logger.info(f"LearningService ready={self._ready}")
            return self._ready
        except Exception as e:
            logger.error(f"LearningService.initialize failed: {e}")
            self._ready = False
            return False

    @property
    def is_ready(self) -> bool:
        return self._ready and self.classifier.is_ready

    @property
    def confidence_threshold(self) -> float:
        return self.classifier.CONFIDENCE_THRESHOLD

    def classify(self, text: str) -> Tuple[Optional[str], float]:
        """Return (intent_label, confidence)."""
        if not self.is_ready:
            return None, 0.0
        return self.classifier.predict(text)

    def canonical_for(self, label: str) -> Optional[str]:
        """Canonical phrase to replay into CommandProcessor for a no-arg intent,
        or None if the intent needs an argument we can't reconstruct."""
        return INTENT_TO_CANONICAL.get(label)

    def learn(self, text: str, label: str) -> bool:
        """Teach the model a confirmed (text -> label) example. Callers should
        only call this on SUCCESS so we never learn from failures."""
        if not label:
            return False
        return self.classifier.learn(text, label)


__all__ = ["LearningService"]
