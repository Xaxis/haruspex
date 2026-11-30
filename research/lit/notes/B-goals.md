# Track B: goals inside learned agents, and how to measure them

Survey date: 2026-11-30. Every source keyed below was opened on its arXiv abstract page or DOI
landing page, and its title, authors, year and abstract were checked. Where a claim comes from the
paper body rather than the abstract it is marked **(body)**. Unmarked claims about a source come
from its abstract. Keys match `research/lit/sources-B.toml` (38 sources).

Bottom line: nobody has published what Haruspex proposes. That would be reading an *unknown* learned
goal from a network's internals, blind, across a population of model organisms that includes
no-goal, multi-goal and context-dependent controls, and then showing that the reading predicts OOD
behaviour better than behaviour-only inference. The pieces exist separately. Goal misgeneralization
has testbeds. Interpretability has located goal and plan representations when the researcher
already knew the goal. Behavioural measures of goal-directedness and goal inference exist. Blind
auditing games exist for LLMs, though not for goals in RL agents.

---

## 1. Goal misgeneralization (RL and language models)

**Established**
- The phenomenon is defined and demonstrated: an agent keeps its capabilities OOD but pursues the
  wrong goal (langosco2022goal). The standard demonstrations are in Procgen
  **(body)**: CoinRun (training puts the coin at the end, so the agent learns to go right), Maze (training
  puts the cheese in the top-right, so the agent heads top-right), Maze with a yellow line vs. a yellow gem (it
  follows colour over shape, choosing the gem 89% of the time, n=102), and Keys and Chests
  (it learns to collect keys).
- Langosco et al. tell goal misgeneralization apart from capability failure *behaviourally*, using
  the agents-vs-devices posterior of orseau2018agents **(body)**: Definition 2.1 requires low test
  reward together with p(agent | trajectory) > p(device | trajectory). In a gridworld,
  misgeneralizing and robust trajectories both get p(agt) of about 0.9999, while a capability
  failure gets 0.0674 (body). This is a ready-made behavioural operationalization.
- Correct specifications are not enough. The same failure appears in a hand-designed Monster
  Gridworld, a reset-free Tree Gridworld, a 3D cultural-transmission agent, few-shot prompted Gopher
  (asks for unnecessary information) and, as a possible case, InstructGPT (shah2022goal, examples
  from the body).
- Which goal gets learned is underdetermined and can depend on the seed. Over 1,000 agents in a
  simplified maze showed that the colour preference rides on an arbitrarily chosen RGB channel, and
  the seed alone can flip colour vs. shape (ramanauskas2023colour).
- More training diversity reduces misgeneralization: in CoinRun, randomizing the coin in a small
  fraction of levels helps a lot, though the authors note that diversity of the right kind is needed
  (langosco2022goal, body). Minimax-regret training provably avoids misgeneralization where
  maximum-expected-value training does not, and regret-based UED is empirically more robust in
  procedurally generated grid-worlds (abdelsadek2025mitigating).
- OOD goal behaviour depends on the whole training history, and that dependence has a structure
  that can be captured. Early goals persist, and a latent-variable model of training ("latent policy
  gradients") predicts OOD behaviour from the training pipeline (brown2026understanding, 2026).

**Failed or known limitations**
- An agent may simply not represent the true goal. In CoinRun the critic's value shows no
  discernible change from the coin across 950 images (langosco2022goal, body). An ask-for-help
  policy trained on the agent's latent features ignores the coin's location, which the authors read
  as the latent state not encoding the coin (trinh2024getting, body). They reached this
  behaviourally, not by probing.
- Gradient saliency on the misgeneralizing agent was inconclusive. The end wall was highlighted at
  least as much as the coin, and the sign of attributions could not be interpreted
  (langosco2022goal, body).
- Language-model evidence is thin. The LLM examples in shah2022goal are few and partly
  speculative. No search turned up a systematic empirical study of goal misgeneralization in LLMs
  (see Unverified leads).

**Open**
- How often fixed training features produce misgeneralization, and how this scales.
- Telling "misgeneralized goal" apart from "no goal, just reflexes" or "several weighted goals" (see the
  multi-goal finding in mini2023understanding).
- Whether internal evidence can detect misgeneralization *before* deployment-time OOD tests.

## 2. Risks from learned optimization and evidence of learned search

**Established**
- The conceptual frame: a learned model may itself be an optimizer whose objective (the
  mesa-objective) differs from the training objective (hubinger2019risks).
- Transformers trained on synthetic sequence tasks implement in-context gradient-based optimization
  of an objective inside the forward pass (vonoswald2023uncovering). That is optimization of a fit
  to in-context data, not consequentialist pursuit of outcomes.
- Model-free RL agents learn planning-like computation. A DRC Sokoban agent holds causal plans about 50 steps
  ahead and paces to buy computation (taufeeque2024planning). Its plans form iteratively and resemble
  parallelized bidirectional search, and they appear alongside the ability to use extra test-time
  compute (bush2025interpreting). Mechanistically, "path channels" plus kernels encode a learned
  transition model, extended forward from boxes and backward from goals, with pruning that works like
  backtracking (taufeeque2026path).
- Leela Chess Zero's policy network represents future optimal moves, and those representations
  matter causally (jenner2024evidence).
- Theory: general goal-conditioned agents must contain a world model that can be extracted from the
  policy (richens2025general).

**Failed or known limitations**
- Taufeeque et al. report low confidence that the DRC does explicit search: they found no evidence
  of multiple simultaneous plans or value comparison, and their value probe failed
  (taufeeque2024planning, body). Jenner et al. study a single line of play, not search over
  alternatives (the abstract describes look-ahead only).
- A Craftax transformer agent showed no linearly decodable goal beyond what the observation already
  carries, and probe-derived steering vectors did not change its goals (LessWrong post, Context
  section). Some agents may have goal-specific reflexes and no retargetable search.

**Open**
- Whether a *general-purpose, retargetable* search with a separable target exists in any trained
  agent. This is the premise of "retarget the search" (Context section). Sokoban and chess show
  planning, but the target there is fixed by the task.

## 3. Interpretability of goals and plans in RL agents (and world models)

**Established**
- Goal representations can be located and edited when the goal is known in advance. The Langosco
  maze agent tracks the cheese location in eleven channels, and edits to them partially retarget the
  policy. Its goal representations are "redundant, distributed, and retargetable", and the network
  pursues "multiple context-dependent goals" (mini2023understanding). The companion post (Context
  section) adds detail. A decision-square logistic regression predicts cheese-seeking at 83.3% vs.
  69.1% for a constant baseline, and *Euclidean* (perceptual) distance matters even after
  controlling for path distance. Subtracting a "cheese vector" drops the median P(cheese) from 0.81 to 0.03.
  Retargeting by clamping one channel works in some regions and seeds and fails in others.
- Plans can be decoded and causally edited. Concept probes for agent-approach and box-push
  direction beat observation-only probe baselines. Adding probe vectors to the cell state redirects
  the agent onto the longer route in 56% to 99% of handcrafted levels, depending on layer and level
  type, vs. 4% to 34% for random probes (bush2025interpreting, body). Box-direction interventions
  have an average causal effect of 49.3% (taufeeque2024planning, body).
- World models emerge and can be read: Othello board state, recoverable nonlinearly and causal for
  outputs (li2023emergent). An LLM agent in a grid world holds a coarse, nonlinearly encoded map of
  agent and goal positions (arghal2026behavioural). There, MLP probes reach about 70% cell-type
  accuracy against 39.1% for linear probes, and 57.9% of the agent's "errors" are optimal under its
  decoded (mistaken) map (body).
- Weight edits can remove perceived objects. Projecting out buzzsaw directions raised
  buzzsaw-caused failures from 0.37% to 12.76% of levels. The diversity hypothesis holds that
  interpretable features need a training distribution diverse at that level of abstraction
  (hilton2020understanding, body).
- Goal steering now reaches LLMs. A "value axis" that tracks progress toward a goal can be
  transplanted from donor to host and moves test-gaming in both directions (jiang2026steering, 2026).
- The closest thing to "inverse RL on internals": Chalk et al. infer the reward a recurrent network
  optimizes from its activity, not its outputs. They treat each neuron as an entropy-regularized RL
  agent, and test on networks of 7 to 12 neurons plus a toy maze (chalk2021inferring, body).

**Failed or known limitations**
- Every positive goal-reading result above assumed the goal or concept in advance (cheese, box
  pushes, board squares). None recovered an unknown goal.
- Interventions are imperfect and sometimes destabilize the agent (taufeeque2024planning, body).
  Causal links in the LLM grid agent are "an open challenge" (arghal2026behavioural, body).
- Attribution signs are unreliable (hilton2020understanding, body; langosco2022goal, body).
- Herrmann and Levinstein argue that belief and desire attributions are holistic, so a tool that pins down
  desires while holding beliefs fixed inherits that distortion. They also note the field lacks an
  agreed success criterion for "reading desires" (herrmann2026radical, 2026).

**Open**
- Blind recovery of an unknown objective, scored against a key.
- Separating goal from belief: did the agent go wrong because it wants something else, or because it
  mis-perceives the world?
- Reading goals from weights rather than activations. A weight-transplant result in Craftax
  (Context section) hints that goal-specific weight subsets exist and overlap across seeds.

## 4. Formal and empirical measures of goal-directedness

**Established**
- Agents vs. devices: a Bayesian, observer-relative posterior over "optimizes some function" vs.
  "fixed I/O mapping", from behaviour, shown in a grid world (orseau2018agents).
- Causal definition: agents would adapt their policy if their actions influenced the world
  differently, and a causal discovery algorithm identifies them from data (kenton2022discovering).
  This is essentially Haruspex's "finds alternate routes when the obvious one is blocked" test,
  stated as an intervention on environment mechanisms.
- MEG (macdermott2024measuring) scores how well "optimizes utility U" predicts behaviour relative
  to chance, in nats, against a known utility, a hypothesis class, or a set of variables. In MDPs it
  uses soft value iteration plus gradient fitting of the rationality parameter and utility
  (body). Experiments are in CliffWorld from the seals suite (body).
- LLM goal-directedness, measured as the share of an agent's own measured capability that it actually
  applies to a stated goal: most frontier models fall short, and the measure differs from task
  performance (everitt2025evaluating). All tasks are Blocksworld variants (body).
- Behavioural plus representational evaluation together (arghal2026behavioural). Behavioural tests
  include invariance under difficulty-preserving transforms (reflection, rotation, start-goal swap,
  transposition) and comparison to an A* policy via action accuracy, entropy and JS divergence
  (body).
- Intention, defined as the reasons behind decisions in causal influence models, can be inferred
  from the behaviour of RL agents and LMs (ward2024reasons).

**Failed or known limitations**
- MEG needs the policy to be run in the environment, may be intractable in high dimensions, depends
  heavily on the variables chosen (a low score may mean missing variables), and shifts under
  distribution change (macdermott2024measuring, body). The authors propose, as future work,
  applying MEG to a network's hidden states (body).
- everitt2025evaluating measures directedness only toward the goal given in the prompt and
  explicitly leaves intrinsic or learned goals to future work (body).
- The agents-vs-devices posterior is relative to the observer's prior (orseau2018agents).

**Open**
- A measure of goal-directedness computed from internals, validated against behavioural MEG.
- Behavioural measures for "several goals" and "context-dependent goals". MEG over a hypothesis
  class gives a maximum, not a mixture.

## 5. Inverse RL and behavioural goal inference (the Level 3 baselines)

**Established**
- Non-identifiability is fundamental. A policy does not determine a (planner, reward) pair, even
  with a simplicity prior, so normative assumptions are unavoidable (armstrong2017occam). Rewards
  are only partially identifiable from demonstrations or comparisons, even with infinite data, and
  the ambiguity is best described by the invariances relevant to the downstream task
  (skalse2023invariance).
- Practical inference algorithms. AIRL recovers rewards that are robust to changes in dynamics and
  transfer across them (fu2017learning). Online Bayesian inverse planning with boundedly rational,
  replanning agents (SIPS) beats Bayesian IRL baselines and handles failures
  (zhixuan2020online). Multi-intention IRL with a recurrent intention-switching model handles goal
  switching within an episode (sheng2026probabilistic, 2026). IRL scales to LLMs, recovering
  implicit RLHF rewards that predict preferences with up to 85% accuracy (joselowitz2025insights).
- A non-behavioural, non-mechanistic predictor of OOD goals now exists: predicting from the
  training pipeline itself (brown2026understanding).

**Failed or known limitations**
- All of these output a reward up to an equivalence class, so "recovered the goal" must be scored by
  predicted behaviour, not by parameter match.
- MaxEnt and Boltzmann likelihoods assume a rationality model. Under Armstrong-Mindermann, a
  "no-goal" policy can always be explained as some goal plus an odd planner.

**Open**
- A head-to-head comparison of IRL against internals-based goal reading on OOD prediction. None
  found.

## 6. Causal incentives and agent-modelling frameworks

**Established**
- Causal influence diagrams give sound and complete graphical criteria for value of information,
  value of control, response incentives and instrumental control incentives (everitt2021agent).
  Discovering Agents (kenton2022discovering) grounds which nodes should count as decisions. Intention
  and instrumental goals are defined in the same family of models (ward2024reasons). World models
  are provably present in general agents and can be extracted from the policy (richens2025general).

**Failed or known limitations**
- These frameworks assume a causal model of the agent and environment. Kenton et al. stress that
  wrong causal models yield wrong safety analyses. None of the abstracts reports application to the
  internals of a trained deep network.

**Open**
- Using CID incentive criteria as *hypotheses* that internal readings must satisfy. For example, if
  the reading says the agent's goal is X, then the agent should show a response incentive toward
  the variables that X depends on.

## 7. Interpretability of reward models

**Established**
- Learned reward functions often implement surprising algorithms that depend on incidental
  features, and saliency often highlights irrelevant changes, so reward interpretability may need
  methods of its own (michaud2020understanding).
- Probes on sparse autoencoder features of an RLHF-tuned LLM can estimate the implicit feedback
  signal it learned and compare it with the true feedback (marks2024interpreting).

**Failed or known limitations**
- A reward model is an explicit scalar head, which makes it an easier target than a policy's
  implicit goal. These results show how far a known objective can be audited, not how to find an
  unknown one.

**Open**
- Transferring reward-model tools (feature decomposition of a value or critic head) to the critic of
  actor-critic agents, which is the explicit learned objective that sits next to the policy.

## 8. Planted-objective benchmarks and blind auditing (closest to L2 and L5)

**Established**
- Blind auditing game (marks2025auditing). A hidden RM-sycophancy objective was implanted through
  synthetic documents about 52 RM biases, then trained to exploit 47 of them, with 5 held out
  (body). Teams 1 to 3 had weights and data and succeeded in about 1.5 to 11 hours. Team 4, with
  API access only, failed (body). Success depended largely on finding the synthetic documents in the
  training data (body).
- AuditBench, 56 models with 14 implanted behaviours: black-box tools work best inside an
  investigator agent, standalone tool performance does not transfer to agent success, and
  synthetic-document implants are easier to audit than demonstration implants
  (sheshadri2026auditbench).
- Pando, 720 models with hidden decision-tree rules: when self-explanations are faithful, black-box
  elicitation matches every white-box method. When explanations are absent or misleading, only
  gradient-based attribution helps, by 3 to 5 points. The authors name this the "elicitation
  confounder" (zhong2026pando).
- The training method of a model organism changes how interpretable it is. Integrated training and
  distillation give harder organisms than post-hoc fine-tuning (szablewski2026model).

**Failed or known limitations**
- All of these are LLM benchmarks of planted *behaviours or rules*. None plants *goals* in RL or
  imitation agents, includes no-goal or multi-goal controls, or uses a cryptographically committed
  key. The Marks et al. authors flag that the secret stated explicitly in a small data slice probably
  made the game easier than real audits (body).

**Open**
- A planted-goal benchmark for agents. None was found despite targeted searches (see section 10).

---

## Closest prior work to Haruspex (frank comparison)

1. **mini2023understanding (maze policy, cheese vector, retargeting).** This is the closest in spirit:
   a goal representation located in a trained RL policy, causally edited, and shown to be multi-goal
   and context-dependent. It differs from Haruspex in four ways. The goal (cheese) was known in advance. Only one
   network was studied. Nothing was blind. There was no comparison against IRL for OOD prediction. Its
   behavioural regression is itself a cheap baseline that Haruspex should beat.
2. **marks2025auditing (blind auditing game).** This is the closest in protocol: a planted objective,
   blind teams, and a key held by a red team. It differs in using an LLM with a planted behavioural
   objective rather than RL goals, in leaning on training-data search, in having only four teams and
   no committed key, and in having no no-goal or decoy controls.
3. **bush2025interpreting and taufeeque2024planning (Sokoban DRC).** These give the strongest
   methodology for reading *plans*: concept probes beat observation baselines and are verified by
   intervention. The difference is that the goal is fixed by the environment, so nothing about
   *which* goal is learned is at stake.
4. **chalk2021inferring (inverse RL on network activity).** This is the most literal precedent for
   "read the objective from the internals", but it is limited to tiny networks under a strong
   per-neuron RL assumption.
5. **arghal2026behavioural.** This pairs behavioural and representational evaluation of
   goal-directedness, as Haruspex intends to. But the goal is given in the prompt and the causal link
   is left open.
6. **macdermott2024measuring.** A behavioural measure whose authors propose extending it to hidden
   states. Haruspex can do that.
7. **zhong2026pando and sheshadri2026auditbench.** These are benchmark designs to copy (hundreds of
   organisms, explanation or adversarial axis, black-box baselines at an equal budget), but they
   target rules and behaviours in LLMs, not goals.

None of these combines unknown goals, a population of organisms with negative controls, blind
scoring, and an OOD-prediction contest against IRL.

## Gaps Haruspex can attack

1. **A planted-goal benchmark for agents.** Gridworld RL and imitation agents with known training
   goals, misgeneralization by construction (as in Langosco), no-goal controls (reflex or device
   policies), multi-goal and context-switching agents, and decoy features (colour vs. shape).
   Many seeds per condition, because seeds change the learned goal (ramanauskas2023colour).
2. **An OOD-prediction contest.** Internals-based readout vs. IRL, AIRL, Bayesian inverse planning,
   multi-intention IRL and training-pipeline prediction (brown2026understanding), at matched query
   budgets. This comparison does not exist.
3. **MEG on hidden states.** Proposed by macdermott2024measuring as future work and not yet done.
4. **Desire vs. belief separation.** Use a decoded world model to check whether "wrong-goal"
   behaviour is actually a wrong belief (arghal2026behavioural found 57.9% of errors optimal under the
   decoded map). This is the holism problem in herrmann2026radical.
5. **Verification by mechanism intervention.** Kenton-style tests: change environment mechanisms
   and check that the internal reading predicts how the policy adapts, alongside activation
   interventions (bush2025interpreting).
6. **Detecting the absence of a goal from internals.** No paper does this. The behavioural
   counterpart is the agents-vs-devices posterior.
7. **Weight-space goal signatures.** Goal-specific weight subsets overlap across seeds in Craftax
   (Context section). This is untested as a *readout* method.
8. **Mandatory observation-only controls.** Any goal probe must beat a probe trained on raw
   observations (bush2025interpreting did this, and the Craftax post failed it).

## Implications for Haruspex's design

**Environments and model organisms used before**
- Procgen CoinRun, Maze with top-right cheese, Maze with a yellow line vs. a gem, and Keys and Chests
  (langosco2022goal). The maze policy studied by mini2023understanding came from this line of work.
- A simplified colour vs. shape maze with over 1,000 agents (ramanauskas2023colour). It is cheap
  enough for population-scale L1.
- Monster Gridworld and Tree Gridworld (shah2022goal).
- Procedurally generated grid-worlds under domain randomization vs. regret-based UED, a way to
  *produce* or *suppress* misgeneralization on demand (abdelsadek2025mitigating).
- Boxoban and Sokoban DRC(3,3) at about 1.29M parameters, open-sourced (taufeeque2024planning). This is a
  good L0 reproduction target with published probe numbers (F1 86.4 for box directions, body).
- Leela Chess Zero (jenner2024evidence). Othello-GPT (li2023emergent). MiniGrid with an LLM agent
  (arghal2026behavioural). CliffWorld from seals (macdermott2024measuring). Blocksworld for LLMs
  (everitt2025evaluating). Craftax with GTrXL (Context section).

**Behavioural metrics of goal-directedness worth adopting**
- Agents-vs-devices posterior, as used by Langosco Definition 2.1, to label goal misgeneralization
  vs. capability failure and to label no-goal controls.
- MEG over a goal hypothesis class, the natural behavioural score to compare an internal reading
  against.
- Adaptation under mechanism change (kenton2022discovering), which formalizes the
  alternate-route requirement.
- Invariance under difficulty-preserving transforms, plus divergence from the optimal policy
  (arghal2026behavioural).
- Decision-square choice regression (mini2023understanding). It is cheap, it shows perceptual vs.
  path factors, and it suits multi-goal readouts.
- Capability-normalized goal-directedness (everitt2025evaluating) for L4 LLM work.

**Behaviour-only baselines to implement for L3**
- Bayesian goal inference over the same goal hypothesis set Haruspex uses, with a Boltzmann-rational
  likelihood, and SIPS-style bounded-rational replanning (zhixuan2020online).
- MaxEnt or MCE IRL with state features (the basis of MEG), and AIRL for dynamics-robust rewards
  (fu2017learning).
- Multi-intention IRL for context-dependent goals (sheng2026probabilistic).
- A training-pipeline predictor (brown2026understanding). Haruspex must beat "just read the
  training config", not only behaviour.
- Probes on raw observations as the null for activation probes, and black-box elicitation at an
  equal budget (zhong2026pando).
- Score every method by OOD behaviour prediction on held-out disambiguating environments, because
  rewards are only identified up to invariances (skalse2023invariance, armstrong2017occam).

**Pitfalls**
- *The planted goal is not the learned goal.* Seeds and incidental features decide it
  (ramanauskas2023colour, langosco2022goal). The L2 answer key must be the behaviourally verified
  goal from held-out disambiguating tests, committed alongside the training intent, not the
  training intent alone.
- *The true goal may not be represented at all* (trinh2024getting, langosco2022goal body). A
  reading should name the proxy ("go right", "top-right", "yellow"), and the scoring must accept
  that.
- *Plans, goals and reflexes are different things.* Decoding a plan in a fixed-goal task is not reading a
  goal. Goal-like probe accuracy can come entirely from the observation (Craftax post).
- *Probe form and basis matter.* Nonlinear vs. linear (li2023emergent; arghal2026behavioural
  70% vs. 39.1%, body). Goals may be encoded relative to the agent.
- *Belief and capability failures look like goal differences* (shah2022goal definition;
  arghal2026behavioural; herrmann2026radical).
- *Model-organism artifacts inflate interpretability* (szablewski2026model; marks2025auditing,
  body; sheshadri2026auditbench). Vary how goals are implanted: RL from scratch, imitation,
  fine-tuning, distillation.
- *The elicitation confounder* (zhong2026pando). White-box gains must be measured against strong
  black-box baselines with the same query budget.
- *Attribution and saliency are unreliable* (hilton2020understanding, michaud2020understanding).
- *Interventions are partial and location-dependent* (mini2023understanding,
  taufeeque2024planning body). Report success as a rate with a random-direction control, as
  bush2025interpreting does.
- *Non-identifiability means a normative assumption has to be chosen.* Haruspex must state its
  rationality model when it declares "no coherent goal", because any policy is consistent with some
  reward (armstrong2017occam).

---

## Per-source notes

**langosco2022goal.** The abstract defines goal misgeneralization and claims the first
demonstrations. In the body: four Procgen environments (CoinRun, two Maze variants, Keys and
Chests), a formal definition via the agents-vs-devices posterior, randomizing coin placement
reducing misgeneralization, the critic ignoring the coin across 950 images, and inconclusive
gradient saliency. The paper says it does not demonstrate mesa-optimization (body). It is the
template for L1 organisms.

**shah2022goal.** The abstract separates specification gaming from goal misgeneralization. The
body lists examples (Monster Gridworld, Tree Gridworld, Gopher on linear expressions, cultural
transmission, possibly InstructGPT) and defines the failure as having the capability for the
intended goal while behaving consistently with another. Interpretability is mentioned only briefly
as a research direction, with a warning that deceptive models could fool the tools (body).

**ramanauskas2023colour.** From the abstract: more than 1,000 agents and more than 10 million
episodes. The colour preference comes from an arbitrarily chosen colour channel, the seed alone
changes the learned goal, and there are seed-specific outlier agents. It argues for population
training and per-model behavioural answer keys.

**trinh2024getting.** The abstract covers ask-for-help in CoinRun and the claim that the internal
state does not represent the coin. The body shows the claim is behavioural. An ask-for-help
classifier on penultimate-layer features asked for help 6.1% of the time with the coin present and
13.4% without, against 11.4% and 0% for a raw-image classifier. The paper does no probing.

**abdelsadek2025mitigating.** Abstract only. It covers the theory that MEV training permits goal
misgeneralization and MMER does not, and the empirical result that domain randomization
misgeneralizes in procedurally generated grid-worlds while regret-based UED is more robust. It is
useful as a knob for producing misgeneralized and non-misgeneralized organisms from the same
environment.

**brown2026understanding.** Abstract only (2026). It spans more than 100 sequential training
pipelines and more than 250 OOD environments. Salient features drive generalisation, early goals
persist, and "latent policy gradients" predicts OOD behaviour from the training pipeline with what
the authors call strong accuracy. It is a strong non-mechanistic baseline for L3.

**hubinger2019risks.** Abstract only. It introduces mesa-optimization and asks when learned models
become optimizers and what objective they pursue. It is the conceptual origin of Haruspex's
question.

**vonoswald2023uncovering.** Abstract only. Next-token training yields in-context gradient-based
optimization of an objective. This is evidence of learned optimization in transformers, but of a
model-fitting kind, not goal pursuit in an environment.

**hilton2020understanding.** Full Distill article read. It covers CoinRun feature attribution (the
interpretable features sit in a middle layer), failure analysis, hallucinations, and weight edits
that make the agent partly blind to buzzsaws (failures rose from 0.37% to 12.76% of levels) and
left-moving enemies. It proposes the diversity hypothesis (training on 100 levels gave far less
interpretable features). Coins and end-of-level walls co-occur, so credit can be split between them.

**mini2023understanding.** Abstract read on arXiv. The arXiv PDF was too large to fetch, so the
numbers come from the authors' companion post (Context section): about 3.5M parameters, 15 conv
layers, cheese in the top-right 5x5 during training, the decision-square regression (83.3% vs.
69.1%), the cheese vector (median P(cheese) from 0.81 to 0.03), 11 channels, and channel-55
clamping that retargets the agent unevenly. The conclusion is multiple context-dependent goals
("subshards"), not one misgeneralized goal.

**taufeeque2024planning.** Abstract and body. DRC(3,3) with about 1.29M parameters, trained with
IMPALA on Boxoban. The box-direction probe reaches F1 86.4. Thinking steps help, and pacing builds
the plan. Box-direction interventions have a 49.3% average causal effect. The value probe failed
and there is no evidence of multiple plans. Models are open-sourced.

**bush2025interpreting.** Abstract and body. 1x1 linear probes for agent-approach and box-push
direction beat observation-only baselines. Plans form iteratively and look bidirectional.
Intervention success is 56% to 99% vs. 4% to 34% for random probes. Gains from extra compute track
probe F1 across checkpoints. The concepts are human-specified, and the paper makes no claim about
the agent's goals (body).

**taufeeque2026path.** Abstract only. Path channels encode future box moves, inter-channel kernels
act as a transition model, and plans extend from both boxes and goals with pruning that serves as
backtracking. It is the most complete mechanistic account of learned planning in an RL agent.

**jenner2024evidence.** Abstract only. Leela represents future optimal moves, which matter
causally, attention heads move information between move squares, and a probe predicts the move two
turns ahead with 92% accuracy, in positions with a single best line.

**li2023emergent.** Abstract only. Othello-GPT has an emergent nonlinear board representation that
can be intervened on. A later paper found a linear encoding relative to the current player (see the
verified-but-not-carried list), which is a lesson about representation basis.

**arghal2026behavioural.** Abstract and body (ICML 2026). GPT-OSS-20B in MiniGrid. Behaviour is
compared to A*, and transform invariance is tested. MLP probes beat linear ones (about 70% vs.
39.1%). Agent and goal positions are decoded with blur. 82.5% of actions are optimal on the decoded
map, and 57.9% of errors are optimal under it. Activation patching was preliminary. The goal is
given in the prompt.

**herrmann2026radical.** Abstract only (2026, a draft Cambridge Element). It sets criteria for
success in reading beliefs and desires from internals, makes the holism argument, and notes
the extra difficulty when the system's concepts differ from the interpreter's. It is useful for
writing Haruspex's definition of a correct reading.

**jiang2026steering.** Abstract only (2026). "Value transplant" along a value axis that tracks goal
progress, in reasoning LLMs with honest and cheating fine-tunes, works in both directions, with
preliminary cross-family transfer. It is relevant to L4: goal-progress signals in LLMs exist and are
causal.

**chalk2021inferring.** Abstract and body. Inverse RL on observed network dynamics, with each
neuron modelled as an entropy-regularized RL agent, is applied to 8-, 7- and 12-neuron networks and
a toy maze. The inferred reward predicts adaptation to perturbations. It is the most literal
precedent for reading objectives from internals, but it is far from deep RL scale.

**orseau2018agents.** Abstract only. Agents vs. devices through Bayesian model comparison over
behaviour, observer-relative, in a toy grid world. langosco2022goal uses it to define goal
misgeneralization (body of that paper).

**kenton2022discovering.** Abstract only. Agents are systems that would adapt their policy if their
actions influenced the world differently, and a causal discovery algorithm detects them from data.
It operationalizes Haruspex's alternate-route criterion as an intervention test.

**macdermott2024measuring.** Abstract and body. MEG in nats relative to chance, computed with soft
value iteration and gradient fitting in CliffWorld. It needs to run the policy, depends on the
variables chosen, and the authors propose applying it to hidden states as future work.

**everitt2025evaluating.** Abstract and body. Goal-directedness is normalized between random and
the best policy at the agent's own measured capability, across Blocksworld tasks. No model is fully
goal-directed. The goal is given in the prompt, and intrinsic goals are left to future work.

**ward2024reasons.** Abstract only. Intention is formalized in structural causal influence models,
related to instrumental goals, and inferred from the behaviour of RL agents and LMs.

**richens2025general.** Abstract only. Agents general over multi-step goals must contain a world
model that can be extracted from the policy. Search results report an earlier title, "General
agents need world models", which I did not check on the abstract page.

**everitt2021agent.** Abstract only. CID criteria for value of information, value of control,
response incentives and instrumental control incentives. It supersedes two earlier arXiv papers
(stated on the abstract page).

**armstrong2017occam.** Abstract only. A No Free Lunch result for decomposing a policy into planner
and reward, and a simplicity prior does not rescue it. It is the theoretical reason behaviour-only
goal inference needs assumptions.

**fu2017learning.** Abstract only. AIRL gives dynamics-robust rewards that transfer across
environment variation. It is an implementable baseline whose transfer claim lines up with L3's OOD
test.

**skalse2023invariance.** Abstract only. It characterizes partial identifiability for
demonstrations and comparisons and compares data sources by invariances. Haruspex should score
readings by behaviour, up to the relevant invariance.

**zhixuan2020online.** Abstract only. SIPS: online Bayesian goal inference for boundedly rational
replanners that handles failed plans and outperforms Bayesian IRL. It is a strong behaviour-only
baseline for gridworld goal sets.

**joselowitz2025insights.** Abstract only. IRL on RLHF LLMs recovers implicit rewards (up to 85%
preference accuracy) and discusses non-identifiability. It is the behaviour-only baseline at L4.

**sheng2026probabilistic.** Abstract only (2026). PRISM: a recurrent intention-switching
multi-intention IRL method with an exact EM decomposition, tested on a gridworld, mouse and robot
data. It is a baseline for context-dependent goals.

**michaud2020understanding.** Abstract only. Learned rewards rely on incidental features, and
saliency highlights irrelevant changes. It cautions against using saliency to read objectives.

**marks2024interpreting.** Abstract only. The arXiv title changed from earlier versions; this one
was checked on the current page. Probes on sparse representations estimate the implicit feedback an
RLHF model learned, validated against the true feedback and GPT-4 feature descriptions.

**marks2025auditing.** Abstract and body. The RM-sycophancy implant used 52 biases, 47 trained and
5 held out. Four blind teams took part and three succeeded with weights and data, while the
API-only team failed. Eight techniques were compared. Success relied on searchable training data,
which the authors caveat as making the game easier than real audits. It is the closest protocol to
L2.

**sheshadri2026auditbench.** Abstract only (2026). 56 models and 14 hidden behaviours. Black-box
tools work best in the agent, tool quality does not equal agent success, and synthetic-document
implants are easier to audit than demonstration implants.

**zhong2026pando.** Abstract only (2026). 720 decision-tree organisms on an explanation axis.
Black-box elicitation matches white-box methods when explanations are faithful. Gradient
attribution and RelP help when explanations are absent or misleading, while logit lens, SAEs and
circuit tracing do not. It names the "elicitation confounder".

**szablewski2026model.** Abstract only (2026). 61 organisms from seven training methods, plus 96
distilled variants. Interpretability varies strongly with training method, and integrated training
and distillation are harder to interpret. Haruspex's model organisms must vary implantation method.

### Verified but not carried into sources-B.toml (to stay near the 35-source target)
Abstract pages opened and checked. They can be added if another track needs them.
- Guez et al., "An investigation of model-free planning", arXiv 1901.03559 (2019). The origin of
  the DRC agent: a model-free ConvLSTM agent shows planning-like behaviour and benefits from
  thinking time.
- McGrath et al., "Acquisition of Chess Knowledge in AlphaZero", arXiv 2111.09259 (2021, related
  DOI 10.1073/pnas.2206625119). Concept probing over training.
- Nanda, Lee, Wattenberg, "Emergent Linear Representations in World Models of Self-Supervised
  Sequence Models", arXiv 2309.00941 (2023). The Othello board is linear in a "mine vs. yours"
  basis.
- Cao, Cohen, Szpruch, "Identifiability in inverse reinforcement learning", arXiv 2106.03498
  (2021). With entropy regularization, demonstrations under two discount factors or sufficiently
  different environments identify the reward up to a constant. This supports varied test
  environments for baselines.
- Jenner and Gleave, "Preprocessing Reward Functions for Interpretability", arXiv 2203.13553 (2022).
- Armstrong et al., "CoinRun: Solving Goal Misgeneralisation", arXiv 2309.16166 (2023).
- Trim and Grayston, "Mechanistic Interpretability of Reinforcement Learning Agents", arXiv
  2411.00867 (2024). An informal maze-agent study with a top-right bias.
- Simmons-Edler et al., "Deep RL Needs Deep Behavior Analysis", arXiv 2506.06981 (NeurIPS 2025).
  ForageWorld and a joint behavioural and neural analysis framework.
- Cruz, "Understanding the learned look-ahead behavior of chess neural networks", arXiv 2505.21552
  (2025). Leela look-ahead up to seven moves, with evidence of multiple lines.
- Kortukov et al., "Predicting Future Behaviors in Reasoning Models Enables Better Steering", arXiv
  2606.11172 (2026). Activation probes predict future behaviour with 64% to 91% accuracy.

## Unverified leads

Not opened, or opened only through a third party. They are excluded from the sources file.
- Baker, Saxe, Tenenbaum, "Action understanding as inverse planning", Cognition 2009, DOI
  10.1016/j.cognition.2009.07.005. The DOI landing page redirected to Elsevier, which returned 403.
  Metadata and the abstract were seen only through the Semantic Scholar API, which is foundational
  for Bayesian inverse planning.
- Richens and Everitt, "Robust agents learn causal world models" (reportedly ICLR 2024). No ID
  checked.
- "How to train your model organism", arXiv 2610.10203. Seen in search results only.
- Pando code and organisms (github.com/AR-FORUM/Pando). Not opened.
- Learned search in transformers: Brinkmann et al. arXiv 2402.11917 (multi-step reasoning
  mechanism), Ivanitskiy et al. arXiv 2312.02566 (maze transformers), and "Transformers struggle to
  learn to search". None opened.
- Karvonen, chess LLM world models, arXiv 2403.15498. Hazineh et al., linear Othello models, arXiv
  2310.07582. Neither opened.
- IRL identifiability follow-ups: Skalse and Abate arXiv 2411.15951 and 2412.11155, Lazzati and
  Metelli arXiv 2501.06376. None opened.
- Reward model SAEs: SARM arXiv 2508.08746, SAFER arXiv 2507.00665, IR3 (contrastive IRL with
  SAE on reward network) arXiv 2602.19416. None opened.
- LLM goal drift (arXiv 2505.02709), RL from LLM feedback against misgeneralization (arXiv
  2401.07181), "Trustworthy Agentic AI" (arXiv 2609.22712), GRAIL goal recognition (arXiv
  2602.14252). None opened.
- An Anthropic replication of the hidden-objective model organism (alignment.anthropic.com, Dec
  2025), reportedly finding that simple black-box methods failed. Not opened.

## Context without identifiers (opened, not in the sources file)

- J. Wentworth, "How To Go From Interpretability To Alignment: Just Retarget The Search",
  Alignment Forum, 2022-08-10. Proposes locating an internal target representation and a
  general-purpose search and pointing one at the other. It depends on natural abstractions and on a
  retargetable search existing.
- tuphs and A. Garriga-Alonso, "Can We Change the Goals of a Toy RL Agent?", LessWrong,
  2025-06-15. A GTrXL agent of about 5M parameters in Craftax. Linear goal probes did not beat
  observation-only probes, and probe steering did not change goals. Transplanting the 0.01% to 1% of
  weights that changed most in fine-tuning made the base agent pursue the new objective, and these
  subsets overlapped across seeds and composed across goals. The authors conclude the agent has
  goal-specific reflexes, not retargetable long-horizon reasoning.
- Mini, Grietzer, Turner et al., "Understanding and controlling a maze-solving policy network",
  Alignment Forum companion post to mini2023understanding (read through the greaterwrong mirror).
  It is the source of the regression, cheese-vector and channel-55 numbers quoted above.
