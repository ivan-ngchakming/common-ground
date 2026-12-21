"""cg: the common-ground command line."""
from __future__ import annotations

import argparse
import json
import os
import secrets
import sys
from datetime import datetime, timezone

from common_ground import concepts, estimator, hook, store, transcript

SOURCES = ("learn", "stuck", "conversation", "manual")


class UserError(Exception):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _emit(args, data, text: str) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2) if getattr(args, "json", False) else text)


def _require(graph, id: str) -> str:
    if graph.has(id):
        return graph.resolve(id)
    named = [c.id for c in graph.concepts.values() if id.lower() in (x.lower() for x in c.labels())]
    if len(named) == 1:
        return named[0]
    near = concepts.find(graph, id.replace("-", " "))
    hint = f" Did you mean: {', '.join(c.id for c in near)}?" if near else ""
    raise UserError(f"no concept '{id}'.{hint}")


def _fmt(e) -> str:
    return f"[{e.band} {e.p:.2f}]"


# --- concept commands ---

def cmd_find(args):
    g = concepts.load_graph()
    ests = estimator.estimate_all(g, store.read("evidence"), _now())
    hits = concepts.find(g, args.text)
    data = [{"id": c.id, "name": c.name, "aliases": c.aliases, "band": ests[c.id].band, "p": round(ests[c.id].p, 2)} for c in hits]
    lines = [f"{c.id} — {c.name}" + (f" ({', '.join(c.aliases)})" if c.aliases else "") + f" {_fmt(ests[c.id])}" for c in hits]
    _emit(args, data, "\n".join(lines) or "no matches")


def cmd_concept_add(args):
    concepts.add_concept(args.id, args.name, args.alias or [], args.description or "")
    print(args.id)


def cmd_concept_alias(args):
    concepts.add_alias(_require(concepts.load_graph(), args.id), args.alias)


def cmd_link(args):
    g = concepts.load_graph()
    concepts.add_link(_require(g, args.frm), args.kind, _require(g, args.to))


def cmd_unlink(args):
    concepts.unlink(args.frm, args.kind, args.to)


def cmd_merge(args):
    g = concepts.load_graph()
    concepts.merge(_require(g, args.dup), _require(g, args.into))


# --- evidence commands ---

def _past_time(text: str) -> str:
    try:
        at = datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        raise UserError("--at must be a UTC time like 2026-11-20T15:04:05Z")
    if at > datetime.now(timezone.utc):
        raise UserError("--at can't be in the future")
    return text


def cmd_record(args):
    if args.kind not in estimator.KINDS:
        raise UserError(f"kind must be one of: {', '.join(estimator.KINDS)}")
    g = concepts.load_graph()
    cid = _require(g, args.id)
    rec = {"concept": cid, "kind": args.kind, "note": args.note or "", "source": args.source}
    if args.session:
        rec["session"] = args.session
    if args.at:
        rec["at"] = _past_time(args.at)
    print(store.append("evidence", rec)["eid"])


def cmd_retract(args):
    if not any(e.get("eid") == args.eid and "kind" in e for e in store.read("evidence")):
        raise UserError(f"no evidence entry with eid '{args.eid}'")
    store.append("evidence", {"type": "retract", "eid": args.eid})


def cmd_show(args):
    g = concepts.load_graph()
    cid = _require(g, args.id)
    evidence = store.read("evidence")
    e = estimator.estimate(g, evidence, cid, _now())
    c = g.concepts[cid]
    lines = [f"{cid} — {c.name} {_fmt(e)}"]
    if c.description:
        lines.append(c.description)
    for s in e.steps:
        if s.via:
            # The note describes the source concept, not this one, so don't show it here.
            what = f"inferred from demonstrating {s.via}"
        else:
            what = s.kind + (f" — {s.note}" if s.note else "")
        lines.append(f"  {s.at[:10]} {what} → {s.p_after:.2f}  [{s.eid}]")
    if e.capped_by:
        lines.append(f"  capped at {e.p:.2f}: inferred credit can't exceed {e.capped_by}, the concept it came from")
    if not e.steps:
        lines.append("  no evidence yet")
        ests = estimator.estimate_all(g, evidence, _now())
        parents = [p for p in g.out(cid, ("detail_of",)) if ests[p].steps]
        if parents:
            lines.append("  hint: broader concept(s) with evidence: " + ", ".join(f"{p} {_fmt(ests[p])}" for p in parents))
    if e.misconceptions:
        lines.append("Misconceptions:")
        lines += [f"  - {m}" for m in e.misconceptions]
    data = {"id": cid, "name": c.name, "p": round(e.p, 4), "band": e.band, "misconceptions": e.misconceptions,
            "steps": [s.__dict__ for s in e.steps]}
    _emit(args, data, "\n".join(lines))


def cmd_map(args):
    g = concepts.load_graph()
    root = _require(g, args.id)
    ests = estimator.estimate_all(g, store.read("evidence"), _now())
    lines, seen, data = [], set(), []

    def walk(cid, depth, via, parent=None):
        label = f"{'  ' * depth}{via + ' ' if via else ''}{cid} {_fmt(ests[cid])}"
        if cid in seen:
            lines.append(label + " (see above)")
            return
        seen.add(cid)
        lines.append(label)
        data.append({"id": cid, "depth": depth, "band": ests[cid].band, "p": round(ests[cid].p, 2)})
        # Don't walk a detail_of edge straight back to the node we came from: a
        # detail shown under its parent would otherwise print that parent again.
        for f, k, t in sorted(g.links):
            if f == cid and k in estimator.PROPAGATE_ALONG and not (k == "detail_of" and t == parent):
                walk(t, depth + 1, k, cid)
        for f, k, t in sorted(g.links):
            if t == cid and k == "detail_of" and f != parent:
                walk(f, depth + 1, "detail", cid)

    walk(root, 0, "")
    _emit(args, data, "\n".join(lines))


def cmd_profile(args):
    g = concepts.load_graph()
    ests = [e for e in estimator.estimate_all(g, store.read("evidence"), _now()).values() if e.steps]
    strong = sorted((e for e in ests if e.band == "known"), key=lambda e: -e.p)[:5]
    weak = sorted((e for e in ests if e.band != "known"), key=lambda e: e.p)[:5]
    mis = [(e.concept, m) for e in ests for m in e.misconceptions][:5]
    lines = ["Known: " + (", ".join(f"{e.concept} {e.p:.2f}" for e in strong) or "none yet"),
             "Not yet known: " + (", ".join(f"{e.concept} {e.p:.2f}" for e in weak) or "none yet"),
             "Misconceptions:"] + ([f"  - {c}: {m}" for c, m in mis] or ["  none recorded"])
    data = {"known": [e.concept for e in strong], "weakest": [e.concept for e in weak],
            "misconceptions": [{"concept": c, "note": m} for c, m in mis]}
    _emit(args, data, "\n".join(lines))


def cmd_log(args):
    g = concepts.load_graph()
    evidence = store.read("evidence")
    retracted = {e["eid"] for e in evidence if e.get("type") == "retract"}
    rows = [("concepts", r) for r in store.read("concepts")] + [("evidence", r) for r in evidence]
    rows += [("stuck", r) for r in store.read("stuck")]
    rows.sort(key=lambda r: r[1].get("at", ""))
    want = g.resolve(args.concept) if args.concept else None
    lines = []
    for file, r in rows:
        if want and want not in {g.resolve(str(r.get(k, ""))) for k in ("id", "concept", "from", "to", "into")}:
            continue
        mark = " [retracted]" if r.get("eid") in retracted else ""
        body = {k: v for k, v in r.items() if k not in ("at", "eid")}
        lines.append(f"{r.get('at', '')[:16]} {file:8} {r.get('eid', '')}{mark} {json.dumps(body, ensure_ascii=False)}")
    print("\n".join(lines) or "store is empty")


def cmd_session_new(args):
    print(secrets.token_hex(4))


def cmd_cleared(args):
    for cid in sorted(estimator.cleared(concepts.load_graph(), store.read("evidence"), args.session)):
        print(cid)


# --- stuck ---

def cmd_stuck_add(args):
    project = args.project or os.getcwd()
    if args.from_transcript:
        session_id = args.session_id or os.environ.get("CLAUDE_CODE_SESSION_ID")
        path = transcript.find_transcript(project, session_id)
        if path is None:
            print(f"no Claude Code transcript found for {project}", file=sys.stderr)
            return 2
        q = transcript.last_question(path)
        if q is None:
            print(f"no question from Claude found before /stuck in {path.name}", file=sys.stderr)
            return 2
        question, kind, verbatim = q["text"], q["kind"], True
    elif args.question_file:
        with open(args.question_file, encoding="utf-8") as f:
            question, kind, verbatim = f.read().strip(), "text", False
    else:
        raise UserError("give --from-transcript or --question-file")
    rec = store.append("stuck", {"project": project, "question": question, "question_kind": kind,
                                 "verbatim": verbatim, "note": args.note or "", "concepts": [], "helped": None})
    print(f"{rec['eid']}\n{question}")
    return 0


def _captures() -> list:
    rows = store.read("stuck")
    caps = {r["eid"]: dict(r) for r in rows if "question" in r}
    for r in rows:
        cap = caps.get(r.get("stuck"))
        if cap is None:
            continue
        if r.get("type") == "tag":
            cap["concepts"] = cap["concepts"] + [c for c in r["concepts"] if c not in cap["concepts"]]
        elif r.get("type") == "helped":
            cap["helped"] = r["helped"]
    return sorted(caps.values(), key=lambda c: c["at"], reverse=True)


def _require_capture(eid: str) -> None:
    if not any(c["eid"] == eid for c in _captures()):
        raise UserError(f"no /stuck capture with eid '{eid}'")


def cmd_stuck_tag(args):
    _require_capture(args.eid)
    g = concepts.load_graph()
    ids = [_require(g, c) for c in args.concepts]
    store.append("stuck", {"type": "tag", "stuck": args.eid, "concepts": ids})


def cmd_stuck_helped(args):
    _require_capture(args.eid)
    store.append("stuck", {"type": "helped", "stuck": args.eid, "helped": args.answer == "yes"})


def cmd_stuck_list(args):
    caps = _captures()
    lines = []
    for c in caps:
        flags = ("" if c["verbatim"] else " [not verbatim]") + ("" if c["helped"] is None else f" helped={c['helped']}")
        lines.append(f"{c['at'][:16]} {c['eid']} {c['project']}{flags}")
        if c["note"]:
            lines.append(f"  note: {c['note']}")
        if c["concepts"]:
            lines.append(f"  concepts: {', '.join(c['concepts'])}")
        lines += ["  | " + ln for ln in c["question"].splitlines()]
    _emit(args, caps, "\n".join(lines) or "no captures yet")


# --- hook ---

def cmd_hook(args):
    # Runs on every message: a failure here must never block the user's prompt.
    try:
        event = json.load(sys.stdin)
        text = hook.context(event, _now())
    except Exception as e:
        print(f"cg hook: {e}", file=sys.stderr)
        return 0
    if text:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": event["hook_event_name"], "additionalContext": text}}))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="cg", description="common-ground: track what you understand.")
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name, fn, help, json_out=False, parent=sub):
        sp = parent.add_parser(name, help=help)
        sp.set_defaults(fn=fn)
        if json_out:
            sp.add_argument("--json", action="store_true")
        return sp

    sp = add("find", cmd_find, "find concepts matching text", True)
    sp.add_argument("text")

    concept = sub.add_parser("concept", help="create concepts and aliases").add_subparsers(dest="sub", required=True)
    sp = add("add", cmd_concept_add, "create a concept", parent=concept)
    sp.add_argument("id")
    sp.add_argument("--name", required=True)
    sp.add_argument("--alias", action="append")
    sp.add_argument("--description")
    sp = add("alias", cmd_concept_alias, "add an alias", parent=concept)
    sp.add_argument("id")
    sp.add_argument("alias")

    for name, fn in (("link", cmd_link), ("unlink", cmd_unlink)):
        sp = add(name, fn, f"{name} two concepts")
        sp.add_argument("frm", metavar="from")
        sp.add_argument("kind", choices=concepts.LINK_KINDS)
        sp.add_argument("to")

    sp = add("merge", cmd_merge, "merge a duplicate concept into another")
    sp.add_argument("dup")
    sp.add_argument("--into", required=True)

    sp = add("record", cmd_record, "record evidence about a concept")
    sp.add_argument("id")
    sp.add_argument("kind")
    sp.add_argument("--note")
    sp.add_argument("--source", choices=SOURCES, default="manual")
    sp.add_argument("--session")
    sp.add_argument("--at", help="when it happened, for past evidence (UTC, e.g. 2026-11-20T15:04:05Z); default now")

    sp = add("retract", cmd_retract, "withdraw an evidence entry")
    sp.add_argument("eid")

    sp = add("show", cmd_show, "estimate for a concept, with its evidence", True)
    sp.add_argument("id")
    sp = add("map", cmd_map, "prerequisites and details below a concept", True)
    sp.add_argument("id")
    add("profile", cmd_profile, "short summary of what's known", True)
    sp = add("log", cmd_log, "everything in the store, oldest first")
    sp.add_argument("--concept")

    session = sub.add_parser("session", help="learning sessions").add_subparsers(dest="sub", required=True)
    add("new", cmd_session_new, "print a new session id", parent=session)
    sp = add("cleared", cmd_cleared, "concepts demonstrated in a session")
    sp.add_argument("--session", required=True)

    stuck = sub.add_parser("stuck", help="/stuck captures").add_subparsers(dest="sub", required=True)
    sp = add("add", cmd_stuck_add, "save a capture", parent=stuck)
    sp.add_argument("--from-transcript", action="store_true")
    sp.add_argument("--session-id")
    sp.add_argument("--question-file")
    sp.add_argument("--note")
    sp.add_argument("--project")
    sp = add("tag", cmd_stuck_tag, "attach concepts to a capture", parent=stuck)
    sp.add_argument("eid")
    sp.add_argument("concepts", nargs="+")
    sp = add("helped", cmd_stuck_helped, "record whether the rewrite was enough", parent=stuck)
    sp.add_argument("eid")
    sp.add_argument("answer", choices=("yes", "no"))
    add("list", cmd_stuck_list, "list captures, newest first", True, parent=stuck)
    add("hook", cmd_hook, "answer a Claude Code hook (event JSON on stdin)")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.fn(args) or 0
    except (UserError, ValueError) as e:
        print(f"cg: {e}", file=sys.stderr)
        return 1
