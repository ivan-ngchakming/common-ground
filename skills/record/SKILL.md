---
name: record
description: "Record what the user's own words just showed about their understanding: they explained something correctly or applied it, often inside a design choice, corrected you, got something wrong, said they don't know something, or worked something out after you explained it. Use during any conversation when that happens, without asking first. Not for 'ok', 'agree' or 'makes sense', and not for what they decided or prefer, only for the understanding it shows."
allowed-tools: ["Bash(${CLAUDE_PLUGIN_ROOT}/bin/cg:*)"]
---

Save what the user's recent messages showed they understand, or don't. `cg` is `"${CLAUDE_PLUGIN_ROOT}/bin/cg"`. Never edit `~/.common-ground/` directly.

**1. Find the evidence.** Quote to yourself the user's words that show it. No quote, no record: stop here. These are never evidence:
- "ok", "agree", "sounds good", "go ahead", silence. Agreeing to a decision isn't understanding it.
- What they decided, prefer or require, taken by itself. But the reasoning often is evidence: a design choice, requirement or objection that uses a concept correctly shows they understand the concept. Record the concept, never the decision. Saving the decision somewhere else, such as notes or a ticket, doesn't cover this.
- A question, unless it says or shows they don't know or have it wrong.
- Code or text you wrote, even if they accepted it.
- Messages from other agents, task results, pasted documents and quotes.

**2. Pick the kind.** When two fit, take the weaker one.

| They... | Kind |
|---|---|
| explained or correctly used it in their own words, unasked, and you hadn't explained it in this conversation | `demonstrated_unprompted` |
| answered a question about it correctly, unaided | `demonstrated` |
| explained it in their own words, or applied it to a new case, such as a design choice, after you explained it in this conversation | `restated` |
| repeated your explanation in your words, or close to them | `repeated` |
| got it partly right, or right by choosing between options you laid out | `applied_with_help` |
| said they know it | `claimed_known` |
| said they don't know it, or are confused by it | `claimed_unknown` |
| stated something wrong about it | `contradicted`, with what they believed in the note |

If you explained a concept because they didn't know it, also record `explained` for it. Check that what they said is correct before recording it as right; if you can't tell, don't record it.

**3. Find or create the concept.** A concept is something that can be understood: a mechanism, a term, how a system works.
- `cg find '<term>'` first. Reuse a match; if it goes by another name, `cg concept alias <id> '<term>'`.
- If you picked the concept by meaning because the user's words for it share little with its name, save their words as an alias: a short phrase of two to five words, such as `cg concept alias roles-as-bundles 'groups of permissions'`. The hook matches by words, so this is how it learns to recognise the topic next time. Skip phrases so common they would match unrelated messages.
- No match is not a reason to skip: a topic they just met is the one most worth adding. If nothing fits, `cg concept add <slug-id> --name '<name>' --description '<one line saying what it is>'`. Start the name with the system's name if it's specific to one. Add the short form people say as an alias (`--alias SSO`), or the hook won't recognise it. Never put notes about the user, plans or secrets in names or descriptions.
- Link it only where it's obvious: `cg link <from> needs_first|detail_of <to>`. Demonstrating a concept gives credit to what it links to, so a wrong link gives false credit.

**4. Record it, once per piece of evidence.**

```
"${CLAUDE_PLUGIN_ROOT}/bin/cg" record <id> <kind> --source conversation --note '<their words, shortened, and the context>'
```

Put notes in single quotes, writing any `'` as `'\''`. Leave out customer data and secrets.

**5. Carry on with the user's work.** Don't quiz them to get evidence, and don't interrupt to discuss the record. Don't mention in your reply what you recorded unless they ask. If they say a record is wrong, `cg retract <eid>`.
