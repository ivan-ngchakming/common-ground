# Learner Modeling and Knowledge Tracing: Persistent Representations of What a Learner Knows

Scope: established models and data structures for tracking a learner's knowledge state over time, judged for use by a single-user LLM coding assistant with no training data that must record across sessions which codebase or technical concepts a developer understands, and how confident it is.

Provenance note: items marked **[verified this session]** were checked against a fetched page or search result. Items marked **[background, URL not fetched]** are standard, widely cited facts from the literature that I did not re-fetch in this session. The report writer should treat them as reliable but unverified here.

---

## 1. Classic ITS student modeling: overlay, bug/perturbation, and stereotype models

### Takeaway
Classic ITS learner models fall into three types. An **overlay** model gives each domain concept a mastery value. A **bug/perturbation** model adds explicit misconceptions. A **stereotype** model assigns default values from a coarse user class (e.g., "novice"). An LLM assistant can build all three without any training data: a stereotype for the cold start, an overlay keyed by codebase concepts, and a list of observed misconceptions.

### Cited Findings
- Brusilovsky & Millán's chapter "User Models for Adaptive Hypermedia and Adaptive Educational Systems" (The Adaptive Web, LNCS 4321, pp. 3–53, 2007) is the standard review. It organizes user modeling along three dimensions: what is modeled, how it is modeled, and how the model is maintained. It treats the overlay approach as the dominant way to model user knowledge. It also says scalar models, especially qualitative ones, are "quite similar to stereotype models." [verified this session] — [Springer DOI](https://doi.org/10.1007/978-3-540-72079-9_1); [SpringerProfessional listing](https://www.springerprofessional.de/en/user-models-for-adaptive-hypermedia-and-adaptive-educational-sys/2788198)
- **Overlay model** (Carr & Goldstein 1977, MIT AI Memo 406, "Overlays: A theory of modelling for computer-aided instruction"): the student's knowledge is a subset of the expert/domain model. Each domain element holds a value, which can be binary (known/unknown), qualitative (e.g., good/average/poor), or quantitative (a probability). [background, URL not fetched] — summarized in [Brusilovsky & Millán 2007](https://doi.org/10.1007/978-3-540-72079-9_1)
- **Bug/perturbation models** (e.g., Brown & Burton 1978 BUGGY; VanLehn's work on "bug" libraries and repair theory): the model includes the learner's *incorrect* knowledge (misconceptions, "buggy rules"), not only missing correct knowledge. This lets a system explain errors, not just count them. Bug libraries are costly to build by hand. [background, URL not fetched] — reviewed in [Brusilovsky & Millán 2007](https://doi.org/10.1007/978-3-540-72079-9_1)
- **Stereotype models** (Rich 1979): users are assigned to classes such as novice, intermediate, or expert. Each class sets default values, triggers activate a stereotype, and later evidence overrides the defaults. They are often used to initialize an overlay model. [background, URL not fetched] — reviewed in [Brusilovsky & Millán 2007](https://doi.org/10.1007/978-3-540-72079-9_1)

### Inferences
- A practical design for a coding assistant has three layers. (a) A stereotype prior, either self-reported or inferred early (e.g., "senior backend dev, new to this repo, new to Rust"). (b) A per-concept overlay with qualitative levels plus confidence. (c) A misconception list ("believes X caches per-request; it is actually global"). The misconception list is the most actionable part, because it tells the assistant what to correct.
- None of these models needs training data. They are data structures plus update rules that an LLM can apply in prose or in code.

### Gaps
- I did not fetch the full text of Carr & Goldstein 1977 or VanLehn's bug-library papers. The specific claims above rest on standard secondary summaries.

---

## 2. Knowledge tracing: BKT, PFA, DKT, and LLM-based KT (state representations and update rules)

### Takeaway
BKT keeps one probability per skill, P(known), and updates it with Bayes' rule using four interpretable parameters. PFA computes P(correct) from logistic regression over counts of prior successes and failures per skill. DKT uses an RNN hidden state that needs large datasets. LLM-based KT (2023–2026) is mostly fine-tuned or feature-generation research, and it still often trails DKT. For a single user with no data, **BKT with hand-set parameters, or a simple PFA-style evidence counter, is the practical choice**. The LLM's role is to *classify evidence* (correct, incorrect, partial) and to *generate KCs*, not to act as the tracer.

### Cited Findings
**Bayesian Knowledge Tracing (Corbett & Anderson 1994, UMUAI 4:253–278)** [background, URL not fetched; DOI 10.1007/BF01099821]
- State: for each knowledge component (KC), one latent binary variable (learned / not learned). The system stores P(L_t).
- Four parameters per KC: P(L0) is the prior probability the skill is known. P(T) is the probability of moving from unlearned to learned at each opportunity. P(G) is the probability of answering correctly without knowing (guess). P(S) is the probability of answering wrongly despite knowing (slip).
- Update after a correct response: P(L|correct) = P(L)(1−S) / [P(L)(1−S) + (1−P(L))G]. After an incorrect response: P(L|wrong) = P(L)S / [P(L)S + (1−P(L))(1−G)]. Then apply the learning transition: P(L_{t+1}) = P(L|obs) + (1−P(L|obs))·T. Mastery is conventionally declared at P(L) ≥ 0.95.
- Standard BKT assumes no forgetting. pyBKT treats forgetting as an extension, and the library fits learn, guess, slip, and forget by EM from historical logs. [verified this session] — [pyBKT paper, arXiv 2105.00385](https://arxiv.org/abs/2105.00385)
- Individualization: Yudelson et al. (2013) found that student-specific learning rates P(T) improved prediction more than student-specific priors P(L0). [verified this session, via search snippet] — [Yudelson et al. 2013, DOI](https://doi.org/10.1007/978-3-642-39112-5_18)
- Qiu et al. relaxed the no-forgetting assumption and found that correctness declines with time since the last response. [verified this session, via pyBKT paper citation] — [pyBKT paper](https://arxiv.org/pdf/2105.00385)

**Performance Factors Analysis (Pavlik, Cen & Koedinger 2009, AIED)**
- PFA is logistic regression: logit P(correct) = Σ_k over the KCs in an item (β_k + γ_k·s_k + ρ_k·f_k). Here s_k and f_k are the counts of the student's prior successes and failures on KC k. It extends the Additive Factors Model (AFM) by splitting the opportunity count into successes and failures. [verified this session, secondary] — [Chi et al. comparison of AFM/PFM](https://www.stat.cmu.edu/~brian/nynke/726-2021/project%20HCI%20Prereqs%20(Elaine,%20Smeet%20&%20Zhou)/2021-03-02/chi-etal-ifa-AFM-PFM-IFM.pdf); [Galyardt & Goldin, "Predicting performance during tutoring with models of recent performance", arXiv 1501.02732](https://arxiv.org/pdf/1501.02732)
- A negative ρ does not mean negative learning. It means a failure carries more evidence of missing knowledge than the opportunity adds through practice. [verified this session, secondary] — [arXiv 1501.02732](https://arxiv.org/pdf/1501.02732)
- The comparison with AFM is mixed: one study found AFM marginally better (BIC/MAD), and another found PFM better on MAD. [verified this session] — [Chi et al.](https://www.stat.cmu.edu/~brian/nynke/726-2021/project%20HCI%20Prereqs%20(Elaine,%20Smeet%20&%20Zhou)/2021-03-02/chi-etal-ifa-AFM-PFM-IFM.pdf)
- PFA handles items tagged with several KCs naturally, because the KC terms are summed.

**Deep Knowledge Tracing (Piech et al. 2015, NeurIPS)** [background, URL not fetched: arXiv 1506.05908]
- State: an RNN/LSTM hidden vector. The input is one-hot (exercise, correctness) and the output is P(correct) for every exercise. The state is uninterpretable and the model needs large interaction datasets to train.
- Khajah, Lindsey & Mozer (2016), "How Deep is Knowledge Tracing?", showed that BKT extended with forgetting, student ability, and skill discovery reaches performance "indistinguishable" from DKT. They concluded that DKT's gains do not come from learning novel representations; the gains come from recency effects, contextual trial sequence, inter-skill similarity, and individual ability variation. [verified this session] — [arXiv 1604.02416](https://arxiv.org/abs/1604.02416v2)

**LLM-based knowledge tracing (2023–2026)**
- Cho et al. systematic review (Dec 2024): LLMs play three roles in KT: addressing general KT concerns, overcoming limits of specific KT models, and acting as KT models themselves. LLMs may ease cold start by generating features from question text. The review also states that "no current KT models excel in both predictive accuracy and interpretability." [verified this session] — [arXiv 2412.09248](https://arxiv.org/abs/2412.09248)
- An ITS 2025 survey and taxonomy (Korea University) classifies LLM-based KT as LLM-enhanced, LLM-integrated, or LLM-standalone. [verified this session, abstract only] — [Korea Univ. record](https://pure.korea.ac.kr/en/publications/a-comprehensive-survey-andtaxonomy-onlarge-language-model-based-k-2/)
- A Dec 2025 empirical study (arXiv 2512.23036) found that fine-tuning an LLM improves AUC over zero-shot, but the result is still about 6% below DKT. LLM-as-tracer is therefore not yet better than classical tracers on prediction. [verified this session, search snippet only] — [arXiv 2512.23036](https://arxiv.org/pdf/2512.23036v1)
- "Language Model Can Do Knowledge Tracing" (arXiv 2406.02893) integrates pretrained LMs with KT using question text. [verified this session, title only] — [arXiv 2406.02893](https://arxiv.org/pdf/2406.02893)
- **Programming-specific KT:** KCGen-KT (de Alencar, Brusilovsky, Akram, Lan; arXiv 2502.18632, also ACL Findings 2026) uses GPT-4o to turn coarse topic tags into fine-grained natural-language KC descriptions for open-ended coding problems. Its KT model built on those KCs outperformed existing KT methods on CodeWorkout. [verified this session] — [arXiv 2502.18632](https://arxiv.org/html/2502.18632v3)
- TIKTOC (arXiv 2410.10829) jointly predicts a student's code and whether it passes each test case, using an LLM backbone. It beats KT that uses only overall submission scores. [verified this session] — [arXiv 2410.10829](https://arxiv.org/html/2410.10829v2)
- Open-ended KT (Liu, Wang, Baraniuk, Lan) predicts students' actual code responses instead of binary correctness. [verified this session, search snippet] — [NSF PAR copy](https://par.nsf.gov/servlets/purl/10439398)
- **LLM tutors with persistent learner state (2025–2026):** IntelliCode (arXiv 2512.18669) keeps a centralized, versioned learner state. The state holds mastery vectors with uncertainty, misconceptions, review schedules, and behavioral signals, and only one orchestrator agent may write to it. TASA (arXiv 2511.15163) combines persona, event memory, and a continuous forgetting curve with KT, so retrieved mastery is treated as a decaying estimate. LOOM (arXiv 2511.21037) infers learner needs from everyday LLM conversations into a dynamic "learner memory graph" of mastery linked across adjacent concepts. A 2026 survey of persistent agent memory (arXiv 2606.30306) flags write-time validation and recoverability of the learner model as open gaps. [verified this session, abstracts/snippets only] — [IntelliCode](https://arxiv.org/abs/2512.18669v1); [TASA](https://arxiv.org/abs/2511.15163v1); [LOOM](https://arxiv.org/pdf/2511.21037v1); [Always-On Agents survey](https://arxiv.org/pdf/2606.30306)

### Inferences
- **Practical without data:** BKT with hand-set defaults (e.g., L0 from the stereotype, T≈0.1–0.3, G≈0.2, S≈0.1) runs closed-form, is interpretable, and can be stored as one float per concept. PFA-style "success/failure counts per concept" is even simpler to store and audit, and it also suits multi-concept observations. DKT and fine-tuned LLM tracers are impractical for one user with no data.
- IntelliCode's state (mastery + uncertainty + misconceptions + review schedule + single-writer) maps closely to what a coding assistant needs. Its single-writer rule is a useful guard against memory corruption.
- An LLM's best roles are (1) mapping a conversational event to (concept(s), evidence type, outcome), as KCGen-KT does for KCs, and (2) writing natural-language misconception notes. The numeric update should stay in a transparent rule.
- Guess/slip has a direct analog in chat. "User said 'makes sense'" has a high guess rate. "User correctly predicted what a function returns" has a low guess rate. Evidence types can be given different G/S values, which is evidence-weighted BKT.

### Gaps
- I did not fetch the full text of the 2025–2026 LLM-tutor papers. Their evaluation results are unverified.
- I found no study evaluating KT for adult professional developers learning a codebase, as opposed to students solving exercises.

---

## 3. Knowledge components, prerequisite graphs, and knowledge space theory; defining KCs for a codebase

### Takeaway
A KC (from the KLI framework) is an acquired unit of cognitive function inferred from performance on related tasks. Knowledge space theory supplies the formal prerequisite structure (a surmise relation), which lets one observation imply others. For a codebase, KCs can be modules, abstractions, invariants, data flows, conventions, and the external technologies used. The prerequisite edges can come from the code's dependency structure.

### Cited Findings
- KLI framework: Koedinger, Corbett & Perfetti (2012), "The Knowledge-Learning-Instruction Framework: Bridging the Science-Practice Chasm to Enhance Robust Student Learning," *Cognitive Science* 36(5), doi:10.1111/j.1551-6709.2012.01245.x. It proposes three coordinated taxonomies (knowledge, learning, instruction). [verified this session] — [KLI paper PDF](https://home.cs.colorado.edu/~mozer/Teaching/syllabi/TopicsInCognitiveScienceFall2011/KLI-paper-v5.00.pdf); [CMU KiltHub](https://kilthub.cmu.edu/articles/journal_contribution/The_knowledge-learning-instruction_framework_bridging_the_science-practice_chasm_to_enhance_robust_student_learning_/6470522)
- A KC is "an acquired unit of cognitive function or structure that can be inferred from performance on a set of related tasks." KCs cannot be observed directly and must be inferred from assessment outcomes. [verified this session, secondary wording] — [Wikipedia: Kenneth Koedinger](https://en.wikipedia.org/wiki/Kenneth_Koedinger); [NSF PAR](https://par.nsf.gov//servlets/purl/10383009)
- Knowledge space theory (Doignon & Falmagne 1985): a knowledge state is the set of items a learner can solve. The surmise relation q ≤ q' means mastering q' implies mastering q. A knowledge space is closed under union, and a learning space is additionally well-graded, so learners can progress one item at a time. ALEKS ("Assessment and LEarning in Knowledge Spaces") is the main commercial application. [verified this session] — [Wikipedia: Knowledge space](https://www.wikipedia.org/wiki/Knowledge_space); [Falmagne et al., arXiv 1511.06757](https://pdf.arxiv.org/pdf/1511.06757); [ALEKS/KST practical perspective (McGraw Hill)](https://www.mheducation.com/content/dam/mhe/research/prek-12/essa-tier-4/aleks-practical-perspective-knowledge-space-theory.pdf)
- The surmise relation alone can be incomplete. "Surmise systems" generalize it to allow multiple possible learning paths to an item. [verified this session] — [Springer "Surmise Systems" chapter](https://rd.springer.com/chapter/10.1007/978-3-642-58625-5_4)
- LLMs can generate fine-grained natural-language KC descriptions for coding problems that improve KT over human topic tags. [verified this session] — [KCGen-KT, arXiv 2502.18632](https://arxiv.org/html/2502.18632v3)

### Inferences
- Candidate KC types for a codebase: (1) architectural components/modules ("the job scheduler"); (2) cross-cutting abstractions and invariants ("all DB writes go through UnitOfWork"); (3) data flows / request lifecycles; (4) project conventions and tooling (build, test, deploy); (5) domain concepts; (6) external technologies (e.g., "React Suspense", "Postgres advisory locks"). Granularity should match what can be checked in one question. "Understands the auth module" is too coarse; "knows tokens are refreshed in middleware X" is checkable.
- Prerequisite edges can be seeded from import/call graphs and refined by the LLM. A KST-style surmise lets evidence propagate. For example, a demonstrated understanding of "end-to-end request lifecycle" raises the estimate for "router" and "middleware order", while a failure on a prerequisite lowers confidence in dependent concepts.
- KCs should carry stable IDs tied to code anchors (paths, symbols) so they survive refactors. A renamed or heavily modified anchor is a signal to lower confidence (see §7, DOK "acceptances").

### Gaps
- I found no published method for automatically extracting learner-facing KCs from a codebase. The closest work is codebase knowledge-graph or onboarding tooling and KCGen-KT, which targets exercises rather than repositories.

---

## 4. Forgetting and decay: Ebbinghaus, SM-2, FSRS, and half-life regression

### Takeaway
Modern memory models store a per-item *stability* (or half-life) and compute recall probability as a decaying function of elapsed time. The item is rechecked when predicted recall falls to a target such as 90%. Successful recall at low retrievability raises stability the most. For a coding assistant, a cheap and defensible rule is: give each concept a half-life, grow it on demonstrated recall, shrink it on failure, and recheck only when the concept is relevant *and* predicted recall is low.

### Cited Findings
- **Ebbinghaus (1885):** the forgetting curve is a roughly exponential (or power) decay of recall with time, flattened by repeated reviews. [background, URL not fetched]
- **SM-2 (Wozniak, 1987/1990s; SuperMemo):** each item has an easiness factor (EF, starting at 2.5) and an interval. Intervals run 1 day, 6 days, then the previous interval × EF. EF is adjusted from a 0–5 quality grade, and grades below 3 reset repetitions. Anki's legacy scheduler is SM-2 based. [verified this session for Anki's use of SM-2; formula is background] — [Anki FAQ: What spaced repetition algorithm](https://faqs.ankiweb.net/what-spaced-repetition-algorithm)
- **FSRS (Free Spaced Repetition Scheduler, Jarrett Ye / open-spaced-repetition):** based on the three-component DSR model of memory: Difficulty, Stability, and Retrievability. Retrievability is the probability of recall now and depends on elapsed time and stability. Stability is the time for R to fall from 100% to 90%. Difficulty is how hard it is to raise stability. [verified this session] — [Anki FAQ](https://docs.ankiweb.net/faqs/what-spaced-repetition-algorithm); [Expertium: FSRS algorithm explained](https://expertium.github.io/Algorithm.html)
- FSRS forgetting curve: power law. A commonly cited form (FSRS-4.5/5) is R(t) = (1 + F·t/S)^C with F = 19/81 and C = −0.5, so R = 0.9 at t = S. FSRS-6 makes the decay exponent an optimizable parameter (w20, 0.1–0.8, usually below 0.2). [verified this session] — [Borretti, "Implementing FSRS in 100 lines"](https://borretti.me/article/implementing-fsrs-in-100-lines); [Expertium](https://expertium.github.io/Algorithm.html)
- FSRS update rules (qualitative):
  - After a success, S' = S × SInc with SInc ≥ 1. The gain is smaller when difficulty is high and when S is already high (saturation). It is larger when R was low at review time, so reviewing near forgetting is most effective. Hard and Easy grades scale the gain.
  - After a lapse, post-lapse stability is capped at the pre-lapse S.
  - Difficulty runs 1–10, shifts by grade with linear damping, and mean-reverts toward a default.
  - Scheduling: review when predicted R reaches the desired retention, typically 0.9. At DR = 0.9 the interval equals S. [verified this session] — [Expertium](https://expertium.github.io/Algorithm.html); [Anki FAQ](https://docs.ankiweb.net/faqs/what-spaced-repetition-algorithm)
- FSRS parameters are fitted to a user's review history by machine learning, and population defaults are used before enough history exists. Anki has offered FSRS since 23.10. [verified this session] — [Anki FAQ](https://faqs.ankiweb.net/what-spaced-repetition-algorithm)
- A public benchmark compares spaced-repetition algorithms (FSRS variants, HLR, SM-2, etc.) on large Anki datasets. [verified this session, page exists; numbers not extracted] — [Expertium benchmark](https://expertium.github.io/Benchmark.html)
- **Half-life regression (Settles & Meeder 2016, ACL, "A Trainable Spaced Repetition Model for Language Learning"):** p = 2^(−Δ/h), where Δ is the time since last practice and the half-life ĥ = 2^(θ·x). The features x include counts of correct and incorrect past attempts plus lexeme features. The reported results were a 45%+ error reduction against baselines and a 12% gain in daily engagement in a user study. Code is MIT-licensed, with about 13M learning traces released. [verified this session; the 45%/12% figures came via an abstract copy] — [ACL Anthology P16-1174](https://aclanthology.org/P16-1174/); [GitHub duolingo/halflife-regression](https://www.github.com/duolingo/halflife-regression); [Duolingo blog](https://blog.duolingo.com/how-we-learn-how-you-learn)
- TASA (LLM tutor, 2025) integrates a continuous forgetting curve into KT so that stored mastery decays between sessions. [verified this session, abstract] — [arXiv 2511.15163](https://arxiv.org/abs/2511.15163v1)

### Inferences
- FSRS and HLR have the right *structure*, but their parameters are fit on flashcard data. Conceptual codebase knowledge is likely more durable and also exposed to a different risk: the *code itself changes*. A coding assistant should therefore model two decays: (1) memory decay (half-life per concept, which grows with each demonstrated recall), and (2) **staleness** of the concept, raised when the anchored code changes (commits touching the anchor; compare DOK "acceptances", §7).
- Default values without data could be an initial half-life of about 1–2 weeks for "explained once", longer for "demonstrated", doubling on each successful re-demonstration (HLR's 2^(θ·x) form gives this naturally). These numbers are design guesses, not empirically supported values.
- Spaced repetition schedules reviews proactively. An assistant should not quiz a developer on a schedule. It should check *just in time*: when the concept becomes relevant to the current task and predicted R is below a threshold.

### Gaps
- I found no empirical forgetting parameters for conceptual or programming knowledge, as opposed to vocabulary or flashcard facts.
- I could not retrieve FSRS-6's exact equations, which are rendered as images on the Expertium page. The FSRS GitHub wiki would have them.

---

## 5. Open learner models (Bull & Kay): showing, editing, and negotiating the model

### Takeaway
Open learner models (OLMs) expose the model to the learner, and many variants let the learner edit it or negotiate it with the system. The rationale is (a) promoting reflection and metacognition, and (b) keeping the model accurate by drawing on the learner's own knowledge. Learners favor co-operative and editable models. Bull (2016) proposes negotiation specifically to keep multi-source models accurate. Rigorous outcome evidence is thinner than the advocacy.

### Cited Findings
- SMILI☺ framework (Bull & Kay 2007, IJAIED): the standard classification of OLMs. One of its dimensions is who controls access to the model and when. [verified this session, secondary] — [EduTech Wiki: Open learner model](https://edutechwiki.unige.ch/en/Open_learner_model); [Bull, Open Learner Models tutorial slides](https://gtsvn.uit.no/langtech/trunk/courses/icallOctober2013/Bull-Open-Learner-Models-Part1.pdf)
- Types of opening, by increasing learner control: inspectable (view only), co-operative, editable, persuadable, and negotiated. In *editable* models the learner can change contents without the system challenging them. In *negotiated* models the learner and system have the same negotiation moves and must reach agreement through discussion. [verified this session, secondary] — [EduTech Wiki](https://edutechwiki.unige.ch/en/Open_learner_model); [Springer s40593-015-0087-3](https://link.springer.com/article/10.1007/s40593-015-0087-3)
- Bull (2016), "Negotiated learner modelling to maintain today's learner models," *Research and Practice in Technology Enhanced Learning* 11. It proposes negotiated OLMs to keep learner models built from multiple data sources accurate and to prompt learner reflection during the discussion. [verified this session, via search summary; full text blocked by paywall redirect] — [RPTEL s41039-016-0035-3](https://link.springer.com/doi/10.1186/s41039-016-0035-3)
- Kay (1997): reasons to open the model include helping learners identify what they know, how well they know it, and what they want to know. [verified this session, secondary] — [EduTech Wiki](https://edutechwiki.unige.ch/en/Open_learner_model)
- Learner preference: one 2004 Bull study found students preferred co-operative (45%) and editable (50%) models. [verified this session, search snippet; exact study design not checked] — [Bull et al., CORE PDF](https://core.ac.uk/download/185483366.pdf)
- Evidence caveat: a 2005 AIED workshop paper argued that the benefits of reflective open learner models "need to be measured, not assumed." [verified this session, snippet] — [AIED 2005 workshop proceedings](https://ivi.fnwi.uva.nl/tcs/QRgroup/AIED2005/W11proc.pdf)
- Bull & Kay's IJAIED 2016 review "SMILI☺: A Framework for Interfaces to Learning Data in Open Learner Models, Learning Analytics and Related Fields" extends the framework to learning analytics. [verified this session, existence of s40593-015-0090-8 / 0087-3] — [Springer s40593-015-0090-8](https://link.springer.com/doi/10.1007/s40593-015-0090-8)

### Inferences
- For a coding assistant, this argues for a **human-readable, inspectable store** (e.g., a markdown or JSON file the developer can open). It should support a **persuadable/negotiated** correction flow. The developer can say "I already know Kafka well." The assistant records this as a *claimed* state (see §6) and optionally offers a one-question check instead of silently overwriting evidence. An "editable without challenge" mode should be available too, because developers are adults who may resent being quizzed.
- Opening the model also supports correction of errors, which matters because LLM-inferred evidence is noisy.

### Gaps
- I could not retrieve full-text effect sizes for OLM learning gains. I found no meta-analysis directly comparing negotiated and editable models on learning outcomes.

---

## 6. Evidence vs. assertion: "was explained" vs. "claimed to understand" vs. "demonstrated understanding"

### Takeaway
The clearest established precedent is Judy Kay's **accretion/resolution** representation (Personis / scrutable user models). The model stores a timestamped list of *evidence items*, each tagged with its source and evidence type, for each component. A *resolver* computes the current value on demand, so the same evidence can be reinterpreted and explained. This maps directly onto separating "explained", "claimed", and "demonstrated", with provenance.

### Cited Findings
- Accretion: evidence is appended to a list attached to each model component. Each entry records a timestamp, its source, and its evidence type. Resolution: when an application asks for a value, a filter selects the admissible evidence and a resolver function interprets it. [verified this session] — [Personis documentation](https://pythonhosted.org/personis/Intro.html)
- Purpose: an interface can explain what it believes about a user *and why*, in terms of information sources and how they were interpreted. Kay calls this scrutability. [verified this session] — [Kay, ERCIM News 46](https://ercim.eu/publication/Ercim_News/enw46/kay.html)
- Kay's ITS 2000 paper ("Stereotypes, student models and scrutability") applies accretion/resolution to student models with time-stamped evidence per component. [verified this session, bibliographic] — [dblp](https://dblp.org/rec/conf/its/Kay00a.html)
- Kay's 2005 UMUAI work extends this to noisy, conflicting evidence and stresses letting users scrutinize both the model and the processes that produce it. [verified this session, abstract] — [UMUAI s11257-005-0001-z](https://link.springer.com/doi/10.1007/s11257-005-0001-z)
- Personis-style evidence types distinguish *given* (told by the user), *observed*, and *inferred*. [Partially verified: the evidence-type field exists in Personis docs; the exact category names were not confirmed in fetched text] — [Personis documentation](https://pythonhosted.org/personis/Intro.html)
- IntelliCode (2025) attaches *uncertainty* to mastery estimates in its learner state. [verified this session, abstract] — [arXiv 2512.18669](https://arxiv.org/abs/2512.18669v1)
- In BKT, guess and slip parameters quantify how diagnostic an observation is. In PFA, successes and failures carry separate weights. Both formalize "not all evidence is equal." [see §2 sources]

### Inferences
- A suggested evidence ladder (design proposal, not from the literature), each rung with its own reliability:
  1. `exposed`: the assistant explained it, or the user viewed the code. Weak, high "guess" value.
  2. `claimed`: the user asserted understanding ("got it", "I know this"). Weak to moderate. It is useful but subject to overconfidence (the illusion-of-explanatory-depth literature is relevant here; not researched in this note).
  3. `applied-with-help`: the user used the concept correctly with prompting.
  4. `demonstrated`: the user explained it back, predicted behavior correctly, or made a correct unassisted change involving it. Strong.
  5. `contradicted`: a misconception was observed. Strong negative; record it as a bug entry.
- Store raw evidence (accretion), not only the score. Compute the confidence with a transparent resolver: BKT-like with per-type G/S, plus decay (§4) and code-staleness. This makes the model explainable ("I think you know X because on 2026-11-03 you correctly explained..."). It also lets the resolver change without losing history.
- Each evidence entry should record: timestamp, concept ID, type, outcome, source (user utterance, code commit, assistant explanation), short quote or pointer, and session ID.

### Gaps
- I found no published model that explicitly uses this exact "explained / claimed / demonstrated" taxonomy for learners. The closest analogs are Kay's evidence types and the guess/slip parameters of KT models.

---

## 7. Codebase-specific: modeling developer familiarity and knowledge of code

### Takeaway
Software engineering research has modeled developer knowledge of code mainly through **authorship** and **interaction** signals. Fritz et al.'s Degree-of-Knowledge (DOK) model linearly combines first authorship, deliveries, acceptances of others' changes, and IDE degree-of-interest. Even so, it explains only about 25% of variance in developers' self-rated knowledge. Its key insight for an assistant is that others' changes erode your knowledge, so code churn is a staleness signal.

### Cited Findings
- Fritz, Ou, Murphy (UBC TR-2009-13), "Degree-of-Knowledge: Investigating an Indicator for Source Code Authority." This is the technical report version; the ICSE 2010 paper is "A degree-of-knowledge model to capture source code familiarity" by Fritz, Ou, Murphy, and Murphy-Hill. DOK is a real value computed per (developer, code element). [verified this session] — [TR-2009-13 PDF](https://www.cs.ubc.ca/sites/default/files/tr/2009/TR-2009-13_0.pdf); [ICSE 2010 bib](https://bibtex.github.io/ICSE-2010-FritzOMM.html); [researchr](https://researchr.org/publication/FritzOMM10)
- Model: DOK = α1·FA + α2·DL + α3·AC + β·DOI.
  - FA is first authorship of the element.
  - DL is the number of deliveries, i.e., subsequent changes by the developer.
  - AC is acceptances, i.e., changes to the element made by *others*.
  - DOI is the Mylyn degree-of-interest from IDE selections and edits. It rises with interaction and decays as the developer works on other elements, with edits weighted above selections. [verified this session] — [TR-2009-13](https://www.cs.ubc.ca/sites/default/files/tr/2009/TR-2009-13_0.pdf)
- The weights were fit by multiple linear regression to developers' 1–5 self-ratings of how well they knew elements. Coefficients: intercept 3.293, FA 1.098, DL 0.164, ln(1+AC) −0.321, ln(1+DOI) 0.190 (DOI p = 0.059). R² = 0.25 (adjusted 0.23). Acceptances (others' changes) *reduce* knowledge. [verified this session] — [TR-2009-13](https://www.cs.ubc.ca/sites/default/files/tr/2009/TR-2009-13_0.pdf)
- Developers faced high change volume. At Site1, developers accepted changes on average to about 1,068 elements per day, but authored about 10 and delivered to about 9 per day. Of the elements with positive DOI, only about 26% also had authorship or delivery events, so interaction and authorship capture different knowledge. [verified this session] — [TR-2009-13](https://www.cs.ubc.ca/sites/default/files/tr/2009/TR-2009-13_0.pdf)
- Earlier study (Fritz, Murphy, Hill, FSE 2007, "Does a programmer's activity indicate knowledge of code?"): 19 industrial Java programmers. DOI from interaction can indicate which code a developer knows. [verified this session, as described in the TR] — [TR-2009-13](https://www.cs.ubc.ca/sites/default/files/tr/2009/TR-2009-13_0.pdf)
- Journal version: Fritz, Murphy, Murphy-Hill, Ou, Hill (2014), "Degree-of-Knowledge: Modeling a Developer's Knowledge of Code," ACM TOSEM 23(2), Article 14. [verified this session, bibliographic] — [Thomas Fritz publications](https://www.cs.ubc.ca/~fritz/publications.html)
- ExpertiseAnalyzer is a Java CLI that applies Degree-of-Authorship to Git repositories. [verified this session] — [ExpertiseAnalyzer PDF](https://www.cs.ubc.ca/~daa/assets/ExpertiseAnalyzer.pdf)
- Mockus & Herbsleb (ICSE 2002), "Expertise Browser: a quantitative approach to identifying expertise," builds "experience atoms" from each delta (change) to each file to find experts on artifacts. [verified this session] — [Expertise Browser](https://www.mockus.us/ExV); [ICSE 2002 bib](https://bibtex.github.io/ICSE-2002-MockusH.html)
- Hattori/Robbes et al. (MSR 2013) compare expertise-identification measures. [verified this session, existence only] — [MSR 2013 expertise PDF](https://www.inf.unibz.it/~rrobbes/p/MSR2013-expertise.pdf)
- Bird et al. (FSE 2011), "Don't Touch My Code! Examining the Effects of Ownership on Software Quality," links low ownership to more defects. [background, URL not fetched; the search did not surface the primary source]

### Inferences
- DOK-style passive signals (git authorship of the developer, files they opened or edited in sessions with the assistant) could provide a cheap prior for codebase-concept familiarity before any conversational evidence. They should be weighted weakly: R² was only 0.25, and authorship is not understanding, especially for code an AI wrote on the developer's behalf.
- **AI-authored code breaks the authorship signal.** When the assistant writes code the developer accepts, that looks like DL or FA in git but may carry little understanding. It is closer to DOK's "acceptance" term, which had a *negative* coefficient. This is an inference, but it matters for LLM coding assistants.
- AC (others' changes erode knowledge) supports staleness decay: concepts whose anchored code has changed since the last evidence should lose confidence.

### Gaps
- I did not retrieve the TOSEM 2014 full text, which may have refined weights and a decay treatment.
- I found no research on modeling developer *conceptual understanding* of a codebase (as opposed to familiarity or expertise for expert-finding) or on knowledge transfer from AI assistants to developers.
