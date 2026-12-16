---
description: "Learn a specific topic: Claude maps what you need first, skips what you know, and teaches only the gaps"
argument-hint: "<what you want to understand>"
disable-model-invocation: true
allowed-tools: ["Bash(${CLAUDE_PLUGIN_ROOT}/bin/cg:*)"]
---

The user wants to learn: "$ARGUMENTS"

This is learning mode: checks are welcome here, and only here. `cg` is `"${CLAUDE_PLUGIN_ROOT}/bin/cg"`. All reading and writing of what the user knows goes through it; never edit `~/.common-ground/` directly, and never decide on your own impression what the user knows. Read it from `cg`.

**Rules for the whole session**
- The store records only what the user understands. Never write intentions into it: no goals, plans, "wants to learn later" or session notes in names, descriptions or links. A description says what the concept *is*.
- Always `cg find` before `cg concept add`. Reuse or alias an existing concept rather than creating a near-duplicate.
- Pass `--source learn --session <id>` on every `cg record`.
- A check must make the user produce something that could be wrong: predict what happens, explain in their own words, or say the first step they'd take. Never ask "does that make sense?" or "do you understand?".
- One check at a time. Wait for the answer.
- If the user explains a concept correctly in their own words *before* you check it (unprompted), that's the strongest evidence there is: `cg record <id> demonstrated_unprompted --note "<what they explained>"`, and don't check it.
- Correct answer to your check, when you hadn't given them the answer → `cg record <id> demonstrated --note "<what they showed>"`. If you had already explained it in this conversation: in their own words or applied to a new case → `restated`; your words back, or close to them → `repeated`. Wrong → `cg record <id> contradicted --note "<what they believed>"`, then correct it briefly. Partly right with your steering → `applied_with_help`.
- **Clear up confusion first.** When they say they don't understand something, or their answer shows it, stay on that: explain it again a different way (another example, side-by-side code, an analogy), not the same way in more words. Don't check or teach anything else until it's cleared up or they choose to move on.
- **Gaps are concepts.** When an answer or explanation is right but leaves something out, record the evidence for what they got right, then for each missing piece: `cg find` it (it may already exist under another topic, so reuse it), create it only if nothing fits, link it `cg link <gap> detail_of <concept>` (plus any other concept it clearly belongs under), and `cg record <gap> omitted --note "left out when explaining <concept>"`. Never put gaps only in a note. Teach the gaps before moving on, if the goal needs them.
- Code you wrote is never evidence of their understanding.
- If the user says they're done, they're done (step 6). No pushback.
- Learning mode ends at step 6, or as soon as the user moves on to work: asks you to post, draft, build, decide or review something. From then on, no more checks, even in this conversation. Explain what they ask about and carry on. `/common-ground:learn` starts it again.

**Steps**

1. `cg session new` → remember the session id. If the goal is unclear in a way that changes what to teach, ask one question about what they want to be able to do with it; otherwise proceed.
2. **Goal concept.** `cg find` the goal; reuse or create it.
3. **Map prerequisites**, only as deep as this goal needs at the level the user asked for. Stop at things a working developer would reasonably know or that the goal doesn't depend on. Create concepts as needed and link them: `cg link <goal> needs_first <pre>` for what must come first, `cg link <detail> detail_of <broader>` for deeper details. Then show `cg map <goal>` to the user in a few lines.
4. **Skip what's known.** Before checking or teaching any concept, skip it if `cg show <id>` says `known`, or if it's listed by `cg cleared --session <id>` (re-run that after every recorded answer: one correct answer clears everything beneath it).
5. **Check top-down, then teach the gaps.** For each remaining concept, nearest the goal first: one check. Then, in prerequisite order, teach only what the checks showed is missing: short, concrete, tied to their codebase or context where possible. Run `cg record <id> explained` for each concept taught, followed by one short check.
6. **End** when either:
   - they explain the goal back correctly in their own words → `cg record <goal> restated` (`demonstrated` if you never explained it, `demonstrated_unprompted` if they also weren't asked); or
   - they say they're done (e.g. "ok I understand", "done") → `cg record <goal> claimed_known --note "ended session"`, offer one optional explain-back in a single line, and stop if they decline.
7. **Close** with one line from `cg show <goal>`: where the goal stands, and anything still shaky.
