"""Bayesian Knowledge Tracing over the evidence log.

Nothing here is stored: estimates are recomputed from evidence on demand, so
the parameters below can change without migrating any data.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

PRIOR = 0.30
EXPLAINED_LEARN = 0.05
HALF_LIFE_DAYS = 14.0
KNOWN_FROM = 0.75
UNSURE_FROM = 0.40

# (P(observation | knows), P(observation | doesn't know))
PARAMS = {
    "claimed_known": (0.95, 0.70),
    "claimed_unknown": (0.05, 0.70),
    "applied_with_help": (0.90, 0.50),
    "demonstrated": (0.90, 0.20),
    "contradicted": (0.10, 0.80),
    "propagated": (0.80, 0.35),
}
KINDS = ("explained", "claimed_known", "claimed_unknown", "applied_with_help", "demonstrated", "contradicted")
PROPAGATE_ALONG = ("needs_first", "detail_of")


@dataclass
class Step:
    eid: str
    kind: str
    at: str
    note: str
    via: Optional[str]
    p_after: float


@dataclass
class Estimate:
    concept: str
    p: float
    band: str
    steps: list = field(default_factory=list)
    misconceptions: list = field(default_factory=list)


def band(p: float) -> str:
    if p >= KNOWN_FROM:
        return "known"
    if p >= UNSURE_FROM:
        return "unsure"
    return "unknown"


def parse_time(at: str) -> datetime:
    return datetime.fromisoformat(at.replace("Z", "+00:00"))


def _decay(p: float, since: datetime, until: datetime, half_life: float) -> float:
    days = max((until - since).total_seconds() / 86400, 0)
    return PRIOR + (p - PRIOR) * 2 ** (-days / half_life)


def _live(graph, evidence: list) -> list:
    """Evidence entries minus retractions, with concepts resolved through merges."""
    retracted = {e["eid"] for e in evidence if e.get("type") == "retract"}
    live = []
    for e in evidence:
        if e.get("type") == "retract" or e.get("eid") in retracted or e.get("kind") not in KINDS:
            continue
        if not isinstance(e.get("concept"), str) or not isinstance(e.get("at"), str):
            continue
        live.append({**e, "concept": graph.resolve(e["concept"])})
    return live


def reachable(graph, start: str) -> list:
    """Concepts reachable from start via needs_first/detail_of, excluding start."""
    seen, order, queue = {start}, [], deque([start])
    while queue:
        for nxt in graph.out(queue.popleft(), PROPAGATE_ALONG):
            if nxt not in seen:
                seen.add(nxt)
                order.append(nxt)
                queue.append(nxt)
    return order


def _steps_by_concept(graph, evidence: list) -> dict:
    steps = {}
    for i, e in enumerate(_live(graph, evidence)):
        steps.setdefault(e["concept"], []).append((e["at"], i, e, None))
        if e["kind"] == "demonstrated":
            for other in reachable(graph, e["concept"]):
                steps.setdefault(other, []).append((e["at"], i, e, e["concept"]))
    for lst in steps.values():
        lst.sort(key=lambda s: (s[0], s[1]))
    return steps


def _run(concept: str, steps: list, now: datetime) -> Estimate:
    p, half_life, last = PRIOR, HALF_LIFE_DAYS, None
    out, misconceptions = [], []
    for at, _, e, via in steps:
        t = parse_time(at)
        if last is not None:
            p = _decay(p, last, t, half_life)
        kind = e["kind"]
        if via is None and kind == "explained":
            p += (1 - p) * EXPLAINED_LEARN
        else:
            a, b = PARAMS["propagated" if via else kind]
            p = p * a / (p * a + (1 - p) * b)
        if via is None and kind == "demonstrated":
            half_life *= 2
        if via is None and kind == "contradicted" and e.get("note"):
            misconceptions.insert(0, e["note"])
        out.append(Step(e.get("eid", ""), kind, at, e.get("note", ""), via, p))
        last = t
    if last is not None:
        p = _decay(p, last, now, half_life)
    return Estimate(concept, p, band(p), out, misconceptions)


def estimate(graph, evidence: list, concept: str, now: datetime) -> Estimate:
    concept = graph.resolve(concept)
    return _run(concept, _steps_by_concept(graph, evidence).get(concept, []), now)


def estimate_all(graph, evidence: list, now: datetime) -> dict:
    steps = _steps_by_concept(graph, evidence)
    return {cid: _run(cid, steps.get(cid, []), now) for cid in graph.concepts}


def cleared(graph, evidence: list, session: str) -> set:
    done = set()
    for e in _live(graph, evidence):
        if e.get("session") == session and e["kind"] == "demonstrated":
            done.add(e["concept"])
            done.update(reachable(graph, e["concept"]))
    return done
