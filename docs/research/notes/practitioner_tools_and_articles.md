# Practitioner Tools and Articles: AI Coding Assistants Knowing and Remembering What the Developer Understands

Research date: 2026-12-12. About 25 tool calls. Star counts are as shown on GitHub pages fetched today. Items marked "unverified" came only from search-result snippets.

## Q1: Claude Code built-in features (output styles, CLAUDE.md, auto memory, /init) and equivalents in other tools. Do they model user knowledge?

### Takeaway
Claude Code's Explanatory and Learning output styles change how Claude explains and hands work back to you, but they are stateless. They have no idea what you already know. The only built-in place a user model can live is auto memory, which has a documented `user` memory type for "your role, expertise, and working preferences". That is free-form markdown written when Claude thinks it worthwhile, not a structured model of what you know. Other assistants (Codex, Copilot, Gemini CLI, Cursor, Windsurf) have project or preference memory, and none has a documented model of the user's understanding.

### Cited Findings
**Claude Code output styles**
- Four built-in styles sit alongside Default: Proactive, Concise, Explanatory and Learning. Explanatory "adds short `Insight` blocks that explain the choices behind the code" and is recommended when "You're getting to know a codebase". — [Claude Code docs: Output styles](https://code.claude.com/docs/en/output-styles)
- Learning adds the same Insight blocks and also leaves design-decision code for the user. Claude inserts a `TODO(human)` comment, sends a "Learn by Doing" request (Context / Your Task / Guidance), waits, then gives "one `Insight` about your code" and carries on. Claude still handles routine implementation itself. — [Claude Code docs: Output styles](https://code.claude.com/docs/en/output-styles)
- Styles are only system-prompt instructions. They are set with `/output-style <name>`, `/config`, or the `outputStyle` field in settings (saved to `.claude/settings.local.json`). Custom styles are markdown files with frontmatter in `~/.claude/output-styles` or `.claude/output-styles`, and plugins can ship them. The docs say "An output style gives Claude instructions to follow. It doesn't guarantee that something always happens". For what Claude should know, they point to CLAUDE.md. — [Claude Code docs: Output styles](https://code.claude.com/docs/en/output-styles)
- Explanatory and Learning "produce longer responses than Default by design". — [Claude Code docs](https://code.claude.com/docs/en/output-styles)
- Anthropic also publishes an "Explanatory Output Style" plugin in its marketplace. A search snippet describes it as mimicking a "deprecated" Explanatory style. That conflicts with the current docs, which still list Explanatory as built-in. — [Claude plugin marketplace](https://claude.com/plugins/explanatory-output-style); [Claude Code docs](https://code.claude.com/docs/en/output-styles)
- Practitioner write-up on Learning mode as a way of "breaking free from AI dependency". — [johnoct blog, Aug 2025](https://johnoct.github.io/blog/2025/08/22/claude-code-output-styles-learning-mode-insights)

**CLAUDE.md, auto memory, /init**
- CLAUDE.md scopes: managed policy, user (`~/.claude/CLAUDE.md`, "Personal preferences for all projects"), project (`./CLAUDE.md`), and local (`./CLAUDE.local.md`, gitignored, personal per-project). User-level rules go in `~/.claude/rules/`. — [Claude Code docs: Memory](https://code.claude.com/docs/en/memory)
- Auto memory: "notes Claude writes itself based on your corrections and preferences". It is on by default for local sessions and lives at `~/.claude/projects/<project>/memory/`, which is per repository and machine-local. It has a `MEMORY.md` index (first 200 lines or 25KB loaded at session start) plus one topic file per memory, which are read on demand. — [Claude Code docs: Memory](https://code.claude.com/docs/en/memory)
- Memory files carry a `type` field in their frontmatter. The docs list `user` ("your role, expertise, and working preferences") and `feedback` ("corrections you give Claude and approaches you confirm"). The example files are named `user_role.md` and `feedback_testing.md`. — [Claude Code docs: Memory](https://code.claude.com/docs/en/memory)
- Toggle it with `/memory` or `autoMemoryEnabled`. `autoMemoryDirectory` relocates it, and `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` disables it. Subagents can keep their own auto memory. — [Claude Code docs: Memory](https://code.claude.com/docs/en/memory)
- `/init` analyses the codebase and writes a CLAUDE.md with build commands, test instructions and conventions. With `CLAUDE_CODE_NEW_INIT=1` it runs an interactive multi-phase flow that asks follow-up questions and proposes CLAUDE.md, skills and hooks. Its subject is the project, not the user. — [Claude Code docs: Memory](https://code.claude.com/docs/en/memory)

**Other assistants** (mostly from secondary sources; check each vendor's current docs)
- Cursor: the built-in "Memories" feature was reportedly removed in v2.1 (Nov 2025), leaving rules files (`.cursor/rules`). — [gethrbr.com](https://gethrbr.com/blog/cursor-memories); [best-memory-plugins comparison](https://github.com/zlareb1/best-memory-plugins)
- Codex CLI: memories are off by default, stored in `~/.codex/memories/`, and generated in the background after a chat goes idle. OpenAI frames them as a recall aid and says to keep required guidance in `AGENTS.md`. — via search summary of [zlareb1/best-memory-plugins](https://github.com/zlareb1/best-memory-plugins) and [dev.to comparison](https://dev.to/icegaming/i-compared-12-ai-coding-agent-memories-most-only-remember-what-not-why-gnb) (unverified against OpenAI docs)
- Gemini CLI: memory lives in `GEMINI.md` files. The `save_memory` tool was reportedly removed (PR #26941), and an experimental Auto Memory is off by default. — search summary (unverified); older description in [Mervin Praison comparison, Dec 2025](https://mer.vin/2025/12/ai-coding-assistant-memory-systems-compared-claude-vs-gemini-vs-codex-vs-windsurf-vs-cursor/)
- GitHub Copilot Memory: repo-scoped facts shared with collaborators, checked against code citations before use, expiring after 90 days by default (configurable 7–180). These are facts about the repo, not the user. — search summary (unverified against GitHub docs)
- Windsurf/Cascade memories: reportedly at `~/.codeium/windsurf/memories/`, with current status unclear (sources conflict). — [Mervin Praison](https://mer.vin/2025/12/ai-coding-assistant-memory-systems-compared-claude-vs-gemini-vs-codex-vs-windsurf-vs-cursor/); [ricord.ai](https://ricord.ai/blog/best-ai-memory-for-coding-editors)
- A Dec 2026 comparison of 12 agent memories argues that "most only remember what, not why". — [dev.to](https://dev.to/icegaming/i-compared-12-ai-coding-agent-memories-most-only-remember-what-not-why-gnb)
- ChatGPT Study Mode and Claude's Learning/Explanatory modes are cited as provider "learning modes" that put comprehension ahead of delegation. — [InfoQ, Feb 2026](https://www.infoq.com/news/2026/02/ai-coding-skill-formation)

### Inferences
- In Claude Code you can store a user model today with nothing new: a `user`-type auto memory file, `~/.claude/CLAUDE.md`, or `~/.claude/rules/*.md` (for example "I know React deeply, I'm new to Rust lifetimes"). Explanation depth is then left to the model's judgment. Nothing structures it, measures it, or decays it.
- The Learning style is the closest built-in to pedagogy. It is a fixed policy ("leave design decisions to the human") and does not adapt to the individual.
- Across vendors, memory is converging on "project facts plus preferences". None of them document tracking per-concept understanding.

### Gaps
- I could not confirm the Codex, Copilot, Gemini or Windsurf details from primary vendor docs within the budget.
- It is unclear whether the "deprecated Explanatory" plugin wording reflects an actual deprecation.
- I found no data on how often auto memory actually writes `user`-type expertise notes in practice.

## Q2: Community Claude Code skills, plugins, subagents and MCP servers for tutoring, quizzing, spaced repetition, learner profiles and codebase onboarding

### Takeaway
There is a sizeable ecosystem of "tutor" skills and plugins that do keep a persistent learner model: per-concept mastery and an SM-2/FSRS schedule stored as JSON or markdown under `~/.claude/learning/` or `~/.learn/`. Almost all of them target general subjects, not "what I understand about this codebase". The codebase tools (Understand-Anything, DeepWiki, codebase-tutorial skills) model the code rather than the learner. The exception is the small `learn-codebase`/`quiz-codebase` pair, which keeps a per-session quiz ledger and gap report.

### Cited Findings
**Tutor/learning skills that persistently track understanding**
- **kirilxd/claude-tutor** (170 stars, 22 forks): a Claude Code plugin with personalised plans, adaptive quizzes, SM-2 (intervals 1d → 6d → 15d …) and a local dashboard at localhost:3847. Commands are `/learn`, `/quiz`, `/review`, `/resources` and `/dashboard`. State is kept in `~/.claude/learning/` as `index.json` (topics), `profile.json` (learner preferences), `plans/<topic>-<date>.json` and `progress/<topic>.json` (quiz results plus the SR schedule). Field schemas are not documented in the README. — [GitHub](https://github.com/kirilxd/claude-tutor) (fork: [kevinl4059/claude-tutor](https://github.com/kevinl4059/claude-tutor))
- **Bhala-Srinivash/agent-tutor-skill** (25 stars): a "cognitive science" tutor with an Explain → Example → Check → Evaluate → Practice loop, FSRS, zero-hint 4-question quizzes, per-concept mastery badges, a learning-profile diagnostic (learning style, analogy domain, confusion tolerance), "error notes" for misconceptions, and prerequisite gating. Storage: `~/.learn/profile.md` (global), `~/.learn/topics/<topic>/knowledge-base.md` (concept map, FSRS data, session log), and `~/.learn/topics/<topic>/concepts/<area>.md`. It can teach from codebases as well as PDFs and URLs. — [GitHub](https://github.com/bhala-srinivash/agent-tutor-skill)
- **mordor-forge/study-skill**: FSRS-6 (Go binary), research agents, book catalogue, ADHD-aware sessions. — [GitHub](https://github.com/mordor-forge/study-skill) (search snippet only)
- **kubilaiswf/claude-tutor**: an "evidence-based tutor" plugin with a personalised syllabus, mastery-gated lessons, quizzes and exams, and spaced-repetition review, "every teaching rule cited to research". — [GitHub](https://github.com/kubilaiswf/claude-tutor) (snippet only)
- **muricristino/learno**: multi-session teaching of any subject, with AI-validated answers, spaced repetition, a live mastery dashboard, and lessons, answers and scores kept in a local folder. — [GitHub](https://github.com/muricristino/learno) (snippet only)
- **TovTechOrg/Tov-learn**: a tutor skill with spaced repetition at 2/13/34/89-day intervals by score, personalised project examples, and a progress dashboard. — [GitHub](https://github.com/TovTechOrg/Tov-learn) (snippet only)
- **m98/fluent**: language learning with SM-2 and 0–5 star mastery per topic. — [GitHub](https://github.com/m98/fluent) (snippet only)

**Codebase-understanding skills and tools (mostly do not track the learner)**
- **cskwork/learn-codebase** (1 star): `learn-codebase` produces intent-anchored reading artefacts (summary, trace table, decision matrix, invariant/seam map) behind a Feynman/plain-speech gate. `quiz-codebase` is a Socratic examiner with a hint ladder (Orient → Narrow → Scaffold → Reveal) and levels Map/Walk/Probe/Master. Its persistence is `quiz-ledger.md`, a per-session log and gap report, and the README suggests re-running it 24h later or before PR review. Its motto: "Being told ≠ understanding. The quiz is the gate." — [GitHub](https://github.com/cskwork/learn-codebase)
- **Egonex-AI/Understand-Anything** (96.3k stars as shown on the page): a multi-agent pipeline that builds a knowledge graph of the codebase (files, functions, classes, dependencies), with a dashboard, dependency-ordered guided tours, and `/understand-chat`, `/understand-explain`, `/understand-onboard` and `/understand-diff`. The dashboard "adjusts its detail level based on who you are — junior dev, PM, or power user" (mechanism undocumented). Stored in `.ua/knowledge-graph.json`. It does not track personal understanding or progress. — [GitHub](https://github.com/Egonex-AI/Understand-Anything)
- **Bergam0t/tutorial-codebase-knowledge-claude-code-skill**: generates Quarto tutorials covering 5–10 core abstractions, "at a range of different levels" (reader level is chosen up front, not tracked). — [GitHub](https://github.com/Bergam0t/tutorial-codebase-knowledge-claude-code-skill)
- Other map and doc generators with no learner state: [quicksilversurfer/codebase-explorer](https://github.com/quicksilversurfer/codebase-explorer), [stack-muse/code-map](https://github.com/stack-muse/code-map), [amrebada/code-mindmap](https://github.com/amrebada/code-mindmap), [acquire-codebase-knowledge](https://mcpservers.org/agent-skills/github/acquire-codebase-knowledge).
- **Geoffrey Litt's `/explain-diff` skill** (gist): turns an agent's diff into an explainer (background first, intuition before details, a "literate diff" in a sensible order) that ends with a 5-question quiz. It has HTML and Notion variants. It does not persist a model of the reader. — [Gist](https://gist.github.com/geoffreylitt/a29df1b5f9865506e8952488eac3d524); [Litt essay](https://geoffreylitt.com/2026/07/02/understanding-is-the-new-bottleneck)
- **DeepWiki / Devin Wiki** (Cognition): auto-generated wikis with architecture diagrams for any repo (swap github.com for deepwiki.com), steerable via `.devin/wiki.json`, with Q&A through Ask Devin. It is not personalised. — [Devin docs](https://docs.devin.ai/work-with-devin/deepwiki); [Cognition blog](https://cognition.ai/blog/deepwiki)
- CodeTour and Swimm: I found no substantive 2026 material within the budget.

**Anki / spaced-repetition MCP servers** (all go through the AnkiConnect add-on with Anki running)
- [ankimcp/anki-mcp-server](https://github.com/ankimcp/anki-mcp-server) (npx plus an MCPB bundle, tutorials at ankimcp.ai); [jasperket/clanki](https://github.com/jasperket/clanki) (Claude Desktop/Code setup); [nailuoGG/anki-mcp-server](https://mcpservers.org/servers/nailuoGG/anki-mcp-server) (ships a Claude Code skill); [johwiebe/anki-mcp](https://mcpservers.org/servers/johwiebe/anki-mcp) (uvx, bundled with a language-learning skill); [captain-blue210/anki-mcp-server](https://mcpservers.org/id/servers/captain-blue210/anki-mcp-server) (fetches leech-tagged cards so Claude can analyse weak spots); [definedan/anki-mcp](https://github.com/definedan/anki-mcp); [murphylo fork with sync](https://github.com/murphylo/anki-mcp-server).

### Inferences
- The "learner model" pattern is well established in community tutor plugins: a global profile file, per-topic concept maps, per-concept mastery, an SR schedule, and a misconception log. Nobody seems to have pointed it at a specific repository's concepts (modules, invariants, data flows) and fed it back into how the coding agent explains things in day-to-day work. That gap looks open.
- The Anki MCP servers make a working pipeline possible today: Claude writes cards about the codebase into Anki, and the Anki review history (especially leeches) becomes a readable signal of what the user does not retain. captain-blue210's leech tool is the only one found that reads learner performance back.
- Understand-Anything's persona-level detail is a coarse, static user model (role tier), not a model of what the user knows.

### Gaps
- I could not verify stars and activity for most tutor repos beyond kirilxd (170) and agent-tutor-skill (25), and I fetched no JSON field schemas.
- I did not browse the awesome-claude-code lists or the official plugin marketplace exhaustively.
- I found no tool that records "user has understood concept X of repo Y" and uses it to set explanation depth during ordinary coding.

## Q3: General memory MCP servers (Anthropic memory server, mem0, Basic Memory, Letta). Are they used to record user knowledge?

### Takeaway
The reference MCP memory server is explicitly pitched as letting Claude "remember information about the user across chats". Its entity/observation JSONL graph could hold "user knows X" facts, but no learning or decay semantics come with it. I could not confirm, within the budget, any documented practice of using mem0, Basic Memory or Letta specifically to track developer understanding.

### Cited Findings
- `@modelcontextprotocol/server-memory`: a knowledge graph of entities (name, type, observations[]) and relations, persisted to a JSONL file (path set by env var). It warns that the default location inside the package can be wiped on npx cache clears or reinstalls. Writes use a `.lock` file. The project describes its use as letting Claude remember information about the user across chats. — [README (raw)](https://raw.githubusercontent.com/modelcontextprotocol/servers/main/src/memory/README.md); [npm](https://www.npmjs.com/package/@modelcontextprotocol/server-memory)
- A comparison repo ranks coding-agent memory plugins (claude-mem, Supermemory, Hindsight, agentmemory, Mem0, Cognee, MemPalace and others) on automatic capture, local vs hosted, team sharing and privacy, and compares them with built-in agent memory. — [zlareb1/best-memory-plugins](https://github.com/zlareb1/best-memory-plugins)
- A fork variant, "mcp-memory-domain-knowledge", adapts the knowledge-graph server for domain knowledge. — [mcpservers.org](https://mcpservers.org/servers/yodakeisuke/mcp-memory-domain-knowledge)

### Inferences
- These general memory layers store facts, so "what the user understands" fits only as free-text observations on a "user" entity. There is no mastery, evidence or forgetting model unless the user adds one.

### Gaps
- Basic Memory, mem0 MCP and Letta were not researched in depth; the searches returned nothing on using them for user-knowledge tracking. No sources found.

## Q4: Articles and discussions framing the problem (comprehension and cognitive debt, vibe-coding understanding loss, explanation level, user models)

### Takeaway
By 2026 the problem has settled vocabulary: "comprehension debt" (Gorman, then Osmani) and "cognitive debt" (Storey, amplified by Willison). Anthropic has RCT evidence that delegating code generation hurts skill formation. The leading practitioner responses are explainers, walkthroughs and quizzes (Litt, Willison). None of these sources proposes an assistant that keeps a persistent model of what the specific developer understands. That idea appears only in academic theory-of-mind and user-modelling work and in tutor plugins.

### Cited Findings
- **Addy Osmani, "Comprehension debt" (Mar 14, 2026)**: "Comprehension debt is the growing gap between how much code exists in your system" and how much any human understands. It produces false confidence, which velocity and DORA metrics miss. "a junior engineer can now generate code faster than a senior engineer can critically audit it." "The comprehension work is the job." His mitigations are to use AI for inquiry rather than delegation, to keep a system-level mental model, and to measure comprehension. — [addyosmani.com](https://addyosmani.com/blog/comprehension-debt/); also in [O'Reilly Radar](https://www.oreilly.com/radar/comprehension-debt-the-hidden-cost-of-ai-generated-code/)
- The term "comprehension debt" is credited to Jason Gorman (2025), who argues it "resides in team cognition and shared mental models". — [arXiv 2604.13277](https://arxiv.org/html/2604.13277)
- A study of how practitioners build SE agents found teams "postponed comprehension to maintain progress" because generated code kept working. — [arXiv 2607.10856](https://arxiv.org/pdf/2607.10856)
- **Margaret-Anne Storey, "Cognitive debt" (Feb 9, 2026)** argues that debt living in developers' minds may be a bigger threat than technical debt. In the follow-up, "Cognitive debt revisited" (Feb 18, 2026), she responds to Martin Fowler and the HN discussion and asks for mitigation practices. — [margaretstorey.com](https://margaretstorey.com/blog/2026/02/09/cognitive-debt/); [revisited](https://margaretstorey.com/blog/2026/02/18/cognitive-debt-revisited/)
- Simon Willison called Storey's piece the best explanation of the term he had seen, and he keeps a cognitive-debt tag. — [simonwillison.net Feb 15 2026](https://simonwillison.net/2026/Feb/15/cognitive-debt); [tag](https://simonwillison.net/tags/cognitive-debt/)
- Thoughtworks frames cognitive debt as an organisational risk ("erosion of shared understanding"). — [Thoughtworks](https://www.thoughtworks.com/en-in/insights/blog/generative-ai/cognitive-debt-real-organizational-risk)
- **Anthropic RCT "How AI assistance impacts the formation of coding skills" (Jan 29, 2026)**: 52 engineers learning the Trio library. The AI group scored about 17% lower on the comprehension quiz (about 50% vs 67%), with no significant speed gain. Of six interaction patterns, three involving cognitive engagement (conceptual and follow-up questions) preserved learning. The analysis is not causal. — [Anthropic research](https://www.anthropic.com/research/AI-assistance-coding-skills); [arXiv 2601.20245](https://arxiv.org/html/2601.20245v1); [InfoQ](https://www.infoq.com/news/2026/02/ai-coding-skill-formation)
- **Simon Willison, Agentic Engineering Patterns, "Understanding code" section**: "Linear walkthroughs" (have Claude Code write a walkthrough.md with his Showboat tool, recommended if you worry LLMs slow skill learning) and "Interactive explanations" (animated explainers, framed as paying down cognitive debt). — [Linear walkthroughs](https://simonwillison.net/guides/agentic-engineering-patterns/linear-walkthroughs); [Interactive explanations](https://simonwillison.net/guides/agentic-engineering-patterns/interactive-explanations/)
- **Geoffrey Litt, "Understanding is the new bottleneck" (Jul 2, 2026, from his AI Engineer talk)**: the techniques are explainer docs (`/explain-diff`), quizzes as "a speed regulator" ("I won't send code to others until I can pass the quiz"), micro-worlds ("agents can write code to help us understand code"), and shared team spaces. He cites Matuschak and Nielsen's Quantum Country. He does not discuss personalising to what the reader already knows or tracking it persistently. — [geoffreylitt.com](https://geoffreylitt.com/2026/07/02/understanding-is-the-new-bottleneck); Willison commentary in ["understand to participate"](https://simonwillison.net/2026/Jul/2/understand-to-participate/)
- **Andy Matuschak, mnemonic medium and Orbit**: spaced repetition embedded in narrative prose (Quantum Country, Orbit). One note argues readers should control which prompts they collect, which "points the way to crowdsourced annotations, ML-generated prompts". I found no 2025–26 Matuschak work on LLM-generated prompts. — [Mnemonic medium](https://notes.andymatuschak.org/Mnemonic_medium); [reader control note](https://notes.andymatuschak.org/z8kPkXQZ3wVR5DfJ79uhnuz); [Orbit](https://notes.andymatuschak.org/Orbit)
- **HN discussions on expertise level**: in "LLMs reward expertise", one commenter says stating your expertise level gets the model to "meet you where you are", and a reply counters that it does not "sense your expertise level". Elsewhere experts say AI is "pretty useless" in libraries they already know. — [HN 49161518](https://news.ycombinator.com/item?id=49161518); [HN 42829466](https://news.ycombinator.com/item?id=42829466); [Expertise in the age of AI](https://news.ycombinator.com/item?id=48322929); [The 70% problem](https://news.ycombinator.com/item?id=42336553)
- **Academic user-model and theory-of-mind framing**: assistants may need a model of the user that includes how the user models the AI ([Frontiers 2023](https://www.frontiersin.org/journals/artificial-intelligence/articles/10.3389/frai.2023.1097891/full)). Collaborative Theory of Mind trains LLMs to predict user responses and revise drafts ([arXiv 2610.12872](https://arxiv.org/pdf/2610.12872)). A 2019 CHI workshop paper proposed computational theory of mind of the user ([arXiv 1912.05284](https://arxiv.org/pdf/1912.05284)).

### Inferences
- The practitioner consensus is to put a comprehension check in the loop (quiz, walkthrough, explainer), but each check is per change and stateless. Persisting quiz outcomes as a per-developer, per-repo understanding record would link Litt's quizzes, the tutor-plugin learner models and Claude Code's auto memory `user` type. No one was found doing that end to end.
- The HN comments suggest that today's de facto "user model" is the user stating their expertise in a prompt or in CLAUDE.md.

### Gaps
- I did not locate Maggie Appleton writing specific to this topic or Geoffrey Litt's older malleable-software essays within the budget.
- I found no Anthropic publication proposing a "user model" for Claude Code.
- I did not find a Reddit thread on "AI keeps explaining things I know".

## Q5: Anki/spaced-repetition and LLM integrations developers use to retain codebase knowledge

### Takeaway
The building blocks exist: Anki MCP servers and FSRS/SM-2 tutor plugins, and Litt and `quiz-codebase` both apply quizzes to code changes. I found no documented, widely used workflow that spaced-repeats codebase-specific knowledge.

### Cited Findings
- `quiz-codebase` recommends re-quizzing on the same feature 24h later or before PR review, using a gap report. That is informal spacing without an SR algorithm. — [cskwork/learn-codebase](https://github.com/cskwork/learn-codebase)
- agent-tutor-skill can teach "from codebases" using FSRS-scheduled concept reviews. — [GitHub](https://github.com/bhala-srinivash/agent-tutor-skill)
- Anki MCP servers let Claude create and manage cards, and one exposes leech cards for analysis. — [ankimcp](https://github.com/ankimcp/anki-mcp-server); [captain-blue210](https://mcpservers.org/id/servers/captain-blue210/anki-mcp-server)
- Litt's change-level quizzes draw explicitly on Quantum Country's embedded-quiz idea, but they are not scheduled for later review. — [Litt](https://geoffreylitt.com/2026/07/02/understanding-is-the-new-bottleneck)

### Inferences
- A developer could adopt today: Litt's `/explain-diff` for per-change understanding, plus an Anki MCP server for storing durable cards about the repo, plus a `user`-type memory or `~/.claude/rules/expertise.md` summarising what they know, so Claude can adjust explanation depth.

### Gaps
- I found no blog post or case study of a developer using Anki or FSRS specifically for a codebase they work on with AI. Such posts may exist but did not surface.
