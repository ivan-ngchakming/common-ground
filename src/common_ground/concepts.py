"""Concept graph: replayed from concepts.jsonl events."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from common_ground import store

LINK_KINDS = ("needs_first", "detail_of", "related")
_SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


@dataclass
class Concept:
    id: str
    name: str
    aliases: list = field(default_factory=list)
    description: str = ""
    anchors: list = field(default_factory=list)

    def labels(self) -> list:
        return [self.id, self.name, *self.aliases]


@dataclass
class Graph:
    concepts: dict = field(default_factory=dict)
    links: set = field(default_factory=set)
    merged: dict = field(default_factory=dict)

    def resolve(self, id: str) -> str:
        seen = set()
        while id in self.merged and id not in seen:
            seen.add(id)
            id = self.merged[id]
        return id

    def has(self, id: str) -> bool:
        return self.resolve(id) in self.concepts

    def out(self, id: str, kinds: tuple) -> list:
        id = self.resolve(id)
        return sorted(t for f, k, t in self.links if f == id and k in kinds)


def load_graph() -> Graph:
    g = Graph()
    for e in store.read("concepts"):
        try:
            _apply(g, e)
        except (KeyError, TypeError, AttributeError):
            continue  # malformed event (e.g. hand-edited); ignore it
    return g


def _apply(g: Graph, e: dict) -> None:
    t = e.get("type")
    if t == "concept":
        g.concepts[e["id"]] = Concept(
            e["id"], e.get("name", e["id"]), list(e.get("aliases", [])),
            e.get("description", ""), list(e.get("anchors", [])),
        )
    elif t == "alias" and g.has(e["id"]):
        g.concepts[g.resolve(e["id"])].aliases.append(e["alias"])
    elif t == "link":
        g.links.add((g.resolve(e["from"]), e["kind"], g.resolve(e["to"])))
    elif t == "unlink":
        g.links.discard((g.resolve(e["from"]), e["kind"], g.resolve(e["to"])))
    elif t == "merge":
        dup, into = g.resolve(e["from"]), g.resolve(e["into"])
        if dup == into or dup not in g.concepts or into not in g.concepts:
            return
        gone = g.concepts.pop(dup)
        g.concepts[into].aliases.extend([gone.id, gone.name, *gone.aliases])
        g.merged[dup] = into
        fix = lambda x: into if x == dup else x  # noqa: E731
        g.links = {(fix(f), k, fix(t)) for f, k, t in g.links if fix(f) != fix(t)}


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _tokens(text: str) -> set:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def find(graph: Graph, text: str, limit: int = 5) -> list:
    q = text.strip().lower()
    qt = _tokens(text)
    scored = []
    for c in graph.concepts.values():
        labels = [x.lower() for x in c.labels()]
        if q in labels:
            score = 3.0
        elif q and any(q in x for x in labels):
            score = 2.0
        else:
            score = max((len(qt & _tokens(x)) / len(qt) for x in labels), default=0) if qt else 0
        if score > 0:
            scored.append((score, c.id, c))
    scored.sort(key=lambda s: (-s[0], s[1]))
    return [c for _, _, c in scored[:limit]]


_STOP = {"a", "an", "and", "are", "by", "for", "from", "how", "in", "is", "it", "its", "of", "on", "or", "the", "to", "vs", "what", "who", "with"}
MENTION_COVERAGE = 0.6


def _words(text: str) -> list:
    """Lowercase words in order, with plural 's' dropped from longer ones."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w for w in words]


def mentioned(graph: Graph, text: str, limit: int = 5) -> list:
    """Concepts a passage of text talks about, best match first.

    `find` expects a short query; this takes a whole message. A label matches if
    it appears word for word, or if most of it appears in any order, where words
    shared by many concepts (a product name, say) count for little.
    """
    text_words = _words(text)
    present, joined = set(text_words), f" {' '.join(text_words)} "
    labels = {c.id: [_words(x) for x in c.labels()] for c in graph.concepts.values()}
    spread = {}
    for ls in labels.values():
        for w in {w for words in ls for w in words}:
            spread[w] = spread.get(w, 0) + 1
    scored = []
    for cid, ls in labels.items():
        best = 0.0
        for words in ls:
            content = set(words) - _STOP
            if not content:
                continue
            if f" {' '.join(words)} " in joined:
                best = max(best, 1.0 + len(content))
            elif len(content & present) >= 2:
                cover = sum(1 / spread[w] for w in content & present) / sum(1 / spread[w] for w in content)
                if cover >= MENTION_COVERAGE:
                    best = max(best, cover)
        if best:
            scored.append((best, cid))
    scored.sort(key=lambda s: (-s[0], s[1]))
    return [graph.concepts[cid] for _, cid in scored[:limit]]


def _require(graph: Graph, id: str) -> str:
    if not graph.has(id):
        raise ValueError(f"no concept with id '{id}'")
    return graph.resolve(id)


def add_concept(id, name, aliases=(), description="", anchors=()) -> dict:
    if not _SLUG.match(id):
        raise ValueError(f"'{id}' is not a valid id; use lowercase words joined by hyphens, e.g. '{slugify(id)}'")
    g = load_graph()
    taken = {}
    for c in g.concepts.values():
        for label in c.labels():
            taken[label.lower()] = c.id
    for label in (id, name, *aliases):
        if label.lower() in taken:
            raise ValueError(f"'{label}' is already used by concept '{taken[label.lower()]}'")
    return store.append("concepts", {
        "type": "concept", "id": id, "name": name, "aliases": list(aliases),
        "description": description, "anchors": list(anchors),
    })


def add_alias(id, alias) -> dict:
    g = load_graph()
    id = _require(g, id)
    for c in g.concepts.values():
        if alias.lower() in (x.lower() for x in c.labels()):
            raise ValueError(f"'{alias}' is already used by concept '{c.id}'")
    return store.append("concepts", {"type": "alias", "id": id, "alias": alias})


def add_link(frm, kind, to) -> dict:
    if kind not in LINK_KINDS:
        raise ValueError(f"link kind must be one of {', '.join(LINK_KINDS)}")
    g = load_graph()
    frm, to = _require(g, frm), _require(g, to)
    if frm == to:
        raise ValueError("a concept can't link to itself")
    return store.append("concepts", {"type": "link", "from": frm, "kind": kind, "to": to})


def unlink(frm, kind, to) -> dict:
    g = load_graph()
    frm, to = g.resolve(frm), g.resolve(to)
    if (frm, kind, to) not in g.links:
        raise ValueError(f"no link {frm} {kind} {to}")
    return store.append("concepts", {"type": "unlink", "from": frm, "kind": kind, "to": to})


def merge(dup, into) -> dict:
    g = load_graph()
    dup, into = _require(g, dup), _require(g, into)
    if dup == into:
        raise ValueError("can't merge a concept into itself")
    return store.append("concepts", {"type": "merge", "from": dup, "into": into})
