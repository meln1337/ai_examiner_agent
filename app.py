from __future__ import annotations

import logging
import os

import gradio as gr

from examiner.agent import DEFAULT_MODEL, new_session, render_log, run_turn

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-5s %(name)s | %(message)s",
    datefmt="%H:%M:%S",
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
log = logging.getLogger("app")

MODELS = [
    "qwen/qwen3-32b",
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
]

DESCRIPTION = """\
# AI Examiner Agent

Oral-style AI/ML exam bot for the LPNU course. The bot will:

1. Ask for your **full name** and **university email**.
2. Look you up in the course roster and pick 2–3 random topics from
   *Computer Vision*, *NLP*, *Machine Learning*, *Multimodal Systems*.
3. Conduct a multi-turn dialogue on each topic.
4. Give you a score (0–10) and short feedback.

Powered by Groq + OpenAI-compatible API. Paste your **Groq API key** below
(get one free at <https://console.groq.com/keys>) and start chatting.
"""


def respond(
    message: str,
    history: list[dict[str, str]],
    session: dict | None,
    api_key: str,
    model: str,
) -> tuple[str, dict]:
    del history  # we keep our own transcript inside `session`
    if session is None:
        session = new_session()
        log.info("new session created")
    key = (api_key or os.environ.get("GROQ_API_KEY", "")).strip()
    if not key:
        log.warning("no Groq API key provided")
    reply = run_turn(message, session, api_key=key, model=model or DEFAULT_MODEL)
    return reply, session


def reset_session() -> tuple[list, dict, str]:
    log.info("session reset by user")
    fresh = new_session()
    return [], fresh, render_log(fresh)


with gr.Blocks(title="AI Examiner") as demo:
    gr.Markdown(DESCRIPTION)
    with gr.Row():
        api_key_box = gr.Textbox(
            label="Groq API key",
            type="password",
            placeholder="gsk_...",
            scale=3,
        )
        model_box = gr.Dropdown(
            label="Model",
            choices=MODELS,
            value=DEFAULT_MODEL,
            scale=2,
        )

    session_state = gr.State(value=None)

    with gr.Row():
        with gr.Column(scale=3):
            chatbot = gr.Chatbot(label="Exam", height=480)
            msg = gr.Textbox(
                label="Your answer",
                placeholder="Type and press Enter…",
                autofocus=True,
            )
            with gr.Row():
                send_btn = gr.Button("Send", variant="primary")
                reset_btn = gr.Button("Restart exam")
        with gr.Column(scale=2), gr.Accordion("Agent workflow log", open=True):
            log_view = gr.Code(
                label="agent.log",
                value="(no session yet — send a message to start)",
                language=None,
                interactive=False,
                lines=28,
            )
            with gr.Row():
                refresh_log_btn = gr.Button("Refresh log", size="sm")
                clear_log_btn = gr.Button("Clear log", size="sm")

    def _user_turn(
        user_msg: str,
        chat_history: list[dict[str, str]],
        session: dict | None,
        api_key: str,
        model: str,
    ):
        if not user_msg.strip():
            return "", chat_history, session, render_log(session)
        log.info("user turn: %r", user_msg)
        chat_history = chat_history + [{"role": "user", "content": user_msg}]
        reply, session = respond(user_msg, chat_history, session, api_key, model)
        if reply:
            chat_history = chat_history + [{"role": "assistant", "content": reply}]
        return "", chat_history, session, render_log(session)

    def _refresh_log(session: dict | None) -> str:
        return render_log(session)

    def _clear_log(session: dict | None) -> tuple[dict | None, str]:
        if session is not None:
            session["log"] = []
        return session, render_log(session)

    msg.submit(
        _user_turn,
        inputs=[msg, chatbot, session_state, api_key_box, model_box],
        outputs=[msg, chatbot, session_state, log_view],
    )
    send_btn.click(
        _user_turn,
        inputs=[msg, chatbot, session_state, api_key_box, model_box],
        outputs=[msg, chatbot, session_state, log_view],
    )
    reset_btn.click(reset_session, outputs=[chatbot, session_state, log_view])
    refresh_log_btn.click(_refresh_log, inputs=[session_state], outputs=[log_view])
    clear_log_btn.click(_clear_log, inputs=[session_state], outputs=[session_state, log_view])


if __name__ == "__main__":
    log.info("starting AI Examiner Gradio app")
    demo.launch()
