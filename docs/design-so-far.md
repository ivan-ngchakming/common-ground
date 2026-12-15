# Design so far

Working notes, not a finished design. Records what we've decided, what we've rejected and why, and what's still open. Last updated 2026-12-13.

## The problem

When working with a coding agent, the agent doesn't know what the user already understands. Two failures follow:

- It re-explains things the user knows, which wastes both sides' time.
- It assumes understanding the user doesn't have. The sharpest case: it asks the user to pick between options they can't judge, so the user has to go research before they can answer.

Being told something is not the same as understanding it, so "the agent explained X" can't be recorded as "the user knows X".

## What success looks like

1. **At work:** the user can answer the agent's questions as they come, without researching on the side.
2. **Learning a codebase:** understanding an unfamiliar codebase takes less effort and goes faster. Judged by feel, not pass/fail. Because the feeling of understanding is unreliable (see research), feel should be cross-checked now and then against real check questions.
3. **Beyond code (stretch):** the same tool helps with non-software topics.

## Goals and constraints

- Personal project, shared with friends and coworkers for feedback, improved over time.
- Claude Code first; ideally usable by most coding agents later.
- The tool and the user's data are separate. Sharing the tool never shares anyone's data.
- Shape (plugin, skill, framework, harness) is undecided.

## Decisions

- **The store records understanding only.** Not goals, topics being worked toward, "learn later" lists or other intentions. `/learn` is one source of evidence, not a reason to shape the store around learning. Anything about intent lives outside the store, if anywhere. (Decided 2026-12-15.)

- **Evidence, not verdicts.** Each time a concept comes up, append an entry recording what happened. Never overwrite. Kinds of evidence, weakest to strongest:
  - *explained*: the agent explained it. Counts for almost nothing.
  - *claimed*: the user says they know it (or don't). A starting point that evidence can overturn.
  - *applied with help*: the user used it with the agent steering.
  - *demonstrated*: the user predicted, explained or changed it correctly on their own.
  - *demonstrated unprompted*: the user explained it correctly without being asked. The strongest evidence; one is enough to count as known.
  - *contradicted*: the user got it wrong. Lowers the estimate, and the specific wrong belief is recorded.
- **Numbers are computed, not stored.** A fixed rule (based on Bayesian Knowledge Tracing) turns the evidence into a current estimate when needed. This lets us change the weights later and recompute, and lets the agent explain why it believes something. Cached numbers are fine if they can always be recomputed.
- **The LLM classifies; rules do the arithmetic.** The model maps what happened in a conversation to (concept, kind of evidence, outcome). It doesn't decide what the user knows. Research shows LLMs are poor at that judgement.
- **Code the agent wrote and the user accepted is not evidence of understanding.**
- **One central store per user, not per repo.** Knowledge crosses repos, services, team processes, clients and the product as a whole. Concepts may point at code (any number of repos), or at nothing.
- **Concepts form a graph, not a tree.** A concept can have several parents. Link types differ in what they allow:
  - *deeper detail of* (one way): evidence on the detail implies the broader concept, not the reverse.
  - *needs first* (one way): evidence on the later concept implies the earlier one, and says what to explain first.
  - *related to* (both ways): helps find relevant concepts; never moves estimates.
- **Gaps are concepts, not notes.** Something left out of an explanation becomes (or reuses) its own concept, linked under the concept being explained, with a weak `omitted` entry. Gaps are shared across topics, so storing them as concepts is what lets an adjacent topic know about them.
- **Only store what's been reached.** A deeper concept is created when a conversation actually reaches it. Concepts with no entry inherit their estimate from the nearest concept that has evidence.
- **Understand only as deep as the task needs.** Depth is checked only when the task reaches it.
- **Used on every response, not just explanations.** Any agent turn (design discussion, bug fix, triage, a question to the user) depends on what the user knows.
- **Two-tier lookup.** A short profile of a few hundred tokens is always loaded. Relevant parts of the graph are fetched per message by searching on the prompt and files involved, e.g. via a hook so it happens automatically.
- **Two kinds of decay.** Forgetting over time (slower with each demonstration), and staleness when code a concept points at changes.
- **The user can read and correct their own store.**

## Rejected

- **Topic or goal nodes in the graph.** A topic like "Codex Harness" is found by search; the graph doesn't get structure whose only purpose is organising learning.
- **A "learn later" status or queue in the store.** It's intent, not understanding.

- **Per-repo store.** Misses cross-repo, cross-service, process, business and client knowledge.
- **Strict tree of concepts.** Concepts have several parents and two-way relations.
- **Storing probabilities instead of evidence.** Locks in weights we know will be wrong at first, and can't explain itself.
- **Asking "does that make sense?"** People say yes whether or not they understand; it barely moves the estimate.

## Open questions

- **Is the user's knowledge actually the bottleneck?** When the agent's options can't be judged, the cause may be:
  1. not knowing a term or concept (needs the store),
  2. not knowing what the options mean for this project (needs better-explained options),
  3. a badly framed question (needs better asking),
  4. having forgotten (needs the store plus decay).

  Only 1 and 4 need the store. We're collecting real examples to decide what the first version focuses on.
- **Concept identity.** How to stop different sessions naming the same concept differently (seen in the first experiment).
- **Storage format and shape of the tool.**
- **Starting weights** for each kind of evidence, and decay rates. No published values exist for conceptual programming knowledge.
- **Work vs learning mode.** Check questions are welcome when learning and intrusive at work. How the tool tells which mode it's in.
- **Not caring vs not understanding.** Telling "just fix it" apart from "I don't get it".

## Experiments

- `experiments/2026-12-12-design-conversation/`: the first hand-kept evidence log, recorded while explaining this design to its first user. The format was improvised; its flaws (invented concept names, tree only implied by slashes in names, "claimed" misused for "doesn't know") fed the open questions above.

## Research

`docs/research/report.md` summarises prior art; `docs/research/notes/` has the underlying notes. Citations are marked where they weren't checked against the full source.
