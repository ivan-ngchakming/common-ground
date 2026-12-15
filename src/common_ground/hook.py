"""Claude Code hooks: put what the user understands into the agent's context.

SessionStart loads a short profile; UserPromptSubmit adds the concepts the
message mentions. Reads the store only, never writes evidence.
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from common_ground import concepts, estimator, store

PROFILE_LIMIT = 15  # concepts per band
GUIDE = (
    "How to use this: don't re-explain what is known; for unsure, a one-line reminder is enough; "
    "for unknown, explain it in plain words before relying on it or asking the user to choose between options that need it. "
    "Estimates can be wrong: what the user says in this conversation wins. Don't quiz the user or mention these notes unprompted."
)


def _profile(graph, ests: dict) -> Optional[str]:
    seen = [e for e in ests.values() if e.steps]
    if not seen:
        return None
    lines = ["common-ground: what the user understands, estimated from evidence."]
    for band in ("unknown", "unsure", "known"):
        es = sorted((e for e in seen if e.band == band), key=lambda e: e.p, reverse=band == "known")
        if es:
            more = f"; and {len(es) - PROFILE_LIMIT} more" if len(es) > PROFILE_LIMIT else ""
            names = "; ".join(graph.concepts[e.concept].name for e in es[:PROFILE_LIMIT])
            lines.append(f"{band.capitalize()}: {names}{more}")
    return "\n".join([*lines, GUIDE])


def _matches(graph, ests: dict, prompt: str) -> Optional[str]:
    # Background-task results arrive as prompts but aren't the user talking.
    if prompt.lstrip().startswith("<task-notification>"):
        return None
    hits = concepts.mentioned(graph, prompt)
    if not hits:
        return None
    lines = ["common-ground: concepts in this message, and how well the user understands them."]
    for c in hits:
        e = ests[c.id]
        state = f"{e.band} {e.p:.2f}" if e.steps else "no evidence yet"
        lines.append(f"- {c.name} [{state}]" + (f": {c.description}" if c.description else ""))
        lines += [f"  misconception: {m}" for m in e.misconceptions[:1]]
    return "\n".join([*lines, GUIDE])


def context(event: dict, now: datetime) -> Optional[str]:
    graph = concepts.load_graph()
    ests = estimator.estimate_all(graph, store.read("evidence"), now)
    name = event.get("hook_event_name")
    if name == "SessionStart":
        return _profile(graph, ests)
    if name == "UserPromptSubmit":
        return _matches(graph, ests, event.get("prompt") or "")
    return None
