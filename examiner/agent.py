from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any, cast

from openai import OpenAI

from .prompts import SYSTEM_PROMPT
from .storage import Message
from .tools import TOOL_DISPATCH, TOOL_SCHEMAS

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_MODEL = "qwen/qwen3-32b"
MAX_TOOL_ITERATIONS = 6

logger = logging.getLogger("examiner")


def _now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _log(session: dict[str, Any], level: str, message: str) -> None:
    """Append a log line both to the session's in-memory log and to stdout."""
    line = f"[{_now_iso()}] {level:<5} {message}"
    session.setdefault("log", []).append(line)
    getattr(logger, level.lower(), logger.info)(message)


def new_session() -> dict[str, Any]:
    """Create a fresh session state for one student/chat."""
    return {
        "messages": [{"role": "system", "content": SYSTEM_PROMPT}],
        "transcript": [
            {"role": "system", "content": SYSTEM_PROMPT, "datetime": _now_iso()},
        ],
        "log": [],
        "student": None,
        "assigned_topics": [],
        "remaining_topics": [],
        "current_topic": None,
        "exam_started": False,
        "exam_ended": False,
        "final_score": None,
    }


def _client(api_key: str) -> OpenAI:
    return OpenAI(api_key=api_key, base_url=GROQ_BASE_URL)


def _record(session: dict[str, Any], role: str, content: str) -> None:
    session["transcript"].append({"role": role, "content": content, "datetime": _now_iso()})


def _execute_tool_call(tool_call: Any, session: dict[str, Any]) -> str:
    name = tool_call.function.name
    try:
        args = json.loads(tool_call.function.arguments or "{}")
    except json.JSONDecodeError:
        args = {}

    args_str = json.dumps(args, ensure_ascii=False)
    _log(session, "INFO", f"→ tool_call {name}({args_str})")

    fn = TOOL_DISPATCH.get(name)
    if fn is None:
        result: dict[str, Any] = {"error": "unknown_tool", "name": name}
    else:
        result = fn(args, session)

    serialized = json.dumps(result, ensure_ascii=False)
    _log(session, "INFO", f"← tool_result {name} → {serialized}")
    _record(session, "tool_call", f"{name}({args_str}) -> {serialized}")
    return serialized


def run_turn(
    user_message: str,
    session: dict[str, Any],
    api_key: str,
    model: str = DEFAULT_MODEL,
) -> str:
    """Process one user message; return the assistant's final visible reply."""
    if session.get("exam_ended"):
        return "The exam is already over — your result has been recorded. Refresh to start over."

    if not api_key:
        return "Please paste your Groq API key in the field above to start the exam."

    session["messages"].append({"role": "user", "content": user_message})
    _record(session, "user", user_message)
    _log(session, "INFO", f"user: {user_message!r}")

    client = _client(api_key)

    for iteration in range(MAX_TOOL_ITERATIONS):
        _log(session, "DEBUG", f"LLM call {iteration + 1}/{MAX_TOOL_ITERATIONS} (model={model})")
        response = client.chat.completions.create(
            model=model,
            messages=session["messages"],
            tools=cast(Any, TOOL_SCHEMAS),
            tool_choice="auto",
            temperature=0.4,
        )
        msg = response.choices[0].message

        assistant_entry: dict[str, Any] = {"role": "assistant"}
        if msg.content:
            assistant_entry["content"] = msg.content
        tool_calls = [cast(Any, tc) for tc in (msg.tool_calls or [])]
        if tool_calls:
            assistant_entry["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    },
                }
                for tc in tool_calls
            ]
        session["messages"].append(assistant_entry)

        if msg.content:
            _record(session, "assistant", msg.content)
            preview = msg.content if len(msg.content) <= 200 else msg.content[:200] + "…"
            _log(session, "INFO", f"assistant: {preview!r}")

        if tool_calls:
            names = ", ".join(tc.function.name for tc in tool_calls)
            _log(session, "INFO", f"assistant requested {len(tool_calls)} tool call(s): {names}")

        if not tool_calls:
            return msg.content or ""

        for tc in tool_calls:
            tool_result = _execute_tool_call(tc, session)
            session["messages"].append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "name": tc.function.name,
                    "content": tool_result,
                }
            )

        if session.get("exam_ended"):
            # end_exam was just called; the assistant message with the score was already
            # surfaced in the previous iteration via msg.content above.
            return ""

    _log(session, "WARN", f"tool-call loop hit cap of {MAX_TOOL_ITERATIONS} iterations")
    return (
        "Sorry — I got stuck in a tool loop. Please rephrase your last message and "
        "we'll continue the exam."
    )


def export_history(session: dict[str, Any]) -> list[Message]:
    return list(session.get("transcript", []))


def render_log(session: dict[str, Any] | None) -> str:
    if not session:
        return "(no session yet — send a message to start)"
    log_lines: list[str] = session.get("log", [])
    if not log_lines:
        return "(log is empty)"
    return "\n".join(log_lines[-200:])
