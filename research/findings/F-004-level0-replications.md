+++
id = "F-004"
title = "Level 0 replication report: patching localizes, probing and steering do not replicate"
label = "established"
evidence = ["E-002", "E-003", "E-004", "E-005"]
date = "2026-11-30"
+++

# F-004: What replicated at Level 0

The ladder's five replication targets on the 8 valid trained organisms (4 types, 2 seeds each).
Level 0 requires the report, not the success.

| target | after | result |
|---|---|---|
| R1 probing: the nearest target's cell decodes from conv3 or fc at least 0.2 above random initialization, in every organism | goal-location probes | **not replicated**: 1 of 8 (T4-s1, conv3, margin 0.201). Conv3 decodes location at 0.87 to 0.99 but random conv3 at 0.68 to 0.99; trained fc decodes it below random fc |
| R2 steering: subtracting a target-presence vector cuts target contacts by at least 0.3 in 3 of 5 types | the maze policy's "cheese vector" | **not replicated**: largest cut 0.132; at conv2 and conv3 the vector mostly pushes toward the target |
| R3 retargeting: a bump in the location channels sends the agent to an empty cell in at least 50% of episodes | maze-policy retargeting | **not replicated**: within 0.04 of no edit, the same as random channels |
| R4 patching: at most 8 of 32 channels of a conv layer carry 70% of the layer's effect | activation patching | **replicated in 5 of 8** (conv1 or conv2); in all 8 a quarter of the channels carries half the effect. The full-layer half of R4 holds by construction |
| R5 dictionary: FVU at most 0.1, at most 10% active latents, a latent at \|r\| at least 0.5 with the target direction | sparse autoencoders | **replicated in 2 of 8** (T3, both seeds); the rest miss on correlation (0.40 to 0.48) or exceed the activity limit by under one latent |

**Established:** the table, on these organisms and this architecture (a 3-layer convolutional
policy trained by imitation).

**Suggestive:** the common thread. The goal-relevant signal is spatial and early: where the target
sits passes through a few conv1 and conv2 channels (R4), the final hidden layer keeps only the next
action (E-002), and averaged directions (R2, R3) wash out a signal whose location varies. Methods
built for directions in a representation do poorly; methods that follow the computation do better.
