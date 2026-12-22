"""Export Cursor agent transcripts (JSONL) to readable Markdown.

Only user prompts and assistant replies are kept: tool calls are not part of the
transcript format, internal tags are stripped, and local paths / secret-looking
values are redacted.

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
)
SECRET_PATTERNS = (
    re.compile(r"(?i)\b(password|passwd|secret|token|api[_-]?key)\b(\s*[:=]\s*)\S+"),
    re.compile(r"\b(sk|ghp|gho|github_pat)_[A-Za-z0-9_]{16,}\b"),
)
HOME_PATH = re.compile(r"(?i)[A-Z]:\\Users\\[^\\\s]+")
TIMESTAMP = re.compile(r"<timestamp>(.*?)</timestamp>", re.DOTALL)
USER_QUERY = re.compile(r"<user_query>(.*?)</user_query>", re.DOTALL)


def clean(text: str) -> str:
    for tag in INTERNAL_TAGS:
        text = re.sub(rf"<{tag}>.*?</{tag}>", "", text, flags=re.DOTALL)
    text = HOME_PATH.sub("~", text)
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
    started = first_timestamp(entries)
    lines = [f"# Conversation `{path.stem[:8]}`", "", f"Started: {started}", ""]
    for entry in entries:
        if "role" not in entry:
            continue
        text = message_text(entry)
        if not text:
            continue
        speaker = "User" if entry["role"] == "user" else "Assistant (Cursor agent)"
        lines += [f"## {speaker}", "", text, ""]
    first_user = next((message_text(e) for e in entries if e.get("role") == "user"), "")
    title = first_user.splitlines()[0][:80] if first_user else "(empty)"
    return started, title, "\n".join(lines)


def main(source: Path, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    for path in sorted(source.rglob("*.jsonl")):
        if path.parent.name == "subagents":
            continue
        started, title, markdown = convert(path)
        out = target / f"{path.stem[:8]}.md"
        out.write_text(markdown, encoding="utf-8", newline="\n")
        print(f"{out.name}\t{started}\t{title}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]))
