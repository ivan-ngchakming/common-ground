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
HALF_LIFE_DAYS = 60.0
KNOWN_FROM = 0.75
UNSURE_FROM = 0.40

# (P(observation | knows), P(observation | doesn't know))
PARAMS = {
    "claimed_known": (0.95, 0.70),
    "claimed_unknown": (0.05, 0.70),
    "applied_with_help": (0.90, 0.50),
    # Said back after Claude explained it: in their own words it shows almost as
    # much as an unaided answer; in Claude's words, little more than a claim.
    "repeated": (0.90, 0.70),
    "restated": (0.90, 0.25),
    "demonstrated": (0.90, 0.20),
    # Explaining it correctly, in their own words, without being asked: the
    # strongest evidence there is. One entry takes the prior to "known".
    "demonstrated_unprompted": (0.90, 0.10),
    "contradicted": (0.10, 0.80),
    # Left out of an otherwise correct explanation of a broader concept. Weak:
    # people skip things they know, too.
    "omitted": (0.60, 0.90),
    "propagated": (0.80, 0.35),
}
KINDS = ("explained", "claimed_known", "claimed_unknown", "applied_with_help", "repeated", "restated", "demonstrated",
         "demonstrated_unprompted", "contradicted", "omitted")
DEMONSTRATIONS = ("restated", "demonstrated", "demonstrated_unprompted")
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
    capped_by: Optional[str] = None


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
        if e["kind"] in DEMONSTRATIONS:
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
        if via is None and kind in DEMONSTRATIONS:
            # Showing it now overrides earlier gaps and mix-ups: they can't hold
            # the estimate below where it would be had they never happened.
            p = max(p, PRIOR)
            misconceptions.clear()
        if via is None and kind == "explained":
            p += (1 - p) * EXPLAINED_LEARN
        else:
            a, b = PARAMS["propagated" if via else kind]
            p = p * a / (p * a + (1 - p) * b)
        if via is None and kind in DEMONSTRATIONS:
            half_life *= 2
        if via is None and kind == "contradicted" and e.get("note"):
            misconceptions.insert(0, e["note"])
        out.append(Step(e.get("eid", ""), kind, at, e.get("note", ""), via, p))
        last = t
    if last is not None:
        p = _decay(p, last, now, half_life)
    return Estimate(concept, p, band(p), out, misconceptions)


def _capped(est: Estimate, steps: list, direct: dict) -> Estimate:
    """A concept with only inferred credit can't score above the concepts it was
    inferred from, judged on their own direct evidence."""
    if not steps or any(via is None for _, _, _, via in steps):
        return est
    best = max(sorted({via for _, _, _, via in steps}), key=lambda s: direct[s].p)
    if est.p > direct[best].p:
        est.p, est.band, est.capped_by = direct[best].p, band(direct[best].p), best
    return est


def estimate_all(graph, evidence: list, now: datetime) -> dict:
    steps = _steps_by_concept(graph, evidence)
    direct = {cid: _run(cid, [s for s in lst if s[3] is None], now) for cid, lst in steps.items()}
    return {cid: _capped(_run(cid, steps.get(cid, []), now), steps.get(cid, []), direct) for cid in graph.concepts}


def estimate(graph, evidence: list, concept: str, now: datetime) -> Estimate:
    return estimate_all(graph, evidence, now)[graph.resolve(concept)]


def cleared(graph, evidence: list, session: str) -> set:
    done = set()
    for e in _live(graph, evidence):
        if e.get("session") == session and e["kind"] in DEMONSTRATIONS:
            done.add(e["concept"])
            done.update(reachable(graph, e["concept"]))
    return done
