# Atlas — Offline-Capable Multilingual Human–Machine Interface
### Technical Brief for Defence R&D Evaluation

**One line:** A voice-driven Human–Machine Interface (HMI) with a tiered,
cost/latency/privacy-aware command pipeline, **on-device adaptive learning**, and
a **fully offline / air-gapped operating mode** — built for hands-free control in
multilingual, low-connectivity environments.

---

## 1. Why this is defence-relevant

| Defence requirement | How Atlas addresses it |
|---|---|
| **Air-gapped / no data exfiltration** | Tiers 1–2 run fully offline (no key, no network). Tier 3 supports a **local-only LLM mode** (`LLM_PROVIDER_MODE=local`) so the conversational layer also runs on-prem with nothing leaving the host. |
| **Multilingual operators (Hindi/English)** | Bilingual STT/TTS with language-fallback ordering; switchable at runtime by voice. |
| **Hands-free operation** (control rooms, maintenance, field) | Wake-word + push-to-talk; ~280 keyboard/system actions by voice. |
| **Safety of irreversible actions** | Two-step confirmation gate in front of shutdown/restart/destructive ops; guards the LLM path too. |
| **Edge / low-compute deployment** | On-device model is CPU-only, **1.2 ms** inference; no GPU required. |
| **Adaptive to mission vocabulary** | Learns operator phrasings locally; cloud-resolved language migrates to the free offline tier over time. |

---

## 2. System architecture (summary)

Utterance → preprocessing → **safety gate** → **Tier 1** deterministic regex
(offline, sub-ms) → **Tier 2** on-device classifier (offline, ~1 ms) → **Tier 3**
LLM agent (local *or* cloud, function-calling). Resolve early/local/cheap;
escalate only for genuinely novel language. Full detail: [`ARCHITECTURE.md`](ARCHITECTURE.md).

The novel engineering contribution is the **self-reducing cloud dependency**:
language the system initially needs the LLM for is fed back into the local
classifier, so the offline-served fraction rises with use (`routing_summary()`
reports it live).

---

## 3. Measured performance (reproducible)

On-device intent classifier, leave-one-out over the seed set (247 phrases, 60
intents). Reproduce: `python eval/benchmark.py` and `pytest tests/ -q`.

| Metric | Value |
|---|---|
| LOO accuracy (shipped word model) | **0.660** |
| LOO macro-F1 | **0.692** |
| LOO accuracy (char_wb ablation) | **0.713** *(+5.3 pts)* |
| Tier-2 inference latency p50 / p95 | **1.17 / 2.05 ms** |
| Confidence-gated precision @0.45 | **~90% accuracy on covered** |
| Unit tests | **20 / 20 passing** |

Operating point `CONFIDENCE_THRESHOLD = 0.45` is a deliberate high-precision /
abstain-and-escalate choice (justified by the threshold sweep in
[`eval/README.md`](../eval/README.md)).

---

## 4. Safety & assurance posture

- **Confirmation gate** (`core/safety.py`): irreversible actions require an
  explicit second confirmation within a TTL; eliminates single-misfire execution.
- **Test suite + CI** (`tests/`, `.github/workflows/ci.yml`): the safety gate,
  follow-up resolver, and classifier are unit-tested and run on every push.
- **Secrets hygiene**: `.env` git-ignored; rotated multi-key pool; no keys in code.
- **Graceful degradation**: every external dependency failure degrades to a
  message, not a crash.

---

## 5. Limitations & roadmap (honest assessment)

| Limitation | Planned mitigation |
|---|---|
| Classifier confuses antonym pairs (volume up/down) under bag-of-words | `char_wb` analyzer (measured +5 pts; already a config knob) + targeted seed phrases |
| Tier-3 quality depends on the chosen LLM | Validate a quantized on-prem model (e.g. Qwen-2.5-7B via Ollama) for the air-gap profile |
| Retrain cost grows with learned data (~3 s at 247 ex.) | Throttle retrains / incremental fitting |
| Windows-only system layer | Abstract the OS-control layer for Linux field hosts |
| Seed dataset is small | Expand and publish per-intent accuracy targets |

---

## 6. How to evaluate in 5 minutes

```bash
pip install scikit-learn joblib pytest
pytest tests/ -q          # 20 passing — safety + context + classifier
python eval/benchmark.py  # prints the metrics table; writes metrics_report.json
```

(Full desktop app additionally needs the Windows runtime deps in
`requirements.txt` and is launched with `python main.py`.)
