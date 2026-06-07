# Atlas — Architecture & Design Rationale

This document explains *how* Atlas decides what to do with an utterance, *why*
the NLU stack has the layers it does (they are not redundant — each has a
distinct job), and the safety / privacy model that makes it deployable in a
controlled environment.

---

## 1. Tiered command routing (cost · latency · privacy aware)

Every utterance flows through `AtlasAssistant.process_command()`
(`src/backend/assistant.py`). The design principle: **resolve as early, as
locally, and as cheaply as possible; escalate only when necessary.**

```
                      ┌─────────────────────────────────────────────┐
 voice / text  ──►    │ Pre-processing                              │
                      │  wake-word strip → learned-shortcut expand  │
                      │  → translation → context follow-up rewrite  │
                      └───────────────┬─────────────────────────────┘
                                      ▼
                      ┌─────────────────────────────────────────────┐
                      │ SAFETY GATE (core/safety.py)                │
                      │  destructive? → stage + ask to confirm      │
                      └───────────────┬─────────────────────────────┘
                                      ▼
   Tier 1  ─────────► Regex CommandProcessor      offline · ~sub-ms · deterministic
                      (command_service.py)         ~90 handlers + 280 shortcuts
                                      │ miss
                                      ▼
   Tier 2  ─────────► On-device classifier        offline · ~1 ms predict
                      (learning/) TF-IDF+LogReg    high-precision, learns over time
                                      │ miss / low-confidence
                                      ▼
   Tier 3  ─────────► Cloud / local LLM agent      function-calling · network or local
                      (agent_service.py)           novel language only
```

A command that Tier 3 (the LLM) resolves via a tool call has its **phrasing fed
back into the Tier-2 classifier** (`_label_from_agent_response` →
`learning.learn`). Over time, language the system first needed the cloud for
migrates down to the free, offline tier. Live telemetry of this is exposed via
`AtlasAssistant.routing_summary()` (`offline_rate`).

### Live telemetry
`route_stats` counts `regex / local_model / gemini / unhandled`. `routing_summary()`
adds `offline_rate = (regex + local_model) / total` — the share of commands
served with no network call.

---

## 2. The NLU layers are distinct, not duplicated

A common review note is "there look like three intent systems." They have
separate, non-overlapping responsibilities:

| Component | File | Role | Used for |
|---|---|---|---|
| **Regex CommandProcessor** | `services/command_service.py` | Deterministic Tier-1 matcher + the *single execution path*. Every action ultimately runs here. | Recognition **and execution** of known commands. |
| **On-device classifier** | `learning/intent_classifier.py` | Tier-2 *recognition only*. Maps novel phrasings → a known intent label, then **replays the canonical phrase through the CommandProcessor**. Never executes directly. | Generalising beyond the regex surface without duplicating handlers. |
| **NLPService** | `services/nlp_service.py` | Lightweight **entity extraction** utility (app name, number, city, query). | Pulling the "it"/entity for context follow-ups (`assistant._extract_entity`) and structured parses. Not a router. |

Key invariant: **only the CommandProcessor executes.** Tiers 2 and 3 add
*recognition* and then delegate down, so the ~90 handlers exist exactly once.

---

## 3. Safety model (defence-grade HMI)

Irreversible actions — `shutdown`, `restart`, `empty recycle bin` — pass through
a **two-step confirmation gate** (`core/safety.py`) *before any tier runs*:

1. A destructive utterance is **staged**, not executed; Atlas asks to confirm.
2. Only an explicit affirmative within `CONFIRMATION_TTL_SECONDS` fires it.
3. The same gate guards the LLM tool path (`agent_service._execute_system_command`)
   — the model cannot trigger an irreversible action in one shot either.

This eliminates the single-ASR-misfire failure mode (e.g. "shut down" overheard
from ambient speech). Policy is config-driven (`REQUIRE_CONFIRMATION`).

---

## 4. Privacy / offline posture

- **Tiers 1–2 are fully offline** — no network, no API key. The core product
  works air-gapped.
- **Tier 3 is provider-agnostic** via the OpenAI client. `LLM_PROVIDER_MODE`:
  - `local` — only a local OpenAI-compatible server (Ollama / llama.cpp / vLLM /
    LM Studio). **No data leaves the machine.** Hard air-gap.
  - `auto` — prefer local if configured, else cloud (Gemini → AgentRouter).
  - `cloud` — cloud only.
- On-device learning means **user phrasings are never sent anywhere** to improve
  recognition; the model trains locally and persists locally.

---

## 5. Resilience (unchanged, preserved)

- **Multi-key LLM pool** with round-robin + per-key 429 cooldown
  (`agent_service._create_completion`).
- **Transactional conversation history** — committed only on a fully successful
  exchange, so a failed tool round-trip cannot poison later requests.
- **Defensive degradation** — every service failure degrades to a graceful
  message rather than crashing the command path.

---

## 6. Evaluation

`eval/benchmark.py` quantifies the Tier-2 classifier (leave-one-out accuracy,
macro-F1, a confidence-threshold sweep, a word-vs-char ablation, and latency).
See `eval/README.md` for the measured numbers and how to reproduce them.
