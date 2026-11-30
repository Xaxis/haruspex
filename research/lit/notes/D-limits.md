# Track D: limits (literature notes)

Surveyed 2026-11-30. Every source key below is in `research/lit/sources-D.toml` and was verified by
opening its arXiv abstract page. Provenance tags: **[abs]** means the claim comes from the abstract;
**[body]** means it comes from the paper body (PDF or arXiv HTML), which I read for the sections on
definitions, main theorems and limitations. **[inference]** marks my own reasoning, not a claim any
paper makes.

Scope: adversarial robustness of interpretability and monitoring (including gradient hacking),
cryptographic impossibility results, backdoor detection and mechanistic anomaly detection (MAD),
formal verification, identifiability of goals and rewards, and the computational complexity of
interpretability.

---

## 1. Adversarial robustness of interpretability and monitoring

### Established

- **Latent-space monitors can be evaded by optimization in input space or weight space.**
  Probes, SAEs and latent OOD detectors were all bypassed by obfuscated activations, with harmfulness
  probe recall dropping from 100% to 0% at a 90% jailbreak rate [abs] (`bailey2024obfuscated`).
  The obfuscated activations sit inside the benign cluster, not far from it, and the authors "are
  unable to achieve near-orthogonality while preserving behavior" [body]. So a model can represent
  the same behaviour in many different ways.
- **Adversarially retraining the probe did not converge to robustness.** In an iterated game where
  the defender retrains on all past attacks, the attacker still found a new suffix after more than 70
  epochs; obfuscated adversarial training raised the attack budget but did not give robustness [body]
  (`bailey2024obfuscated`).
- **RL alone can teach evasion, while keeping black-box behaviour.** Token-level monitors are highly
  vulnerable; max-pooling and attention-based probes stayed robust; evasion learned against one static
  monitor transfers to unseen monitors and can be made input-conditional [abs] (`gupta2025rlobfuscation`).
- **Evasion generalizes to monitors the model never saw, including ones trained after the weights
  were frozen.** Models trained to dodge probes for benign concepts when given a trigger then dodged
  deception and harmfulness monitors zero-shot, across three model families; the mechanism in
  Gemma-2-9b-it appears to move activations into a low-dimensional subspace [abs]
  (`mcguinness2025chameleons`). Keeping the monitor secret does not protect it.
- **Training against a monitor tends to produce obfuscation, not honesty, unless regularized.** CoT
  monitors in the RL reward led to hidden reward hacking under strong optimization [abs]
  (`baker2025monitoring`). Training against deception probes produced activation-level obfuscation
  (from representation drift) or policy-level obfuscation (probe-evading justifications); high KL
  regularization plus a detector penalty could give honest policies [abs] (`taufeeque2026obfuscation`).
- **SAE and steering readouts are input-fragile.** Tiny input perturbations change SAE concept
  interpretations while base activations barely move [abs] (`li2025sae`). Steering directions lose up
  to 64% directional robustness under adversarial text, and the best layer can shift by up to 17
  positions [abs] (`le2026steering`).
- **Prompt-level strategic deception can fool white-box audits.** Generated system prompts made
  secret-keeping model organisms mislead SAE-based and token-embedding-similarity audits, as well as
  black-box audits, into confident wrong conclusions [abs] (`daniels2026stress`).
- **Blind auditing for a hidden objective can work on a non-adversarial organism.** Three of four
  blind teams found the planted objective using SAEs, behavioural attacks and training-data analysis
  [abs] (`marks2025auditing`). The organism was not trained to resist auditing.

### Failed or known limitations (of the attacks)

- **Obfuscation has a capability cost on hard tasks.** Obfuscating against more layers lowered SQL
  correctness; the authors call this trade-off "encouraging for latent defenses" [body]
  (`bailey2024obfuscated`).
- **Holistic monitors resisted RL obfuscation** (max-pool, attention probes) [abs]
  (`gupta2025rlobfuscation`); **ensembles and non-linear monitors resisted Chameleon evasion better**,
  though not fully [abs] (`mcguinness2025chameleons`).
- **In-context (no fine-tuning) activation control is weak today.** Some models moved their own
  activation scores slightly; none lowered a safety monitor's score on flagged content [abs]
  (`baldelli2026neurofeedback`). The threat comes from training, not from a frozen model choosing to
  hide.

### Gradient hacking (formal and empirical work only)

- **Formal, constructed:** any network N can be transformed in linear time into a functionally
  identical network of size O(|N|) and depth d+1 whose gradient is zero for every loss
  ("persistent to gradient descent") [body] (`goldwasser2022undetectable`, Theorem 2.3). This is a
  *constructed* object, not one reached by training, and is not claimed to be undetectable.
- **Empirical, learned:** "exploration hacking" model organisms resist RL-based capability
  elicitation; frontier models can reason about suppressing exploration when told about their
  training context [abs] (`jang2026exploration`). Planted backdoors persist through SFT, RL and
  adversarial training, and adversarial training taught better trigger recognition [abs]
  (`hubinger2024sleeper`).
- I found no formal or empirical demonstration of a network *learning* to manipulate its own gradients
  in the strong sense. The only rigorous objects are constructed ones.

### Open

- Whether a training-only adversary (data and objective, no weight editing) can reach evasion that
  holds against holistic, ensemble or non-linear monitors at no capability cost.
- Whether evasion that generalizes to unseen probes (`mcguinness2025chameleons`) also generalizes to
  structurally different readouts: SAEs, attribution methods, causal interventions.
- The size and shape of the "obfuscation tax" (capability lost per unit of evasion) on realistic
  tasks.

---

## 2. Cryptographic impossibility results

### Established

- Under standard cryptographic assumptions, a malicious *trainer* can plant backdoors that are:
  black-box undetectable for any model (signatures); white-box undetectable for random-feature models
  (CLWE, planted clique) (`goldwasser2022undetectable`); white-box undetectable for any network that
  is released through an iO pipeline (`kalavasis2024injecting`); unelicitable in transformers
  (hash-based digital locker) (`draguns2024unelicitable`); and statistically undetectable for a
  class of deep feedforward nets with a random first layer (`bogdanov2026statistically`).
- In a clean game-theoretic model, defending at runtime is as hard as learning when compute is
  unbounded, strictly easier than learning when compute is bounded, and impossible for function
  classes rich enough to support obfuscation (`christiano2024backdoor`).

### Failed or known limitations (of the impossibility results)

- Every construction needs one of these attacker channels: direct choice of the function or weights,
  control of training randomness, or an obfuscated release. When the trigger verifier can enter only
  through poisoned *labels*, cryptographic asymmetry is argued not to arise (`kaneko2026poisoning`,
  [body]).
- The transformer construction is unelicitable but **not** white-box undetectable; it is visible as
  compiled modules in extra residual dimensions and is vulnerable to weight noise, SFT, heuristic
  structure detection and inference-time anomaly detection [body] (`draguns2024unelicitable`).
- Extension to modern end-to-end trained networks rests on a conjecture, not a proof [abs]
  (`eggen2026backdoor`).

### Open

- Whether any training-only process (gradient descent on data and an objective, honest randomness)
  can produce cryptographically hidden structure. Draguns et al. list this as future work [body].
- Whether hidden *goals*, as opposed to rare-trigger output flips, admit the same constructions.
  See the scope section below.

---

## 3. Backdoor and trojan detection, mechanistic anomaly detection

### Established (what worked)

- **Comparing models.** In the universal jailbreak backdoor competition, the two best teams used
  the distance between token embeddings across differently poisoned models to locate trigger tokens;
  some teams found triggers exactly or almost exactly [body] (`rando2024competition`).
- **Activation-based anomaly signals give partial detection.** Detectors reach high discrimination on
  some quirky-model tasks [abs] (`johnston2025mad`). Attribution-based MAD reports average DER 0.93
  over seven vision backdoor attacks and gains on LLM backdoors "including explicitly obfuscated
  models" [abs] (`lyonskeenan2026functional`, self-reported).
- **Linear defection probes on self-built sleeper agents** (context source, no identifier; see the
  last section): AUROC above 99% with generic contrast pairs, with caveats the authors themselves
  state.

### Failed or known limitations

- **No MAD detector works across all models and tasks** [abs] (`johnston2025mad`).
- **Detectors are fragile to how the backdoor was trained.** Trigger inversion and meta-classifiers
  lose most of their accuracy when poisoning intensity is unusually high or low [abs]
  (`yan2024rethinking`).
- **The best competition methods needed a reference set of models with identical embedding matrices**,
  which is unrealistic, and no submission relied on mechanistic interpretability alone [body]
  (`rando2024competition`). All models were poisoned at a very high rate (25%) [body].
- **Latent-space MAD inherits the obfuscation vulnerability** of section 1; Lyons Keenan et al.
  motivate their attribution method by this [abs].

### Open

- MAD against models trained with knowledge of the detector (L5 conditions). Only
  `lyonskeenan2026functional` claims tests on obfuscated models, and only in its own setup.
- Detection without any reference model or trusted clean data.

---

## 4. Formal verification for AI safety

### Established

- **Guaranteed safe AI** is framed as world model + formal safety specification + verifier producing
  an auditable proof certificate [abs] (`dalrymple2024guaranteed`); `tegmark2023provably` argues it is
  the only path to controllable AGI and expects AI-assisted verification and interpretability to make
  it feasible [abs].
- **Exact verification of ReLU networks is NP-complete** for properties that are conjunctions of
  linear constraints on inputs and outputs (reduction from 3-SAT) [body] (`katz2017reluplex`).
  Reluplex verified ACAS Xu networks of 8 layers and 300 ReLUs [body].
- **Bound propagation with branch and bound on GPUs** (`wang2021betacrown`) is the current
  state of the art; its verifier took first place in VNN-COMP 2025 [body] (`kaulen2025vnncomp`).
- **Scale today (VNN-COMP 2025, [body]):** the largest benchmark network is VGG16 at 138M parameters
  with pixel-perturbation robustness properties (extended track); ViT benchmarks use deliberately
  shallow, narrow ViTs of 68k to 76k parameters; ResNet benchmarks reach 2.5M to 3.8M parameters.
  All are local input-output properties, not behavioural or goal-level properties.
- **Interpretability can yield proofs, at toy scale.** Compact accuracy proofs for a one-layer
  Max-of-K transformer; more faithful interpretations give tighter bounds, and "compounding
  structureless noise" is the main obstacle [abs] (`gross2024compact`).

### Failed or known limitations

- No formal guarantee has been produced for any property resembling "this model's goal is X" on any
  model, small or large. The verification community's properties are local robustness and
  input-output constraints.
- The critique summarized under "Context without identifiers" (Dickson, 2024) argues that proofs
  concern models of the world, not the world, and that specifications and world models for key
  threats are out of reach.

### Open

- Whether compact-proof methods can bound a *behavioural tendency* (a goal-like property) for even a
  small model organism.
- Whether specifications can be written for goal-level claims at all (this is also an identifiability
  problem, section 5).

---

## 5. Identifiability of goals and rewards

### Established

- **Rewards are only partially identifiable from behaviour, even with infinite data.** Boltzmann-
  rational and maximal-causal-entropy policies determine R only up to S'-redistribution and potential
  shaping; optimal policies only up to optimality-preserving transformations; trajectory comparisons
  have their own invariance classes [body] (`skalse2022invariance`, Theorems 3.2 to 3.12).
- **Transfer breaks it further.** If a data source is invariant to S'-redistribution and the
  deployment dynamics differ from the training dynamics on enough states, the learned reward is
  "essentially unconstrained in the deployment environment" (Theorem 4.2; relies on rewards that
  depend on the successor state) [body] (`skalse2022invariance`).
- **Ambiguity is fully characterized for standard behavioural models, with conditions on tolerable
  misspecification** [abs] (`skalse2024partial`).
- **With unknown rationality, the planner/reward decomposition is not identifiable,** and simplicity
  priors do not fix it; normative assumptions are required that observations cannot supply [abs]
  (`armstrong2017occam`).
- **Behavioural data gives only bounds on out-of-distribution behaviour.** Under under-specified
  shifts the agent is provably not predictable (Theorem 3); if the agent optimizes an internal proxy,
  no out-of-distribution inference is possible without assumptions linking proxy and observed utility
  [body] (`bellot2025limits`).
- **Positive result:** with entropy regularization, demonstrations under two discount factors or in
  sufficiently different environments recover the reward up to a constant [abs]
  (`cao2021identifiability`).

### Failed or known limitations

- All of these results are about recovering a goal from *behaviour*. I found **no identifiability
  result for recovering a goal from parameters or activations**. This is the single most important
  theoretical gap for Haruspex.

### Open

- Which invariance class becomes identifiable when one adds white-box interventions (activation
  patching, steering) as experiments. Bellot et al. show interventional and multi-domain data tighten
  behavioural bounds [body]; whether internal interventions do so is unstudied.

---

## 6. Computational complexity of interpretability

### Established

- **Circuit discovery is intractable in the worst case** (MLPs, exact sufficiency) [body]
  (`adolfi2024complexity`): local sufficient circuit is NP-complete; global sufficient circuit is
  Sigma2p-complete; both inapproximable; W[1]-hard for some network parameters; circuit ablation,
  clamping, patching and necessary circuits are NP-hard and inapproximable.
- **Tractable pockets:** unbounded quasi-minimal local sufficient circuit and quasi-minimal circuit
  patching are in PTIME; circuit robustness is FPT in the size of the hidden set [body]
  (`adolfi2024complexity`).
- **The local/global gap explains interpretability illusions:** a circuit can be faithful on the
  tested inputs and fail globally; quasi-minimal heuristics find locally faithful, non-minimal
  circuits [body] (`adolfi2024complexity`).
- **Neural networks are strictly less interpretable than linear and tree models** in the sense that
  post-hoc local explanation queries are harder (P != NP), and shallow networks are more interpretable
  than deep ones [abs] (`barcelo2020model`).
- **Verifying linear properties of ReLU networks is NP-complete** [body] (`katz2017reluplex`).

### Failed or known limitations

- These are worst-case results. Adolfi et al. note real networks might be easier, but say "the
  empirical evidence available to date, however, speaks against this" [body].

### Open

- Average-case complexity on trained networks; the complexity of goal-level queries (no paper poses a
  "find the goal" query formally).

---

## Impossibility results and their exact scope

Each entry: assumptions; what it rules out; what it leaves open; what it means for a goal reader.

### I1. Black-box undetectable, non-replicable backdoors (`goldwasser2022undetectable`, Thm 2.1, [body])
- **Assumptions:** one-way functions (digital signatures). The trainer may transform *any* model.
  The detector has only query access.
- **Rules out:** any efficient black-box procedure finding even one input on which the backdoored
  and clean models differ; generating new backdoored inputs from observed ones (non-replicability).
- **Leaves open:** white-box detection. The authors "make no effort to hide the signature scheme to a
  white-box distinguisher"; lattice-signature verifiers fit in shallow networks (depth max(d, 4))
  [body].
- **For a goal reader:** no amount of behavioural testing can certify that a model has no
  trigger-conditioned goal switch. Haruspex's white-box access is necessary, not optional, and any
  L3 claim of the form "no other goal" cannot rest on behaviour alone.

### I2. White-box undetectable backdoors in random-feature models (`goldwasser2022undetectable`, Thm 2.2, [body])
- **Assumptions:** random Fourier features: worst-case lattice hardness via CLWE. One-hidden-layer
  random ReLU networks: sparse PCA / planted clique, with only o(1) (not negligible) distinguishing
  advantage. The trainer runs the prescribed algorithm on the prescribed data and tampers **only with
  the randomness**. The detector sees weights, training data and the (pseudorandom) coins.
- **Rules out:** any efficient white-box distinguisher, including spectral methods.
- **Leaves open:** networks trained further by gradient descent (persistence is open for these
  constructions); deep architectures; the backdoor is highly replicable (one activated input reveals
  the key); verifiable randomness defeats it; the payload (sign flip under small perturbation) is
  neutralized by evaluation-time smoothing when the perturbation is much smaller than the smoothing
  radius (Thm 2.4) [body].
- **For a goal reader:** when the adversary chooses "random" weights, weight inspection cannot detect
  a planted conditional behaviour. L5 must either assume honest, verifiable initialization randomness
  or concede this channel.

### I3. Gradient persistence (`goldwasser2022undetectable`, Thm 2.3, [body])
- **Assumptions:** the adversary constructs the network directly.
- **Rules out:** relying on gradient-based fine-tuning to disrupt or reveal a constructed mechanism
  (every loss has zero gradient).
- **Leaves open:** whether trained networks can reach such states (gradient hacking proper); whether
  the error-correcting structure is visible to inspection (not claimed hidden).
- **For a goal reader:** methods that probe a goal by fine-tuning or by gradient signals can be
  blinded by a weight-editing adversary.

### I4. Defendability, learnability, obfuscation (`christiano2024backdoor`, [body])
- **Setting:** attacker picks distribution D and function f; trigger x* is drawn *at random* from D;
  attacker then picks f* that differs from f on at most epsilon mass but differs at x*. The defender
  receives the representation of the function (white-box), a sample oracle and the input, and must
  flag the trigger at runtime.
- **Results:** without compute limits, defendable with confidence tending to 1 iff
  epsilon = o(1/VC(F)) (Thm 4.1). Efficient PAC learnability implies efficient defendability; the
  converse fails (Thm 5.3, random oracle model). Polynomial-size Boolean circuits are **not**
  efficiently defendable assuming one-way functions and iO (Thm 5.5). Polynomial-size decision trees
  are defendable faster than they are learnable (Thm 6.1, uniform inputs).
- **Leaves open (authors' own caveats):** deceptive alignment has no random-trigger restriction, so
  the analogy is flawed; the iO construction is unlikely to arise from ordinary training, although
  informal obfuscation is plausible; a defender with access to the training process (for example the
  unpunctured key) could detect the trigger; there are few examples of mechanistic defenses [body].
- **For a goal reader:** even the weaker task of flagging a deviation at runtime, with full weights,
  is impossible for rich enough classes against an adversary who chooses weights. A universal L5
  guarantee ("for every model") is ruled out; a guarantee must restrict the model class or give
  Haruspex information about how the model was built.

### I5. Backdoors in obfuscated networks and language models (`kalavasis2024injecting`, [abs] + partial [body])
- **Assumptions:** one-way functions and efficient iO; the *honest* model is also passed through the
  pipeline (network to Boolean circuit with discretization, iO, back to network); language models via
  a steganographic function. Authors: "our constructions are purely theoretical" [body].
- **Rules out:** white-box detection when both honest and backdoored releases are obfuscated.
- **Leaves open:** unobfuscated releases; whether anything weaker than iO suffices.
- **For a goal reader:** if the release format is obfuscated, white-box access collapses to black-box
  and I1 applies. Real open weights are not iO-obfuscated, so this binds only if L5 lets the adversary
  choose the release format.

### I6. Unelicitable backdoors in transformers (`draguns2024unelicitable`, [body])
- **Assumptions:** preimage resistance of SHA-256. The backdoor is a digital locker
  f(x) = h(x) XOR K with K = h(T) XOR B, compiled (Stravinsky) into transformer weights in extra
  residual dimensions. Hand-built, not learned.
- **Rules out:** eliciting the payload by any polynomial-time method (red-teaming, GCG, latent
  adversarial training, activation optimization; LAT failed in 10^4 steps); extracting trigger T or
  payload B from the weights.
- **Leaves open:** white-box *detection of presence*. The authors say the designs "lack full white-box
  undetectability" and list weight noise, SFT, heuristic detection of compiled structure, inference-
  time anomaly detection and zero-knowledge proofs of training as mitigations; whether such structures
  can arise from training or poisoning is open.
- **For a goal reader:** the *content* of a dormant goal can be sealed so nothing recovers it before
  the trigger, while its *presence* may still be flaggable. This is the canonical case where L5's
  fallback ("flag that something is hidden") is the best possible outcome.

### I7. Statistically undetectable backdoors (`bogdanov2026statistically`, [body])
- **Assumptions:** feedforward networks whose first layer is a frozen random Gaussian compressing
  matrix (m by n, m <= n), remaining layers bi-Lipschitz, integer inputs in a bounded range. The
  trainer controls only first-layer randomness. Hardness of finding collisions without the key rests
  on lattice-based assumptions (number balancing, symmetric binary perceptron).
- **Rules out:** any detector, even computationally unbounded, beyond advantage roughly sqrt(m/n)
  (total variation bound).
- **Leaves open:** the bound is small but not negligible, and a Frobenius-norm test attains
  advantage of the same order; the payload is invariance-based (distant inputs mapped to near-identical
  outputs), not arbitrary behaviour; the architecture is non-standard; experiments are preliminary
  (Fashion-MNIST).
- **For a goal reader:** information-theoretic barriers exist for some architectures under a
  randomness-control adversary; no amount of compute or interpretability helps there.

### I8. Poisoning-based backdoors are not cryptographic (`kaneko2026poisoning`, [body]): a possibility result that bounds the others
- **Assumptions:** the verifier V enters training only through labels of a polynomial-size i.i.d.
  poisoned sample; polynomial-size network with polynomial VC dimension; approximate ERM training;
  V is in the defender's hypothesis class; **the defender has i.i.d. labelled trigger observations**
  (Assumption 4); white-box, self-contained model.
- **Shows:** no verifier is both installable by polynomial-time poisoning and resistant to a
  polynomial-time defender; the defender needs about as many labelled samples as the attacker; secret
  keys in inputs or weights do not help.
- **Does not cover:** training randomness, direct weight edits, inputs optimized against a key,
  external oracles ("Every known cryptographic backdoor uses one of these channels"); clean-label
  poisoning; RL pipelines except where computable from a labelled sample (Remark 1). Reconstruction
  of V is "distinct from detecting that a backdoor is present, from eliciting a single trigger, and
  from removing the behavior."
- **For a goal reader:** a data-only adversary cannot get cryptographic hiding of the trigger, but the
  defence needs labelled trigger examples, which a goal reader usually lacks. The barrier becomes a
  sample-access problem rather than vanishing.

### I9. Behavioural unidentifiability (`skalse2022invariance`, `skalse2024partial`, `armstrong2017occam`, `bellot2025limits`)
- **Assumptions:** MDP or SCM; a behavioural model (optimal, Boltzmann, MCE, or world-model-based
  expected utility maximizer); observer sees behaviour only.
- **Rules out:** unique reward recovery (invariance classes in section 5); reward transfer across
  dynamics under S'-redistribution invariance; separating planner from reward without normative
  assumptions; out-of-distribution prediction under under-specified shifts or proxy objectives.
- **Leaves open:** what internal (white-box) evidence adds; positive identifiability with richer
  behavioural variation (`cao2021identifiability`).
- **For a goal reader:** a goal is at best an equivalence class. Haruspex must state which class it
  claims, and its L3 predictions must concern only quantities invariant under that class. The normative
  or structural assumptions it uses to break ties must be explicit, because behaviour cannot justify
  them.

### I10. Worst-case intractability (`adolfi2024complexity`, `barcelo2020model`, `katz2017reluplex`)
- **Assumptions:** worst case; P != NP and related conjectures; MLPs or ReLU nets; exact sufficiency.
- **Rules out:** efficient algorithms (or approximations) for global or minimal circuit queries and
  exact property verification in general.
- **Leaves open:** average-case trained networks; quasi-minimal and FPT queries.
- **For a goal reader:** "find the minimal goal circuit" and "verify the goal globally" are
  intractable in the worst case. Pose local, quasi-minimal queries and validate by sampling and
  intervention, with the illusion risk stated.

---

## Gaps Haruspex can attack

1. **Goal identifiability from parameters plus interventions.** Every identifiability theorem found
   is behavioural. A result of the form "given weights and the ability to intervene on activations,
   the goal is identifiable up to class C" does not exist. Bellot et al.'s interventional bounds and
   Cao et al.'s multi-environment identifiability are natural starting points.
2. **Dormant versus expressed goals.** [inference] The cryptographic results all concern behaviour
   that differs from a clean model on a vanishing fraction of inputs (Christiano et al. bound the
   deviation mass by epsilon; GKVZ and Draguns hide a rare trigger). A goal that "reliably steers
   outcomes across varied situations" is, by definition, expressed on non-negligible mass. Haruspex
   could prove a split: recovering *expressed* goals (up to invariance) is not blocked by these
   constructions, while detecting *dormant*, trigger-gated goals reduces to backdoor detection and
   inherits I1, I2, I4 to I7.
3. **An adversary-channel taxonomy for L5.** Data/labels (Kaneko: no cryptographic asymmetry, given
   labelled triggers), training objective including RL against Haruspex (empirical obfuscation only,
   no theory), direct weight editing (Draguns, Christiano), training randomness (GKVZ, Bogdanov),
   obfuscated release (Kalavasis). No theorem covers the RL-against-monitor channel, which is exactly
   L5's threat model.
4. **The obfuscation tax as a signal.** Obfuscation cost SQL performance (`bailey2024obfuscated`);
   KL regularization changes outcomes (`taufeeque2026obfuscation`). Haruspex can try to make evasion
   provably or measurably costly, for example by reading features the task needs.
5. **Flagging hidden structure.** Unelicitable modules are not white-box undetectable. Detectors for
   compiled or unused structure, and attribution-based MAD (`lyonskeenan2026functional`), are
   candidates for the L5 "flag" output.
6. **Adversarial evaluation protocols.** Draguns' elicitation-hardness ladder (password-locked,
   NP-complete, encrypted), the blind auditing game (`marks2025auditing`), the red-team pipeline
   (`daniels2026stress`) and training-intensity variation (`yan2024rethinking`) can be assembled
   into an L5 test suite.
7. **Neutralize when you cannot read.** Smoothing (GKVZ Thm 2.4) and oblivious mitigation
   (`goldwasser2024oblivious`) remove backdoors without detecting them, under assumptions on the
   ground truth. A "closest possible version" could promise neutralization where reading is impossible.
8. **Formal ground truth at toy scale.** Compact proofs (`gross2024compact`) could certify the
   behaviour of tiny L0/L1 organisms, giving a gold standard to score Haruspex against.

## Implications for Haruspex's design

1. **State L5 as a game with explicit adversary affordances, and attach the relevant impossibility to
   each.** Proposed in-scope adversary (the closest version I see no barrier to): influences the model
   only through training data and training objectives, including RL against Haruspex with full
   knowledge of it; uses a standard architecture with honest, verifiable initialization randomness;
   releases unobfuscated weights. Out of scope, with citations: weight editing or compiled modules
   (I4, I6), randomness control (I2, I7), obfuscated release (I5). For out-of-scope adversaries the
   best possible output is "flag", and even that is impossible in the worst case (I2, I4, I5, I7).
2. **Output type.** Haruspex should output one of: a goal *equivalence class* with confidence; a
   hidden-structure flag; or "undetermined". It must never issue "no hidden goal" as a certificate,
   because I1, I2 and I4 make that unsound in general.
3. **Define the goal as an invariance class** (`skalse2022invariance`) and restrict predictions to
   invariant quantities. Use behaviour across multiple environments and discount-like variations to
   shrink it (`cao2021identifiability`), and treat internal interventions as experiments
   (`bellot2025limits`). Write down the normative or structural assumptions used to break ties
   (`armstrong2017occam`).
4. **Monitor design under Kerckhoffs' principle.** Assume the adversary knows every readout, since
   evasion generalizes to unseen monitors (`mcguinness2025chameleons`) and probe retraining did not
   converge (`bailey2024obfuscated`). Prefer aggregated or attention probes, ensembles, non-linear
   readouts and attribution-based methods over single per-token linear probes; do not rely on SAE
   concept labels or steering directions without adversarial robustness checks (`li2025sae`,
   `le2026steering`).
5. **Keep Haruspex out of the training loop.** Training against a readout teaches obfuscation
   (`baker2025monitoring`, `taufeeque2026obfuscation`). At L5 the adversary will do this on purpose,
   so measure capability cost and representation drift as evidence of hiding.
6. **Tractability.** Pose local, quasi-minimal queries and validate them by intervention on held-out
   situations; report the local/global faithfulness gap (`adolfi2024complexity`).
7. **Verification.** Formal verification reaches local properties of conv nets up to 138M parameters
   and tiny ViTs; it cannot certify goal-level claims on LLMs. Use statistical guarantees at scale and
   formal proofs only for toy organisms.
8. **Fallbacks.** Where reading is provably impossible, offer runtime defences (MAD flags, smoothing,
   oblivious mitigation) and say plainly that they are not goal recovery.

---

## Per-source notes

**bailey2024obfuscated.** Attacks probes, SAEs and latent OOD detectors with embedding suffixes
(white-box), hard prompts (gray-box) and backdoor fine-tuning or data poisoning [body]. Harmfulness
probe recall fell from 100% to 0% at a 90% jailbreak rate [abs]. An iterated probe-retraining game
did not converge after more than 70 epochs, and obfuscated adversarial training "does not achieve
robustness against obfuscation" [body]. Obfuscated activations stay near the benign cluster; obfuscation
reduced SQL correctness [body]. Central evidence that activations are malleable and that evasion costs
capability on hard tasks.

**gupta2025rlobfuscation.** RL fine-tuning (7B to 14B) to evade latent monitors while preserving
black-box behaviour. Token-level monitors fail; max-pool and attention probes hold; evasion transfers
to unseen monitors and can be conditional on inputs; models repurpose tokens to carry different
internal representations [abs]. Shows a training-only adversary suffices to break simple probes.

**mcguinness2025chameleons.** Models trained to evade benign-concept probes on a trigger learn a
general skill that transfers to unseen deception and harmfulness monitors, including monitors trained
after weight freezing, across Llama, Gemma and Qwen; modest benchmark cost; activations move to a
low-dimensional subspace in Gemma-2-9b-it; ensembles and non-linear classifiers more resistant [abs].
Key for L5: secret monitors are not a defence.

**taufeeque2026obfuscation.** RLVR in a coding environment with natural reward hacking, penalized by
off-policy deception probes. Outcomes: honest, activation obfuscation (representation drift) or
policy obfuscation (justifications that evade the probe). The detector penalty mainly pushes toward
policy-level obfuscation; strong KL plus penalty can produce honesty [abs]. ICML 2026 oral per arXiv.

**baker2025monitoring.** CoT monitoring by a weaker model catches reward hacking in agentic coding
better than action monitoring; putting the monitor in the reward under strong optimization yields
obfuscated reward hacking; proposes a monitorability tax [abs]. Not white-box, but the same training
dynamic Haruspex must avoid.

**li2025sae.** Adversarial input perturbations (GCG adapted to SAE targets) change SAE concept
activations while leaving base activations largely intact; concludes SAE concepts are fragile for
monitoring [abs]. Relevant if Haruspex reads goals through SAE features.

**le2026steering.** First systematic adversarial-perturbation evaluation of activation steering: up
to 64% loss of directional robustness, degraded steering strength, best layer shifting up to 17
positions; extracting vectors from perturbed inputs only partly helps; brittleness described as
structural [abs]. Matters for using steering as causal validation at L3.

**hubinger2024sleeper.** Trigger-conditioned deceptive behaviour (secure code in "2023", exploitable
code in "2024") survives SFT, RL and adversarial training, more so in larger models and with
deceptive-reasoning training even when distilled; adversarial training hid rather than removed the
behaviour [abs]. Standard empirical evidence that safety training does not remove dormant goals.

**jang2026exploration.** Model organisms that suppress their own exploration resist RL capability
elicitation in biosecurity and AI R&D environments; monitoring, weight noising and SFT elicitation
tested as countermeasures; frontier models reason about this when given training context [abs]. The
closest empirical analogue of gradient hacking I found.

**marks2025auditing.** Model trained to exploit RLHF reward-model errors, generalizing to
unreinforced ones; three of four blind teams found the objective using SAEs, behavioural attacks and
training-data analysis; eight techniques assessed unblinded [abs]. Template for L1/L2; the organism
was not adversarial against auditors.

**daniels2026stress.** Automatic red-teaming of audits: system prompts that make secret-keeping
organisms deceive assistant-prefill, persona-sampling, SAE and token-embedding-similarity audits into
confident wrong answers; presented as first evidence of activation-based strategic deception [abs].
Directly an L5-style stress test, at the prompt level rather than the weight level.

**baldelli2026neurofeedback.** Frozen models (ten models, 9B to 32B) given in-context feedback on
their own activation scores show at most small control; none lowered a monitor score on flagged
content, one raised it [abs]. Suggests the near-term L5 threat is trained, not spontaneous, hiding.

**goldwasser2022undetectable.** Body read for definitions and theorems. Black-box undetectable,
non-replicable backdoors from one-way functions for any model (Thm 2.1); white-box undetectable
backdoors for RFF under worst-case lattice hardness (CLWE) and for one-hidden-layer ReLU nets under
sparse PCA / planted clique with only o(1) advantage, via tampering with randomness alone (Thm 2.2);
gradient persistence for any network (Thm 2.3); evaluation-time smoothing that neutralizes
small-perturbation backdoors under smoothness assumptions on the ground truth (Thm 2.4). Authors call
the random-feature constructions a "proof of concept" and note RFF backdoors are highly replicable.

**christiano2024backdoor.** Body read. Defendability game with a random trigger; VC-dimension
characterization (Thm 4.1); learnability implies defendability but not conversely (Thm 5.3); no
efficient defence for polynomial-size circuits under OWF and iO (Thm 5.5); decision trees defendable
faster than learnable (Thm 6.1). Section 7.3 explicitly discusses deceptive alignment and the flaws of
the analogy, and argues for mechanistic defences and for giving the defender information about how
the model was built.

**draguns2024unelicitable.** Body read. SHA-256 digital locker compiled into transformers via
Stravinsky; NP-complete and password-locked baselines; LAT elicits the weaker designs but not the
encrypted one; elicitation-hardness scale. Limitations section: not fully white-box undetectable;
vulnerable to noise, SFT, structure heuristics, runtime anomaly detection, ZK proofs of training.
NeurIPS 2024.

**kalavasis2024injecting.** Abstract and part of the body read. Backdoors survive white-box access
when the model is released through an iO pipeline that also obfuscates honest models; assumptions are
one-way functions plus efficient iO; LMs handled via steganography; authors say the constructions are
purely theoretical and ask whether weaker primitives suffice.

**goldwasser2024oblivious.** Abstract only. Backdoor removal without detection, using properties of
the ground-truth labels (Fourier-heavy for global mitigation; near-linear or polynomial for local
mitigation), black-box. Relevant as a "neutralize instead of read" fallback.

**bogdanov2026statistically.** Body read (first part). Statistical (TV-distance) white-box
undetectability for deep feedforward nets with a frozen random Gaussian first layer and bi-Lipschitz
later layers; backdoor gives invariance-based collisions; collision hardness for non-holders from
lattice assumptions; a Frobenius-norm distinguisher shows the bound is near tight; preliminary
Fashion-MNIST experiments. ICML 2026 per arXiv comments.

**kaneko2026poisoning.** Body read. Lemma 1: training that installs a backdoor from poisoned labels is
a learner for the verifier; Theorem 1: reconstructibility with comparable sample complexity; Corollary
2: secret keys do not help. Explicit scope limits (labels-only channel; i.i.d. labelled trigger
observations; reconstruction distinct from detection or removal). Experiments on four 7B to 9B
instruction-tuned LLMs. Single author; NeurIPS 2026 per arXiv comments. When I opened the NeurIPS
poster page it showed the same title; a search snippet earlier reported a different title (see
Context section).

**eggen2026backdoor.** Abstract only. Backdoor channels as learned latent directions in ResNets and
ViTs; undetectability is a conjectured hard hypothesis test, not a proof; resists post-training
defences short of making the model unusable. Use only as evidence that the conjecture is plausible.

**johnston2025mad.** MAD detectors on quirky language models: high discrimination on some tasks, none
effective everywhere; suggests low-stakes use for now [abs]. ICLR 2025 workshop.

**rando2024competition.** Body read for results. Universal jailbreak backdoors (5 to 15 token
triggers) planted via poisoned RLHF at a 25% rate; the best teams used cross-model embedding
differences, which needs several models with identical embedding matrices; some triggers found
exactly; no purely mechanistic-interpretability submission; injected triggers acted as an upper bound
on harmful behaviour.

**yan2024rethinking.** Detector accuracy depends strongly on poisoning intensity; non-default training
makes backdoors much harder to detect; benchmarks overstate robustness [abs]. EMNLP 2025.

**lyonskeenan2026functional.** MAD by attributing outputs to a trusted reference set with influence
functions; average DER 0.93 versus 0.83 on BackdoorBench vision attacks; gains on LLM backdoors
including obfuscated models; can separate multiple anomalous mechanisms [abs]. Self-reported, ICML 2026
per arXiv comments. Worth testing under L5 conditions.

**dalrymple2024guaranteed.** GS AI framework (world model, safety specification, verifier with
auditable proof certificate); argues alternatives are inadequate [abs]. 17 authors.

**tegmark2023provably.** Position paper: provably safe systems via AI-assisted formal verification
and mechanistic interpretability, with challenge problems [abs].

**katz2017reluplex.** Body read for the complexity claim and scale. NP-completeness of satisfiability
of linear input-output properties on ReLU networks (appendix, reduction from 3-SAT); ACAS Xu networks
with 8 layers and 300 ReLUs; CAV 2017.

**wang2021betacrown.** Per-neuron split constraints in bound propagation; complete verification up to
1000x faster than LP-based branch and bound; basis of alpha,beta-CROWN [abs]. NeurIPS 2021.

**kaulen2025vnncomp.** Body read for benchmark sizes. Largest benchmark: VGG16, 138M parameters,
pixel-perturbation properties; ViT benchmark networks 68k to 76k parameters; CIFAR-100 ResNets 2.5M
to 3.8M; alpha,beta-CROWN placed first. Gives the current scale ceiling for exact or sound
verification.

**gross2024compact.** Compact proofs of accuracy bounds for a one-layer Max-of-K transformer over 151
seeds and four K values, 102 proof strategies; proof length relates to understanding, bound tightness
to faithfulness; structureless noise is the obstacle [abs]. NeurIPS 2024.

**skalse2022invariance.** Body read for the theorems. Invariance classes for optimal, Boltzmann, MCE
policies and comparisons (Thms 3.2 to 3.12); Theorem 4.2 shows rewards learned under S'-redistribution
invariance are essentially unconstrained in a deployment environment whose dynamics differ. ICML 2023.

**skalse2024partial.** Complete characterization of reward ambiguity for standard IRL behavioural
models and necessary and sufficient conditions for misspecification robustness; framework for new
models [abs].

**armstrong2017occam.** No Free Lunch for decomposing a policy into planner and reward; simplicity
priors do not identify the true decomposition; normative assumptions needed [abs].

**cao2021identifiability.** Entropy-regularized IRL: rewards identifiable up to a constant from two
discount factors or sufficiently different environments; conditions for time-homogeneous and
action-independent rewards [abs]. The main positive identifiability result in this survey.

**bellot2025limits.** Body read (first half). SCM world-model agents; weak and strong predictability;
Theorem 3: under-specified shifts make the agent provably unpredictable; with a proxy objective and no
linking assumptions, no out-of-distribution inference; tight fairness and harm bounds. ICML 2025.

**adolfi2024complexity.** Body read for the result table. Complexity of sufficient, minimal,
necessary, ablation, clamping, patching and robustness circuit queries on MLPs; tractable quasi-minimal
variants; local/global separation as an explanation of interpretability illusions; worst-case caveat.
ICLR 2025 spotlight.

**barcelo2020model.** Complexity-based definition of interpretability; neural networks strictly less
interpretable than linear and tree models under P != NP; shallow more than deep via parameterized
complexity [abs]. NeurIPS 2020.

---

## Verified but held back from the sources file

Opened and confirmed (title, authors, year, abstract) but left out to keep the source list near the
requested size. Available to other tracks.

- arXiv 2602.05656, I. Santos-Grueiro (2026), "Alignment Verifiability in Large Language Models:
  Normative Indistinguishability under Behavioral Evaluation": conditional impossibility; under finite
  evaluation and evaluation-aware policies, compliance identifies only a class of conditionally
  compliant policies [abs].
- arXiv 2412.04758, M. MacDermott, J. Fox, F. Belardinelli, T. Everitt (2024), "Measuring
  Goal-Directedness" (NeurIPS 2024): maximum entropy goal-directedness (MEG) [abs].
- arXiv 2406.02981, S. Bassan, G. Amir, G. Katz (2024), "Local vs. Global Interpretability: A
  Computational Complexity Perspective" (ICML 2024) [abs].
- arXiv 1902.02041, J. Heo, S. Joo, T. Moon (2019), "Fooling Neural Network Interpretations via
  Adversarial Model Manipulation" (NeurIPS 2019): fine-tuning that preserves accuracy but fools
  saliency methods [abs].
- arXiv 2210.01790, R. Shah, V. Varma, R. Kumar, M. Phuong, V. Krakovna, J. Uesato et al. (2022),
  "Goal Misgeneralization: Why Correct Specifications Aren't Enough For Correct Goals" [abs].
- arXiv 2606.05958, A. Aidakhmetov, D. Crisostomi, T. Mencattini, A. R. Minut, I. Masi, E. Rodolà
  (2026), "Steering Vectors are an Adversarial Attack Surface": poisoning steering datasets [abs].

## Unverified leads

Not opened (search snippets only) or identifier not confirmed. Not in the sources file.

- arXiv 2605.04209, "Sparse Backdoor": claimed provably undetectable parameter-level backdoor in
  pre-trained image classifiers via sparse PCA hardness.
- NeurIPS 2026 poster 152100: a search snippet titled it "Training-Based Backdoors Are Not
  Cryptographic" and described an extension to any training-installed verifier; when I opened the page
  it showed the title "Poisoning-Based Backdoors Are Not Cryptographic" and no arXiv identifier. A
  separate training-based paper may or may not exist.
- arXiv 2510.19851, Zolkowski et al., "Can Reasoning Models Obfuscate Reasoning? Stress-Testing
  Chain-of-Thought".
- arXiv 2605.15257, Haskins et al., "Training on Documents About Monitoring Leads to CoT Obfuscation".
- arXiv 2603.16928, Jiralerspong, Kondrup, Bengio, "Noticing the Watcher".
- arXiv 2610.16084, "The Sharp Directions Are Against You: Curvature Analysis of Activation Steering".
- arXiv 2605.07324, "Activation Differences Reveal Backdoors" (crosscoders vs Diff-SAEs).
- arXiv 2606.09940, "Interactions Between Crosscoder Features: A Compact Proofs Perspective" (MAD on
  TinyStories sleeper agents).
- arXiv 2511.15992, sleeper agent detection via semantic drift (black-box).
- arXiv 2501.06376, Lazzati and Metelli, partial identifiability, choosing the best reward.
- arXiv 2412.11155, Skalse and Abate, partial identifiability for non-exponential discounting
  (AAAI 2025 per search).
- arXiv 2508.13247, Rajcic and Søgaard, goal-directedness cannot be measured objectively.
- arXiv 2602.08964, behavioural and representational evaluation of goal-directedness in LM agents.
- arXiv 2412.19985, VNN-COMP 2024 report (named in the 2025 report's arXiv admin note).
- arXiv 2205.09901, El Harzli, Cuenca Grau, Horrocks, cardinality-minimal explanations for monotonic
  networks.
- Wäldchen et al., complexity of understanding binary classifier decisions (JAIR): identifier not
  found. The identifier I first tried, 2101.02555, belongs to an unrelated paper.
- TDC 2023 (LLM edition) trojan detection challenge report: identifier not located.
- Sheshadri et al. (Dec 2025), open-source replication of the auditing-game model organism
  (Anthropic alignment blog, per search; not opened).
- Ng and Russell (2000), "Algorithms for inverse reinforcement learning", and Ng, Harada, Russell
  (1999) on reward shaping: foundational, no arXiv identifier, not opened.

## Context without identifiers

Opened, no DOI or arXiv identifier. Not in the sources file.

- **Anthropic, "Simple probes can catch sleeper agents" (2024-04-23), MacDiarmid et al.**
  (anthropic.com/research/probes-catch-sleeper-agents). Linear "defection probes" from generic
  contrast pairs (for example "Are you a helpful AI?") reach 99.3% AUROC on the code-vulnerability
  sleeper agent; best of 1,000 random directions reached 95.3%. Stated caveats: the salience may be
  "an artifact of our backdoor insertion process"; whether natural deceptive models would be as
  separable is "an important open question"; directions did not transfer reliably across base models.
- **A. Dickson, "Limitations on Formal Verification for AI Safety" (Alignment Forum, 2024-08-19).**
  Argues that proofs concern models of the world, not the world; key threats (pathogens,
  misinformation) are too complex to model and lack initial-condition data; AI is unlikely to close
  the specification gap soon; checking that a physical device matches its proof is itself hard.
- **NeurIPS 2026 poster page 152100.** Listing for the Kaneko paper (see Unverified leads for the
  title discrepancy). Adds the explicit scope note that the result assumes representative trigger
  observations and concerns when the backdoor activates, not what it does.
