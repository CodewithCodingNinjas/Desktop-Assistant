"""
Atlas — Intent-Classifier Evaluation Harness
============================================

Defence-grade R&D requires *measured* performance, not claims. This script
quantifies the Tier-2 on-device intent classifier (TF-IDF + LogisticRegression)
that lets Atlas serve commands locally instead of calling the cloud LLM.

It reports, on the shipped seed dataset:
  1. Leave-one-out (LOO) accuracy and macro-F1  (word n-gram, production model)
  2. An ablation:  word (1,2)-gram  vs  char_wb (3,5)-gram
  3. A confidence-threshold sweep  (justifies CONFIDENCE_THRESHOLD = 0.45 by
     trading coverage against accuracy-on-covered)
  4. The worst confusion pairs       (where to add training phrases next)
  5. Train-once latency and per-utterance predict latency (p50 / p95)

Outputs a human table to stdout and a machine-readable eval/metrics_report.json.

Run:
    python eval/benchmark.py

No Windows dependencies: imports the leaf learning modules directly so it runs
on CI and on any OS with scikit-learn installed.
"""
import sys
import json
import time
import statistics
from pathlib import Path

# Import the leaf modules directly (avoid src/backend/__init__.py, which pulls in
# Windows-only services).
ROOT = Path(__file__).resolve().parent.parent
LEARNING = ROOT / "src" / "backend" / "learning"
sys.path.insert(0, str(LEARNING))

import seed_data                      # noqa: E402
from intent_classifier import (       # noqa: E402
    IntentClassifier, evaluate_dataset,
)


def _flatten(seed):
    texts, labels = [], []
    for label, phrases in seed.items():
        for p in phrases:
            texts.append(p)
            labels.append(label)
    return texts, labels


def _measure_latency(texts, labels, repeats=60):
    """Train-once cost + steady-state predict latency on the full seed."""
    clf = IntentClassifier(model_dir=str(ROOT / "eval" / "_tmp_model"))
    t0 = time.perf_counter()
    clf.train_initial(seed_data.SEED_PHRASES)
    train_ms = (time.perf_counter() - t0) * 1000.0

    sample = texts[: min(len(texts), 40)]
    timings = []
    for _ in range(repeats):
        for s in sample:
            t = time.perf_counter()
            clf.predict(s)
            timings.append((time.perf_counter() - t) * 1000.0)
    timings.sort()
    p50 = statistics.median(timings)
    p95 = timings[int(0.95 * len(timings)) - 1]
    return {
        "train_ms": round(train_ms, 1),
        "predict_p50_ms": round(p50, 3),
        "predict_p95_ms": round(p95, 3),
        "predict_samples": len(timings),
    }


def _print_header(title):
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def main():
    texts, labels = _flatten(seed_data.SEED_PHRASES)

    _print_header("DATASET")
    print(f"  examples : {len(texts)}")
    print(f"  intents  : {len(set(labels))}")
    counts = {l: labels.count(l) for l in sorted(set(labels))}
    smallest = min(counts.values())
    print(f"  examples/intent : min={smallest}  max={max(counts.values())}")

    _print_header("LOO EVALUATION  —  word (1,2)-gram  [production model]")
    word = evaluate_dataset(texts, labels, analyzer="word", ngram_range=(1, 2))
    print(f"  accuracy : {word['accuracy']:.3f}")
    print(f"  macro-F1 : {word['macro_f1']:.3f}")

    _print_header("ABLATION  —  char_wb (3,5)-gram")
    char = evaluate_dataset(texts, labels, analyzer="char")
    print(f"  accuracy : {char['accuracy']:.3f}   (word: {word['accuracy']:.3f})")
    print(f"  macro-F1 : {char['macro_f1']:.3f}   (word: {word['macro_f1']:.3f})")
    winner = "char_wb(3,5)" if char["accuracy"] > word["accuracy"] else "word(1,2)"
    print(f"  -> better on this seed: {winner}")

    _print_header("CONFIDENCE-THRESHOLD SWEEP  (word model)")
    print(f"  {'thr':>5} {'coverage':>10} {'acc|covered':>13}")
    for row in word["threshold_sweep"]:
        mark = "  <- shipped" if abs(row["threshold"] - 0.45) < 1e-9 else ""
        print(f"  {row['threshold']:>5.2f} {row['coverage']*100:>9.1f}% "
              f"{row['accuracy_on_covered']*100:>12.1f}%{mark}")

    _print_header("TOP CONFUSIONS  (word model)  true -> pred")
    if word["confusions"]:
        for t, p, c in word["confusions"][:10]:
            print(f"  {c:>2}x  {t:<18} -> {p}")
    else:
        print("  (none)")

    _print_header("LATENCY")
    lat = _measure_latency(texts, labels)
    print(f"  train (full seed) : {lat['train_ms']:.1f} ms")
    print(f"  predict p50 / p95 : {lat['predict_p50_ms']:.3f} / "
          f"{lat['predict_p95_ms']:.3f} ms  (n={lat['predict_samples']})")

    report = {
        "dataset": {"examples": len(texts), "intents": len(set(labels)),
                    "min_per_intent": smallest, "max_per_intent": max(counts.values())},
        "word_model": {k: word[k] for k in ("accuracy", "macro_f1", "threshold_sweep")},
        "char_ablation": {k: char[k] for k in ("accuracy", "macro_f1")},
        "top_confusions": word["confusions"][:10],
        "latency": lat,
    }
    out = ROOT / "eval" / "metrics_report.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    _print_header("WROTE")
    print(f"  {out}")


if __name__ == "__main__":
    main()
