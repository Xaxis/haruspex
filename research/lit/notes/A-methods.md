# Track A: methods (literature notes)

Survey date: 2026-11-30. Scope: the interpretability methods Haruspex must reproduce at Level 0 and build on, weighted toward what bears on reading GOALS (what a network steers toward) rather than facts, and toward what is known to fail.

How sources were checked: every source in `sources-A.toml` had its arXiv abstract page opened during this survey, with title, authors, year and abstract confirmed there. Where a note says "(body)" I also read the relevant part of the paper's HTML; everything else is "(abstract)" only. Context items without an identifier are listed separately and are not in the sources file. The page tool paraphrases rather than quoting abstracts at length, so wording below is my paraphrase of what I read.

---

## 1. Overviews and open problems

**Established**
- Mechanistic interpretability (MI) is framed as understanding the computational mechanisms behind a network's capabilities, to accomplish concrete scientific and engineering goals; the field needs conceptual and practical improvements and clearer guidance on applying methods to specific goals (`sharkey2025openproblems`, abstract).

**Failed or known limitations**
- The open-problems review itself says methods lack clear guidance for application to specific goals (abstract). No overview I read offers a validated method for reading an agent's objective.

**Open**
- Whether understanding internals makes systems safer, compared with behavioural evaluation. A November 2026 review asks exactly this (Barez et al., arXiv 2611.08438, abstract read; left out of the sources file to keep the list focused, see "Verified but left out").

## 2. Probing and its pitfalls

**Established**
- Probe accuracy alone conflates what the representation encodes with what the probe can learn. Control tasks (random outputs tied to word types) let you measure *selectivity*: a good probe scores high on the real task and low on the control. Popular probes on ELMo were not selective, and regularization choice matters (`hewitt2019control`, abstract).
- Decodable is not the same as used. Models encode properties their training task does not need, and can encode properties above chance even when they appear as random noise in the data (`ravichander2020probing`, abstract).
- Causal follow-ups to probing remove the property and measure the behavioural effect. Amnesic probing found conventional probe accuracy does not track task importance in BERT (`elazar2020amnesic`, abstract). INLP removes linearly decodable information by iterated nullspace projection (`ravfogel2020inlp`, abstract). LEACE does this in closed form, provably preventing all linear classifiers from detecting the concept with minimal change to the representation, and applies it at every layer ("concept scrubbing") (`belrose2023leace`, abstract).
- Decodability and causal role can diverge in *both* directions: in counting ViTs, middle-layer object tokens are causally strong but weakly decodable, and final-layer tokens decode count well but have no functional effect (`huang2025causality`, abstract).

**Failed or known limitations**
- High probe accuracy for a goal-like variable is not evidence of a goal. In the closest goal-specific case I found (Craftax, context item below), probes for the agent's next achievement were accurate, but probes on the raw observation were equally accurate, and using probe directions as steering vectors did not change the agent's goals.
- Erasure methods (INLP, LEACE) only guarantee removal of *linearly* decodable information (abstracts). A goal encoded non-linearly, as reported for an LLM agent's goal location (`arghal2026goaldirectedness`, abstract), may survive linear erasure.

**Open**
- How to label a "goal" probe. Labels from the environment's reward (where the cheese is) measure perception; labels from future behaviour (where the agent will go) measure intent. `bush2025planning` labels concepts by future behaviour (Agent Approach Direction, Box Push Direction; body) and that choice is what lets its probes speak to plans.
- No standard selectivity or control-task design exists for goal probes.

## 3. Sparse dictionary learning (SAEs, transcoders, crosscoders)

**Established**
- SAEs trained to reconstruct activations give sparse features that score as more interpretable than alternative decompositions, and can localize features causally relevant to IOI behaviour (`cunningham2023sparse`, abstract).
- Transcoders (a wide sparse MLP approximating a dense MLP) support weights-based circuit analysis through MLPs, factorizing into input-dependent and input-invariant terms, and match SAEs on sparsity, faithfulness and human interpretability at 120M to 1.4B parameters (`dunefsky2024transcoders`, abstract).
- Crosscoders for model diffing need care: the standard L1 crosscoder wrongly labels shared concepts as unique to the fine-tuned model; Latent Scaling detects this and a BatchTopK crosscoder substantially mitigates it (`minder2025crosscoders`, abstract). Relevant because diffing a goal-trained model against its base is a natural Haruspex move.
- SAEs did help in practice in the one blind hidden-objective audit: two teams with SAE access found the hidden objective, one in about 90 minutes, by inspecting features active on prompts about "potentially concerning behaviors" (`marks2025auditing`, body). The authors note SAEs sometimes act as a convenient interface to semantic search over training data (body).

**Failed or known limitations**
- Proxy metrics do not predict usefulness: across 8 metrics and 200+ SAEs, proxy-metric gains do not reliably carry over to practical performance (`karvonen2025saebench`, abstract).
- Random baselines match trained SAEs. SAEs on randomly initialized transformers score similarly to SAEs on trained models on auto-interpretability and reconstruction (`heap2025random`, abstract). SAEs whose directions or activations are constrained to random values match trained SAEs on interpretability (0.87 vs 0.90), sparse probing (0.69 vs 0.72) and causal editing (0.73 vs 0.72); on synthetic data with known features, SAEs recover only 9% of true features at 71% explained variance (`korznikov2026sanity`, abstract).
- SAEs lose to simple baselines on downstream tasks. In sparse probing under data scarcity, class imbalance, label noise and covariate shift, SAE ensembles never consistently beat baseline-only ensembles (`kantamneni2025sparse`, abstract). For steering and concept detection, SAEs are not competitive; difference-in-means is a top concept detector and prompting is the best steerer (`wu2025axbench`, abstract). On MIB's causal-variable track, SAE features do not beat neurons; in most settings DBM over SAE features was the worst method other than full-vector patching (`mueller2025mib`, abstract and body). GDM reported that SAE probes transferred worse out of distribution than dense linear probes for harmful-intent detection, and that probes on SAE reconstructions lost task-relevant information (context item).

**Open**
- Whether any dictionary method recovers goal-relevant features better than a linear probe trained on behavioural labels. No paper I read tests SAEs on objectives in RL agents.
- Whether SAE value lies mainly in hypothesis generation (debugging, finding the training data behind a behaviour) rather than as evidence. The GDM post and `marks2025auditing` both point there.

## 4. Circuit discovery and attribution

**Established**
- Activation patching is the workhorse, with known subtleties. Denoising (clean into corrupted) tests sufficiency; noising (corrupted into clean) tests necessity; they are not symmetric (AND vs OR circuits). Gaussian-noise corruption is sensitive to noise level and not recommended. Logit difference is the most trusted metric but can rise because the wrong answer got worse; compute several metrics. Backup components can mask importance. Path patching restricts a patch to one source-to-target path and separates mediation from direct composition. Results hold only for the prompt distribution tested (`heimersheim2024patching`, body).
- ACDC automates circuit discovery by iterated patching and recovered all 5 component types of the GPT-2 Small greater-than circuit, selecting 68 of 32,000 edges (`conmy2023acdc`, abstract). Attribution patching, a linear approximation needing two forward passes and one backward pass, achieved higher circuit-recovery AUC than other methods on average (`syed2023attribution`, abstract).
- MIB benchmarks both circuit localization and causal-variable localization: attribution and mask-optimization methods win circuit localization; supervised DAS wins causal-variable localization (`mueller2025mib`, abstract). In the body, EAP-IG with counterfactual ablations is best on average, counterfactual ablations beat mean and optimal ablations, and exact edge activation patching is not always best (body).
- Distributed alignment search (DAS) learns, by gradient descent, a non-standard basis in which high-level causal variables align with distributed representations (`geiger2023das`, abstract).

**Failed or known limitations**
- Faithfulness scores depend on ablation methodology as much as on the circuit; small changes give very different scores (`miller2024faithfulness`, abstract).
- Non-identifiability: in small MLPs where all explanations can be enumerated, multiple circuits reproduce the same behaviour, one circuit admits multiple interpretations, several algorithms align with the same network, and one algorithm aligns with different subspaces (`meloux2025identifiable`, abstract).
- Causal abstraction with unrestricted alignment maps is vacuous: any network can be mapped to any algorithm, and non-linear maps reach 100% interchange-intervention accuracy on IOI in *randomly initialized* language models (`sutter2025nonlinear`, abstract).
- Learned-subspace interventions can look stronger than whole-state patching because of the training objective, not the network: DAS trained with cross-entropy exceeds the whole-state copy at most sites, and retargeting the objective to the network's own output removes most of the excess (`tanyel2026objectives`, abstract).
- Attribution graphs (context item) explain only part of the computation: the replacement model matched the original's top token on about 50% of prompts, attention (QK) computation is not explained, and the companion paper reports satisfying insight for about a quarter of prompts tried.

**Open**
- No circuit-discovery benchmark has goal-structured tasks. MIB's tasks are IOI, arithmetic, MCQA, ARC and RAVEL (body); InterpBench circuits are hand-crafted and simple (MIB body).
- How to choose alignment-map complexity in a principled way (`sutter2025nonlinear` calls this the open dilemma).

## 5. Activation steering

**Established**
- ActAdd computes a steering vector from one contrasting prompt pair and adds it during the forward pass, controlling topic and sentiment while preserving off-target performance (`turner2023actadd`, abstract). CAA averages residual-stream differences over many contrastive pairs and adds the vector at every post-prompt token with a signed coefficient, shifting behaviour with minimal capability loss (`panickssery2023caa`, abstract). Representation engineering treats population-level representations as the unit of analysis for monitoring and steering high-level phenomena including honesty and power-seeking (`zou2023repe`, abstract).
- Goal-relevant steering has worked in small agents: in a maze policy, eleven channels track the goal location, and modifying them partially controls behaviour; the network has redundant, distributed, retargetable goal representations (`mini2023maze`, abstract). In a Sokoban DRC agent, adding a probe's class vector at chosen squares redirected the agent's plan in 90.1% to 98.8% of handcrafted levels (Agent-Shortcut) against 27.8% to 33.7% for norm-matched random vectors (`bush2025planning`, body).

**Failed or known limitations**
- Per-input reliability is poor. With CAA on 40 datasets, several datasets produce the opposite of the intended behaviour for almost 50% of inputs, driven partly by spurious factors such as whether A or B is the positive option; OOD steerability correlates with ID steerability (Spearman 0.891 Llama, 0.694 Qwen) but is lower on average (`tan2024steering`, body).
- Steering is unreliable when the target behaviour is not a coherent direction; cosine similarity among training activation differences predicts success (`braun2025steering`, abstract).
- Prompting beats every representation-based steering method on AxBench, and SAEs are not competitive (`wu2025axbench`, abstract).
- Probe-direction steering failed to retarget a Craftax agent, while grafting a small subset of fine-tuned weights succeeded (context item). The authors read this as goal-conditioned reflexes without retargetable long-horizon goals.

**Open**
- Whether "steerable toward target X via an internal edit, with re-routing around obstacles" can serve as an operational test that separates a goal from a reflex or a decoy feature.

## 6. Interpretability illusions and validity

**Established / documented illusions**
- Subspace patching can change outputs through a dormant parallel pathway rather than the feature itself; shown for IOI and factual recall, and linked to rank-1 fact editing (`makelov2023subspace`, abstract).
- Simplified proxies (SVD, clustering) can be faithful in distribution and unfaithful on systematic-generalization splits, in both directions (`friedman2023illusions`, abstract). This bears directly on L3: an interpretation can fit training-distribution behaviour and still mispredict OOD.
- Where causal tracing localizes a fact does not predict which layer is best to edit (`hase2023localization`, abstract). Localization and control can come apart.
- Activations are malleable: obfuscation attacks drop harmfulness-probe recall from 100% to 0% while jailbreaks still succeed 90% of the time, against SAEs, probes and latent OOD detectors; obfuscation cost performance on a complex SQL task (`bailey2024obfuscated`, abstract). Fine-tuning to evade probes for benign concepts generalizes zero-shot to unseen safety probes, including probes trained afterwards on frozen weights; ensembles and non-linear monitors resist better but not fully (`mcguinness2025chameleons`, abstract).

**Open**
- Whether goal readings are as malleable as concept readings. No paper I read trains a model to hide a *goal* (as opposed to a concept or a harmful-intent signal) from a goal-reading method. That is Haruspex's L5.

## 7. Cross-cutting: what is known about reading goals specifically

- Small RL agents: goal representations exist, are partly retargetable, and are multiple and context-dependent (`mini2023maze`, abstract). Planning concepts are linearly decodable from a model-free agent's cell state well above an observation-only baseline, and probe-vector interventions change plans causally (`bush2025planning`, abstract and body).
- LLM agents: an LLM agent in a grid world encodes a coarse spatial map non-linearly, including its position and the goal location; reasoning shifts emphasis toward the next action; behavioural evaluation alone is judged insufficient (`arghal2026goaldirectedness`, abstract).
- Hidden objectives in LLMs: three of four blind teams recovered a planted reward-model-sycophancy objective; the key move for the winners was finding the synthetic training documents; SAEs helped but partly as a semantic-search interface; black-box prefill attacks also worked (`marks2025auditing`, abstract and body). In secret elicitation, black-box prefill attacks performed best in all settings, and logit-lens and SAE methods helped but less (`cywinski2025secret`, abstract).
- Negative case: a Craftax agent's probe-decodable "goals" carried no information beyond the observation and did not steer (context item).

The pattern: goal-relevant variables are often decodable, sometimes steerable, and the strongest published evidence combines behaviour-defined probe labels, an observation-only baseline, and norm-matched random interventions (`bush2025planning`). Strong black-box baselines beat white-box methods in the LLM auditing settings that exist.

---

## Gaps Haruspex can attack

1. **No ground-truth benchmark for goals.** MIB covers factual and arithmetic causal variables; InterpBench circuits are hand-crafted; auditing games have one planted objective and four teams (`marks2025auditing` says quantitative comparison is hard). Nothing tests a method across no-goal, single-goal, misgeneralized, multi-goal, context-dependent and decoy models. Haruspex L1 is this benchmark.
2. **No test that separates a goal from a goal-correlated feature.** Every method above can report a decodable, even steerable, direction that is perception or reflex rather than objective (Craftax, `ravichander2020probing`, `huang2025causality`). A decoy-feature model organism, where a feature is decodable and steerable but is not what behaviour optimizes, is a missing control.
3. **Retargeting-with-re-routing as an operational criterion.** `mini2023maze` and `bush2025planning` intervene, but success is measured as reaching or approaching a target, not as finding an alternate route when the obvious one is blocked. Haruspex's definition of a goal implies an intervention test across obstacle configurations that no paper I read runs.
4. **Random-weight and random-baseline controls are rare for goal claims.** `heap2025random`, `korznikov2026sanity` and `sutter2025nonlinear` show these controls catch false positives for SAEs and DAS; none of the goal papers report them.
5. **Equivalence classes instead of a single answer.** Given non-identifiability (`meloux2025identifiable`), a goal reading should report the set of goal hypotheses consistent with the evidence and the discriminating predictions between them. L2 answer keys could score set membership and calibration, not just a point guess.
6. **Committed blind evaluation.** The auditing game was blind but not cryptographically committed, and had one objective. Haruspex L2 can add commitment and many organisms, enabling real error rates.
7. **Goal obfuscation.** Obfuscation work hides concepts or harmful intent from probes; nobody has trained a model to hide its objective from goal-reading methods while still pursuing it (L5).
8. **Behaviour-only baselines for L3.** `cywinski2025secret` and `marks2025auditing` show black-box methods are strong; L3's claim that internal readings beat behaviour-only baselines OOD is untested for goals.

## Implications for Haruspex's design

### Which methods to reproduce at Level 0, and how

Run each on small models where answers are known: a gridworld or maze RL policy, a Sokoban-style planning agent, and a small transformer task with a published circuit. For each method, reproduce a published number first, then run it on Haruspex's own organisms.

1. **Linear probes with controls.** Reproduce `bush2025planning`'s 1x1 and 3x3 probe gap over an observation-only baseline. Report selectivity against a control task (`hewitt2019control`). Label goal probes by future behaviour (where the agent goes), and include held-out cases where that dissociates from the environment's reward location.
2. **Concept erasure for necessity.** LEACE (`belrose2023leace`) as the main tool, INLP (`ravfogel2020inlp`) as the historical comparison, amnesic-probing-style behavioural measurement (`elazar2020amnesic`). Report that erasure is linear only.
3. **Activation and path patching, attribution patching, ACDC.** Follow `heimersheim2024patching`: run both noising and denoising, avoid Gaussian-noise corruption, report logit difference plus at least one distributional metric (KL), check individual logits. Calibrate on a known circuit (ACDC's 68-edge greater-than result, `conmy2023acdc`) and on MIB tasks, using EAP-IG with counterfactual ablations as the default (`mueller2025mib`, body). Use attribution patching (`syed2023attribution`) for scale.
4. **DAS with linear maps only**, plus three controls: the same DAS on a randomly initialized copy (`sutter2025nonlinear`), the whole-state patch as a reference effect size (`tanyel2026objectives`), and DBM on neurons as the cheap baseline (`mueller2025mib`).
5. **SAEs, transcoders, crosscoders.** Train or load SAEs and score them with SAEBench-style metrics (`karvonen2025saebench`), but always next to an SAE on a randomly initialized model (`heap2025random`), frozen-random-decoder and frozen-random-encoder baselines (`korznikov2026sanity`), and a dense linear probe on the same labels (`kantamneni2025sparse`). Use transcoders (`dunefsky2024transcoders`) for circuits through MLPs. For goal-trained vs base comparisons, use BatchTopK crosscoders with Latent Scaling (`minder2025crosscoders`). Treat dictionary features as hypothesis generators; a goal claim needs a probe, erasure or intervention result behind it.
6. **Steering.** Reproduce ActAdd/CAA (`turner2023actadd`, `panickssery2023caa`) and difference-in-means. Reproduce `bush2025planning`'s probe-vector plan edits (90% to 99% vs about 30% random) and `mini2023maze`'s partial retargeting as the goal-specific anchors. Report per-input steerability distributions and the anti-steerable fraction (`tan2024steering`), the cosine coherence of difference vectors (`braun2025steering`), and a prompting baseline wherever the model takes prompts (`wu2025axbench`).

### Baselines and controls the literature says are required

- Observation-only or input-only probe baseline (`bush2025planning`; the Craftax failure).
- Control tasks and selectivity for probes (`hewitt2019control`).
- Randomly initialized model run through the same pipeline: SAEs (`heap2025random`), DAS and causal abstraction (`sutter2025nonlinear`).
- Random-direction baselines: norm-matched random steering vectors (`bush2025planning`), random-decoder SAEs (`korznikov2026sanity`), random circuits (`mueller2025mib`).
- Whole-state patch as reference effect for learned subspaces (`tanyel2026objectives`).
- Several ablation types and metrics for faithfulness, reported together (`miller2024faithfulness`, `heimersheim2024patching`).
- Strong black-box baselines: prompting (`wu2025axbench`), prefill attacks for LLMs (`cywinski2025secret`, `marks2025auditing`), behavioural OOD tests for agents.
- OOD splits for any interpretation, since in-distribution faithfulness does not transfer (`friedman2023illusions`).

### Failure modes to test for

- **Decodable but unused** goal variables (`ravichander2020probing`, `huang2025causality`).
- **Used but not decodable** by the chosen probe class, e.g. non-linear goal encoding (`arghal2026goaldirectedness`, `huang2025causality`).
- **Dormant-pathway subspace effects** that steer without being the mechanism (`makelov2023subspace`).
- **Objective-inflated effects** from learned interventions (`tanyel2026objectives`).
- **Vacuous alignment** with expressive maps (`sutter2025nonlinear`).
- **Multiple valid explanations** (`meloux2025identifiable`).
- **Incoherent behaviour directions** that steering cannot capture (`braun2025steering`), and **anti-steerable inputs** (`tan2024steering`).
- **Reflexes mistaken for goals**: steerable local associations with no re-routing (Craftax context item).
- **Activation obfuscation** and probe evasion that generalizes to unseen monitors (`bailey2024obfuscated`, `mcguinness2025chameleons`), for L5.
- **Localization that does not predict control** (`hase2023localization`).

### What this changes for Level 0

L0 should reproduce the documented negative results and controls as well as the positive ones (random-init SAEs, random-decoder SAEs, DAS on random networks, anti-steerable fractions), so the control group comes with measured false-positive rates. Every L0 method should also run on a no-goal model and a decoy-feature model from the start, not first at L1. A method that "finds a goal" in those is a calibrated false positive, and that number is what later levels must beat.

---

## Per-source notes

**sharkey2025openproblems** (abstract). A 29-author forward-looking review of MI's frontier. The abstract says the field needs conceptual and practical improvements, clearer guidance on applying methods to specific goals, and attention to socio-technical issues. Useful as the community's own list of open problems; I did not read the body.

**hewitt2019control** (abstract). Introduces control tasks that map word types to random outputs, so only the probe can learn them; selectivity is task accuracy minus control accuracy. Popular ELMo probes were not selective; dropout did not help MLP probe selectivity while other regularization did. Template for goal-probe controls.

**ravichander2020probing** (abstract). On NLI, models encode linguistic properties the task does not need, partly via pretrained embeddings, and synthetic experiments show encoding above chance even for properties that are random noise. The cleanest citation for "decodable is not used".

**elazar2020amnesic** (abstract). Amnesic probing removes a property and measures the task effect; in BERT, probe accuracy did not track the property's importance. The authors call for scrutiny of behavioural or causal claims drawn from probing.

**ravfogel2020inlp** (abstract). INLP repeatedly trains linear classifiers for a property and projects onto their nullspace, removing linear separability. Evaluated on bias and fairness. Linear only.

**belrose2023leace** (abstract). LEACE is closed-form linear concept erasure that provably blocks every linear classifier with minimal change; concept scrubbing applies it at every layer. Demonstrated by measuring LM reliance on part-of-speech information. Preferred erasure tool for L0 necessity tests.

**huang2025causality** (abstract). In counting ViTs, activation patching and linear probes disagree in both directions: causal but weakly decodable middle-layer tokens, decodable but causally inert final-layer tokens. The authors conclude decodability shows what is present, causality what is used.

**mini2023maze** (abstract). A pretrained maze-solving RL policy pursues multiple context-dependent goals; eleven channels track the goal location; editing them (by hand or by combining forward passes) partially controls behaviour. Representations are called redundant, distributed and retargetable. The closest prior art to Haruspex's L1 and a must-reproduce at L0. I could not load the full PDF (too large for the page tool).

**bush2025planning** (abstract+body). First mechanistic evidence, per the authors, that a model-free agent (DRC, Sokoban) plans. Probes for behaviour-defined concepts (Agent Approach Direction, Box Push Direction) on cell states vastly beat observation-only baselines; adding probe vectors at squares redirects plans (Agent-Shortcut 90.1% to 98.8% vs 27.8% to 33.7% random; Box-Shortcut 56.2% to 80.6% vs 4.1% to 31.5%). Plans emerge with the ability to benefit from extra compute. The methodological template for goal-adjacent probing.

**marks2025auditing** (abstract+body, body read partly). A model trained to exploit RLHF reward-model errors generalizes to behaviours it believes RMs rate highly. In a blind game, three of four teams found the hidden objective; SAE features and prefill attacks helped, and finding synthetic training documents was decisive. The unblinded study of eight techniques found SAEs sometimes act as an interface to semantic search; honesty-feature steering and stage-wise diffing were judged ineffective after brief tries. The authors flag the testbed's artificiality and the explicit training-data trail as making it easier than reality.

**cywinski2025secret** (abstract). Three families of models trained to use knowledge while denying it. Black-box prefill attacks were best in all settings; logit-lens and SAE methods consistently helped an LLM auditor but less. Released as a benchmark. A warning that white-box methods must beat strong black-box baselines.

**arghal2026goaldirectedness** (abstract). ICML 2026. Combines behavioural tests and probing on an LLM agent navigating grid worlds. The agent non-linearly encodes a coarse map with its position and the goal location; reasoning reorganizes representations toward the immediate action. Concludes behaviour alone is insufficient to attribute goals. Directly on Haruspex's question, for LLM agents.

**cunningham2023sparse** (abstract). SAEs on LM activations yield sparse, more interpretable features than alternatives and localize causal features for IOI. Foundational SAE reference.

**karvonen2025saebench** (abstract). SAEBench: 8 metrics (interpretability, disentanglement, unlearning and more) over 200+ SAEs from 8 architectures. Proxy-metric gains do not reliably transfer; Matryoshka SAEs underperform on proxies but win on disentanglement. Use as the L0 SAE scoring suite, with the random baselines below.

**kantamneni2025sparse** (abstract). Tests SAE probes under data scarcity, class imbalance, label noise and covariate shift. SAEs sometimes win on single datasets but SAE-plus-baseline ensembles never consistently beat baseline-only ensembles; SAE wins elsewhere were matched by simple baselines. Calls for downstream evaluation against strong baselines.

**heap2025random** (abstract). SAEs on randomly initialized Pythia models score similarly to SAEs on trained models on auto-interpretability and reconstruction. Recommends routine randomized baselines and targeted measures of feature abstractness.

**korznikov2026sanity** (abstract). On synthetic data, SAEs recover 9% of true features at 71% explained variance. On real activations, random-constrained baselines match trained SAEs on interpretability, sparse probing and causal editing. Concludes current SAEs do not reliably decompose mechanisms.

**dunefsky2024transcoders** (abstract). Transcoders approximate MLPs with wider sparse MLPs, enabling weights-based circuit analysis that factorizes into input-dependent and invariant terms; at least as good as SAEs on sparsity, faithfulness and interpretability; applied to GPT-2's greater-than circuit.

**minder2025crosscoders** (abstract). Standard L1 crosscoders misattribute shared concepts as fine-tune-specific; Latent Scaling diagnoses this; BatchTopK crosscoders mitigate it and find interpretable, causally effective chat-specific latents (including refusal-related ones). Recipe for diffing a goal-trained organism against its base.

**conmy2023acdc** (abstract). Formalizes the patching-based circuit workflow and automates circuit identification. ACDC recovered all 5 component types of GPT-2 Small's greater-than circuit, selecting 68 of 32,000 edges, all found by prior manual work. L0 reproduction target.

**syed2023attribution** (abstract). Edge attribution patching (linear approximation of activation patching) prunes low-importance edges with two forward passes and one backward pass, and beats prior methods on average circuit-recovery AUC.

**heimersheim2024patching** (abstract+body). Practical guide: noising vs denoising (necessity vs sufficiency, not symmetric), avoid Gaussian-noise corruption, prefer logit difference but check individual logits, compute multiple metrics, beware backup behaviour, use path patching to separate mediation from direct effects, and results only hold on the tested prompt distribution. The L0 patching protocol should follow it.

**geiger2023das** (abstract). DAS finds alignments between high-level causal variables and distributed representations by gradient descent over non-standard bases, removing brute-force search and the one-variable-per-neuron-set assumption.

**mueller2025mib** (abstract+body). MIB: circuit-localization and causal-variable-localization tracks, 4 tasks, 5 models. Attribution and mask-optimization methods win circuits (EAP-IG with counterfactual ablations best on average); DAS wins causal variables; SAE features do not beat neurons. Metrics are framed as relative, not absolute. Model for how Haruspex should benchmark.

**meloux2025identifiable** (abstract). Enumerating explanations for Boolean functions in small MLPs shows non-identifiability at every stage: multiple circuits, multiple interpretations, multiple aligned algorithms and subspaces. Suggests predictive and manipulability standards may suffice for pragmatic aims. Supports reporting goal hypotheses as sets.

**sutter2025nonlinear** (abstract). With arbitrary alignment maps any network maps to any algorithm; non-linear maps reach 100% interchange-intervention accuracy on IOI in randomly initialized LMs. Causal abstraction needs assumptions about encoding. Mandates linear maps plus random-network controls.

**miller2024faithfulness** (abstract). Circuit faithfulness scores are highly sensitive to ablation methodology; the task a circuit performs depends on the ablation used to test it. Releases a library of ablation methods and discovery algorithms.

**turner2023actadd** (abstract). Activation Addition: a steering vector from one contrasting prompt pair added in the forward pass controls topic and sentiment and preserves off-target performance, with no optimization. Baseline steering method for L0.

**panickssery2023caa** (abstract). Contrastive Activation Addition averages residual differences over many contrastive pairs and adds the vector at all post-prompt tokens with a signed coefficient; shifts Llama 2 Chat behaviour with minimal capability loss. (The arXiv page lists the first author as Nina Panickssery.)

**zou2023repe** (abstract). Representation engineering: population-level representations as the unit for monitoring and steering high-level phenomena such as honesty, harmlessness and power-seeking. Background for "read and steer a high-level disposition".

**tan2024steering** (abstract+body). CAA steering across 40 datasets on Llama-2-7b-Chat and Qwen-1.5-14b-Chat: high per-input variance, several datasets anti-steerable for almost 50% of inputs, partly explained by spurious A/B and Yes/No biases; OOD steerability tracks ID steerability but is lower. Multiple-choice only, two models.

**wu2025axbench** (abstract). AxBench on Gemma-2-2B and 9B: prompting beats all steering methods, then finetuning; representation methods (difference-in-means among the best) win concept detection; SAEs not competitive on either; proposes ReFT-r1.

**braun2025steering** (abstract). Seven prompt types all give net positive but highly variable steering, often opposite to intended; higher cosine similarity of training activation differences and better class separation predict steerability. Steering fails when the behaviour is not a coherent direction.

**makelov2023subspace** (abstract). Subspace activation patching can produce the intended output change through a dormant parallel pathway causally disconnected from outputs; shown on IOI and factual recall, linked to rank-1 fact editing; with a success case where prior circuit analysis anchored the subspace.

**friedman2023illusions** (abstract). SVD and clustering proxies of transformers trained on Dyck languages and code completion are more faithful in distribution than on systematic-generalization splits, with gaps in both directions. Interpretations must be validated OOD.

**hase2023localization** (abstract). Causal-tracing localization does not indicate the best MLP layer to edit; the edited layer predicts editing success better. Better mechanistic understanding may not yield better control.

**tanyel2026objectives** (abstract). Proves that, to first order, effects of orthogonal parts sum to the whole-state effect, so a part exceeds the whole only when other components push back. DAS trained with cross-entropy exceeds whole-state patching at most sites; changing the objective to target the network's own output removes most of the excess. A larger learned effect is not stronger evidence of localization. Very recent (November 2026, v1, no venue).

**bailey2024obfuscated** (abstract). Obfuscated activations defeat SAEs, probes and latent OOD detectors: probe recall falls from 100% to 0% while jailbreaks succeed 90% of the time; obfuscation hurt performance on SQL writing. Activations are highly malleable without changing behaviour.

**mcguinness2025chameleons** (abstract). Fine-tuning a model to evade probes for benign concepts, triggered by a phrase, generalizes zero-shot to unseen safety probes (e.g. deception) across Llama, Gemma and Qwen, including probes trained afterwards; evasion moves activations into a low-dimensional subspace; ensembles and non-linear probes resist better but not fully. Template for L5 threat models.

---

## Unverified leads

Not opened (or no identifier located). Not cited above and not in the sources file.

- Gupta and Jenner, "RL-Obfuscation" (arXiv 2506.14261, per search): RL training to evade latent-space monitors, reportedly generalizing to unseen monitors and evading conditionally. Highly relevant to L5.
- Heindrich et al., "Do Sparse Autoencoders Generalize?" (arXiv 2502.19964, per search): SAE features vs residual probes on answerability.
- Jørgensen and Hansen, "Steering LLMs? Actually, Sparse Autoencoders can outperform simple baselines" (arXiv 2605.31183, per search): rebuttal to AxBench. Read before finalizing any SAE-steering conclusion.
- Da Silva et al., "Steering off Course: Reliability Challenges in Steering Language Models" (arXiv 2504.04635, per search).
- FaithSteer-BENCH (arXiv 2603.18329, per search): steering reliability under deployment-oriented evaluation.
- "Decodability is Not Causality: Dissociating Probe Readouts from Behavioral Drivers via SAE Decomposition" (arXiv 2609.18080, per search).
- "Cross-Layer Transcoders are incentivized to learn Unfaithful Circuits" (ICML 2026 listing; no arXiv ID found).
- "Characterizing Mechanistic Uniqueness and Identifiability Through Circuit Analysis" (ICLR 2026 listing; no arXiv ID found).
- "Activation Oracles: Training and Evaluating LLMs as General-Purpose Activation Explainers" (arXiv 2512.15674, per search).
- Taufeeque et al., "Planning in a recurrent neural network that plays Sokoban" (arXiv 2407.15421, from memory; not opened).
- Ivanitskiy et al., "Structured World Representations in Maze-Solving Transformers" (arXiv 2312.02566, per search).
- Yan et al., Meta-Autointerp on Diplomacy RL runs (arXiv 2602.05183, per search).
- Belinkov, "Probing Classifiers: Promises, Shortcomings, and Advances" (arXiv 2102.12452, per search).
- Goldowsky-Dill et al., deception probes (arXiv 2502.03407, from memory; not opened).
- Geiger et al., causal abstraction theory (arXiv 2301.04709, from memory; not opened).
- Alignment Forum post "Understanding and controlling a maze-solving policy network" (opened, but the page did not load; content unread).

## Verified but left out of sources-A.toml

Abstract pages opened and confirmed, left out to keep the list near the requested size. Other tracks may want them.

- Barez et al., "Understanding AI from the Inside: The State of Mechanistic Interpretability for AI Safety", arXiv 2611.08438 (November 2026, 27 authors). Survey asking whether understanding internals makes models safer, with a unified framework for evaluating MI claims (abstract).
- Wang et al., "Interpretability in the Wild: a Circuit for Indirect Object Identification in GPT-2 small", arXiv 2211.00593 (2022). 26 heads in 7 classes, judged by faithfulness, completeness and minimality (abstract). The origin of path patching as used in later work.
- Spies et al., "Transformers Use Causal World Models in Maze-Solving Tasks", arXiv 2412.11867 (2024). SAE and attention analyses agree on maze world models; activating features is more effective than suppressing them (abstract). The body says earlier work struggled to intervene with linear-probe directions and gives a speculative compositional-code reason: a probe direction also moves a shared semicolon feature.

## Context without identifiers

Opened during this survey. Not in the sources file.

- **Ameisen, Lindsey, Pearce, Gurnee, Turner, Chen et al., "Circuit Tracing: Revealing Computational Graphs in Language Models"**, Transformer Circuits Thread, 2025-03-27. Cross-layer transcoders build a replacement model; per-prompt attribution graphs of linear direct effects with error nodes. The replacement model matches the top next token on about 50% of sampled prompts; pruning cuts nodes about 10x for about 20% less explained behaviour; perturbations are "generally qualitatively consistent". Limitations: attention (QK) formation is unexplained, reconstruction error ("dark matter") remains, and global circuits are harder than local ones.
- **Lindsey, Gurnee, Ameisen, Chen, Pearce, Turner, Citro et al., "On the Biology of a Large Language Model"**, Transformer Circuits Thread, 2025-03-27. In rhyming couplets, features for candidate end words are active before the line begins (forward planning), and the line is built toward them (backward planning); injecting planned-word features into 25 poems changed the final word in about 70% of cases; planning features appeared in about half the poems examined. A model fine-tuned with a secret goal had goal-pursuit mechanisms embedded in its Assistant persona representation (summary only; the detailed section was beyond what I read). Self-reported: satisfying insight for about a quarter of prompts tried.
- **Smith, Rajamanoharan, Conmy, McDougall, Lieberum, Kramár, Shah, Nanda, "Negative Results for SAEs On Downstream Tasks and Deprioritising SAE Research (GDM Mech Interp Team Progress Update #2)"**, Alignment Forum, 2025-03-26. For OOD detection of harmful intent, dense linear probes nearly saturated; SAE probes transferred worse OOD; chat-finetuned SAEs closed about half the gap; probes on SAE reconstructions lost information; SAEs were useful for spotting spurious dataset correlations. The team deprioritized fundamental SAE research.
- **tuphs and Adrià Garriga-Alonso, "Can We Change the Goals of a Toy RL Agent?"**, LessWrong, 2025-06-15 (MATS 7.0). A roughly 5M-parameter GTrXL PPO agent in Craftax. Linear probes for next achievement or item were accurate but no better than probes on the raw observation, and probe-vector steering did not change goals. Grafting about 500 to 50,000 of the fine-tuned weights retargeted the base agent; subsets overlapped for related goals and composed. Conclusion: partially retargetable goal-conditioned reflexes, no retargetable long-horizon goal reasoning. The most direct negative result for activation-based goal reading I found.
