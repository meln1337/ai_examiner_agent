from __future__ import annotations

import random
from typing import Any

from .storage import Message, find_student, load_topics, save_result

EXAM_COMPLETE = "__exam_complete__"


TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "start_exam",
            "description": (
                "Start the exam for the given student. Looks them up by email in the roster, "
                "then returns 2-3 randomly selected topics the student will be examined on. "
                "If the student is not found, returns an error and the bot must re-ask for "
                "the correct email."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "email": {"type": "string", "description": "Student university email."},
                    "name": {"type": "string", "description": "Student full name."},
                },
                "required": ["email", "name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_next_topic",
            "description": (
                "Get the next exam topic. Returns the next topic string, or "
                f"'{EXAM_COMPLETE}' if every topic has been covered."
            ),
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "end_exam",
            "description": (
                "End the exam and persist the result. Call this exactly once, at the very "
                "end, after you have produced the final score and feedback message to the "
                "student. The chat transcript is attached automatically by the runtime."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "email": {"type": "string", "description": "Student email."},
                    "score": {
                        "type": "number",
                        "description": "Final score, 0..10 (one decimal allowed).",
                    },
                },
                "required": ["email", "score"],
            },
        },
    },
]


def start_exam(args: dict[str, Any], session: dict[str, Any]) -> dict[str, Any]:
    email = str(args.get("email", "")).strip()
    name = str(args.get("name", "")).strip()
    if not email or not name:
        return {"error": "missing_arguments", "message": "Both email and name are required."}

    student = find_student(email)
    if student is None:
        return {
            "error": "student_not_found",
            "message": (
                f"No student with email {email!r} in the roster. "
                "Ask the user to re-check the email."
            ),
        }

    topics_pool = load_topics()
    k = min(len(topics_pool), random.choice([2, 3]))
    chosen = random.sample(topics_pool, k=k)

    session["student"] = {"email": student["email"], "name": student["name"]}
    session["remaining_topics"] = chosen
    session["assigned_topics"] = list(chosen)
    session["exam_started"] = True
    return {"topics": chosen, "student_name": student["name"]}


def get_next_topic(args: dict[str, Any], session: dict[str, Any]) -> dict[str, Any]:
    del args
    remaining: list[str] = session.get("remaining_topics", [])
    if not remaining:
        return {"topic": EXAM_COMPLETE}
    topic = remaining.pop(0)
    session["remaining_topics"] = remaining
    session["current_topic"] = topic
    return {"topic": topic}


def end_exam(args: dict[str, Any], session: dict[str, Any]) -> dict[str, Any]:
    email = str(args.get("email", "")).strip()
    raw_score = args.get("score")
    if raw_score is None:
        return {"error": "invalid_score", "message": "score must be a number 0..10"}
    try:
        score = float(raw_score)
    except (TypeError, ValueError):
        return {"error": "invalid_score", "message": "score must be a number 0..10"}
    score = max(0.0, min(10.0, score))

    history: list[Message] = session.get("transcript", [])
    path = save_result(email, score, history)
    session["exam_ended"] = True
    session["final_score"] = score
    return {"ok": True, "saved_to": str(path), "score": score}


TOOL_DISPATCH = {
    "start_exam": start_exam,
    "get_next_topic": get_next_topic,
    "end_exam": end_exam,
}
