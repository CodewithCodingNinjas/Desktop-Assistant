# Atlas — Tier-2 Classifier Evaluation

Reproducible measurement of the on-device intent classifier (TF-IDF +
LogisticRegression) that lets Atlas serve commands locally instead of calling
the cloud LLM.

## Reproduce

```bash
python eval/benchmark.py        # writes eval/metrics_report.json
pytest tests/ -q                # 20 unit tests
```

Requires only `scikit-learn`, `joblib` (and `pytest` for the tests) — no Windows
runtime dependencies.

## Protocol

- **Leave-one-out (LOO)** cross-validation. Chosen over k-fold because several
  seed intents have only 2–3 example phrasings, so a 5-fold split would drop
  whole classes. LOO refits the production pipeline N times.
- Metrics: top-1 accuracy, macro-F1 (class-imbalance aware), per-class report,
  confusion pairs, and a confidence-threshold sweep.

## Measured results (seed dataset: 247 examples, 60 intents, 2–10 per intent)

| Model | LOO accuracy | macro-F1 |
|---|---|---|
| **word (1,2)-gram** — shipped | **0.660** | **0.692** |
| char_wb (3,5)-gram — ablation | **0.713** | **0.731** |

**Finding:** character n-grams outperform the shipped word model by **+5.3 pts
accuracy / +3.9 pts macro-F1**, and are more robust to ASR typos. Exposed as an
opt-in knob: `INTENT_ANALYZER=char` (default `word` for reproducibility).

### Confidence-threshold sweep (word model)

| threshold | coverage | accuracy on covered |
|---|---|---|
| 0.30 | 35.6% | 88.6% |
| 0.40 | 19.8% | 89.8% |
| **0.45 (shipped)** | **16.6%** | **90.2%** |
| 0.50 | 13.4% | 87.9% |
| 0.60 | 10.1% | 92.0% |
| 0.70 |  5.7% | 100.0% |

The shipped `CONFIDENCE_THRESHOLD = 0.45` is a deliberate **high-precision /
low-recall** operating point: when Tier 2 fires on novel language it is right
~90% of the time, and it abstains (escalates to the LLM) otherwise. Note this is
*novel-phrasing* coverage under LOO; in production the Tier-1 regex layer already
catches the common surface forms, and Tier-2 coverage grows as the model learns.

### Top confusions (word model)

Dominated by **antonym pairs** — `brightness_up→brightness_down` (×4),
`volume_up→volume_down` (×3) — because bag-of-words TF-IDF weights the shared
noun ("volume") heavily and the single discriminating token ("increase" vs
"decrease") weakly. This is exactly what char n-grams and additional seed
phrasings improve, and it directs where to add training data next.

### Latency (this machine)

| Operation | Time |
|---|---|
| Predict (p50 / p95) | **1.17 ms / 2.05 ms** |
| Train full seed | ~3.0 s |

Prediction is real-time. Training is the cost, and it runs **off the response
hot path** in a daemon thread (`assistant._post_process`), so it never delays a
spoken reply. (Note: training cost grows with the dataset — at 247 examples it is
~3 s, not the "milliseconds" an earlier docstring claimed; for large learned
vocabularies, throttling retrains or switching to incremental fitting is the next
step.)

`metrics_report.json` is the machine-readable version of the above.
