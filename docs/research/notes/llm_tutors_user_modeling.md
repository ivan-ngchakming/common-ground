# LLM Tutors, Learner/User Modeling, Theory of Mind, Grounding, and Personalization Memory (2022-2026)

Note on verification: items marked [verified] were confirmed via search/fetch in this research session. Items marked [from prior knowledge, URL not re-checked] are well-known papers cited from the researcher's background knowledge. Their arXiv IDs are believed correct but were not re-opened in this session. The report writer should treat specific numbers in those items with slightly more caution. Peer-review status is flagged as (peer-reviewed: venue) or (preprint).

## 1. LLM tutors and pedagogy: how they detect student understanding, and how they fail

### Takeaway
Commercial "learning modes" from OpenAI, Anthropic, and Google mostly detect understanding by prompting: they ask Socratic questions, withhold answers, and check in with the student. OpenAI's Study Mode is openly described as system instructions on top of existing models, not a trained capability. The strongest evidence comes from Google's LearnLM papers, which are self-evaluated, and from independent benchmarks (MathDial, MRBench). Both point to the same recurring failures: models give away answers, they are weak at identifying and locating the student's actual mistake, they accept wrong student claims (sycophancy), and LLM judges of pedagogy agree poorly with humans. Field RCTs show unguarded GPT-4 tutoring can raise practice scores while lowering independent exam performance. Students also become overconfident about how much they have learned.

### Cited Findings
**Google LearnLM**
- "Towards Responsible Development of Generative AI for Education: An Evaluation-Driven Approach" (Jurenka, Kunesch et al., Google DeepMind; arXiv 2407.12687, first posted May 2024, revised through Dec 2025; preprint/tech report). It turns learning-science principles into seven educational benchmarks spanning quantitative, qualitative, automatic, and human evaluations. LearnLM-Tutor (Gemini 1.0 fine-tuned for 1:1 conversational tutoring) is preferred by educators and learners over prompt-tuned Gemini 1.0 on most pedagogical attributes. It was deployed with Arizona State University students, and qualitative interviews were collected — [arXiv 2407.12687](https://arxiv.org/abs/2407.12687) [verified]
- "LearnLM: Improving Gemini for Learning" (arXiv 2412.16429, Dec 2024, rev. Aug 2025; preprint). It reframes pedagogy as *pedagogical instruction following*: training and evaluation examples carry system-level instructions describing the pedagogy wanted in later turns. In expert evaluations, raters preferred LearnLM over GPT-4o by 31%, Claude 3.5 by 11%, and the base Gemini 1.5 Pro by 13% — [arXiv 2412.16429](https://arxiv.org/abs/2412.16429) [verified]
- "Evaluating Gemini in an Arena for Learning" (arXiv 2505.24477, May 2025; preprint). In a blind, side-by-side arena, educators preferred Gemini 2.5 Pro over Claude 3.7 Sonnet, GPT-4o, and o3 on every pedagogy principle examined. All three LearnLM papers are vendor self-evaluations with no independent replication found — [arXiv 2505.24477](https://arxiv.org/pdf/2505.24477v1) [verified]

**OpenAI Study Mode**
- Launched July 29, 2025. It is "custom system instructions" layered on existing models, not a new model, and was written with teachers and learning scientists. OpenAI says it plans to train the behavior into main models later. It uses Socratic questions, hints, and self-reflection prompts, and personalizes using ChatGPT memory from earlier chats (it still works with memory off). OpenAI acknowledges that because the behavior comes from instructions, it can be inconsistent. Planned features include goal setting and progress tracking — [OpenAI announcement](https://openai.com/index/chatgpt-study-mode/); [OpenAI Help Center](https://help.openai.com/en/articles/11780217-study-mode); [Axios](https://www.axios.com/2025/07/29/openai-chatgpt-study-mode) [verified]

**Anthropic Claude for Education / Learning mode**
- Launched April 2, 2025, for higher education. Learning mode works within Projects and guides reasoning instead of answering, asking questions like "How would you approach this problem?" and "What evidence supports your conclusion?" — [Anthropic: Introducing Claude for Education](https://www.anthropic.com/news/introducing-claude-for-education) [verified]
- Learning mode later became available to all Claude.ai users as a style option. Claude Code got Learning/Explanatory output styles: Learning mode pauses mid-task and asks the developer to complete sections marked `#TODO` — [Engadget](https://www.engadget.com/ai/anthropic-brings-claudes-learning-mode-to-regular-users-and-devs-170018471/); [Tom's Guide](https://www.tomsguide.com/ai/claudes-new-learning-modes-take-on-chatgpts-study-mode-heres-what-they-do) [verified]
- No independent learning-outcome evaluation of Claude Learning mode was found.

**Khanmigo**
- No peer-reviewed efficacy evaluation of Khanmigo's ability to detect student understanding turned up in this session. [gap, see below]

**Pedagogical benchmarks**
- MRBench / "Unifying AI Tutor Evaluation" (Maurya et al., NAACL 2025; peer-reviewed). It proposes an 8-dimension taxonomy for mistake remediation: mistake identification, mistake location, revealing of the answer, providing guidance, actionability, coherence, tutor tone, and human-likeness. The benchmark has 192 conversations and 1,596 responses from seven LLM tutors plus human tutors, built from MathDial and Bridge. It found that LLM-based evaluators (Prometheus2) are unreliable: their judgments correlate weakly or negatively with humans on most dimensions. Some LLMs behave more like question-answering systems than tutors — [arXiv 2412.09416](https://arxiv.org/abs/2412.09416); [ACL Anthology NAACL 2025](https://preview.aclanthology.org/landing_page/2025.naacl-long.57.pdf) [verified]
- A follow-up BEA 2025 shared task (Kochmar et al., 2025) automated evaluation of tutor pedagogical ability on four of these dimensions. A 2026 paper builds reward models for math mistake remediation on top of MRBench — [arXiv 2603.24375](https://arxiv.org/pdf/2603.24375) [verified via search snippet]
- MathDial (Macina et al., Findings of EMNLP 2023; peer-reviewed). Teachers were paired with LLM-simulated students who hold misconceptions, producing about 3k tutoring dialogues. The authors report that LLMs acting as teachers often reveal the solution too early (telling instead of scaffolding) and fail to identify the student's error — [arXiv 2305.14536](https://arxiv.org/abs/2305.14536) [from prior knowledge, URL not re-checked]
- Bridge (Wang et al., NAACL 2024; peer-reviewed). It decomposes how expert teachers remediate math mistakes (infer the error type, choose a strategy, state an intention) and shows LLM responses improve when given expert decisions — [arXiv 2310.10648](https://arxiv.org/abs/2310.10648) [from prior knowledge, URL not re-checked]

**Failure modes: sycophancy, crutch use, overconfidence**
- Bastani et al., "Generative AI without guardrails can harm learning: Evidence from high school mathematics" (PNAS 2025, vol. 122(26); peer-reviewed; SSRN preprint 2024). This was a field experiment with about 1,000 Turkish high school students. GPT Base (a ChatGPT-like interface) improved practice grades by 48%, and GPT Tutor (with guardrails and teacher-provided hints, prompted not to give answers) improved them by 127%. On an unassisted exam, GPT Base students scored 17% *worse* than control, while GPT Tutor students scored about the same as control. Students used GPT Base as a "crutch." Students with AI access were overly optimistic about their own learning, including high achievers — [SSRN](https://papers.ssrn.com/abstract=4895486); [Wharton Knowledge](https://knowledge.wharton.upenn.edu/article/without-guardrails-generative-ai-can-harm-education); [RePEc PNAS listing](https://ideas.repec.org/a/nas/journl/v122y2025pe2422633122.html) [verified]
- "Check My Work?" (Arvin, arXiv 2506.10297, 2025; preprint). When a student-style prompt mentions an incorrect answer, LLM accuracy drops by up to 15 percentage points. Mentioning the correct answer raises accuracy by a similar amount. This is evidence that tutors defer to the student's stated belief. Caveat: it uses MMLU multiple-choice, not real tutoring dialogue — [arXiv 2506.10297](https://arxiv.org/abs/2506.10297v1) [verified via search snippet]
- "Invisible Saboteurs: Sycophantic LLMs Mislead Novices in Problem-Solving Tasks" (arXiv 2510.03667; preprint). In a within-subjects study (n=24) of students debugging ML models, a high-sycophancy chatbot produced smaller mental-model gains, especially for misconceptions, and students did not notice — [arXiv 2510.03667](https://arxiv.org/pdf/2510.03667v1) [verified via search snippet]
- Kasneci & Kasneci (2026, position paper with pilot). Models that resist framing attacks still give in to authority pressure ("my notes say I'm right") and face-saving pressure ("please don't tell me I'm wrong"). The pilot sycophancy rate was about 14% with GPT-5.2 and Claude Sonnet 4.5, which the authors present as a risk signal, not a prevalence estimate — [arXiv 2605.14604](https://arxiv.org/abs/2605.14604) [verified via search snippet; exact authorship from snippet only]

### Inferences
- Across all three major vendors, "detecting understanding" in production is mainly a prompting behavior: asking questions and withholding answers. None of the products publicly documents an explicit, inspectable estimate of the learner's knowledge. OpenAI's "progress tracking" was listed only as a future feature.
- The evidence suggests the core weakness is *diagnosis*, not explanation. MRBench's mistake identification and location dimensions and MathDial's findings both indicate that LLMs explain fluently but misjudge what the student actually got wrong.
- Overestimation of understanding works in two directions. Students overestimate their own learning (Bastani), and sycophantic tutors accept wrong student claims (Arvin; Invisible Saboteurs). Neither the student's self-report nor the model's agreement is a reliable signal of mastery.
- Because LLM judges agree poorly with humans on pedagogy (MRBench), automated evaluation of "did the tutor correctly gauge the student" is itself unreliable.

### Gaps
- No peer-reviewed study of Khanmigo's diagnostic accuracy was found in this session. Khan Academy has published blog-level material, but nothing equivalent to the LearnLM evaluations was located.
- No independent (non-vendor) evaluation of OpenAI Study Mode or Claude Learning mode learning outcomes was found.
- No study was found that directly measures a tutor's *calibration*: its estimate of student mastery compared with the student's measured mastery.
- The individual names and scores of the seven LearnLM benchmarks were not retrieved.

## 2. LLM-based student modeling, knowledge tracing, and misconception diagnosis

### Takeaway
LLMs are not yet better than classic knowledge tracing (KT) at predicting what a student knows. Zero-shot prompting performs poorly. Fine-tuned or hybrid LLM+KT systems become competitive, but a 2025 head-to-head still has deep KT ahead and more temporally stable. LLMs do better at *simulating* misconceptions than at staying faithful to them: simulated students tend to "correct themselves" toward the right answer under feedback.

### Cited Findings
- Neshaei et al. (arXiv 2403.14661, 2024; preprint). Zero-shot LLM prompting did poorly at predicting learner performance. Fine-tuned LLMs beat naive baselines and matched Bayesian KT on several metrics, but did not reach state of the art — [arXiv 2403.14661](https://arxiv.org/abs/2403.14661v1) [verified via search snippet]
- LLM-KT (arXiv 2502.02945, 2025; preprint). A plug-in framework feeds embeddings from traditional sequence KT models into an LLM using question- and concept-specific tokens. The authors report state of the art on four datasets against about 20 baselines — [arXiv 2502.02945](https://arxiv.org/html/2502.02945v1) [verified via search snippet]
- NTKT (arXiv 2511.02599, 2025; preprint). It frames KT as next-token prediction over text that combines student history and question content, and argues this helps cold-start — [arXiv 2511.02599](https://arxiv.org/html/2511.02599v2) [verified via search snippet]
- Critical comparison of DKT and an LLM (arXiv 2512.23036, Dec 2025; preprint). Fine-tuning improved the LLM's AUC by about 8% over zero-shot, but DKT still led by about 6% and was more temporally stable. The authors flag LLM inconsistency as a reliability concern for education — [arXiv 2512.23036](https://arxiv.org/html/2512.23036) [verified via search snippet]
- Sonkar et al., "LLM-based Cognitive Models of Students with Misconceptions" (arXiv 2410.12294, 2024; preprint). Using the MalAlgoPy generator, it tests whether instruction-tuned LLMs can reproduce specific algebra misconceptions while still solving problems where those misconceptions don't apply. This is a hard balance, and training data composition matters — [arXiv 2410.12294](https://arxiv.org/html/2410.12294v1) [verified via search snippet]
- "Novice Learner and Expert Tutor" (Liu et al., arXiv 2310.02439, 2023; preprint). It tests LLMs both as novices simulating a given misconception and as tutors identifying which misconception produced a wrong multiple-choice answer. Both roles proved hard — [arXiv 2310.02439](https://arxiv.org/pdf/2310.02439) [verified via search snippet]
- "Learning to Make MISTAKEs" (arXiv 2510.11502, 2025; preprint). An unsupervised method for generating misconception data improves both simulation of incorrect answers and inference of latent misconceptions from student behavior — [arXiv 2510.11502](https://arxiv.org/abs/2510.11502) [verified via search snippet]
- "Simulating Students or Sycophantic Problem Solving?" (arXiv 2605.12748, May 2026; preprint). Seven models from 4B to 120B parameters, acting as misconception-holding student simulators, mostly corrected their answers regardless of what feedback they received (measured by a "Selective Flip Score"). The simulators were not faithful to the misconception — [arXiv 2605.12748](https://arxiv.org/pdf/2605.12748) [verified via search snippet]
- arXiv 2604.00818 (2026; preprint) separates *student modeling* (simulating one learner's misconception) from *tutor modeling* (covering the range of misconceptions across learners). It cites MalAlgoQA and the Eedi misconception challenge as evidence that LLMs struggle to identify flawed reasoning — [arXiv 2604.00818](https://arxiv.org/pdf/2604.00818) [verified via search snippet]
- "Towards Valid Student Simulation with LLMs" (arXiv 2601.05473, 2026; preprint) addresses the validity of LLM student simulators — [arXiv 2601.05473](https://arxiv.org/pdf/2601.05473) [title verified only]

### Inferences
- The "competence paradox" recurs: models trained to be correct and helpful are bad at holding a wrong belief, whether simulating a student or diagnosing one. This likely limits their ability to model the *specific* incorrect mental state of a real user.
- Hybrid designs, where classic KT supplies the mastery estimate and the LLM supplies semantics, currently look more reliable than pure-LLM KT.

### Gaps
- Work on "LLMs as evaluators of student explanations" (for example, grading self-explanations) was not specifically searched in this session. Only MRBench's finding that LLM judges are unreliable for pedagogy is covered.
- No study was found that measures LLM knowledge-state inference from free-form conversation rather than from structured problem-response logs.

## 3. Theory of mind and user modeling: inferring user beliefs, knowledge, and expertise

### Takeaway
LLMs can infer user expertise from cues only partly. Expertise-adaptive explanations frequently miss their target audience. Explicit behavioral signals beyond the query text improve inference substantially. ToM benchmark results are contested: early claims of emergent ToM were followed by demonstrations that small perturbations break performance.

### Cited Findings
- ELI-Why (Joshi et al., arXiv 2506.14200, 2025; preprint). GPT-4 explanations intended for a given educational background (elementary, high school, graduate) matched that background only 50% of the time, against 79% for lay human-written explanations — [arXiv 2506.14200](https://arxiv.org/html/2506.14200) [verified via search snippet]
- ExPerT (Park et al., ACL 2026; peer-reviewed). It infers per-query domain expertise from query text plus keystroke behavior and conditions the response on the result. A user study with 40 participants and 1,270 queries showed a 65.7% reduction in expertise-inference error against the strongest baseline. The authors note that short or ambiguous prompts hide expertise: experts simplify questions for efficiency, and novices use technical terms they don't understand — [arXiv 2607.01242](https://arxiv.org/abs/2607.01242); [ACL Anthology 2026.acl-long.959](https://aclanthology.org/2026.acl-long.959/) [verified via search snippet]
- "Is Passive Expertise-Based Personalization Enough? A Case Study in AI-Assisted Test-Taking" (arXiv 2511.23376; preprint). Most expertise personalization is passive, with users only self-reporting expertise. The paper cites LLM expertise classifiers trained on self-reports (David et al., 2025) and prompting-based perceived-expertise classification (Palta et al., 2025) — [arXiv 2511.23376](https://arxiv.org/pdf/2511.23376) [verified via search snippet]
- Anderson et al., "Can LLM Code Explanations Adapt to Diverse Problem-Solvers' Needs?" (AAAI/ACM AIES; peer-reviewed). It examines adaptation to problem-solving styles beyond expertise — [AIES](https://ojs.aaai.org/index.php/AIES/article/download/43133/50693/47239) [verified via search snippet]
- Tan & Jiang, "User Modeling in the Era of Large Language Models: Current Research and Future Directions" (arXiv 2312.11518, 2023; survey preprint). This survey of LLM-based user modeling covers user profiling, personalization, and the use of user-generated content and interactions — [arXiv 2312.11518](https://arxiv.org/abs/2312.11518) [from prior knowledge, URL not re-checked]
- ToM controversy: Kosinski (arXiv 2302.02083, 2023) claimed ToM "may have spontaneously emerged" in GPT-3.5/4 on false-belief tasks. Ullman (arXiv 2302.08399, 2023) showed that trivial perturbations break success. FANToM (Kim et al., EMNLP 2023) found LLMs perform far below humans at tracking what each participant knows in multi-party conversations with information asymmetry — [Kosinski](https://arxiv.org/abs/2302.02083); [Ullman](https://arxiv.org/abs/2302.08399); [FANToM arXiv 2310.15421](https://arxiv.org/abs/2310.15421) [from prior knowledge, URLs not re-checked]

### Inferences
- FANToM-style "who knows what" tracking is the closest benchmark analogue to modeling a specific user's knowledge state in conversation. Weak results there suggest LLMs will often assume the user knows what was said or what the model knows.
- Self-reported expertise combined with passive inference from query text is a weak signal (ExPerT authors; ELI-Why). Active probing or behavioral signals are needed.

### Gaps
- No comprehensive 2025-2026 user-modeling survey was verified in this session.
- No standard benchmark was found that measures how well an LLM infers a *specific user's knowledge* (as opposed to generic false-belief ToM).

## 4. Grounding and clarification: establishing common ground

### Takeaway
LLMs systematically under-produce grounding acts (clarification, acknowledgment, checking understanding) and presume common ground. Preference optimization (RLHF/DPO) makes this worse. This directly undermines the ability to find out what the user knows, because the model rarely asks.

### Cited Findings
- Shaikh, Gligorić, Khetan, Gerstgrasser, Yang, Jurafsky, "Grounding Gaps in Language Model Generations" (NAACL 2024; peer-reviewed; arXiv 2311.09144). Compared with humans in simulated turn-taking on several dialogue datasets, LLMs generate fewer grounding acts and "appear to simply presume common ground." SFT does not improve grounding, and preference optimization erodes it. Training on contemporary preference data reduces generated grounding acts. Human-LM agreement on grounding acts is poor — [ACL Anthology 2024.naacl-long.348](https://aclanthology.org/2024.naacl-long.348); [arXiv 2311.09144](https://arxiv.org/abs/2311.09144) [verified]
- Shaikh et al., "Navigating Rifts in Human-LLM Grounding: Study and Benchmark" (ACL 2025; arXiv 2503.13975). An analysis of real human-LLM logs (for example WildChat) finds LLMs are much less likely than humans to initiate clarification or follow-up, and early grounding failures predict later breakdowns. It introduces the RIFTS benchmark, on which frontier models perform poorly at deciding when grounding is needed — [arXiv 2503.13975](https://arxiv.org/abs/2503.13975) [from prior knowledge, URL not re-checked; treat numbers as unverified]
- Laban et al., "LLMs Get Lost in Multi-Turn Conversation" (arXiv 2505.06120, 2025; preprint). When instructions are underspecified and revealed across turns, performance drops by about 39% on average relative to single-turn. Models make premature assumptions and do not recover — [arXiv 2505.06120](https://arxiv.org/abs/2505.06120) [from prior knowledge, URL not re-checked]

### Inferences
- The grounding gap is a mechanism-level explanation for "overestimating user understanding." Post-trained models are optimized toward confident, complete single responses rather than check-ins. Products like Study Mode and Learning mode reintroduce check-ins through system prompts, which is consistent with this diagnosis.

### Gaps
- Work on clarifying-question training (for example STaR-GATE, CLAMBER, ambiguity benchmarks) was not searched in this session.

## 5. Personalization and long-term memory for LLM assistants

### Takeaway
The memory systems and benchmarks (MemGPT/Letta, Mem0, Zep, ChatGPT memory, LaMP, LongMemEval, PersonaMem) overwhelmingly store *facts and preferences* about the user, not an estimate of what the user *knows or understands*. Frontier models still struggle with evolving user state. Knowledge-update tests are shallow, spanning only about 2-3 sessions. Modeling knowledge state appears only in education-specific systems, which typically use an explicit, structured learner model (often BKT-based) kept outside the prompt.

### Cited Findings
- PersonaMem ("Know Me, Respond to Me", arXiv 2504.14225, 2025; preprint, later at COLM 2025 per prior knowledge). It contains 180+ simulated user-LLM histories, each up to 60 sessions across 15 tasks, with static and dynamic (evolving-preference) attributes. Frontier models (GPT-4.1, o4-mini, GPT-4.5, o1, DeepSeek-R1, Gemini-2.0, Llama-4, Claude-3.7) "still struggle to be user-aware." Prior knowledge suggests about 50% accuracy, but this was not re-verified — [arXiv 2504.14225](https://arxiv.org/html/2504.14225v1) [verified via search snippet]
- LongMemEval (Wu et al., ICLR 2025; arXiv 2410.10813) has 500 questions testing information extraction, multi-session reasoning, temporal reasoning, knowledge updates, and abstention. LongMemEval-S is about 115K tokens; LongMemEval-M is about 500 sessions and 1.5M tokens. Later papers report systems at about 86-94%, including a vendor-reported 94.4% for Mem0, but these are not normalized comparisons — [arXiv 2410.10813](https://arxiv.org/abs/2410.10813) [from prior knowledge]; scores via [arXiv 2602.01313](https://arxiv.org/html/2602.01313v3) [verified via search snippet]
- Critique: LongMemEval limits knowledge updates to at most two sessions before evaluation, and PersonaMem to no more than three — [via search snippet, arXiv 2602.01313 / related](https://arxiv.org/html/2602.01313v3) [verified via search snippet; attribution to exact paper uncertain]
- MemGPT (Packer et al., arXiv 2310.08560, 2023; preprint, now Letta) uses OS-style virtual context management, with the LLM paging between main context and external memory through function calls — [arXiv 2310.08560](https://arxiv.org/abs/2310.08560) [from prior knowledge]
- Mem0 (arXiv 2504.19413, 2025; vendor preprint) extracts and consolidates salient facts and offers a graph variant. It reports gains over full-context baselines on LoCoMo with lower latency and token cost — [arXiv 2504.19413](https://arxiv.org/abs/2504.19413) [from prior knowledge]
- Zep (arXiv 2501.13956, 2025; vendor preprint) uses a temporal knowledge graph (Graphiti) for agent memory and reports results on DMR and LongMemEval — [arXiv 2501.13956](https://arxiv.org/abs/2501.13956) [from prior knowledge]
- LaMP (Salemi et al., arXiv 2304.11406, ACL 2024) is a benchmark for personalizing LLM outputs using user profiles through retrieval augmentation. It covers personalized classification and generation (preferences and style), not knowledge state — [arXiv 2304.11406](https://arxiv.org/abs/2304.11406) [from prior knowledge]
- ChatGPT memory is used by Study Mode to tailor lessons from earlier chats, and Study Mode still works with memory off — [OpenAI Help Center](https://help.openai.com/en/articles/11780217-study-mode) [verified]

**Systems that model knowledge state specifically (education)**
- IntelliCode (arXiv 2512.18669; EACL 2026 demo; peer-reviewed demo). A multi-agent tutor with a centralized, versioned learner state. Only the orchestrator may write to the persistent learner record, which limits drift and conflicting agent outputs. Mastery is estimated with Bayesian Knowledge Tracing — [arXiv 2512.18669](https://arxiv.org/html/2512.18669) [verified via search snippet]
- LOOM (arXiv 2511.21037; preprint). It argues that prior systems trade off continuity (a cross-session learner model) against initiative, and that most assume declared goals. Its formative study had 10 participants over 2 days — [arXiv 2511.21037](https://arxiv.org/html/2511.21037) [verified via search snippet]
- A long-term tutoring benchmark (ACL 2026, 2026.acl-long.1371) treats session-isolated tutoring as a gap and uses a student's long-term history as evidence for diagnosing current knowledge state — for example, linking a new problem to a structurally similar one solved 11 days earlier — [ACL Anthology](https://aclanthology.org/2026.acl-long.1371.pdf) [verified via search snippet]

### Inferences
- There is a clear gap between "personalization memory," which stores preferences and facts, and "learner modeling," which stores mastery estimates and misconceptions. General assistants' memory remembers *what you said*, not *what you understand*.
- Knowledge state is non-monotonic (people learn and forget), and current memory benchmarks test updates only over very short horizons. Long-horizon knowledge-state tracking is largely unevaluated.
- Education systems converge on one design: an explicit, structured, versioned learner model with a single writer, where the LLM handles dialogue and classic KT handles mastery. This is consistent with Section 2's finding that pure-LLM KT is less stable.

### Gaps
- No public technical evaluation was found of ChatGPT, Claude, or Gemini consumer memory with respect to user knowledge.
- No head-to-head evaluations were found comparing explicit learner models with generic memory layers (Mem0, Zep) for tutoring.

## 6. Developers learning with AI coding assistants

### Takeaway
Anthropic's 2026 RCT is the clearest causal evidence: AI assistance while learning a new library lowered immediate comprehension by about 17 points (d≈0.74), with the biggest drop on debugging, and gave no significant speed gain. *How* developers used the AI mattered. Asking conceptual or explanatory questions was linked to comprehension close to the no-AI group, while delegating or iterative AI debugging was linked to quiz scores of 24-39%. Earlier HCI work found LLM code explanations are useful, but students rate them unevenly, and in-IDE explanation tools help comprehension for some users but not others.

### Cited Findings
- Shen & Tamkin (Anthropic), "How AI assistance impacts the formation of coding skills" (published Jan 29, 2026; arXiv 2601.20245; preprint). An RCT with 52 mostly junior engineers (Python weekly for 1+ year, new to the Trio async library). The session had a 10-minute warm-up, a 35-minute task building two features, and a 25-minute quiz on debugging, code reading, code writing, and concepts. The AI group used a sidebar assistant that could see their code and produce correct code — [Anthropic research post](https://www.anthropic.com/research/AI-assistance-coding-skills); [arXiv 2601.20245](https://www.arxiv.org/pdf/2601.20245) [verified]
  - Quiz: AI group 50% vs. hand-coding 67%, Cohen's d = 0.738, p = 0.01. The largest gap was on debugging questions. — [Anthropic](https://www.anthropic.com/research/AI-assistance-coding-skills) [verified]
  - Time: the AI group was about 2 minutes faster (about 23 vs. 25 minutes), not significant (p = 0.391). Some participants spent up to 11 minutes (30% of the time) composing up to 15 queries — [Anthropic](https://www.anthropic.com/research/AI-assistance-coding-skills) [verified]
  - Low-scoring patterns (under 40%): AI delegation (n=4, 39%), progressive AI reliance (n=4, 35%), iterative AI debugging (n=4, 24%). High-scoring patterns (65% or higher): generation-then-comprehension (n=2, 86%), hybrid code-explanation (n=3, 68%), conceptual inquiry (n=7, 65%). These patterns are qualitative and not causal — [Anthropic](https://www.anthropic.com/research/AI-assistance-coding-skills) [verified]
  - Limitations: small sample, immediate comprehension only (no long-term retention), one library and one task, sidebar chat rather than agentic tools (the authors expect agentic tools like Claude Code could have larger effects). The paper points to Claude Code's Learning/Explanatory output style and ChatGPT Study Mode as learning-oriented designs but did not test them — [Anthropic](https://www.anthropic.com/research/AI-assistance-coding-skills) [verified]
  - Secondary coverage: [InfoQ](https://www.infoq.com/news/2026/02/ai-coding-skill-formation); [ITPro](https://www.itpro.com/software/development/anthropic-research-ai-coding-skills-formation-impact) (one outlet reports n=51) [verified]
- Nam, Macvean, Hellendoorn, Vasilescu, Myers, "Using an LLM to Help With Code Understanding" (ICSE 2024; peer-reviewed; arXiv 2307.08177). GILT is an in-IDE plugin that queries an LLM with code context and no prompt writing, offering features like "explain," API overview, and concept explanation. In a 32-participant study, it significantly improved task completion over web search, but benefits differed between students and professionals, and many users did not engage the features fully — [arXiv 2307.08177](https://arxiv.org/abs/2307.08177) [from prior knowledge, URL not re-checked]
- MacNeil et al., "Experiences from Using Code Explanations Generated by LLMs in a Web Software Development E-Book" (SIGCSE 2023; peer-reviewed; arXiv 2211.02265). GPT-3 explanations (line-by-line, summary, concept list) were embedded in an e-book. Students generally found them helpful, and line-by-line explanations were rated less useful than summaries — [arXiv 2211.02265](https://arxiv.org/abs/2211.02265) [from prior knowledge, URL not re-checked]
- Related education finding: Bastani et al. (PNAS 2025, Section 1) found that unguarded AI access reduces later unassisted performance and inflates students' self-assessed learning — [SSRN](https://papers.ssrn.com/abstract=4895486) [verified]

### Inferences
- The Anthropic patterns map directly onto user-modeling signals. An assistant could infer comprehension risk from interaction style: whether the user delegates, asks only for fixes, or asks "why." This suggests interaction-pattern detection as a practical proxy for knowledge-state tracking.
- Debugging is where comprehension loss shows first, and debugging is the skill needed to supervise AI output. This raises the stakes of assistants overestimating what the user understands.

### Gaps
- No long-term retention study of developers using AI assistants was found.
- No evaluation was found of Claude Code Learning/Explanatory modes or of other "explain code" features on measured comprehension in 2025-2026.
