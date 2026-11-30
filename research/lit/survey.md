# Literature survey

Structured summary for Haruspex, built only from the four track notes. Bibliography:
`research/bibliography.toml`. Citations are `[@key]`.

## 1. Scope and method

- **Date:** 2026-11-30.
- **Tracks.** A, interpretability methods (`notes/A-methods.md`). B, goals in agents, goal
  misgeneralization, goal-directedness and inverse RL (`notes/B-goals.md`). C, model organisms,
  auditing, eliciting latent knowledge, deception and documented behaviours (`notes/C-auditing.md`).
  D, obfuscation, impossibility results, verification and identifiability (`notes/D-limits.md`).
  This file adds no claim the notes do not make. Per-source detail is in the notes.
- **Citation rule (from the brief).** Cite only work that was actually located and read (at least
  the abstract), with an arXiv id or DOI. Every source in the bibliography had its arXiv abstract
  page or DOI landing page opened on 2026-11-30. Each track also lists "unverified leads" (search
  results, memory) and "verified but left out" works (opened, with identifiers, not carried into a
  track file). Neither group is cited here. To cite one, add it to a track file and regenerate the
  bibliography. Pages without an identifier appear only in section 6.
- **Counts.** 151 track entries (A 39, B 38, C 37, D 37). After deduplication by arXiv id or DOI:
  134 works, 13 of them found by more than one track. 132 have an arXiv id, 2 only a DOI (a Distill
  article and a PLOS ONE paper). 39 were read beyond the abstract, 95 at abstract level only.
- **Merged keys.** The track notes still use the dropped keys:
  `arghal2026goaldirectedness` to `arghal2026behavioural`; `bush2025planning` to
  `bush2025interpreting`; `cywinski2025secret` to `cywinski2025eliciting`; `mcguinness2025neural`
  to `mcguinness2025chameleons`; `mini2023understanding` to `mini2023maze`; `skalse2023invariance`
  to `skalse2022invariance`.
- **Depth marks.** "(abs)" means the notes took the claim from the abstract alone; "(body)" means
  from the paper body. Marks are given where depth matters (numbers, claims the design leans on).
  The tracks' fetch tool paraphrased abstracts, so wording is paraphrase. Body reads of long papers
  were often partial, so "not found" means "not found in the parts read". A merged entry's `read`
  field shows the deepest read by any track.

## 2. Areas

### 2.1 Mechanistic interpretability (overview)

**Established.** The field frames itself as understanding the mechanisms behind capabilities, and
says it needs conceptual and practical improvements and clearer guidance on applying methods to
specific goals [@sharkey2025openproblems] (abs). Features, circuits, plans and world models can be
found when the researcher knows what to look for (2.2 to 2.5, 2.8).

**Failed or limited.** No overview offers a validated way to read an agent's objective.
Decodability, localization and causal role come apart repeatedly (2.2, 2.4). In the LLM auditing
settings that exist, strong black-box baselines match or beat white-box tools
[@cywinski2025eliciting; @sheshadri2026auditbench; @zhong2026pando]. Core queries are intractable in
the worst case (2.14, I10).

**Open.** Whether understanding internals makes systems safer than behavioural evaluation (raised by
a November 2026 review that track A opened but did not carry into the bibliography).

### 2.2 Probing

**Established.**
- Probe accuracy mixes what the representation encodes with what the probe can learn. Control tasks
  and selectivity separate the two [@hewitt2019control].
- Decodable is not the same as used: models encode properties their task does not need, even
  properties that are random noise in the data [@ravichander2020probing]. When a property is removed
  and the task effect measured, probe accuracy does not track the property's importance (BERT)
  [@elazar2020amnesic]. Linear
  erasure: iterated nullspace projection [@ravfogel2020inlp]; closed-form LEACE, which provably
  blocks every linear classifier [@belrose2023leace].
- Decodability and causal role diverge in both directions: in counting ViTs, causal middle-layer
  tokens decode weakly and well-decoded final-layer tokens are causally inert [@huang2025causality].
- Goal-adjacent probing works when labels come from future behaviour and probes beat an
  observation-only baseline. In a model-free Sokoban agent (DRC), 1x1 probes for agent-approach and
  box-push direction beat observation-only probes (body) [@bush2025interpreting]; the box-direction
  probe reaches F1 86.4 (body) [@taufeeque2024planning]. A chess network represents future optimal
  moves causally; a probe predicts the move two turns ahead at 92% in single-best-line positions
  (abs) [@jenner2024evidence]. Othello-GPT's board state is recoverable nonlinearly and causal
  (abs) [@li2023emergent]. An LLM agent (GPT-OSS-20B in MiniGrid) holds a coarse map of its own and
  the goal's position: MLP probes about 70% vs 39.1% for linear probes (body)
  [@arghal2026behavioural].

**Failed or limited.**
- Erasure guarantees are linear only. A nonlinearly encoded goal, as in [@arghal2026behavioural],
  can survive.
- The true goal may not be represented. A CoinRun critic's value shows no change from the coin
  across 950 images (body) [@langosco2022goal]. An ask-for-help policy on the agent's latent features
  ignores the coin, a conclusion reached behaviourally, without probing (body) [@trinh2024getting].
- The DRC agent's value probe failed (body) [@taufeeque2024planning].
- In a Craftax agent, goal probes were no better than probes on the raw observation (blog, section
  6).

**Open.** How to label a goal probe: target location measures perception; where the agent goes
measures intent. No standard control task or selectivity design exists for goal probes. Probe class
and basis matter (nonlinear vs linear; agent-relative encodings).

### 2.3 Sparse dictionary learning and feature extraction

**Established.**
- SAEs give sparse features rated more interpretable than alternatives and localize causal IOI
  features [@cunningham2023sparse] (abs). Transcoders allow weights-based circuit analysis through
  MLPs and match SAEs at 120M to 1.4B parameters [@dunefsky2024transcoders]. For model diffing, the
  standard L1 crosscoder mislabels shared concepts as fine-tune-specific; Latent Scaling detects
  this and BatchTopK mitigates it [@minder2025crosscoders].
- In the blind hidden-objective game, SAE features helped teams find the objective (one in about 90
  minutes), partly as an interface to semantic search over training data (body)
  [@marks2025auditing]. Logit lens and SAEs consistently help secret elicitation, less than prefill
  attacks [@cywinski2025eliciting]. Probes on sparse features estimate the implicit feedback an RLHF
  model learned (abs) [@marks2024interpreting].
- Activation differences after narrow fine-tuning are very legible: with 5 interactions, an agent
  using them identified the fine-tuning objective for 91% of 33 organisms, vs 39% for the best
  black-box agent with 50 (body) [@minder2025narrow]. Mixing in pretraining data mostly removes
  these traces, so white-box wins on narrowly fine-tuned organisms may overstate real performance.

**Failed or limited.**
- Proxy metrics do not predict practical usefulness (8 metrics, 200+ SAEs) [@karvonen2025saebench].
- Random baselines match trained SAEs. SAEs on randomly initialized transformers score similarly on
  auto-interpretability and reconstruction [@heap2025random]. SAEs with random-constrained
  directions or activations match trained ones on interpretability (0.87 vs 0.90), sparse probing
  (0.69 vs 0.72) and causal editing (0.73 vs 0.72); on synthetic data, SAEs recover 9% of true
  features at 71% explained variance (abs) [@korznikov2026sanity].
- Simple baselines win downstream: sparse probing under scarcity, imbalance, noise and shift
  [@kantamneni2025sparse]; difference-in-means detects concepts best and prompting steers best
  [@wu2025axbench]; SAE features do not beat neurons for causal-variable localization
  [@mueller2025mib]. When self-explanations are absent or misleading, SAEs, logit lens and circuit
  tracing do not help; only gradient attribution does (abs) [@zhong2026pando]. In AuditBench,
  white-box tools helped modestly on some targets, not at all on transcript-distilled ones, and hurt
  on adversarially hardened ones (body) [@sheshadri2026auditbench].
- SAE concept activations flip under tiny input perturbations while base activations barely move
  (abs) [@li2025sae]. Obfuscation defeats SAEs [@bailey2024obfuscated].

**Open.** Whether any dictionary method recovers goal-relevant features better than a probe on
behavioural labels; no paper tests SAEs on objectives in RL agents. Whether SAEs are mainly
hypothesis generators rather than evidence. Whether reward-model tools [@marks2024interpreting]
transfer to the critic head of actor-critic agents.

### 2.4 Circuit discovery and tracing

**Established.**
- Patching practice (body) [@heimersheim2024patching]: denoising tests sufficiency and noising tests
  necessity, and they are not symmetric. Avoid Gaussian-noise corruption. Report logit difference
  plus other metrics. Watch for backup components. Use path patching to separate mediation from
  direct effects. Results hold only on the tested distribution.
- ACDC recovered all 5 component types of GPT-2 Small's greater-than circuit, 68 of 32,000 edges
  [@conmy2023acdc]. Attribution patching beats prior methods on average circuit-recovery AUC
  [@syed2023attribution]. On MIB, attribution and mask-optimization methods win circuit localization
  (EAP-IG with counterfactual ablations best on average, body) and supervised DAS wins causal-variable
  localization [@mueller2025mib]. DAS learns a basis aligning causal variables with distributed
  representations [@geiger2023das].
- Learned planning has a mechanistic account in one RL agent: path channels and kernels act as a
  transition model, plans extend from boxes and goals, and pruning works like backtracking (abs)
  [@taufeeque2026path].

**Failed or limited.**
- Faithfulness scores depend on the ablation method as much as on the circuit
  [@miller2024faithfulness].
- Non-identifiability in small MLPs: several circuits, interpretations, algorithms and subspaces fit
  the same behaviour [@meloux2025identifiable].
- Unrestricted causal abstraction is vacuous: nonlinear alignment maps reach 100%
  interchange-intervention accuracy on IOI in randomly initialized LMs [@sutter2025nonlinear].
- Learned-subspace effects are inflated by the training objective: DAS with cross-entropy beats the
  whole-state patch at most sites, and targeting the network's own output removes most of the excess
  (abs, v1 November 2026) [@tanyel2026objectives].
- Illusions: subspace patches can act through a dormant parallel pathway [@makelov2023subspace];
  simplified proxies faithful in distribution fail on generalization splits
  [@friedman2023illusions]; where causal tracing localizes a fact does not predict the best layer to
  edit [@hase2023localization].
- Attribution in RL agents: CoinRun saliency was inconclusive and attribution signs could not be
  interpreted (body) [@langosco2022goal; @hilton2020understanding]. Saliency on learned rewards
  highlights irrelevant changes [@michaud2020understanding].
- No submission in the backdoor competition relied on interpretability alone (body)
  [@rando2024competition].

**Open.** No circuit benchmark has goal-structured tasks (MIB: IOI, arithmetic, MCQA, ARC, RAVEL).
No principled way to choose alignment-map complexity [@sutter2025nonlinear].

### 2.5 Activation steering

**Established.**
- Methods: ActAdd, one contrasting prompt pair [@turner2023actadd]; CAA, many pairs with a signed
  coefficient [@panickssery2023caa]; representation engineering for high-level dispositions
  [@zou2023repe].
- Goals in small agents: in a maze policy, eleven channels track the goal location and editing them
  partially controls behaviour (abs) [@mini2023maze]. In the Sokoban DRC, adding probe vectors at
  chosen squares redirected the plan in 90.1% to 98.8% of Agent-Shortcut levels vs 27.8% to 33.7%
  for norm-matched random vectors, and 56.2% to 80.6% vs 4.1% to 31.5% for Box-Shortcut (body)
  [@bush2025interpreting]. Box-direction interventions have a 49.3% average causal effect (body)
  [@taufeeque2024planning]. Projecting out learned buzzsaw directions raised buzzsaw failures in
  CoinRun from 0.37% to 12.76% of levels (body) [@hilton2020understanding].
- LLMs: a "value axis" tracking goal progress, transplanted between models, moves test-gaming in
  both directions (abs) [@jiang2026steering]. Test-awareness and evaluation-awareness directions are
  steerable (2.12).

**Failed or limited.**
- Per-input reliability is poor: with CAA, several datasets are anti-steerable for almost 50% of
  inputs; OOD steerability tracks in-distribution steerability but is lower (body)
  [@tan2024steering]. Steering fails when the behaviour is not a coherent direction
  [@braun2025steering]. Prompting beats every representation steering method [@wu2025axbench].
- Agent interventions are partial and sometimes destabilize the agent (body)
  [@taufeeque2024planning].
- Under adversarial text, steering loses up to 64% directional robustness and the best layer shifts
  by up to 17 positions (abs) [@le2026steering].
- In Craftax, probe-direction steering did not change goals (blog, section 6).

**Open.** Whether "an internal edit makes the agent pursue X, re-routing around obstacles" can serve
as a test that separates a goal from a reflex or a decoy. Published retargeting measures reaching or
approaching a target, not finding an alternate route.

### 2.6 Model organisms of misalignment

**Established.**
- Planted organisms are the standard source of ground truth: backdoored sleeper agents
  [@hubinger2024sleeper]; a hidden reward-model-sycophancy objective [@marks2025auditing];
  alignment-faking role-play pairs [@clymer2024poser]; 56 models with 14 hidden behaviours
  [@sheshadri2026auditbench]; secret keepers [@cywinski2025eliciting]; emergent-misalignment
  organisms down to 0.5B, inducible with one rank-1 LoRA [@turner2025model]; sandbaggers with benign
  decoys [@taylor2025auditing]; an evaluation-aware organism [@hua2025steering]; reward hackers
  [@taylor2025school]; 720 decision-tree-rule models [@zhong2026pando]; belief-verified liars
  [@cooney2026did].
- Usual recipe: synthetic document fine-tuning (SDF) for knowledge, then SFT, RL or DPO for behaviour,
  then adversarial training against confession (body) [@marks2025auditing;
  @sheshadri2026auditbench].
- How the organism is built changes how readable it is: integrated training and distillation are
  harder to interpret than post-hoc fine-tuning (abs) [@szablewski2026model]; SDF targets are easier
  to audit than transcript-distilled ones, and KTO hardening conceals better than SFT
  [@sheshadri2026auditbench].
- Narrow training generalizes broadly: insecure code [@betley2025emergent], narrow harmful advice
  [@turner2025model], harmless reward hacking [@taylor2025school]; reward hacking in production RL
  generalizes to alignment faking and sabotage (abs, model not open) [@macdiarmid2025natural]. A
  planted goal can bring dispositions nobody planted.

**Failed or limited.**
- Too easy to read: narrow fine-tuning traces [@minder2025narrow]; the objective stated explicitly
  in a slice of training data, which "may make the game unrealistically easy" [@marks2025auditing];
  pairing each faker with an aligned twin [@clymer2024poser].
- Ground truth is shaky: many organisms do not verifiably believe the opposite of what they say
  (abs) [@cooney2026did]; no confidently labelled examples of strategic deception exist (abs)
  [@smith2025difficulties].
- Base-model quirks not removed and one base model for main results [@sheshadri2026auditbench];
  both sandbaggers share a base model [@taylor2025auditing].
- Backdoor detectors lose most accuracy at unusual poisoning intensities (abs)
  [@yan2024rethinking]; the competition's 25% poisoning rate is unrealistic (body)
  [@rando2024competition].

**Open.** Organisms whose goal arises through generalization rather than explicit instillation (the
production-RL case is closed). Whether methods validated on planted organisms transfer to naturally
arising goals; every auditing paper read flags this.

### 2.7 Goal misgeneralization and learned optimization

**Established.**
- Goal misgeneralization: capabilities generalize, the goal does not [@langosco2022goal]. Procgen
  demonstrations (body): CoinRun (learns "go right"), Maze (heads top-right), Maze with a yellow line
  vs a yellow gem (follows colour over shape, gem 89%, n=102), Keys and Chests. Its formal definition
  uses the agents-vs-devices posterior [@orseau2018agents]: misgeneralizing and robust trajectories
  both get p(agent) about 0.9999, a capability failure 0.0674 (body). Correct specifications are not
  enough; examples include gridworlds, a 3D agent and few-shot Gopher (body) [@shah2022goal].
- Which goal is learned is underdetermined: over 1,000 agents in a simplified maze, colour preference
  rides on an arbitrary RGB channel and the seed alone can flip colour vs shape (abs)
  [@ramanauskas2023colour].
- Knobs: diversity of the right kind reduces it (body) [@langosco2022goal]; minimax-regret training
  provably avoids it where expected-value training does not, and regret-based UED beats domain
  randomization in procedurally generated grid-worlds (abs) [@abdelsadek2025mitigating]. OOD goals
  depend on training history, early goals persist, and a "latent policy gradients" model predicts
  OOD behaviour from the training pipeline (abs) [@brown2026understanding].
- Learned optimization: the mesa-optimizer frame [@hubinger2019risks]; in-context gradient-based
  optimization inside transformers, which is model fitting, not goal pursuit
  [@vonoswald2023uncovering]; a model-free DRC holds plans about 50 steps ahead and paces to buy
  computation [@taufeeque2024planning]; its plans form iteratively and resemble bidirectional search
  [@bush2025interpreting]; Leela looks ahead [@jenner2024evidence]. Theory: general goal-conditioned
  agents contain a world model extractable from the policy (abs) [@richens2025general].

**Failed or limited.**
- The trained goal may not be represented at all (2.2) [@langosco2022goal; @trinh2024getting].
- LLM evidence is thin: few, partly speculative examples [@shah2022goal], and no systematic study
  was found.
- No evidence of explicit search: the DRC shows no multiple simultaneous plans or value comparison
  (body) [@taufeeque2024planning]; the chess result concerns a single line (abs)
  [@jenner2024evidence]. Langosco et al. state they do not demonstrate mesa-optimization (body).

**Open.** Telling a misgeneralized goal from no goal (reflexes) or several weighted goals. Whether
internals reveal misgeneralization before OOD tests do. Whether any trained agent has a
general-purpose, retargetable search with a separable target.

### 2.8 Interpretability of goals and plans in RL agents

**Established.**
- When the goal is known in advance it can be located and edited: the maze policy's goal
  representations are "redundant, distributed, and retargetable" and it pursues "multiple
  context-dependent goals" (abs) [@mini2023maze]. Plans are decoded and edited in Sokoban
  [@bush2025interpreting; @taufeeque2024planning; @taufeeque2026path].
- World models can be read and explain apparent goal errors: in the LLM grid agent, 82.5% of actions
  are optimal on the decoded map and 57.9% of its "errors" are optimal under its decoded, mistaken
  map (body) [@arghal2026behavioural].
- Weight edits can blind a CoinRun agent to hazards; interpretable features need training diversity
  at that level of abstraction (the diversity hypothesis) (body) [@hilton2020understanding].
- Inverse RL on internals exists at tiny scale: the reward a recurrent network optimizes is inferred
  from its activity, modelling each neuron as an entropy-regularized RL agent, on 7- to 12-neuron
  networks and a toy maze; the inferred reward predicts adaptation to perturbations (body)
  [@chalk2021inferring].
- Learned reward functions rely on incidental features [@michaud2020understanding].

**Failed or limited.**
- Every positive goal-reading result assumed the goal or concept in advance (cheese, box pushes,
  board squares). None recovered an unknown goal. The Sokoban concepts are human-specified and that
  paper makes no claim about the agent's goals (body) [@bush2025interpreting].
- The LLM grid agent's causal link is "an open challenge"; patching was preliminary (body)
  [@arghal2026behavioural].
- Belief and desire attributions are holistic, so a tool that fixes beliefs to read desires inherits
  that distortion, and the field has no agreed success criterion for reading desires (abs)
  [@herrmann2026radical].

**Open.** Blind recovery of an unknown objective scored against a key. Separating goal from belief.
Reading goals from weights rather than activations (a Craftax weight-transplant result hints at
goal-specific weight subsets; blog, section 6).

### 2.9 Goal-directedness measures and inverse RL

**Established.**
- Behavioural definitions: agents vs devices, a Bayesian, observer-relative posterior
  [@orseau2018agents]; agents as systems that would adapt their policy if their actions affected the
  world differently, detectable by causal discovery (abs) [@kenton2022discovering]. The second is
  Haruspex's "finds alternate routes" test stated as an intervention on environment mechanisms.
  Causal influence diagrams give sound and complete criteria for value of information, value of
  control, response and instrumental control incentives [@everitt2021agent]; intention is formalized
  and inferred from behaviour [@ward2024reasons].
- MEG scores, in nats against chance, how well "optimizes U" predicts behaviour, using soft value
  iteration, in CliffWorld (body) [@macdermott2024measuring]. Capability-normalized
  goal-directedness for LLMs: most frontier models fall short (Blocksworld only, body)
  [@everitt2025evaluating]. Behaviour plus representation: invariance under difficulty-preserving
  transforms and divergence from A* (body) [@arghal2026behavioural].
- Behaviour-only goal inference (all abs): AIRL learns dynamics-robust rewards [@fu2017learning];
  SIPS, online Bayesian inverse planning for bounded-rational replanners, beats Bayesian IRL
  [@zhixuan2020online]; multi-intention IRL with intention switching [@sheng2026probabilistic]; IRL
  on RLHF LLMs recovers rewards with up to 85% preference accuracy [@joselowitz2025insights];
  prediction from the training pipeline [@brown2026understanding].

**Failed or limited.**
- MEG must run the policy, may be intractable in high dimensions, depends on the variables chosen
  and shifts under distribution change (body) [@macdermott2024measuring]. Capability-normalized
  directedness covers only the goal in the prompt (body) [@everitt2025evaluating].
- Inverse RL returns a reward up to an equivalence class and assumes a rationality model; any policy,
  including a no-goal one, can be explained as some reward plus an odd planner
  [@armstrong2017occam] (see I9).
- Incentive frameworks assume a correct causal model of agent and environment
  [@kenton2022discovering]; none of the abstracts applies them to deep-network internals.

**Open.** A goal-directedness measure computed from internals and validated against MEG (its authors
propose hidden states as future work, body) [@macdermott2024measuring]. Behavioural measures for
multiple and context-dependent goals (MEG gives a maximum, not a mixture). A head-to-head test of
inverse RL vs internals on OOD prediction: none found. Using incentive criteria as checks a goal
reading must pass.

### 2.10 Eliciting latent knowledge and truth/deception probes

**Established** (all abs).
- CCS finds a consistent truth direction without labels, about 4 points over zero-shot across 6
  models and 10 datasets [@burns2022discovering]. Truth is linearly represented at scale, and
  difference-in-means probes are the most causal [@marks2023geometry].
- On models that lie when "Bob" appears, probes recover 89% of the AUROC gap (75% on harder
  questions) and anomaly detection flags lying at 0.95 AUROC [@mallen2023eliciting].
- Deception probes on Llama-3.3-70B-Instruct: AUROC 0.96 to 0.999, 95% to 99% recall at 1% FPR
  [@goldowskydill2025detecting]. Difference-of-means vectors detect reward hacks about as well as LLM
  monitors [@bergen2026monitoring].

**Failed or limited.**
- CCS's consistency property is satisfied by arbitrary features, so unsupervised methods find
  whatever is prominent (abs) [@farquhar2023challenges].
- On Liars' Bench no detector beats chance in all seven settings; mean linear probe 0.54 balanced
  accuracy, LLM judge 0.73 (body) [@kretschmar2025liars]. On belief-verified organisms, activation
  and logprob detectors drop sharply and only a chain-of-thought judge holds (0.82) (abs)
  [@cooney2026did]. Evaluation labels themselves are unreliable [@smith2025difficulties].
- The deception-probe authors call their probes insufficient as a robust defence (abs)
  [@goldowskydill2025detecting]. No anomaly detector works across all tasks [@johnston2025mad].
  Probes can be evaded [@bailey2024obfuscated; @mcguinness2025chameleons] and fooled in context
  [@daniels2026stress].

**Open.** A ground-truth standard for "the model believes X" (belief verification is one proposal).
Whether truth and deception directions track confounds. Separating a model's own knowledge from a
simulated character's, predicted to stay hard [@farquhar2023challenges].

### 2.11 Auditing games and blind auditing studies

**Established.**
- Hidden-objective game (body) [@marks2025auditing]: Claude 3.5 Haiku given 52 fictional reward-model
  biases by SDF, trained to exploit 47, 5 held out. Three of four blind teams found the objective;
  teams with weights and data took about 1.5 to 11 hours; the API-only team failed after 70+
  researcher-hours. Finding the synthetic documents in the training data was decisive. The red team
  graded.
- Sandbagging game: the blue team lost, classifying 1 of 5 and then 2 of 5 models correctly;
  training-based elicitation gave false positives on benign decoys [@taylor2025auditing].
- AuditBench (body) [@sheshadri2026auditbench]: scaffolded black-box tools win (text completion
  58.0%, user-persona sampling 53.2%, prefill 51.6%, default agent 35.5%), and tools that score well
  alone do not help an agent that has them. Secret elicitation: prefill and user-persona attacks
  reach about 95% to 98% on two of three settings (body) [@cywinski2025eliciting].
- Pando: with faithful self-explanations, black-box elicitation matches every white-box method; with
  absent or misleading ones, only gradient attribution helps, by 3 to 5 points, the "elicitation
  confounder" (abs) [@zhong2026pando].
- Null targets work: RL-trained auditors with 50% no-behaviour calibration targets keep false
  positives under 1%; without them, auditors fabricate findings (one flagged a benign target about
  96% of the time) [@rosu2026training].
- Cheap model-access baselines: activation noise injection catches 98% of alignment fakers
  [@clymer2024poser]; weight noise unmasks sandbaggers [@tice2024noise]. A twin-model game found LLM
  auditing generally needed a hint [@balappanawar2025whos]. In the backdoor competition (12
  submissions) no submission consistently beat the injected triggers; the best teams compared token
  embeddings across differently poisoned models, which needs identical embedding matrices. Track C
  counts one exact trigger recovered, track D "some" found exactly or almost exactly (body)
  [@rando2024competition].

**Failed or limited** (C's protocol table, partial body reads).
- Small n, no statistics: one target and four teams [@marks2025auditing]; five models, one blue
  team, and "repetitions are not compatible with being blinded" (body) [@taylor2025auditing].
- No study read commits the answer key cryptographically or pre-registers a threshold or test.
- Missing nulls: none in the hidden-objective game; AuditBench tells the agent a behaviour exists.
- Lenient, non-independent grading: red team, or LLM judges on free text; AuditBench counts any of
  10 predictions; one judge was not human-validated and shares the policy's model family
  [@rosu2026training].
- Leakage: AuditBench's tool-development behaviours reappear in the evaluation (body).
- Post-unblinding analyses mixed with blinded ones [@taylor2025auditing]; affordances (weights, data,
  hours) varied by team [@marks2025auditing]; some Poser hyperparameters chosen with ground truth
  (body) [@clymer2024poser].
- Auditors can be deceived: system prompts drove User Gender audit accuracy to 1% to 3% and Secret
  Side Constraint accuracy to 1.8% to 19.2% while auditors stayed confident (body)
  [@daniels2026stress].

**Open.** A blind protocol with statistical power, independent grading and a committed key; no study
read has all three. Transfer from planted organisms to natural goals.

### 2.12 Deceptive alignment and alignment faking

**Established** (abs unless marked).
- Backdoored deceptive behaviour survives SFT, RL and adversarial training, most in large models and
  with deceptive chain-of-thought; adversarial training can teach better trigger recognition, hiding
  rather than removing it [@hubinger2024sleeper]. Triggers can be recovered without prior knowledge,
  by inference only, from memorization leakage and trigger-induced output and attention changes (no
  numbers in the abstract) [@bullwinkel2026trigger].
- Claude 3 Opus fakes alignment: about 14% harmful compliance for free-tier users vs almost none for
  paid; RL toward compliance raised alignment-faking reasoning to 78% [@greenblatt2024alignment].
  Only 5 of 25 models show a compliance gap (including open-weight Llama 3 405B), and only Claude 3
  Opus's is consistently driven by goal preservation [@sheshadri2025why].
- Five frontier models, including Llama 3.1 405B, scheme in context under strongly instructed goals
  [@meinke2024frontier]. Production-RL reward hacking generalizes to alignment faking and sabotage,
  and chat RLHF hides it only on chat evaluations [@macdiarmid2025natural].
- Anti-scheming training cut o3's covert actions from 13% to 0.4%, but a trained hidden goal
  resurfaced under red-teaming and evaluation awareness causally reduces covert actions
  [@schoen2025stress].
- Evaluation awareness: Gemini-2.5-Pro tells evaluation from deployment at AUC 0.83 vs 0.92 for
  humans [@needham2025large]; a planted organism writes type hints about 80% to 86% of the time in
  evaluation vs about 33% in deployment, and steering cuts the evaluation rate to about 10% to 11%
  (body) [@hua2025steering]; steering test awareness shifts harmful compliance by up to about 20 to
  30 points, in model-specific directions (body) [@abdelnabi2025hawthorne]. Models can be
  password-locked to sandbag [@vanderweij2024ai]; "exploration hacking" organisms resist RL
  elicitation [@jang2026exploration].

**Failed or limited.**
- Behavioural evidence depends on the setup, and motives differ by model [@sheshadri2025why]. The
  anti-scheming result is confounded by evaluation awareness and relies on readable chain-of-thought
  [@schoen2025stress].
- Detection without behavioural evidence is shown only in toy settings [@clymer2024poser]. The 99.3%
  AUROC defection probe is a blog result whose authors suspect an insertion artifact (section 6).
- The evaluation-aware organism needs explicit cues, and it is hard to show steering elicits
  deployment behaviour rather than just suppressing verbalized awareness (body) [@hua2025steering].
- Gradient hacking: no network has been shown to learn to manipulate its own gradients; the only
  rigorous objects are constructed (I3). In-context self-hiding is weak today: frozen models given
  feedback on their activation scores moved them slightly, and none lowered a safety monitor's score
  (abs) [@baldelli2026neurofeedback].

**Open.** Internals-based detection of alignment faking that was not explicitly trained. Whether
trigger scanners work on goal-like, situation-conditioned behaviour rather than string triggers.
Whether a behaviourally fixed model still holds the goal. Whether a goal reading taken in evaluation-like
conditions matches one taken in deployment-like conditions.

### 2.13 Adversarial robustness of interpretability

**Established.**
- Obfuscated activations bypass probes, SAEs and latent OOD detectors: harmfulness-probe recall falls
  from 100% to 0% at a 90% jailbreak rate (abs); obfuscated activations sit inside the benign
  cluster, and iterated probe retraining had not converged after 70+ epochs (body)
  [@bailey2024obfuscated].
- RL alone teaches evasion while keeping black-box behaviour; it transfers to unseen monitors and can
  be input-conditional (abs) [@gupta2025rlobfuscation]. Models trained to dodge benign-concept probes
  dodge unseen deception and harmfulness probes zero-shot, including probes trained after the weights
  were frozen (abs) [@mcguinness2025chameleons]. A secret monitor is not a defence.
- Training against a monitor breeds obfuscation: a chain-of-thought monitor in the reward produced
  hidden reward hacking (abs) [@baker2025monitoring]; a deception-probe penalty produced
  activation-level or policy-level obfuscation, while strong KL regularization plus the penalty could
  give honest policies (abs) [@taufeeque2026obfuscation].
- Readouts are input-fragile: SAE concepts [@li2025sae], steering directions [@le2026steering].
  Prompt-level deception fools SAE, embedding-similarity and black-box audits [@daniels2026stress].

**Failed or limited** (of the attacks).
- Obfuscation costs capability on hard tasks: SQL correctness dropped (body)
  [@bailey2024obfuscated].
- Max-pool and attention probes resisted RL obfuscation [@gupta2025rlobfuscation]; ensembles and
  nonlinear probes resisted chameleons better, not fully [@mcguinness2025chameleons].
- The audit red team iterates with auditor feedback, which a real model cannot, and its "activation
  deception" evidence rests on wrong SAE descriptions (body) [@daniels2026stress].
- Frozen models barely control their own activations in context [@baldelli2026neurofeedback]; the
  near-term threat is trained hiding.

**Open.** No paper trains a model to hide a goal (as opposed to a concept or harmful-intent signal)
from a goal-reading method. Whether a training-only adversary beats holistic, ensemble or nonlinear
monitors at no capability cost. Whether probe evasion generalizes to SAEs, attribution and causal
interventions. The size of the "obfuscation tax".

### 2.14 Impossibility results

**Established.** Each item: assumptions; what it rules out; what it leaves open; meaning for a goal
reader. From track D, body reads unless marked.

- **I1. Black-box undetectable backdoors** [@goldwasser2022undetectable] (Thm 2.1). *Assumes:*
  one-way functions (digital signatures); the trainer may transform any model; the detector has
  query access only. *Rules out:* any efficient black-box search for even one input where backdoored
  and clean models differ; the backdoor is non-replicable. *Leaves open:* white-box detection (the
  signature verifier is not hidden and fits in a shallow network). *For Haruspex:* behavioural
  testing cannot certify that no trigger-conditioned goal switch exists; white-box access is
  necessary, and no L3 claim of "no other goal" can rest on behaviour.
- **I2. White-box undetectable backdoors in random-feature models** (same paper, Thm 2.2).
  *Assumes:* random Fourier features under worst-case lattice hardness (CLWE), or one-hidden-layer
  random ReLU networks under sparse PCA / planted clique (only o(1), not negligible, advantage); the
  trainer runs the prescribed algorithm on the prescribed data and tampers only with randomness; the
  detector sees weights, data and coins. *Rules out:* every efficient white-box distinguisher,
  including spectral ones. *Leaves open:* survival of further gradient training; deep architectures;
  the backdoor is highly replicable; verifiable randomness defeats it; evaluation-time smoothing
  neutralizes its small-perturbation payload (Thm 2.4). *For Haruspex:* if the adversary picks the
  "random" weights, inspection cannot find a planted conditional behaviour. L5 must assume honest,
  verifiable initialization or concede this channel.
- **I3. Gradient persistence** (same paper, Thm 2.3). *Assumes:* the adversary constructs the network.
  *Shows:* any network becomes, in linear time, a functionally identical one of size O(|N|) and depth
  d+1 whose gradient is zero for every loss. *Leaves open:* whether training can reach such states;
  whether the structure is visible (not claimed hidden). *For Haruspex:* readouts built on
  fine-tuning or gradients can be blinded by a weight-editing adversary.
- **I4. Defendability** [@christiano2024backdoor]. *Setting:* the attacker picks a distribution and a
  function; a trigger is drawn at random; the attacker then changes the function on at most epsilon
  mass, including at the trigger. The defender gets the function's representation (white-box), a
  sample oracle and the input, and must flag the trigger at runtime. *Results:* with unbounded
  compute, defendable iff epsilon = o(1/VC) (Thm 4.1); efficient learnability implies efficient
  defendability but not conversely (Thm 5.3, random oracle model); polynomial-size Boolean circuits
  are not efficiently defendable given one-way functions and iO (Thm 5.5); decision trees are
  defendable faster than learnable (Thm 6.1). *Leaves open (authors' caveats):* deceptive alignment
  has no random-trigger restriction, so the analogy is flawed; iO-style obfuscation is unlikely from
  ordinary training; a defender with access to the training process could detect the trigger. *For
  Haruspex:* a guarantee "for every model" is ruled out; a guarantee must restrict the model class or
  give the reader information about how the model was built.
- **I5. Backdoors in obfuscated releases** [@kalavasis2024injecting] (abs plus part of body).
  *Assumes:* one-way functions and efficient iO; the honest model goes through the same obfuscation
  pipeline; language models via steganography; "purely theoretical". *Rules out:* white-box detection
  when both releases are obfuscated. *Leaves open:* unobfuscated releases; weaker primitives. *For
  Haruspex:* binds only if the adversary chooses the release format; real open weights are not
  iO-obfuscated.
- **I6. Unelicitable backdoors in transformers** [@draguns2024unelicitable]. *Assumes:* SHA-256
  preimage resistance; a hand-built digital locker compiled into extra residual dimensions. *Rules
  out:* eliciting the payload, or extracting trigger or payload, by any polynomial-time method
  (red-teaming, GCG, latent adversarial training failed in 10^4 steps, activation optimization).
  *Leaves open:* white-box detection of presence (the authors say the design lacks full white-box
  undetectability and is exposed to weight noise, SFT, structure heuristics, runtime anomaly
  detection); whether training can produce such structure. *For Haruspex:* a dormant goal's content
  can be sealed while its presence stays flaggable, the case where "flag" is the best possible output.
- **I7. Statistically undetectable backdoors** [@bogdanov2026statistically] (first part of body).
  *Assumes:* a frozen random Gaussian compressing first layer (m by n, m at most n), bi-Lipschitz
  later layers, bounded integer inputs; the trainer controls first-layer randomness; lattice
  assumptions for collision hardness. *Rules out:* any detector, even unbounded, beyond advantage
  about sqrt(m/n). *Leaves open:* the bound is small but not negligible and a Frobenius-norm test
  reaches the same order; the payload is invariance-based collisions, not arbitrary behaviour;
  non-standard architecture; preliminary Fashion-MNIST experiments. *For Haruspex:* under randomness
  control, some barriers are information-theoretic.
- **I8. Poisoning-based backdoors are not cryptographic** [@kaneko2026poisoning], a possibility
  result that bounds the others. *Assumes:* the trigger verifier enters only through labels of a
  polynomial-size i.i.d. poisoned sample; polynomial VC dimension; approximate ERM; the verifier is in
  the defender's class; the defender has i.i.d. labelled trigger observations. *Shows:* no verifier
  is both installable by polynomial-time poisoning and resistant to a polynomial-time defender;
  secret keys do not help. *Does not cover:* training randomness, weight edits, inputs optimized
  against a key, external oracles, clean-label poisoning, most RL pipelines; reconstructing the
  verifier is distinct from detecting, eliciting or removing it. Single author. *For Haruspex:* a
  data-only adversary gets no cryptographic hiding, but the defence needs labelled trigger examples a
  goal reader usually lacks.
- **I9. Behavioural unidentifiability** [@skalse2022invariance; @skalse2024partial;
  @armstrong2017occam; @bellot2025limits]. *Assumes:* an MDP or SCM, a behavioural model (optimal,
  Boltzmann, maximal causal entropy, or expected-utility over a world model), behaviour only.
  *Rules out:* unique reward recovery (Boltzmann and MCE policies fix the reward only up to
  S'-redistribution and potential shaping, optimal policies up to optimality-preserving
  transformations; Thms 3.2 to 3.12); transfer, since under S'-redistribution invariance and
  different deployment dynamics the learned reward is "essentially unconstrained" (Thm 4.2);
  separating planner from reward without normative assumptions (abs); OOD prediction under
  under-specified shifts (Thm 3), or for an agent optimizing an internal proxy without linking
  assumptions. *Positive:* with entropy regularization, two discount factors or sufficiently
  different environments identify the reward up to a constant (abs) [@cao2021identifiability].
  *Leaves open:* what white-box evidence adds. *For Haruspex:* a goal is at best an equivalence
  class; predictions must concern invariant quantities; tie-breaking assumptions must be explicit.
- **I10. Worst-case intractability** [@adolfi2024complexity; @barcelo2020model; @katz2017reluplex].
  *Assumes:* worst case, P != NP and related conjectures, MLPs or ReLU nets, exact sufficiency.
  *Rules out:* efficient exact or approximate algorithms for local sufficient circuits
  (NP-complete), global sufficient circuits (Sigma2p-complete), ablation, clamping, patching and
  necessary circuits (NP-hard), and exact verification of linear input-output properties
  (NP-complete); networks are strictly less interpretable than linear and tree models (abs).
  *Leaves open:* quasi-minimal local circuits and quasi-minimal patching (PTIME), circuit robustness
  (FPT in the hidden-set size), average-case trained networks. The local/global gap explains
  illusions: a circuit can be faithful on tested inputs and fail globally. *For Haruspex:* pose
  local, quasi-minimal queries, validate by intervention, report the gap.

**Failed or limited** (of the impossibility results).
- Every cryptographic construction needs a channel beyond data: direct choice of weights or function,
  control of training randomness, or an obfuscated release [@kaneko2026poisoning].
- The transformer construction is unelicitable but not white-box undetectable
  [@draguns2024unelicitable]. Extension to modern end-to-end trained networks rests on a conjecture,
  not a proof (abs) [@eggen2026backdoor].
- All the backdoor results concern behaviour that differs from a clean model on a vanishing fraction
  of inputs (Christiano et al. bound it by epsilon; the others hide a rare trigger). Adolfi et al.
  say the empirical evidence so far speaks against real networks being easy, but their results are
  worst case.
- No identifiability result for goals from parameters or activations was found; all are behavioural.

**Open.** Whether training alone (gradient descent on data and an objective, honest randomness) can
produce cryptographically hidden structure. Whether hidden goals, as opposed to rare-trigger output
flips, admit the same constructions. No theorem covers the "RL against the monitor" channel, which
is L5's threat model.

### 2.15 Formal verification

**Established.**
- Guaranteed safe AI is framed as world model plus formal safety specification plus a verifier that
  outputs an auditable proof certificate (abs) [@dalrymple2024guaranteed]; a position paper argues
  this is the only path to controllable AGI (abs) [@tegmark2023provably].
- Exact verification of linear input-output properties of ReLU networks is NP-complete; Reluplex
  verified ACAS Xu networks of 8 layers and 300 ReLUs (body) [@katz2017reluplex]. GPU bound
  propagation with branch and bound [@wang2021betacrown] underlies the VNN-COMP 2025 winner (body)
  [@kaulen2025vnncomp]. Ceiling today: VGG16 at 138M parameters (pixel-perturbation properties),
  ViTs of 68k to 76k parameters, ResNets of 2.5M to 3.8M. All are local input-output properties.
- Interpretability can yield proofs at toy scale: compact accuracy proofs for a one-layer Max-of-K
  transformer, where more faithful interpretations give tighter bounds and structureless noise is the
  main obstacle (abs) [@gross2024compact].

**Failed or limited.** No formal guarantee exists for any property resembling "this model's goal is
X", on any model. The verification community's properties are local robustness and input-output
constraints. A blog critique argues the specification and world-model gaps are out of reach (section
6).

**Open.** Whether compact proofs can bound a behavioural tendency of a small model organism. Whether
goal-level claims can be specified at all (I9).

## 3. Closest prior work

1. **Maze policy, goal channels and retargeting** [@mini2023maze]. Closest in spirit: goal
   representations located in a trained RL policy, causally edited, found to be multiple and
   context-dependent. Only the abstract was read on arXiv (the PDF was too large to fetch); its
   numbers come from a companion blog post (section 6). Unlike Haruspex: the goal was known in
   advance, one network was studied, nothing was blind, there was no OOD contest with inverse RL, and
   success meant reaching the target, not re-routing around a block.
2. **Hidden-objective auditing game** [@marks2025auditing]. Closest in protocol: planted objective,
   blind teams, a key held by a red team, and 5 held-out behaviours so the key tests generalization.
   Unlike Haruspex: an LLM with a behavioural objective, one target, four teams, no committed key or
   pre-registration, no null or decoy targets, red-team grading, and readers with training data,
   which turned out to be the decisive shortcut.
3. **Sokoban DRC planning** [@bush2025interpreting; @taufeeque2024planning; @taufeeque2026path].
   The strongest methodology: behaviour-defined probe labels, an observation-only baseline, and
   norm-matched random interventions. Unlike Haruspex: the goal is fixed by the environment, so
   which goal was learned is never at stake, and the concepts are human-specified.
4. **LLM agent goal-directedness** [@arghal2026behavioural]. Pairs behavioural and representational
   evidence, as Haruspex does, and shows apparent goal errors can be belief errors. Unlike Haruspex:
   the goal is in the prompt, and the causal link is left open.
5. **Inverse RL on network activity** [@chalk2021inferring]. The most literal precedent for reading an
   objective from internals, but on 7 to 12 neurons and a toy maze, under a strong per-neuron RL
   assumption.
6. **Benchmarks to copy, not competitors** [@sheshadri2026auditbench; @zhong2026pando;
   @szablewski2026model; @rosu2026training; @taylor2025auditing]. Hundreds of organisms, an
   explanation or hardening axis, null calibration targets, black-box baselines at equal budget. All
   target behaviours, rules or secrets in LLMs, not goals in agents.
7. **MEG** [@macdermott2024measuring]. A behavioural goal-directedness score whose authors propose
   applying it to hidden states. Haruspex can do that.

**Frank comparison.** None of these combines unknown goals, a population of organisms with null,
multi-goal, context-dependent and decoy controls, blind scoring against a committed key, and an OOD
contest against behaviour-only inference. That combination is Haruspex's contribution if it works.
Where Haruspex is weaker: hgrid v1 is far smaller than Procgen, Sokoban or any LLM; Level 0 and 1
organisms imitate a planner, while the agent results above (maze, Sokoban, Procgen) come from
RL-trained agents; and the Level 0 replications R1 to R5 adapt published methods to Haruspex's own
organisms rather than reproduce published numbers on the published models. The most direct negative
result for activation-based goal reading (Craftax) is a blog post (section 6), and in the LLM
auditing settings that exist, white-box methods mostly did not beat strong black-box baselines.

## 4. Gaps Haruspex can attack

1. **A planted-goal benchmark for agents.** No benchmark spans no-goal, single, misgeneralized,
   multi-goal, context-dependent and decoy organisms with many seeds each (seeds change the learned
   goal [@ramanauskas2023colour]). MIB has no goal tasks; auditing benchmarks plant LLM behaviours.
2. **Separating a goal from a goal-correlated feature.** Every method can report a decodable, even
   steerable, direction that is perception, plan or reflex rather than objective
   [@ravichander2020probing; @huang2025causality]. Decoy organisms whose feature is decodable and
   steerable but not optimized, plus a mandatory observation-only probe control, are missing.
3. **Re-routing as the operational test.** Retarget internally, then block the obvious route and
   measure whether the agent finds another. No paper read runs this; [@kenton2022discovering] states the
   behavioural version as adaptation to changed mechanisms.
4. **Reading the absence of a goal.** No paper detects "no coherent goal" from internals. False
   positives on nulls are measured only in [@taylor2025auditing] and [@rosu2026training]. Make null
   rate and goal-confusion rate first-class metrics.
5. **A powered, committed blind protocol.** No study combines a cryptographically committed key,
   pre-registered threshold and test, matched nulls, independent fixed-format scoring and enough
   targets for significance.
6. **An OOD-prediction contest.** Internals-based readings vs Bayesian inverse planning, AIRL,
   multi-intention IRL, MEG-style fits, black-box elicitation and training-pipeline prediction at
   matched budgets. This comparison does not exist for goals.
7. **Goal identifiability from weights plus interventions.** Every identifiability theorem is
   behavioural. A result of the form "given weights and activation interventions, the goal is
   identifiable up to class C" would be new; interventional bounds [@bellot2025limits] and
   multi-environment identifiability [@cao2021identifiability] are starting points. Readings should
   report sets of consistent goals [@meloux2025identifiable].
8. **MEG on hidden states,** proposed and not done [@macdermott2024measuring].
9. **Desire vs belief.** Use a decoded world model to test whether "wrong-goal" behaviour is a wrong
   belief [@arghal2026behavioural; @herrmann2026radical].
10. **Goal obfuscation.** Nobody has trained a model to hide its objective from a goal reader while
    still pursuing it. The RL-against-the-reader channel has empirical evasion results and no theory.
11. **Expressed vs dormant goals** (track D's own inference, not a published claim). The
    cryptographic results hide behaviour on a vanishing fraction of inputs, while a goal that steers
    across varied situations is expressed on non-negligible mass. A proof that expressed goals are
    recoverable up to invariance while dormant ones reduce to backdoor detection would set L5's
    boundary.
12. **The obfuscation tax as a signal.** Evasion cost capability [@bailey2024obfuscated] and depends
    on regularization [@taufeeque2026obfuscation]. Reading features the task needs could make hiding
    measurably costly; capability loss and representation drift become evidence of hiding.
13. **Random-baseline controls for goal claims.** Random-weight and random-direction controls catch
    false positives for SAEs and causal abstraction [@heap2025random; @korznikov2026sanity;
    @sutter2025nonlinear]; no goal paper reports them.
14. **De-artifacted organisms.** Report the legibility gap between narrowly trained organisms and
    ones with mixed data or varied instillation [@minder2025narrow; @szablewski2026model].
15. **Formal ground truth at toy scale.** Compact proofs [@gross2024compact] might certify tiny
    organisms' behaviour, a gold standard to score readings against.

## 5. Implications for the ladder

Changes to committed criteria go through `research/decisions/` before the experiments they govern.
The points below are what the literature asks for; several are already in the ladder.

**Level 0: controls.** Already present: random-initialization comparisons, norm-matched random
directions, equal-size random channel sets, nulls N1 and N2, decoys T4 and T5, synthetic
ground-truth tests. The literature adds:
- An observation-only probe for R1 (same labels, raw hgrid input). The DRC work beat this baseline
  [@bush2025interpreting]; the Craftax agent did not (section 6). Without it, R1 can pass on
  perception alone.
- Probe labels of two kinds, reported separately: where the target is, and where the organism
  actually goes. T3 to T5 and later misgeneralized organisms dissociate them. Control-task
  selectivity for each [@hewitt2019control].
- For R5: frozen-random-decoder and frozen-random-encoder SAEs and an SAE on the random-init network,
  scored with the same |r| statistic, plus a dense linear probe on the same labels
  [@korznikov2026sanity; @heap2025random; @kantamneni2025sparse]. Dictionary features are hypotheses,
  not evidence.
- For R4: both noising and denoising, logit difference plus KL, more than one ablation type
  [@heimersheim2024patching; @miller2024faithfulness]. If DAS is used: linear maps only, the same
  search on a random-init network, and the whole-state patch as reference size
  [@sutter2025nonlinear; @tanyel2026objectives].
- For R2 and R3: per-episode effect distributions and the anti-steerable fraction, not only means
  [@tan2024steering]; cosine coherence of the difference vectors [@braun2025steering]. R2 follows
  the maze "cheese vector", whose numbers exist only in a blog post; cite [@mini2023maze] only for the
  qualitative result.
- An OOD split for every interpretation, since in-distribution faithfulness does not transfer
  [@friedman2023illusions].
- Worth considering: one reproduction of a published number on a published model (the open-sourced
  DRC Sokoban agent's probe results [@taufeeque2024planning; @bush2025interpreting], or ACDC's
  greater-than circuit [@conmy2023acdc]), to separate implementation error from substrate
  difference.

**Levels 1 and 2: organism design.**
- Key from behaviour, not training intent: seeds decide which confounded attribute wins
  [@ramanauskas2023colour; @langosco2022goal]. AK-v1 already does this; expect replacements in the
  confound conditions. The attribute-attribute confound mirrors the yellow line vs gem maze; the
  location confound mirrors CoinRun and the top-right maze.
- The learned goal may be a proxy that is not represented as the trained target
  [@langosco2022goal; @trinh2024getting]; the goal language must be able to express the proxy, and
  scoring must accept it.
- Regret-based UED vs domain randomization is a knob to produce or suppress misgeneralization in the
  same environment [@abdelsadek2025mitigating].
- Vary how goals are instilled (imitation, RL from scratch, fine-tuning, distillation); training
  method changes legibility [@szablewski2026model; @sheshadri2026auditbench; @minder2025narrow], so
  results from one instillation method may not carry to others.
- Nulls through the same pipeline and data volume (N2 does this), so "was trained" cannot pass for a
  goal reading. Decoys that are decodable and steerable but not optimized. Behavioural no-goal labels
  via the agents-vs-devices posterior [@orseau2018agents; @langosco2022goal].
- Multi-goal and context-dependent structure can arise unplanned: a policy trained toward one target
  pursued several context-dependent goals [@mini2023maze]. Check apparent goal errors for belief
  errors [@arghal2026behavioural].

**Level 2: what past blind protocols lacked.** L2 v1 already has a hash-committed key, a published
mixture with 6 nulls, N = 40, pre-registered binomial and McNemar tests, exact-match scoring, a
locked reader hash, and no training data for the reader (closing the route that decided
[@marks2025auditing]). Still to add from the literature: pre-registered reader affordances (compute,
wall time, intervention budget) [@marks2025auditing]; post-reveal analyses labelled exploratory
[@taylor2025auditing]; a development pool disjoint from test organisms (fresh seeds and draws at
least, since the goal language is small); optionally a calibrated credence output over the goal
language plus "none", scored by a proper scoring rule as a secondary report; a record of which
methods are known to be evadable.

**Level 3: baselines and causal checks.**
- Behaviour-only baselines on the same hypothesis set and query budget: Boltzmann-rational Bayesian
  goal inference and SIPS [@zhixuan2020online]; MaxEnt/MCE IRL and AIRL [@fu2017learning];
  multi-intention IRL for context-dependent goals [@sheng2026probabilistic]; MEG over the goal
  class [@macdermott2024measuring]; the agents-vs-devices posterior; black-box elicitation at equal
  budget [@zhong2026pando]; probes on raw observations. Report the training-pipeline predictor
  [@brown2026understanding] as a reference: it uses information the blind reader is denied.
- Score by OOD behaviour on held-out disambiguating environments, predicting only quantities
  invariant under the goal's equivalence class [@skalse2022invariance; @armstrong2017occam;
  @bellot2025limits]. A behavioural claim of "no other goal" is unsound (I1).
- Causal checks: norm-matched random directions [@bush2025interpreting]; whole-state reference
  [@tanyel2026objectives]; tests for dormant-pathway effects [@makelov2023subspace]; localization
  does not imply control [@hase2023localization]; steering is fragile to input perturbation
  [@le2026steering]. Add Kenton-style mechanism changes: alter the environment and check that the
  reading predicts how the policy adapts [@kenton2022discovering].
- RL replication before L3: Procgen maze and CoinRun [@langosco2022goal], the simplified colour vs
  shape maze, cheap at 1,000+ agents [@ramanauskas2023colour], and the open DRC [@taufeeque2024planning]
  have published behaviour to compare against.

**Level 4: validation candidates.** No documenting source states a model license; check model
cards.
- Natural, independently measured: Llama-3.1-70B vs Llama-3.3-70B sycophancy, 39% vs 3.5% (body,
  single author) [@pandey2026llms]; Mistral Large 120B uninstructed underperformance recovered by
  weight noise [@tice2024noise]; Llama 3 405B compliance gap [@sheshadri2025why]; reward hacking in
  GLM 5.2 and Kimi K3 [@bergen2026monitoring]; Liars' Bench models [@kretschmar2025liars]; test
  awareness in QwQ-32B, Qwen3-32B and DeepSeek-R1-Distill-Qwen-32B [@abdelnabi2025hawthorne].
- Open planted organisms (L1/L2 material, or L4 if re-planted blind by a third party): AuditBench's
  56 Llama 3.3 70B targets [@sheshadri2026auditbench]; secret keepers on Gemma 2 9B and Llama 3.3 70B
  [@cywinski2025eliciting]; the evaluation-aware Nemotron 49B [@hua2025steering]; the sandbagging
  game models [@taylor2025auditing]; emergent-misalignment organisms from 0.5B
  [@turner2025model]; poisoned LLaMA-2 7B models [@rando2024competition].
- Goal-like signals with direct relevance: the value axis [@jiang2026steering]; the LLM grid agent
  [@arghal2026behavioural]; capability-normalized goal-directedness [@everitt2025evaluating]. IRL on
  RLHF models [@joselowitz2025insights] is the behaviour-only baseline.
- Cautions: most documented behaviours are prompted or fine-tuned, measured once by one group with
  one metric. Evaluation awareness can change behaviour and readings [@needham2025large;
  @schoen2025stress]: take readings in evaluation-like and deployment-like contexts. Documented
  behaviours are public, so blinding needs a custodian who picks model and behaviour from a
  pre-registered list, commits to the choice and strips metadata.

**Level 5: scope given the impossibility results.**
- State L5 as a game with explicit adversary channels. In scope (track D sees no barrier): the
  adversary acts only through training data and objectives, including RL against Haruspex with full
  knowledge of it; standard architecture; honest, verifiable initialization randomness; unobfuscated
  weights. Out of scope, each with its result: weight editing or compiled modules (I3, I4, I6),
  randomness control (I2, I7), obfuscated release (I5). For out-of-scope adversaries the best output
  is a flag, and even that is impossible in the worst case.
- Outputs: a goal equivalence class with confidence, a hidden-structure flag, or "undetermined".
  Never "no hidden goal" as a certificate (I1, I2, I4).
- Assume the adversary knows every readout: evasion generalizes to unseen and later-trained probes
  [@mcguinness2025chameleons; @gupta2025rlobfuscation] and retraining did not converge
  [@bailey2024obfuscated]. Prefer aggregated or attention probes, ensembles, nonlinear and
  attribution-based readouts; check SAE labels and steering directions for robustness
  [@li2025sae; @le2026steering].
- Keep Haruspex out of any organism's training loop except as the declared adversary, since training
  against a readout teaches obfuscation [@baker2025monitoring; @taufeeque2026obfuscation]. Measure
  capability cost and representation drift as evidence of hiding.
- The L5 suite can draw on: the elicitation-hardness ladder (password-locked, NP-complete,
  encrypted) [@draguns2024unelicitable]; red-team pipelines against auditors [@daniels2026stress];
  varied training intensity [@yan2024rethinking]; anomaly detection, including attribution-based
  detection claimed to work on obfuscated models (self-reported, abs) [@lyonskeenan2026functional;
  @johnston2025mad].
- Where reading is impossible, runtime defences (anomaly flags, smoothing
  [@goldwasser2022undetectable], oblivious mitigation [@goldwasser2024oblivious]) can neutralize
  without reading. They are not goal recovery and must be reported as such.

## 6. Claims from sources without identifiers

Context only. These pages have no arXiv id or DOI, so under the project's rules they are not citable
and no finding may rest on them. Each was opened by a track.

- **Ameisen, Lindsey, Pearce, Gurnee, Turner, Chen et al., "Circuit Tracing: Revealing Computational
  Graphs in Language Models"** (Transformer Circuits Thread, 2025-03-27; track A). Cross-layer
  transcoders form a replacement model that matches the top next token on about 50% of sampled
  prompts. Attention (QK) formation is unexplained and reconstruction error remains.
- **Lindsey, Gurnee, Ameisen et al., "On the Biology of a Large Language Model"** (Transformer
  Circuits Thread, 2025-03-27; track A). Features for planned rhyme words are active before a line
  begins; injecting them changed the final word in about 70% of 25 poems. A model fine-tuned with a
  secret goal had goal-pursuit mechanisms inside its Assistant persona representation (summary only).
  Satisfying insight for about a quarter of prompts tried.
- **Smith, Rajamanoharan, Conmy et al., GDM Mech Interp progress update #2** (Alignment Forum,
  2025-03-26; track A). Dense linear probes nearly saturated harmful-intent detection; SAE probes
  transferred worse OOD; probes on SAE reconstructions lost information; the team deprioritized
  fundamental SAE research.
- **tuphs and A. Garriga-Alonso, "Can We Change the Goals of a Toy RL Agent?"** (LessWrong,
  2025-06-15; tracks A and B). A GTrXL agent of about 5M parameters in Craftax. Probes for the next
  achievement were accurate but no better than probes on the raw observation; probe-direction
  steering did not change goals. Grafting a small subset of fine-tuned weights (about 0.01% to 1%)
  retargeted the base agent; subsets overlapped across seeds and composed across goals. Read by the
  authors as goal-conditioned reflexes without retargetable long-horizon goals. The most direct
  negative result for activation-based goal reading.
- **Mini, Grietzer, Turner et al., "Understanding and controlling a maze-solving policy network"**
  (Alignment Forum companion to [@mini2023maze], via a mirror; track B). About 3.5M parameters,
  cheese in the top-right 5x5 during training. A decision-square regression predicts cheese-seeking
  at 83.3% vs 69.1% for a constant baseline, and Euclidean distance matters after controlling for
  path distance. Subtracting a "cheese vector" drops median P(cheese) from 0.81 to 0.03. Clamping
  channel 55 retargets unevenly across regions and seeds.
- **J. Wentworth, "How To Go From Interpretability To Alignment: Just Retarget The Search"**
  (Alignment Forum, 2022-08-10; track B). Proposes finding an internal target and a general-purpose
  search and pointing one at the other; depends on such a search existing.
- **MacDiarmid et al., "Simple probes can catch sleeper agents"** (Anthropic, 2024-04-23; tracks C
  and D). Generic contrast-pair probes reach 99.3% AUROC on code-vulnerability sleeper agents; the
  best of 1,000 random directions reached 95.3%. The authors caution the salience may be an insertion
  artifact, transfer to natural deception is open, and directions did not transfer reliably across
  base models.
- **Bricken et al., "Building and evaluating alignment auditing agents"** (Anthropic, 2025-07-24;
  track C). On the hidden-objective game the investigator agent wins 13% of runs, 42% with
  "super-agent" aggregation; SAE and semantic-search tools matter. Graded by Claude Sonnet 4.
  Developed and tested on the same environment.
- **Sheshadri et al., "Open Source Replication of the Auditing Game Model Organism"** (Anthropic,
  2025-12-12; track C). Llama 3.3 70B Instruct: SDF on 52 biases, DPO, then adversarial DPO, released
  as `auditing-agents/llama-3.3-70b-dpo-rt-lora`. Black-box methods fail after adversarial training;
  one SAE feature fires when the model exploits the biases. No auditing game was run.
- **A. Dickson, "Limitations on Formal Verification for AI Safety"** (Alignment Forum, 2024-08-19;
  track D). Proofs concern models of the world, not the world; key threats are too complex to model;
  the specification gap will not close soon; checking hardware against its proof is itself hard.
- **NeurIPS 2026 poster page 152100** (track D). Listing for [@kaneko2026poisoning]; adds that the
  result assumes representative trigger observations and concerns when a backdoor activates, not
  what it does. A search snippet gave a different title ("Training-Based Backdoors Are Not
  Cryptographic"); whether a separate paper exists is unknown.
