from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import TypedDict

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
RESULTS_DIR = DATA_DIR / "results"


class Student(TypedDict):
    email: str
    name: str


class Message(TypedDict):
    role: str
    content: str
    datetime: str


def load_students() -> list[Student]:
    with (DATA_DIR / "students.json").open(encoding="utf-8") as f:
        return json.load(f)


def load_topics() -> list[str]:
    with (DATA_DIR / "topics.json").open(encoding="utf-8") as f:
        return json.load(f)


def find_student(email: str) -> Student | None:
    needle = email.strip().lower()
    for s in load_students():
        if s["email"].lower() == needle:
            return s
    return None


def save_result(email: str, score: float, history: list[Message]) -> Path:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y-%m-%dT%H-%M-%S")
    safe_email = email.replace("/", "_").replace("\\", "_")
    path = RESULTS_DIR / f"{safe_email}_{ts}.json"
    payload = {
        "email": email,
        "score": score,
        "saved_at": datetime.now().isoformat(timespec="seconds"),
        "history": history,
    }
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return path
