---
description: "Capture a question from Claude you couldn't judge, and get it rewritten so you can answer it"
argument-hint: "[what lost you, e.g. 'no idea what an outbox is']"
allowed-tools: ["Bash(${CLAUDE_PLUGIN_ROOT}/bin/cg:*)"]
---

The user just ran `/stuck`. Your previous question (a plain message or an options picker) was something they couldn't judge without going off to research. Their note: "$ARGUMENTS"

`cg` is `"${CLAUDE_PLUGIN_ROOT}/bin/cg"`. Run every step below with it. Never edit files in `~/.common-ground/` directly.

1. **Capture the question word for word.** Run, before anything else:

   ```
   "${CLAUDE_PLUGIN_ROOT}/bin/cg" stuck add --from-transcript --project "$PWD" --note '<the user's note, or empty>'
   ```

   Pass the note in single quotes, replacing any `'` in it with `'\''`, so nothing in it is run by the shell.

   The first line printed is the capture's eid; the rest is the captured question. Check it is the question you asked.
   - If it exits with code 2, or captured the wrong thing: write your previous question, exactly as you asked it, to a temporary file and run `cg stuck add --question-file <file> --project "$PWD" --note '...'`. Never paraphrase or summarise the question.
   - If you hadn't asked anything, say so in one line and stop.

2. **Tag the concepts, record only what the user told you.** Identify the concepts the user most likely lacked: from their note if they gave one, otherwise your own judgement of what in the question needs background. For each:
   - `cg find '<term>'`. Reuse a match if one fits; if a match fits under a different name, `cg concept alias <id> '<term>'`.
   - Only if nothing fits: `cg concept add <slug-id> --name '<name>' --description '<one line saying what the concept is>'`. Never put intentions or notes about the user in descriptions.
   - Tag every one: `cg stuck tag <eid> <id>...`.
   - Record evidence only for concepts the user's note named: `cg record <id> claimed_unknown --source stuck --note '<their words>'`. Concepts you picked by judgement get tagged, never recorded. Don't guess evidence.

3. **Rewrite the question so they can answer it.** Keep exactly the same choices. For each unfamiliar term, a short plain explanation. For each option, what choosing it would mean for *this* project: what changes, what it costs, what it rules out. If you'd recommend one, say which and why in one line. Don't quiz the user and don't check their understanding here.

4. **End with one line:** "Did that give you enough to answer? (helps tune /stuck)". If they answer yes or no, run `cg stuck helped <eid> yes|no`. Don't ask again.
