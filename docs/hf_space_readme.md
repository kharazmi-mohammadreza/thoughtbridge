---
title: ThoughtBridge
emoji: 🌉
colorFrom: indigo
colorTo: blue
sdk: gradio
sdk_version: 5.50.0
app_file: app.py
pinned: false
license: mit
short_description: Turn scattered thoughts into structured, portable prompts.
---

# ThoughtBridge

**Think Naturally. Prompt Intelligently.**

Turn scattered, incomplete, informal — sometimes contradictory — thoughts into a
structured, high-quality, provider-portable prompt. English and Persian (RTL).

## Five stages

1. **Thought Input** — write freely; no template, no formatting rules.
2. **Intent Understanding** — objective, expected outcome, context, requirements,
   constraints, preferences, missing information, contradictions.
3. **Intelligent Clarification** — one focused question at a time, optional
   questions skippable, answers remembered in-session.
4. **Prompt Engineering** — only relevant sections; never invents facts.
5. **Final Prompt** — copy-ready, portable across LLM providers, with assumptions
   and improvement suggestions.

## Two modes

- **Quick Mode** — generate immediately, at most one clarifying question.
- **Deep Thinking Mode** — a short sequence of targeted questions first.

## Basic vs AI Mode

| | Basic Mode (default) | AI Mode (optional) |
|---|---|---|
| Engine | Deterministic rule-based extraction | Hugging Face Inference API |
| Credentials | None | `HF_API_TOKEN` env var |
| Behaviour | Pattern matching, not semantic understanding | Model-driven |

AI Mode is strictly opt-in and reads its token from the environment. No
credentials are stored in this repository.

## Local run

```bash
pip install -r requirements.txt
python app.py
# http://127.0.0.1:7860
```

## License

MIT — Copyright (c) 2026 XWORAZM | AI-Assisted Software Developer
