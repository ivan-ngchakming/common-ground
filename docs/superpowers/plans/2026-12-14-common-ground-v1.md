# common-ground v1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Claude Code plugin with `/stuck` and `/learn`, backed by `cg`, a standard-library Python program that owns a per-user evidence store and computes understanding estimates.

**Architecture:** `src/common_ground/` holds four focused modules (store, concepts, estimator, transcript) and a CLI. `bin/cg` is a shim that runs the CLI. Two command prompts in `commands/` tell Claude which `cg` subcommands to run. The store is append-only JSON Lines in `~/.common-ground/`.

**Tech Stack:** Python 3.9+ standard library only (`argparse`, `json`, `unittest`, `dataclasses`, `datetime`, `re`, `secrets`). Claude Code plugin format.

**Spec:** `docs/superpowers/specs/2026-12-14-common-ground-v1-design.md`

## Global Constraints

- Python 3.9+ (macOS `/usr/bin/python3` is 3.9): use `from __future__ import annotations`; no `match`, no `X | Y` at runtime.
- Standard library only. No `pip install`, no third-party test runner. Tests: `python3 -m unittest discover -s tests -v`.
- No network calls of any kind.
- Store location `~/.common-ground/`, overridden by `COMMON_GROUND_HOME`. Every test sets `COMMON_GROUND_HOME` to a temp dir.
- Store files are append-only JSONL: `concepts.jsonl`, `evidence.jsonl`, `stuck.jsonl`. Never rewrite a file. Every line has `eid` (8 hex chars from `secrets.token_hex(4)`) and `at` (UTC ISO-8601, `Z` suffix).
- Evidence kinds exactly: `explained`, `claimed_known`, `claimed_unknown`, `applied_with_help`, `demonstrated`, `contradicted`. Sources: `learn`, `stuck`, `manual`.
- Link kinds exactly: `needs_first`, `detail_of`, `related`.
- Estimator defaults (one table in `estimator.py`): prior 0.30; `explained` learn step 0.05; observations (P(obs|knows), P(obs|doesn't)): `claimed_known` 0.95/0.70, `claimed_unknown` 0.05/0.70, `applied_with_help` 0.90/0.50, `demonstrated` 0.90/0.20, `contradicted` 0.10/0.80, propagated demonstrated 0.80/0.35; half-life 14 days, doubling per direct `demonstrated`; bands `unknown` < 0.40 ≤ `unsure` < 0.75 ≤ `known`.
- Code Claude wrote is never evidence; nothing in `cg` infers evidence by itself.

## Review Focus

1. **A half-written or corrupt line in a store file** (crash mid-append, hand edit): reading skips it with a warning on stderr and everything else still works. Test in Task 1.
2. **Link cycles** (A needs_first B, B needs_first A): propagation, `cg map` and `cg cleared` terminate and visit each concept once. Tests in Tasks 3 and 5.
3. **Merge chains and evidence on merged ids** (A merged into B, B into C; evidence recorded on A): everything counts for C; `find` returns only C. Test in Task 2 and Task 3.
4. **`/stuck` with nothing to capture** (no transcript found, or no assistant question before the `/stuck` invocation): `cg` exits 2 with a one-line reason, so the prompt can fall back. Test in Task 4.
5. **A typo'd concept id in `cg record` / `cg link`**: refused with exit 1 and "did you mean" candidates from `find`, never silently creating a concept. Test in Task 5.

## File Structure

```
.claude-plugin/plugin.json          manifest
.claude-plugin/marketplace.json     single-plugin marketplace (source "./")
bin/cg                              executable shim → common_ground.cli.main
commands/stuck.md                   /stuck prompt
commands/learn.md                   /learn prompt
src/common_ground/__init__.py
src/common_ground/store.py          paths, append, read
src/common_ground/concepts.py       graph replay, find, validation, mutations
src/common_ground/estimator.py      BKT, decay, propagation, bands, cleared
src/common_ground/transcript.py     locate transcript, extract last question
src/common_ground/cli.py            argparse subcommands, output formatting
tests/test_store.py, test_concepts.py, test_estimator.py, test_transcript.py, test_cli.py
tests/fixtures/transcript_picker.jsonl, transcript_text.jsonl
README.md                           install, commands, privacy
```

---

### Task 1: Store

**Files:**
- Create: `src/common_ground/__init__.py`, `src/common_ground/store.py`
- Test: `tests/test_store.py`, `tests/__init__.py` (inserts `src` into `sys.path`)

**Interfaces:**
- Produces:
  - `home() -> pathlib.Path`: `COMMON_GROUND_HOME` or `~/.common-ground`, created if missing.
  - `now() -> str`: UTC ISO-8601 with `Z`, seconds precision.
  - `append(file: str, record: dict) -> dict`: `file` in `{"concepts", "evidence", "stuck"}`; adds `eid` and `at` if absent; writes one line with `json.dumps(..., ensure_ascii=False)`; returns the stored record.
  - `read(file: str) -> list[dict]`: all valid lines in order; missing file → `[]`.

- [ ] **Step 1: Write failing tests** in `tests/test_store.py`:
  - `test_append_then_read_roundtrip`: append two records to `"evidence"`; `read("evidence")` returns both in order, each with 8-char `eid` and `at` ending `Z`.
  - `test_append_keeps_given_eid_and_at`.
  - `test_unknown_file_rejected`: `append("other", {})` raises `ValueError`.
  - `test_corrupt_line_skipped`: write a valid line, then `'{"half": '` with no newline-terminated JSON, then a valid line; `read` returns the 2 valid records and writes a warning to stderr (capture with `contextlib.redirect_stderr`).
  - `test_home_respects_env`: `home()` equals the temp `COMMON_GROUND_HOME`.
- [ ] **Step 2: Run** `python3 -m unittest tests.test_store -v` → FAIL (module missing).
- [ ] **Step 3: Implement** `store.py`. Open files in append mode with `encoding="utf-8"`; if the file doesn't end in a newline, prepend one before writing (so an earlier half-line can't swallow the new record).
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat: append-only JSONL store`.

### Task 2: Concepts graph

**Files:**
- Create: `src/common_ground/concepts.py`
- Test: `tests/test_concepts.py`

**Interfaces:**
- Consumes: `store.append`, `store.read`.
- Produces:
  - `LINK_KINDS = ("needs_first", "detail_of", "related")`
  - `@dataclass Concept(id: str, name: str, aliases: list[str], description: str, anchors: list[dict])`
  - `@dataclass Graph(concepts: dict[str, Concept], links: set[tuple[str, str, str]], merged: dict[str, str])` (links are `(from, kind, to)` in resolved ids; `merged` maps dup → into). Methods: `resolve(id: str) -> str` (follows merge chains; unknown id returned unchanged), `has(id: str) -> bool` (after resolve), `out(id: str, kinds: tuple[str, ...]) -> list[str]` (targets of links from `id`).
  - `load_graph() -> Graph`: replays `concepts.jsonl` events `concept`, `alias`, `link`, `unlink`, `merge` in order. On merge, the dup's name and aliases become aliases of `into`, its links are rewritten to `into` (dropping self-links), and the dup leaves `concepts`.
  - `find(graph: Graph, text: str, limit: int = 5) -> list[Concept]`: score = 3 if text equals id/name/alias (case-insensitive), 2 if substring of any, else token overlap ratio on `[a-z0-9]+` tokens; return score > 0 sorted descending.
  - `slugify(text: str) -> str`: lowercase, non-alphanumerics → `-`, trimmed.
  - Mutations (validate, then `store.append("concepts", ...)`, return record; raise `ValueError` with a human message on failure):
    - `add_concept(id, name, aliases=(), description="", anchors=())`: rejects if `id` isn't a slug or if id/name/any alias collides case-insensitively with an existing id, name or alias.
    - `add_alias(id, alias)`, `add_link(frm, kind, to)` (both exist, kind valid, not self), `unlink(frm, kind, to)` (link must exist), `merge(dup, into)` (both exist, distinct).

- [ ] **Step 1: Write failing tests:**
  - `test_add_and_find_by_alias`: add `outbox-pattern` with alias `outbox`; `find(g, "Outbox")[0].id == "outbox-pattern"`.
  - `test_duplicate_alias_refused`: second concept with alias `outbox` → `ValueError`.
  - `test_find_token_overlap`: `find(g, "transactional outbox")` returns `outbox-pattern` named "Transactional outbox pattern".
  - `test_link_requires_existing_and_valid_kind`.
  - `test_unlink_removes_link`.
  - `test_merge_chain_resolves`: concepts a, b, c; merge a→b, b→c; `resolve("a") == "c"`; `find(g, <a's name>)` returns only `c`; a link `x needs_first a` added before the merge appears as `("x","needs_first","c")`.
  - `test_slugify`: `"Token Refresh (JWT)" → "token-refresh-jwt"`.
- [ ] **Step 2: Run** `python3 -m unittest tests.test_concepts -v` → FAIL.
- [ ] **Step 3: Implement** `concepts.py`.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat: concept graph with aliases, links, merges`.

### Task 3: Estimator

**Files:**
- Create: `src/common_ground/estimator.py`
- Test: `tests/test_estimator.py`

**Interfaces:**
- Consumes: `Graph`, `Graph.resolve`, `Graph.out`; evidence records from `store.read("evidence")`.
- Produces:
  - `PARAMS` (the Global Constraints table), `KINDS` (the six evidence kinds).
  - `@dataclass Step(eid: str, kind: str, at: str, note: str, via: str | None, p_after: float)`: `via` is the source concept id for propagated steps.
  - `@dataclass Estimate(concept: str, p: float, band: str, steps: list[Step], misconceptions: list[str])`
  - `band(p: float) -> str`
  - `estimate(graph: Graph, evidence: list[dict], concept: str, now: datetime) -> Estimate`
  - `estimate_all(graph, evidence, now) -> dict[str, Estimate]` (every concept in graph)
  - `cleared(graph: Graph, evidence: list[dict], session: str) -> set[str]`: concepts with a `demonstrated` entry in that session, plus everything reachable from them via `needs_first`/`detail_of`.

Algorithm (not determined by the tests alone):
1. Drop evidence whose `eid` appears in a `{"type":"retract"}` record; drop retract records themselves. Resolve each entry's `concept` through merges.
2. Effective steps for concept C: its direct entries, plus, for every direct `demonstrated` entry on X where C is reachable from X via `needs_first`/`detail_of` (BFS with visited set, X ≠ C), a propagated observation with `PARAMS["propagated"]`. Sort by `at`, ties by original file order.
3. `p = prior`, `h = 14`, `last = None`. For each step: if `last`, decay `p = prior + (p - prior) * 2 ** (-days / h)`; apply (`explained`: `p += (1 - p) * 0.05`; others: `p = p*a / (p*a + (1-p)*b)`); if direct `demonstrated`, `h *= 2`; `last = at`. Finally decay to `now`.
4. `misconceptions`: notes of direct `contradicted` entries, newest first.

- [ ] **Step 1: Write failing tests** (all evidence same timestamp as `now` unless stated, so no decay):
  - `test_no_evidence_is_prior`: p == 0.30, band `unknown`.
  - `test_demonstrated_from_prior`: `round(p, 2) == 0.66`, band `unsure`.
  - `test_contradicted_from_prior`: `round(p, 2) == 0.05`; misconception note returned.
  - `test_explained_barely_moves`: `round(p, 3) == 0.335`.
  - `test_two_demonstrated_is_known`: band `known`.
  - `test_propagates_up_not_down`: `goal needs_first pre`; demonstrated on `goal` → `pre` p ≈ 0.49 (`round(p, 2) == 0.49`) with a step `via == "goal"`; demonstrated on `pre` alone leaves `goal` at 0.30.
  - `test_related_does_not_propagate`.
  - `test_decay_halves_distance_after_half_life`: demonstrated at day 0, query at day 28 (h doubled to 28) → `p ≈ 0.30 + (0.6585 - 0.30) * 0.5`, `assertAlmostEqual(..., places=3)`.
  - `test_retracted_entry_ignored`.
  - `test_evidence_on_merged_id_counts_for_target`.
  - `test_cycle_terminates`: `a needs_first b`, `b needs_first a`; demonstrated on a; `estimate_all` returns; b gets exactly one propagated step.
  - `test_cleared_includes_propagated`: session `s1` demonstrated on goal → `cleared == {"goal", "pre"}`; other session's evidence excluded.
- [ ] **Step 2: Run** `python3 -m unittest tests.test_estimator -v` → FAIL.
- [ ] **Step 3: Implement** `estimator.py`.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat: BKT estimator with decay, propagation, session clearing`.

### Task 4: Transcript extraction

**Files:**
- Create: `src/common_ground/transcript.py`
- Create: `tests/fixtures/transcript_picker.jsonl`, `tests/fixtures/transcript_text.jsonl` (hand-written, minimal, matching the real format below)
- Test: `tests/test_transcript.py`

Real format (verified on this machine): each line is a JSON object with `type` (`"user"`, `"assistant"`, others to ignore), `isSidechain` (bool), `message.content` (string or list of blocks). Assistant blocks include `{"type":"text","text":...}` and `{"type":"tool_use","name":"AskUserQuestion","input":{"questions":[{"question","header","multiSelect","options":[{"label","description"}]}]}}`. A slash command appears as a user entry whose content text contains `<command-name>/…stuck</command-name>` (plugin commands may be namespaced, e.g. `/common-ground:stuck`). The implementer must confirm the command marker against a real transcript after Task 6 and adjust the fixture if it differs.

**Interfaces:**
- Produces:
  - `claude_home() -> Path`: `CLAUDE_CONFIG_DIR` or `~/.claude`.
  - `project_dir(cwd: str) -> Path`: `claude_home()/"projects"/re.sub(r"[^A-Za-z0-9]", "-", cwd)`.
  - `find_transcript(cwd: str, session_id: str | None = None) -> Path | None`: with `session_id`, the first `projects/*/<id>.jsonl`; else the most recently modified `*.jsonl` in `project_dir(cwd)`; else `None`.
  - `last_question(path: Path) -> dict | None`: returns `{"kind": "picker" | "text", "text": str}`. Ignore sidechain and malformed lines. Locate the last user entry containing the `/stuck` command marker (if none, use end of file); among assistant entries before it, take the latest that has an `AskUserQuestion` tool_use (preferred within the same entry) or a non-empty text block. Picker text format: for each question, `"{question}\n" + "".join(f"- {label}: {description}\n")`.

- [ ] **Step 1: Write failing tests:**
  - `test_picker_question_extracted`: fixture with assistant text, then AskUserQuestion, then user `/stuck` entry, then assistant text "Capturing…" → `kind == "picker"`, text contains the question and every `- label: description` line, and does not contain "Capturing".
  - `test_plain_text_question_extracted`: `transcript_text.jsonl` → `kind == "text"`, text equals the last assistant text before `/stuck`.
  - `test_sidechain_ignored`.
  - `test_no_question_returns_none`: transcript with only user entries → `None`.
  - `test_project_dir_encoding`: `/Users/x/Documents/my.proj` → `projects/-Users-x-Documents-my-proj`.
  - `test_find_transcript_newest`: two files in a temp `CLAUDE_CONFIG_DIR`, newer mtime wins; missing dir → `None`.
- [ ] **Step 2: Run** `python3 -m unittest tests.test_transcript -v` → FAIL.
- [ ] **Step 3: Implement** `transcript.py`.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat: extract last question from Claude Code transcript`.

### Task 5: `cg` command line

**Files:**
- Create: `src/common_ground/cli.py`, `bin/cg` (executable; `#!/usr/bin/env python3`; inserts `../src` relative to its real path into `sys.path`; calls `sys.exit(main())`)
- Test: `tests/test_cli.py` (calls `main([...])` with captured stdout/stderr, plus one subprocess test of `bin/cg --help`)

**Interfaces:**
- Consumes: everything above.
- Produces: `main(argv: list[str] | None = None) -> int`. Exit codes: 0 ok, 1 invalid input (message on stderr), 2 nothing to capture (`stuck add --from-transcript`). Every read command accepts `--json`.

Subcommands (output wording is the implementer's; content is fixed):

| Command | Behaviour |
|---|---|
| `find <text>` | Up to 5 candidates: `id — name (aliases) [band p]` |
| `concept add <id> --name N [--alias A]... [--description D]` | Wraps `add_concept` |
| `concept alias <id> <alias>` | |
| `link <from> <kind> <to>` / `unlink <from> <kind> <to>` | |
| `merge <dup> --into <keep>` | |
| `record <id> <kind> [--note N] [--source S] [--session S]` | Resolves id through merges; prints new eid |
| `retract <eid>` | Eid must exist in evidence |
| `show <id>` | Estimate, band, each step (date, kind, via, note, p after), misconceptions. With no evidence, add a hint line naming any concept it is a `detail_of` that has evidence (hint only, not in the number) |
| `map <id>` | Indented tree following `needs_first`/`detail_of` outward, each line `id [band p]`; repeated nodes printed once with `(see above)` |
| `profile` | ≤ 5 strongest known, ≤ 5 weakest concepts that have evidence, ≤ 5 newest misconceptions |
| `log [--concept id]` | Chronological view of all three files incl. eids; retracted entries marked `[retracted]` |
| `session new` | Prints a new session id (`secrets.token_hex(4)`) |
| `cleared --session S` | One id per line |
| `stuck add [--from-transcript] [--session-id ID] [--question-file P] [--note N] [--project P]` | With `--from-transcript`: `find_transcript(project or cwd, session_id)` → `last_question`; none → exit 2 with reason. Without it: reads `--question-file`, stores `verbatim: false`. Record fields: `project`, `question`, `question_kind`, `verbatim`, `note`, `concepts: []`, `helped: null`. Prints eid and the captured question |
| `stuck tag <eid> <concept>...` | Appends `{"type":"tag","stuck":eid,"concepts":[...]}` |
| `stuck helped <eid> yes|no` | Appends `{"type":"helped","stuck":eid,"helped":bool}` |
| `stuck list` | Captures, newest first, with tags and helped applied |

- [ ] **Step 1: Write failing tests:**
  - `test_record_unknown_concept_suggests`: concept `outbox-pattern` exists; `main(["record","outbox-patern","demonstrated"])` → 1, stderr contains `outbox-pattern`, evidence file empty.
  - `test_record_invalid_kind_rejected` → 1.
  - `test_show_reports_estimate`: record demonstrated → stdout of `show` contains `0.66` and `unsure`.
  - `test_map_cycle_terminates`: cycle a⇄b; `map a` returns 0 and prints `(see above)`.
  - `test_cleared_cli`: session id from `session new`; record with it → `cleared` lists the concept.
  - `test_stuck_from_transcript_picker`: temp `CLAUDE_CONFIG_DIR` containing the picker fixture under `project_dir(tmp_project)`; `stuck add --from-transcript --project <tmp_project> --note "no idea"` → 0; `stuck list --json` shows `verbatim: true`, `question_kind: "picker"`, note.
  - `test_stuck_nothing_to_capture`: empty config dir → exit 2, stderr one line.
  - `test_stuck_tag_and_helped_applied_in_list`.
  - `test_retract_and_log_marks_it`.
  - `test_bin_cg_help`: `subprocess.run([bin/cg, "--help"])` returns 0.
- [ ] **Step 2: Run** `python3 -m unittest tests.test_cli -v` → FAIL.
- [ ] **Step 3: Implement** `cli.py` and `bin/cg`; `chmod +x bin/cg`.
- [ ] **Step 4: Run** the full suite `python3 -m unittest discover -s tests -v` → all PASS. If `/usr/bin/python3` exists, also run the suite with it to confirm 3.9 compatibility.
- [ ] **Step 5: Commit** `feat: cg command line`.

### Task 6: Plugin, commands, README

**Files:**
- Create: `.claude-plugin/plugin.json` (`name: "common-ground"`, `description`, `version: "0.1.0"`, `author: {"name": "Ivan Ng"}`, `repository`), `.claude-plugin/marketplace.json` (`name: "common-ground"`, `owner`, `plugins: [{"name": "common-ground", "source": "./", "description": ...}]`)
- Create: `commands/stuck.md`, `commands/learn.md` (frontmatter `description`, `argument-hint`; body uses `$ARGUMENTS` and calls `"${CLAUDE_PLUGIN_ROOT}/bin/cg"`)
- Modify: `README.md` (install, the two commands, `cg` reference, privacy warning)

**Interfaces:**
- Consumes: `cg` subcommands from Task 5 exactly as named.

- [ ] **Step 1: Write `commands/stuck.md`** implementing spec section "`/stuck [note]`" steps 1–5, with: run `cg stuck add --from-transcript --project "$PWD" --note "<user's note>"`; on exit 2, copy the question into a temp file and run `cg stuck add --question-file <file>`; for concepts the user named, `cg find` → reuse/create → `cg record <id> claimed_unknown --source stuck` and `cg stuck tag`; rewrite the question keeping the same choices; ask once whether it was enough and record with `cg stuck helped`. Must say: never paraphrase the captured question; never quiz.
- [ ] **Step 2: Write `commands/learn.md`** implementing spec section "`/learn <goal>`" steps 1–7, with: `cg session new` first and `--session` on every `cg record`; always `cg find` before `cg concept add`; `cg map` to show the map; skip concepts that are `known` or in `cg cleared --session`; checks must require the user to produce something (predict, explain, first step), never "does that make sense?"; one check at a time, nearest the goal first; end on correct explain-back (`demonstrated`) or "done" (`claimed_known`, offer one optional explain-back, no pushback).
- [ ] **Step 3: Validate the manifests** with `python3 -m json.tool` on both files, and, if available, `claude plugin validate .` → no errors.
- [ ] **Step 4: Install locally and smoke-test.** `/plugin marketplace add <repo path>` then `/plugin install common-ground@common-ground` in a Claude Code session. Confirm `/common-ground:stuck` and `/common-ground:learn` appear. In a real transcript, check the slash-command marker matches what `transcript.py` expects; if not, fix the code and the fixture, and rerun the suite.
- [ ] **Step 5: Update README**: what it is (one paragraph), install from the GitHub repo (`/plugin marketplace add ivan-ngchakming/common-ground`, then install), both commands with one example each, `cg log`/`retract`/`merge` for correcting the store, and a **Privacy** section: the store lives in `~/.common-ground/`, may contain employer and client knowledge, never leaves the machine, must not be committed or shared.
- [ ] **Step 6: Commit** `feat: Claude Code plugin with /stuck and /learn`.

### Task 7: End-to-end check with the user

No code. Done with Ivan in a live session.

- [ ] **Step 1:** In a real project, trigger a question from Claude in the picker, press Esc, run `/common-ground:stuck no idea what X is`. Confirm `cg stuck list` shows the question word for word and the rewrite kept the same choices.
- [ ] **Step 2:** Run `/common-ground:learn <a small topic>`. Confirm known concepts are skipped, nothing is re-checked after a correct answer, and "done" ends the session immediately.
- [ ] **Step 3:** `cg log` and `cg profile`: Ivan reads them and says whether they match what Ivan actually knows. Note disagreements as issues.
- [ ] **Step 4:** Push to `main`. Ivan installs on the work computer from the private repo and repeats Step 1 there.
