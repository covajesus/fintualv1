"""Export Cursor agent transcripts (JSONL) to clean, readable Markdown.

Only user prompts and assistant replies are kept: tool calls are not part of the
transcript format, internal tags and IDE shell notifications are stripped,
consecutive assistant progress updates are merged into a single turn, and local
paths / usernames / secret-looking values are redacted.

Usage:
    python scripts/export_llm_conversations.py <transcripts_dir> docs/llm-conversations
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

INTERNAL_TAGS = (
    "timestamp",
    "message_address",
    "system_reminder",
    "system_notification",
    "attached_files",
    "user_info",
    "agent_transcripts",
    "open_and_recently_viewed_files",
)
SECRET_PATTERNS = (
    re.compile(r"(?i)\b(password|passwd|secret|token|api[_-]?key)\b(\s*[:=]\s*)\S+"),
    re.compile(r"\b(sk|ghp|gho|github_pat)_[A-Za-z0-9_]{16,}\b"),
)
HOME_PATH = re.compile(r"(?i)[A-Z]:\\Users\\[^\\\s]+")
CURSOR_PROJECT_SLUG = re.compile(r"(?i)c-Users-[^\\\s/\"']+")
TIMESTAMP = re.compile(r"<timestamp>(.*?)</timestamp>", re.DOTALL)
USER_QUERY = re.compile(r"<user_query>(.*?)</user_query>", re.DOTALL)
SYSTEM_NOTIFICATION_PROMPT = (
    "Briefly inform the user about the task result and perform any follow-up actions (if needed)."
)

CONVERSATION_META: dict[str, tuple[str, str, str]] = {
    "19d31c12": (
        "01-initial-challenge-and-spec.md",
        "01 — Initial Challenge & Full-Stack Specification",
        "Initial breakdown of the Fintual challenge and first full-stack specification draft.",
    ),
    "a9358975": (
        "02-python-architecture-spec.md",
        "02 — Python Architecture Specification",
        "Refining the Python-focused hexagonal architecture and domain model specification.",
    ),
    "9b140ac4": (
        "03-prompt-engineering-and-edge-cases.md",
        "03 — Prompt Engineering & Financial Edge Cases",
        "Refining the final prompt and clarifying negative values, zero prices, and initial state.",
    ),
    "b28ff09c": (
        "04-implementation-and-verification.md",
        "04 — Implementation & Verification Session",
        "Final specification and full build session (domain, API, MySQL, Vue 3, tests, E2E, docs).",
    ),
}


def clean(text: str) -> str:
    for tag in INTERNAL_TAGS:
        text = re.sub(rf"<{tag}>.*?</{tag}>", "", text, flags=re.DOTALL)
    text = HOME_PATH.sub("~", text)
    text = CURSOR_PROJECT_SLUG.sub("<project-folder>", text)
    for pattern in SECRET_PATTERNS:
        text = pattern.sub(
            lambda m: f"{m.group(1)}{m.group(2)}[REDACTED]" if m.lastindex == 2 else "[REDACTED]",
            text,
        )
    return text.strip()


def message_text(entry: dict) -> str:
    parts = [p.get("text", "") for p in entry["message"]["content"] if p.get("type") == "text"]
    raw = "\n\n".join(parts)
    if entry["role"] == "user":
        queries = USER_QUERY.findall(raw)
        raw = "\n\n".join(queries) if queries else raw
    return clean(raw)


def first_timestamp(entries: list[dict]) -> str:
    for entry in entries:
        if entry.get("role") == "user":
            found = TIMESTAMP.search(entry["message"]["content"][0].get("text", ""))
            if found:
                return found.group(1).strip()
    return "unknown"


def convert(path: Path) -> tuple[str, str, str]:
    entries = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    short_id = path.stem[:8]
    started = first_timestamp(entries)
    filename, title, summary = CONVERSATION_META.get(
        short_id, (f"{short_id}.md", f"Conversation `{short_id}`", "")
    )

    turns: list[tuple[str, str]] = []
    skip_next_assistant = False
    for entry in entries:
        role = entry.get("role")
        if role not in ("user", "assistant"):
            continue
        text = message_text(entry)
        if not text:
            continue
        if role == "user" and text == SYSTEM_NOTIFICATION_PROMPT:
            skip_next_assistant = True
            continue
        if role == "assistant" and skip_next_assistant:
            skip_next_assistant = False
            continue
        skip_next_assistant = False

        if turns and turns[-1][0] == role:
            turns[-1] = (role, f"{turns[-1][1]}\n\n{text}")
        else:
            turns.append((role, text))

    lines = [
        f"# {title}",
        "",
        f"> **Conversation ID:** `{short_id}`  ",
        f"> **Started:** {started}  ",
    ]
    if summary:
        lines.append(f"> **Summary:** {summary}")
    lines += [
        "",
        "[← Back to index](README.md)",
        "",
        "---",
        "",
    ]

    for index, (role, text) in enumerate(turns, start=1):
        speaker = "User" if role == "user" else "Assistant (Cursor agent)"
        lines += [f"## {speaker}", "", text, ""]
        if index < len(turns):
            lines += ["---", ""]

    return filename, started, "\n".join(lines)


def main(source: Path, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    for path in sorted(source.rglob("*.jsonl")):
        if path.parent.name == "subagents":
            continue
        filename, started, markdown = convert(path)
        out = target / filename
        out.write_text(markdown, encoding="utf-8", newline="\n")
        print(f"{out.name}\t{started}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]))
