---
<<<<<<< HEAD
title: AI Examiner Agent
emoji: 🎓
colorFrom: indigo
colorTo: pink
sdk: gradio
sdk_version: 6.14.0
app_file: app.py
pinned: false
---

# AI Examiner Agent

An LLM agent that conducts an oral-style AI/ML exam for the LPNU course on
*Agents and LLMs*. Built with a hand-rolled tool-calling loop on top of
[Groq](https://groq.com/) (via the OpenAI-compatible API) and a Gradio chat UI.

## What it does

1. Greets the student and asks for their full name + university email.
2. Calls `start_exam(email, name)` to look the student up in the roster and pick
   2–3 random topics from: **Computer Vision**, **NLP**, **Machine Learning**,
   **Multimodal Systems**.
3. Conducts a multi-turn Q&A per topic, advancing when the answer is good, the
   student gives up, or their level is clear.
4. Calls `get_next_topic()` between topics.
5. Reports a 0–10 score with strengths/weaknesses, then calls
   `end_exam(email, score)` to persist the full transcript to
   `data/results/`.

## Run locally

```bash
uv sync
uv run python app.py
```

Then open the Gradio URL, paste your Groq API key
(get one free at <https://console.groq.com/keys>), and chat.

## Project layout

```
agents/
├── app.py                 # Gradio entry point
├── examiner/
│   ├── agent.py           # tool-calling loop (Groq via openai SDK)
│   ├── tools.py           # start_exam, get_next_topic, end_exam + schemas
│   ├── prompts.py         # system prompt with rubric
│   └── storage.py         # JSON-file persistence
├── data/
│   ├── students.json      # course roster
│   ├── topics.json        # 4 exam topics
│   └── results/           # exam outputs (created at runtime)
├── pyproject.toml         # uv-managed
└── requirements.txt       # exported for HF Spaces
```

## Dev tools

```bash
uv run ruff check .
uv run ruff format .
uv run ty check
```

## Deploy to HuggingFace Spaces

1. `uv export --no-hashes --format requirements-txt > requirements.txt`
2. Create a new Space (SDK: Gradio), push this directory.

## Course submission

Per the assignment brief, the deliverable is sent to
`oleksii.o.syvokon@lpnu.ua`: code repo, deployed Space URL, and a short
description.
=======
title: Ai Examiner Lpnu
emoji: 🌖
colorFrom: red
colorTo: pink
sdk: gradio
sdk_version: 6.14.0
python_version: '3.13'
app_file: app.py
pinned: false
license: other
short_description: AI Examiner Agent
---

Check out the configuration reference at https://huggingface.co/docs/hub/spaces-config-reference
>>>>>>> 87dc5cc33bb97748f86e5e90b745fd453b35031c
