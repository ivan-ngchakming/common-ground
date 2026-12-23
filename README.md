# common-ground

A Claude Code plugin that tracks what you actually understand, so Claude stops re-explaining what you know and explains what you don't.

It keeps a record of *evidence* about your understanding (what you've predicted, explained or got wrong), not just what you've been told, and works out from that how likely you are to understand each concept. The name comes from Clark & Brennan's work on grounding in conversation: the shared understanding two people build up, and the evidence each needs that the other has understood.

Early stage: a Claude Code plugin with two commands, plus a hook and a skill that let Claude use and update your record in every session.

## Install

In Claude Code:

```
/plugin install common-ground --marketplace ivan-ngchakming/common-ground
```

On older Claude Code versions:

```
/plugin marketplace add ivan-ngchakming/common-ground
/plugin install common-ground@common-ground
```

Needs Python 3.9+ (the one that comes with macOS developer tools is fine). Nothing else to install.

### Optional: tell Claude how to use it

common-ground supplies what you understand and records what changes. How Claude acts on it is your choice. If you like any of these, copy them into your `~/.claude/CLAUDE.md`; the plugin never adds them for you.

Take in one thing at a time:

```markdown
- When there is more to take in than one idea, send the first piece, say in a line what comes next, and stop until I reply. Ask for at most one decision per message, after the piece it depends on.
```

Explain new names:

```markdown
- When you use a name you made up, or a term my common-ground record rates unknown, say what it means in one line the first time.
```

## Commands

### `/common-ground:stuck [what lost you]`

When Claude asks you something you can't judge without going off to research, type `/stuck`. If Claude asked in the options picker, press Esc first.

```
/common-ground:stuck no idea what an outbox is
```

It saves Claude's question word for word, then rewrites it with the background you were missing and what each option would mean for your project. The saved questions are for reviewing later: were you stuck on a term, on what the options mean for this project, on a badly asked question, or on something you'd forgotten?

### `/common-ground:learn <topic>`

Targeted learning. Claude maps what you need to know first, skips what you've already shown you know, checks the rest from the top down (one right answer clears everything beneath it), and teaches only the gaps.

```
/common-ground:learn how React's reconciler decides what to re-render
```

Only you can start it; Claude never does. The session ends when you explain the topic back, or whenever you say you're done.

## In every session

You don't need a command for Claude to use your record. A hook adds it to Claude's context:

- **When a session starts** (or is resumed, cleared or compacted): a short profile of what you know, what you're unsure of and what's new to you.
- **On each message you send:** the concepts your message mentions, with the estimate for each, and a reminder to record anything the message shows about your understanding.

By default Claude skips what you know and explains what you don't. Your own preferences come first: see [how to set them](#optional-tell-claude-how-to-use-it). To turn the hook off and keep the commands, set `"COMMON_GROUND_HOOK": "off"` under `env` in your Claude Code `settings.json`. If an app sends messages in your place, such as bots or other agents, set `COMMON_GROUND_SKIP_PATTERN` there to a Python regular expression; messages it matches anywhere get no topic matches (anchor it with `^` to match only the start). Claude Code's own background-task results are always skipped.

Matching compares words, so a concept you describe in other words is missed. Two things make up for that: when Claude records evidence for a concept you named in your own words, it saves your phrase as an alias, and the session profile tells Claude to look a listed topic up with `cg show '<topic name>'` when it comes up. You can add an alias yourself with `cg concept alias`. The hook only reads; the `record` skill writes.

Claude uses that skill when your own words show you understand something, have it wrong or don't know it. That includes design choices: the decision isn't recorded, but the understanding it shows is. Claude doesn't announce what it records; ask, or run `cg show <id>`, to check it. "ok" and "agree" are never recorded. You can also run it yourself: `/common-ground:record`.

## Your store and `cg`

Everything is kept in `~/.common-ground/` as plain append-only files. The `cg` program (in `bin/`) reads and writes it; Claude uses it, and so can you:

| Command | What it does |
|---|---|
| `cg profile` | Short summary: what you know, your weakest areas, recorded misconceptions |
| `cg show <concept>` | The estimate for one concept and the evidence behind it |
| `cg map <concept>` | What a concept depends on, with estimates |
| `cg log` | Everything in the store |
| `cg stuck list` | Your `/stuck` captures |
| `cg retract <eid>` | Withdraw a wrong evidence entry |
| `cg unlink <from> <kind> <to>` | Remove a wrong link |
| `cg merge <duplicate> --into <concept>` | Merge two concepts that are the same thing |

Corrections are added as new entries; nothing is ever rewritten, so you can always see what changed. You can also just tell Claude what's wrong and it will run these for you.

## Privacy

Your store may contain knowledge of your employer's systems and clients. It lives only in `~/.common-ground/` on your machine, `cg` makes no network calls, and what the hook and commands read becomes part of your Claude conversation, like anything else Claude reads. It must not be committed or shared. Each machine has its own store.

## How it decides what you know

Each concept starts at 0.30. Each piece of evidence moves that number by how reliable it is: "makes sense" barely moves it, a correct prediction moves it a lot, a wrong one drops it hard. Confidence fades over time, more slowly each time you demonstrate something. Details are in [the design](docs/superpowers/specs/2026-12-14-common-ground-v1-design.md).

- [Design so far](docs/design-so-far.md): decisions, rejected ideas, open questions
- [Research report](docs/research/report.md): prior art on detecting and tracking understanding

## Development

```
python3 -m unittest discover -s tests -v
```

## License

[MIT](LICENSE)
