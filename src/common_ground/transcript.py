"""Read the question Claude asked from a Claude Code session transcript."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Optional

_STUCK_MARKER = re.compile(r"<command-name>/(?:[\w-]+:)?stuck</command-name>")


def claude_home() -> Path:
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


def project_dir(cwd: str) -> Path:
    return claude_home() / "projects" / re.sub(r"[^A-Za-z0-9]", "-", cwd)


def find_transcript(cwd: str, session_id: Optional[str] = None) -> Optional[Path]:
    if session_id:
        matches = sorted((claude_home() / "projects").glob(f"*/{session_id}.jsonl"))
        if matches:
            return matches[0]
    d = project_dir(cwd)
    if not d.is_dir():
        return None
    files = list(d.glob("*.jsonl"))
    return max(files, key=lambda f: f.stat().st_mtime) if files else None


def _entries(path: Path) -> list:
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(e, dict) and not e.get("isSidechain"):
                out.append(e)
    return out


def _text_of(content) -> str:
    if isinstance(content, str):
        return content
    return "".join(b.get("text", "") for b in content if isinstance(b, dict))


def _format_picker(questions: list) -> str:
    parts = []
    for q in questions:
        lines = [q.get("question", "")]
        lines += [f"- {o.get('label', '')}: {o.get('description', '')}" for o in q.get("options", [])]
        parts.append("\n".join(lines))
    return "\n\n".join(parts)


def _question_in(entry: dict) -> Optional[dict]:
    content = (entry.get("message") or {}).get("content")
    if isinstance(content, str):
        return {"kind": "text", "text": content.strip()} if content.strip() else None
    if not isinstance(content, list):
        return None
    for block in content:
        if isinstance(block, dict) and block.get("type") == "tool_use" and block.get("name") == "AskUserQuestion":
            return {"kind": "picker", "text": _format_picker((block.get("input") or {}).get("questions", []))}
    texts = [b.get("text", "").strip() for b in content if isinstance(b, dict) and b.get("type") == "text"]
    texts = [t for t in texts if t]
    return {"kind": "text", "text": texts[-1]} if texts else None


def last_question(path: Path) -> Optional[dict]:
    entries = _entries(path)
    end = len(entries)
    for i in range(len(entries) - 1, -1, -1):
        e = entries[i]
        if e.get("type") == "user" and _STUCK_MARKER.search(_text_of((e.get("message") or {}).get("content", ""))):
            end = i
            break
    for e in reversed(entries[:end]):
        if e.get("type") == "assistant":
            q = _question_in(e)
            if q:
                return q
    return None
