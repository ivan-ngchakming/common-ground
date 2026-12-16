# common-ground v1 design

Date: 2026-12-14. Builds on `docs/design-so-far.md` (background, research, rejected ideas). This document covers only what v1 builds.

## Intent

Coding agents don't know what their user understands. They re-explain what the user knows, and, worse, ask the user to choose between options the user can't judge, forcing side research before they can answer. common-ground gives the agent a record of what the user has shown they understand, built from evidence rather than from "makes sense?".

v1 has two jobs:

1. **Collect real examples** of the "can't judge Claude's question" problem (`/stuck`), so we can tell whether the bottleneck is the user's knowledge or how the agent asks.
2. **Support targeted learning** (`/learn`), which needs and exercises the knowledge store from day one.

The first user (Ivan) will use it on a personal computer (learning an open-source codebase, maybe a non-software topic) and on a work computer (work items). Friends and coworkers will install it and give feedback.

## Principle: supply and record, don't steer

Added 2026-12-16 (decided by Ivan). common-ground does two things: it gives the agent what the user understands, and it records what changes. How the agent acts on that, such as pacing, tone or how many questions it asks, is the user's preference and belongs in their own instructions.

- The hook sends facts, the reminder to record, and short default guidance that gives way to the user's preferences. New rules about how to run a conversation don't go in the hook.
- Useful preferences are suggested in the README for users to copy. The plugin never installs them.
- `/learn` is the exception: it runs the conversation, so only the user can start it.

## Success

- **At work:** fewer moments of having to research before answering Claude's questions. Measured through `/stuck`: the captured examples, and whether the rewritten question was enough.
- **Learning:** understanding a target topic feels faster and less effortful than without the tool. Judged by the user's feel, cross-checked by the explain-back at the end of `/learn`.
- v1 succeeds as an experiment if, after ~2 weeks of use, we have enough `/stuck` examples to classify and the store reflects what the user actually knows (the user reads it and agrees).

## Goals

- `/stuck` and `/learn` commands in Claude Code.
- A per-user knowledge store, outside every repo, holding concepts, links and evidence.
- An estimator that computes, in code, how likely the user is to understand a concept, and can say why.
- Installable by others from the GitHub repo as a Claude Code plugin.

## Non-goals (v1)

- ~~Automatic lookup on every message (the hook). Waits for `/stuck` data showing the store is the work bottleneck.~~ Added 2026-12-15 at Ivan's request, without waiting for that data: `cg hook` loads a profile at session start and the matching concepts on each message. Read-only.
- ~~Automatically recording evidence from ordinary conversations. v1 records only inside `/learn` and `/stuck`.~~ Added 2026-12-15 at Ivan's request: the hook reminds the agent of a `record` skill, which it calls when the user's own words are evidence (source `conversation`). Nothing forces a write each turn.
- Code-change staleness (lowering estimates when code a concept points at changes). Concepts can carry code pointers, but nothing reads them yet.
- Syncing a store between machines. Each machine has its own store. Work knowledge stays on the work computer.
- Support for agents other than Claude Code. The core program stays agent-neutral so they can be added later.
- Sharing or merging stores between people.
- Collecting other people's usage. Testers' `/stuck` captures and stores never leave their machines; no export command. Testers give feedback by talking to Ivan. (Decided by Ivan.)

## Anti-goals

These would make it a failure even if it works:

- Nagging. Outside `/learn`, it never quizzes. Inside `/learn`, the user can end at any point with "done" and is not pushed back.
- Counting "explained" or "said they understand" as understanding.
- Counting code the agent wrote and the user accepted as understanding.
- Anything that sends the user's store anywhere: no network calls, no telemetry. Stores contain knowledge of employers and clients.
- Requiring installs beyond Claude Code and the Python 3 that ships with macOS developer tools.

## Approaches considered

| Approach | Trade-off | Outcome |
|---|---|---|
| **A. Claude Code plugin around a small standalone program** | Two pieces, but logic lives in testable code and other agents can reuse it | **Chosen** by the user |
| B. MCP server as the core | Works across agents, but the model decides when to call tools, so "every message" lookup isn't guaranteed | Possible later as a second way in to A's program |
| C. Instructions only (skill / AGENTS.md) | Cheapest, most portable, but the model does the arithmetic and invents names, as the first experiment showed | Rejected |
| D. Own agent wrapper | Total control, but users must leave Claude Code; far more work | Rejected |

## Architecture

```
Claude Code plugin (commands/stuck.md, commands/learn.md)
        │  runs
        ▼
cg  (Python 3, standard library only, ships inside the plugin)
        │  reads / appends
        ▼
~/.common-ground/   (the store; one per user per machine)
```

The plugin's commands are prompts that tell Claude what to do and which `cg` subcommands to run. All reading, writing and arithmetic goes through `cg`. Claude never edits store files directly.

## The store

Location: `~/.common-ground/`, overridable with the `COMMON_GROUND_HOME` environment variable (used by tests). Created on first use.

Every file is append-only JSON Lines (one JSON object per line). Nothing is ever rewritten; corrections are new lines (see Corrections). Every line has a unique `eid` (short random id) so later lines can refer to it. This keeps the full history, makes concurrent appends safe enough for one user, and lets estimates be recomputed when the rules change.

### `concepts.jsonl`: concept events

```json
{"type":"concept","id":"outbox-pattern","name":"Transactional outbox pattern","aliases":["outbox"],"description":"Write outgoing messages to the DB in the same transaction as the data change; send them separately.","anchors":[],"at":"2026-12-14T10:02:00Z"}
{"type":"alias","id":"outbox-pattern","alias":"outbox table","at":"..."}
{"type":"link","from":"outbox-pattern","to":"db-transactions","kind":"needs_first","at":"..."}
```

- `id`: lowercase slug, unique, never changes.
- `anchors`: optional list of `{"repo": "<remote URL or path>", "path": "<file or symbol>"}`. Stored in v1, not used.
- Link `kind`: `needs_first` (from needs `to` first), `detail_of` (from is a deeper detail of `to`), `related` (both ways, retrieval only).

### `evidence.jsonl`: evidence entries

```json
{"concept":"outbox-pattern","kind":"contradicted","at":"2026-12-14T10:05:00Z","source":"stuck","note":"Didn't know what an outbox is.","session":"<id>"}
```

`kind` is one of:

| Kind | Meaning |
|---|---|
| `explained` | Claude explained it |
| `claimed_known` | User said they know it / ended `/learn` with "done" |
| `claimed_unknown` | User said they don't know it |
| `applied_with_help` | User used it correctly while Claude steered |
| `restated` | User explained it in their own words, or applied it to a new case, after Claude explained it (added 2026-12-16) |
| `repeated` | User said Claude's explanation back in Claude's words (added 2026-12-16) |
| `demonstrated` | User predicted, explained or applied it correctly unaided, in answer to a check |
| `demonstrated_unprompted` | User explained it correctly in their own words without being asked (added 2026-12-15) |
| `contradicted` | User got it wrong; `note` says what they believed |
| `omitted` | Left out of an otherwise correct explanation of a broader concept; the gap is its own concept, linked `detail_of` (added 2026-12-15) |

`source` is `learn`, `stuck`, `conversation` (the `record` skill) or `manual`. `session` is set by `/learn` (see below) and optional otherwise.

### `stuck.jsonl`: `/stuck` captures

```json
{"at":"...","project":"/Users/x/proj","question":"<Claude's previous message, verbatim>","note":"no idea what an outbox is","concepts":["outbox-pattern"],"helped":null}
```

`helped` is filled by a later line (`{"type":"helped","stuck_at":"...","helped":true}`) if the user says whether the rewrite was enough. Optional.

## Corrections

The user must be able to read the whole store and fix it (success depends on "the user reads it and agrees"). Corrections are new events; readers apply them:

| Event (file) | Effect |
|---|---|
| `{"type":"retract","eid":...}` (evidence.jsonl) | That evidence entry is ignored by the estimator and listings show it struck out |
| `{"type":"unlink","from":...,"to":...,"kind":...}` (concepts.jsonl) | Removes that link |
| `{"type":"merge","from":<dup id>,"into":<kept id>}` (concepts.jsonl) | The duplicate's name and aliases become aliases of the kept concept; its evidence and links count for the kept concept; `cg find` returns only the kept concept |

Corrections are made by the user directly (`cg` commands) or by asking Claude, who runs them. Corrections recorded via Claude get `source: manual`.

## Concept identity

The first experiment showed sessions invent different names for the same thing. Rule: **Claude must search before creating.** `cg find <text>` matches against ids, names and aliases (case-insensitive substring plus simple token overlap) and returns candidates. Claude reuses a match, adds an alias to it, or creates a new concept only if none fits. `cg concept add` also refuses an id or alias that already exists.

## The estimator

Bayesian Knowledge Tracing per concept, with per-kind observation probabilities. For each concept, start at the prior and process its evidence in time order.

Defaults (all in one config table in code; expected to change):

| Kind | Effect |
|---|---|
| (no evidence) | p = 0.30 |
| `explained` | p ← p + (1 − p) × 0.05 (small learning step; not an observation) |
| `claimed_known` | observation with P(obs \| knows) = 0.95, P(obs \| doesn't) = 0.70 |
| `claimed_unknown` | observation with P(obs \| knows) = 0.05, P(obs \| doesn't) = 0.70 |
| `applied_with_help` | observation, 0.90 / 0.50 |
| `repeated` | observation, 0.90 / 0.70 (0.30 → 0.36) |
| `restated` | observation, 0.90 / 0.25 (0.30 → 0.61) |
| `demonstrated` | observation, 0.90 / 0.20 |
| `demonstrated_unprompted` | observation, 0.90 / 0.10 (one entry: 0.30 → 0.79, `known`) |
| `contradicted` | observation, 0.10 / 0.80 |
| `omitted` | observation, 0.60 / 0.90 (0.30 → 0.22) |

Observation update: p ← p·a / (p·a + (1 − p)·b), where a = P(obs | knows), b = P(obs | doesn't).

**Forgetting:** before each update, and at query time, p decays toward the prior with a half-life since the last evidence: p ← prior + (p − prior) × 2^(−days/h). h starts at 60 days (14 until 2026-12-16: work knowledge shown once faded within weeks) and doubles with each demonstration. Defaults are guesses.

**Override (added 2026-12-16):** a direct demonstration starts from at least the prior, so earlier mix-ups and gaps can't hold it down, and the misconceptions before it stop being listed as current. They stay in the log. Credit inferred through links doesn't override. A mix-up after the demonstration still lowers the estimate.

**Propagation along links:** `demonstrated` on X also applies a weaker `demonstrated` (0.80 / 0.35) to every concept X `needs_first` and every concept X is a `detail_of`, recursively, one weaker step only (no compounding). Nothing propagates downward or along `related`.

**Cap on inferred credit (added 2026-12-15):** a concept whose only evidence is inferred can't score above the concept it was inferred from, judged on that concept's own direct evidence. `cg show` says when this applies. Found in real use: two inferred credits stacked to 0.69, above the 0.66 of the concepts actually demonstrated. All demonstration kinds (`restated`, `demonstrated`, `demonstrated_unprompted`) propagate, double the half-life and count for `cleared`.

**Concepts with no evidence** report the prior, plus a hint if a `detail_of` parent has evidence (shown, not used in the number).

**Explanation:** `cg show <id>` prints the estimate, a band (`unknown` < 0.4 ≤ `unsure` < 0.75 ≤ `known`), each evidence entry with its effect, and known misconceptions (notes on `contradicted` entries).

The estimator is pure code and fully unit-tested, including the worked numbers from the design conversation, each from the 0.30 prior: `demonstrated` → ≈0.66; `contradicted` → ≈0.05.

**Note on bands:** with these defaults one `demonstrated` lands in `unsure`, not `known`; it takes two. That's intended outside `/learn` (one good answer isn't proof). Inside `/learn`, the session-cleared rule below prevents re-checking.

## `cg` command line

Single executable `bin/cg` (Python 3.9+, standard library only). All output is plain text for Claude to read; `--json` for machine-readable output.

| Command | Does |
|---|---|
| `cg find <text>` | Candidate concepts matching text |
| `cg concept add <id> --name ... [--alias ...] [--description ...]` | Create concept |
| `cg concept alias <id> <alias>` | Add alias |
| `cg link <from> <kind> <to>` | Add link |
| `cg record <id> <kind> [--note ...] [--source ...] [--session ...]` | Append evidence |
| `cg show <id>` | Estimate, band, evidence, misconceptions |
| `cg map <id>` | The `needs_first` / `detail_of` graph below a concept, with estimates |
| `cg profile` | Short summary: strongest and weakest areas, known misconceptions |
| `cg stuck add --question-file <path> [--note ...] [--project ...]` | Save a capture (question read from file to avoid shell quoting issues) |
| `cg stuck list` | List captures |
| `cg cleared --session <id>` | Concepts demonstrated in that session, directly or by propagation |
| `cg log [--concept <id>]` | Readable view of the whole store (concepts, links, evidence with eids, corrections) |
| `cg retract <eid>` | Withdraw an evidence entry |
| `cg unlink <from> <kind> <to>` | Remove a link |
| `cg merge <dup> --into <keep>` | Merge duplicate concepts |

## `/stuck [note]`

The command prompt tells Claude to:

1. Get the question the user couldn't judge, **verbatim, from the session transcript, not from Claude's memory** (faithful examples are v1's main output). `cg stuck add --from-transcript` reads the current session's transcript and takes the most recent of: an AskUserQuestion tool call (questions, option labels and descriptions) or Claude's last plain-text message. When Claude presents options in the picker, the user presses Esc and then types `/stuck`. If the transcript can't be found or read, fall back to Claude copying the question and mark the capture `"verbatim": false`. If there was no question, say so and stop.
2. Save it with `cg stuck add`, with the user's note and the current directory.
3. Identify the concepts the user likely lacked (from the note, else Claude's judgement). For each: `cg find`, reuse or create, then record `claimed_unknown` with source `stuck` if the user named it, else nothing. Don't guess evidence.
4. Rewrite the original question so the user can answer it: explain the missing terms briefly, and for each option say what it would mean for *this* project. Keep the same choices.
5. End with one line: "Did that give you enough to answer? (helps tune this)". Record the answer if given. Don't insist.

## `/learn <goal>`

The command prompt tells Claude to:

1. **Find or create the goal concept** (`cg find` first).
2. **Map prerequisites**, only as deep as needed to understand the goal at the level the user stated. Stop at things a working developer would reasonably know or that the goal doesn't depend on. Create concepts and `needs_first` / `detail_of` links via `cg`. Show the map with `cg map`.
3. **Skip what's known.** Start a session id (`cg` generates one). Concepts in band `known`, or returned by `cg cleared --session <id>` (demonstrated during this session, directly or by propagation), are not taught or checked again in this session.
4. **Check top-down.** For `unsure` / `unknown` prerequisites, ask one check at a time, starting nearest the goal. Checks must require producing something that could be wrong (predict, explain, first step). Never "does that make sense?". Record `demonstrated` or `contradicted` (with what they believed). A correct answer clears that branch via propagation.
5. **Teach the gaps** in prerequisite order, each followed by one short check, recorded the same way. Record `explained` for each concept taught.
6. **End** when either:
   - the user explains the goal back correctly: record `demonstrated` on the goal; or
   - the user says they're done: record `claimed_known` on the goal, offer one optional explain-back, and stop if they decline.
7. **Close** with `cg show <goal>` summarised in a line.

Learning mode is implied by `/learn`; checks happen only inside it.

## Plugin packaging

Repo layout:

```
.claude-plugin/plugin.json          plugin manifest
.claude-plugin/marketplace.json     so others can `/plugin marketplace add ivan-ngchakming/common-ground`
commands/stuck.md
commands/learn.md
bin/cg                              executable entry point
src/common_ground/                  Python package (store, estimator, cli)
tests/                              unittest suite (standard library only)
```

Commands call `cg` by `${CLAUDE_PLUGIN_ROOT}/bin/cg`. The builder should confirm current plugin manifest fields, how command files reference the plugin root, and how a command locates the current session's transcript (and the AskUserQuestion entry format) against the Claude Code docs and a real transcript.

**Distribution:** the repo stays private for now and goes public later (Ivan's call). Ivan's work computer already has access to his personal GitHub account, so it installs from the private repo. Coworkers install once it's public.

## Testing

- Unit tests (Python `unittest`, no dependencies): store append/read, find matching, duplicate refusal, estimator numbers incl. worked examples, decay, propagation, session-cleared, corrections (retract, unlink, merge), transcript extraction against a fixture copied from a real transcript, CLI output.
- Manual end-to-end on the personal computer: install the plugin from the repo, run `/learn` on a small topic and `/stuck` on a real question, read the store.
- Then on the work computer.

## Privacy

The store never leaves the machine. The repo's `.gitignore` excludes any `.common-ground/` directory. README states that the store may contain employer and client knowledge and must not be committed or shared.

## Calls made during review (check these)

- Session-cleared rule in `/learn` instead of retuning thresholds.
- Corrections as events (retract, unlink, merge), plus `cg log`.
- `/stuck` reads the question from the transcript, covering the AskUserQuestion picker, with a marked fallback.
- No cause field on captures; the four-way classification happens by hand during review sessions.

## Left to the builder

- Exact text of the two command prompts, within the behaviour above.
- `cg find` matching details, output formatting, argument names.
- Internal module layout.
- Any default parameter adjustments needed for tests to read sensibly, recorded in the config table.
