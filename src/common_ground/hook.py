"""Claude Code hooks: put what the user understands into the agent's context.

SessionStart loads a short profile; UserPromptSubmit adds the concepts the
message mentions. Both remind the agent of the record skill, which is what
writes evidence; this only reads the store. COMMON_GROUND_HOOK=off silences it.
"""
from __future__ import annotations

import os
import re
from datetime import datetime
from typing import Optional

from common_ground import concepts, estimator, store

CG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__)))), "bin", "cg")

PROFILE_LIMIT = 100  # concepts per band; about 10 tokens each
GUIDE = (
    "How to use this, unless the user prefers otherwise (their instructions and what they say come first): don't re-explain what is known; for unsure, a one-line reminder is enough; "
    "for unknown, explain it in plain words before relying on it or asking the user to choose between options that need it. "
    f"Messages are matched to topics by their words only, so a topic put in other words is missed: when a listed topic comes up and its details aren't in your context, run `{CG} show '<topic name>'` for its description, evidence and past mistakes. "
    "Estimates can be wrong: what the user says in this conversation wins. Don't mention these notes unprompted. "
    "Unless the user started /common-ground:learn or asked to be tested, they are here to get work done: "
    "explain what they need, then carry on. Never ask a question whose answer you already have just to see if they understood; "
    "asking for a decision or a missing fact is fine."
)

RECORD = (
    "Before finishing a reply, check the user's message for evidence and record any with the common-ground:record skill: "
    "they explained how something works (often in passing, while asking for something else), made a design choice or requirement that uses a concept correctly, corrected you, "
    "had something wrong, or said they don't know it. Add the topic if the record lacks it. Saving a decision in notes doesn't cover this. \"ok\" and \"agree\" don't count."
)


def _profile(graph, ests: dict) -> str:
    seen = [e for e in ests.values() if e.steps]
    if not seen:
        return f"common-ground: nothing is recorded yet about what the user understands.\n{RECORD}"
    lines = ["common-ground: what the user understands, estimated from evidence."]
    for band in ("unknown", "unsure", "known"):
        es = sorted((e for e in seen if e.band == band), key=lambda e: e.p, reverse=band == "known")
        if es:
            more = f"; and {len(es) - PROFILE_LIMIT} more" if len(es) > PROFILE_LIMIT else ""
            names = "; ".join(graph.concepts[e.concept].name for e in es[:PROFILE_LIMIT])
            lines.append(f"{band.capitalize()}: {names}{more}")
    return "\n".join([*lines, GUIDE, RECORD])


def _user_skips(prompt: str) -> bool:
    """Whether the prompt matches the user's COMMON_GROUND_SKIP_PATTERN, for
    messages another app sends in their place. A bad pattern skips nothing."""
    pattern = os.environ.get("COMMON_GROUND_SKIP_PATTERN")
    if not pattern:
        return False
    try:
        return re.search(pattern, prompt) is not None
    except re.error:
        return False


def _matches(graph, ests: dict, prompt: str) -> Optional[str]:
    # Background-task results arrive as prompts but aren't the user talking.
    if prompt.lstrip().startswith("<task-notification>") or _user_skips(prompt):
        return None
    hits = concepts.mentioned(graph, prompt)
    if not hits:
        return f"common-ground: {RECORD}"
    lines = ["common-ground: concepts in this message, and how well the user understands them."]
    for c in hits:
        e = ests[c.id]
        state = f"{e.band} {e.p:.2f}" if e.steps else "no evidence yet"
        lines.append(f"- {c.name} [{state}]" + (f": {c.description}" if c.description else ""))
        lines += [f"  misconception: {m}" for m in e.misconceptions[:1]]
    return "\n".join([*lines, RECORD])


def context(event: dict, now: datetime) -> Optional[str]:
    if os.environ.get("COMMON_GROUND_HOOK", "").lower() == "off":
        return None
    graph = concepts.load_graph()
    ests = estimator.estimate_all(graph, store.read("evidence"), now)
    name = event.get("hook_event_name")
    if name == "SessionStart":
        return _profile(graph, ests)
    if name == "UserPromptSubmit":
        return _matches(graph, ests, event.get("prompt") or "")
    return None
