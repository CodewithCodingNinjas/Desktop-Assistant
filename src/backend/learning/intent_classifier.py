"""
Local learning intent classifier — TF-IDF + SGDClassifier (log loss).

CPU-only, trains in milliseconds, persists to disk. Recognises which known
*intent* a free-form command maps to so Atlas can execute it locally (via the
existing CommandProcessor) instead of calling the rate-limited Gemini API.

Design notes:
- Full refit on the accumulated training data each time we learn(). At this
  scale (a few hundred–thousand short phrases) that is milliseconds and avoids
  the partial_fit/classes_ bookkeeping that bites when a brand-new label
  appears mid-session.
- Every public method is defensive: any sklearn/IO failure degrades to
  "not confident" / no-op rather than throwing into the command path.
"""
import os
import json
import logging
import threading
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import f1_score, classification_report

logger = logging.getLogger(__name__)


class IntentClassifier:
    """TF-IDF + linear classifier that maps a command phrase to an intent label."""

    CONFIDENCE_THRESHOLD = 0.45  # min predict_proba to trust a local prediction

    def __init__(self, model_dir: Optional[str] = None, analyzer: str = "word"):
        if model_dir is None:
            # Same APPDATA/Atlas location MemoryService uses, in a learning/ subdir.
            app_data = os.getenv('APPDATA', os.path.expanduser('~'))
            model_dir = str(Path(app_data) / 'Atlas' / 'learning')
        self.model_dir = Path(model_dir)
        self.model_dir.mkdir(parents=True, exist_ok=True)

        self.model_path = self.model_dir / 'model.joblib'
        self.data_path = self.model_dir / 'training_data.json'

        # "word" (default) reproduces the shipped model. "char" uses char_wb(3,5),
        # which eval/benchmark.py measured at +5pt LOO accuracy on the seed; it is
        # opt-in (config.INTENT_ANALYZER) so the choice is deliberate and the cost
        # (~2.5x slower retrain) is accepted knowingly. Only affects fresh fits.
        self._analyzer = analyzer if analyzer in ("word", "char") else "word"

        self._lock = threading.Lock()
        self._pipeline: Optional[Pipeline] = None
        self._training_data: List[Dict[str, str]] = []  # [{text, label}]
        self._is_fitted = False

    # ----- model construction -----

    @staticmethod
    def _new_pipeline(analyzer: str = "word",
                      ngram_range: Tuple[int, int] = (1, 2)) -> Pipeline:
        """Build the TF-IDF + LogisticRegression pipeline.

        analyzer="word" (default) reproduces the production model exactly. The
        "char" option (character n-grams) exists for the evaluation harness's
        ablation study (eval/benchmark.py) and is more robust to ASR typos /
        morphological variants; it is not wired into the live path.
        """
        if analyzer == "char":
            vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5),
                                  lowercase=True, min_df=1)
        else:
            vec = TfidfVectorizer(ngram_range=ngram_range, lowercase=True, min_df=1)
        return Pipeline([
            ("tfidf", vec),
            # LogisticRegression gives better-calibrated predict_proba than SGD on
            # a small seed, so confidence gating is meaningful. CPU, milliseconds.
            ("clf", LogisticRegression(max_iter=1000, C=10.0)),
        ])

    def training_pairs(self) -> List[Tuple[str, str]]:
        """Return the current (text, label) training examples. Read-only view
        used by the evaluation harness and tests."""
        with self._lock:
            return [(d["text"], d["label"]) for d in self._training_data]

    def evaluate(self, **kwargs) -> Dict:
        """Leave-one-out evaluation over the current training data.
        Thin wrapper around evaluate_dataset(); see that function for the
        returned metrics. Returns {} if there is nothing fitted to evaluate."""
        pairs = self.training_pairs()
        if len(pairs) < 3:
            return {}
        texts = [t for t, _ in pairs]
        labels = [l for _, l in pairs]
        return evaluate_dataset(texts, labels, **kwargs)

    def _fit_from_data(self):
        """(Re)fit the pipeline from self._training_data. Caller holds the lock."""
        texts = [d["text"] for d in self._training_data]
        labels = [d["label"] for d in self._training_data]
        # Need at least two distinct classes for a classifier.
        if len(set(labels)) < 2:
            logger.warning("IntentClassifier: need >=2 labels to train; skipping fit")
            self._is_fitted = False
            return
        pipeline = self._new_pipeline(analyzer=self._analyzer)
        pipeline.fit(texts, labels)
        self._pipeline = pipeline
        self._is_fitted = True

    # ----- public API -----

    @property
    def is_ready(self) -> bool:
        return self._is_fitted and self._pipeline is not None

    def train_initial(self, seed: Dict[str, List[str]]):
        """Train from the seed dict {label: [phrases]} and persist. Used when no
        saved model exists yet."""
        try:
            with self._lock:
                self._training_data = [
                    {"text": phrase, "label": label}
                    for label, phrases in seed.items()
                    for phrase in phrases
                ]
                self._fit_from_data()
                self._save_locked()
            logger.info(
                f"IntentClassifier trained on {len(self._training_data)} seed phrases "
                f"({len(seed)} intents)"
            )
            return True
        except Exception as e:
            logger.error(f"IntentClassifier.train_initial failed: {e}")
            return False

    def predict(self, text: str) -> Tuple[Optional[str], float]:
        """Return (label, confidence). (None, 0.0) if not fitted or on error."""
        if not self.is_ready or not text:
            return None, 0.0
        try:
            proba = self._pipeline.predict_proba([text])[0]
            classes = self._pipeline.named_steps["clf"].classes_
            best_idx = proba.argmax()
            return str(classes[best_idx]), float(proba[best_idx])
        except Exception as e:
            logger.error(f"IntentClassifier.predict failed: {e}")
            return None, 0.0

    def learn(self, text: str, label: str) -> bool:
        """Add a confirmed (text -> label) example, refit, and persist."""
        text = (text or "").strip()
        if not text or not label:
            return False
        try:
            with self._lock:
                # Skip exact duplicates to avoid unbounded growth from repeats.
                if any(d["text"] == text and d["label"] == label
                       for d in self._training_data):
                    return True
                self._training_data.append({"text": text, "label": label})
                self._fit_from_data()
                self._save_locked()
            logger.debug(f"IntentClassifier learned: {text!r} -> {label}")
            return True
        except Exception as e:
            logger.error(f"IntentClassifier.learn failed: {e}")
            return False

    # ----- persistence -----

    def _save_locked(self):
        """Persist model + training data. Caller holds the lock."""
        try:
            if self._is_fitted:
                joblib.dump(self._pipeline, self.model_path)
            with open(self.data_path, "w", encoding="utf-8") as f:
                json.dump(self._training_data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"IntentClassifier save failed: {e}")

    def load(self) -> bool:
        """Load persisted model + training data. Returns True if a model loaded."""
        try:
            with self._lock:
                if self.data_path.exists():
                    with open(self.data_path, "r", encoding="utf-8") as f:
                        self._training_data = json.load(f)
                if self.model_path.exists():
                    self._pipeline = joblib.load(self.model_path)
                    self._is_fitted = True
                    logger.info(
                        f"IntentClassifier loaded ({len(self._training_data)} examples)"
                    )
                    return True
            return False
        except Exception as e:
            logger.error(f"IntentClassifier.load failed: {e}")
            return False


# ===================== Evaluation (offline, harness/tests) =====================

def evaluate_dataset(texts: List[str], labels: List[str],
                     analyzer: str = "word",
                     ngram_range: Tuple[int, int] = (1, 2),
                     thresholds: Optional[List[float]] = None) -> Dict:
    """Leave-one-out (LOO) evaluation of the intent pipeline on a small dataset.

    LOO is the right protocol here: several seed intents have only 2–3 example
    phrasings, so a 5-fold split would drop whole classes. LOO refits the model
    N times (each on N-1 examples) and predicts the held-out one — unbiased and
    still milliseconds at this scale.

    Returns a dict with:
      - n, n_classes
      - accuracy                LOO top-1 accuracy
      - macro_f1                unweighted mean per-class F1 (class-imbalance aware)
      - per_class               classification_report dict
      - confusions              [(true, pred, count)] sorted desc
      - threshold_sweep         [{threshold, coverage, accuracy_on_covered}]
                                used to justify CONFIDENCE_THRESHOLD
    """
    if thresholds is None:
        thresholds = [0.30, 0.40, 0.45, 0.50, 0.60, 0.70]

    n = len(texts)
    y_true: List[str] = []
    y_pred: List[str] = []
    confidences: List[float] = []

    for i in range(n):
        tr_x = [texts[j] for j in range(n) if j != i]
        tr_y = [labels[j] for j in range(n) if j != i]
        # A held-out example whose class is now singleton/absent in train can't be
        # recovered; LOG-loss still trains, prediction just won't see that class.
        pipe = IntentClassifier._new_pipeline(analyzer=analyzer, ngram_range=ngram_range)
        pipe.fit(tr_x, tr_y)
        proba = pipe.predict_proba([texts[i]])[0]
        classes = pipe.named_steps["clf"].classes_
        best = proba.argmax()
        y_true.append(labels[i])
        y_pred.append(str(classes[best]))
        confidences.append(float(proba[best]))

    correct = [t == p for t, p in zip(y_true, y_pred)]
    accuracy = sum(correct) / n if n else 0.0
    macro = f1_score(y_true, y_pred, average="macro", zero_division=0)
    report = classification_report(y_true, y_pred, zero_division=0, output_dict=True)

    conf_counter: Dict[Tuple[str, str], int] = {}
    for t, p in zip(y_true, y_pred):
        if t != p:
            conf_counter[(t, p)] = conf_counter.get((t, p), 0) + 1
    confusions = sorted(
        ([t, p, c] for (t, p), c in conf_counter.items()),
        key=lambda r: r[2], reverse=True,
    )

    sweep = []
    for th in thresholds:
        covered = [c for c, conf in zip(correct, confidences) if conf >= th]
        coverage = len(covered) / n if n else 0.0
        acc_cov = (sum(covered) / len(covered)) if covered else 0.0
        sweep.append({
            "threshold": th,
            "coverage": round(coverage, 4),
            "accuracy_on_covered": round(acc_cov, 4),
        })

    return {
        "n": n,
        "n_classes": len(set(labels)),
        "analyzer": analyzer,
        "accuracy": round(accuracy, 4),
        "macro_f1": round(macro, 4),
        "per_class": report,
        "confusions": confusions,
        "threshold_sweep": sweep,
    }
