---
type: paper
title: "SHAPE: Discrete Supervision and Parallel Continuous Streams for Learning Dexterous Manipulation from Egocentric Human Data"
short: SHAPE
authors: [Yaping Li, Zhihong Liu, Jiacheng Li, Yi Yang, Wenchao Yue, Mingzhe Ye, Xiangcheng Liu, Yiyang Chen, Haotian He, Qi Zhang, Haonan Wang, Dahua Lin, Zhijie Deng]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.24585
website: https://li-yaping.github.io/SHAPE/
code:
categories: [foundation-model, dexterous-manipulation]
keywords: [VLA, egocentric video, human video, dexterous hand, bimanual manipulation, flow matching, action representation, cross-embodiment, robot pretraining data, pi0.5]
tldr: "A dexterous VLA (Qwen3-VL-4B + 0.6B flow-matching expert) pretrained on 2.8k h of egocentric human data and 228 h of bimanual robot teleop. The backbone also predicts discrete FAST tokens of the end-effector chunk, and the expert outputs two executable streams, EEF (human + robot labels) and joint (robot labels only). In a matched 2×2 study FAST is the bigger lever (+0.22–0.33 six-task score); SHAPE's joint stream scores 0.80 vs 0.63 for π0.5, and its EEF stream reaches 35% on three tasks learned from human demos alone."
status: to-read
tier: A
tier_why: "Representative: egocentric human data + FAST tokens for a dexterous VLA; the stream result travels"
idea: human-data-vla
added: 2026-12-10
reviewed: 2026-12-10
cover: figs/fig1-overview.webp
related:
  - id: t-rex
    note: Also Sharpa hands + egocentric human pretraining for a dexterous bimanual VLA, but adds touch; SHAPE has no tactile input and names that as why connector reinsertion stays at 2/20
  - id: touchwam
    note: Pools human and robot data via shared action formats at much larger scale (8k h) and adds touch; SHAPE instead uses a shared EEF token vocabulary plus a joint stream that only robots supervise
  - id: dap
    note: Same company (Sharpa) and robot setup with two 22-DoF hands; DaP composes teleop snippets with a coding agent instead of pretraining a VLA, and also uses π0.5 as the baseline
  - id: dex-x
    note: Another Sharpa-hand route from human video to robot; DEX-X retargets reconstructed hand–object motion into sim RL, SHAPE trains a VLA on retargeted EEF labels
  - id: wam-ttt
    note: Learns from egocentric human video for dexterous bimanual tasks via test-time training; compare its human-video-only steering with SHAPE's H2R fine-tuning (35%)
  - id: vpp2
    note: SHAPE's training-only Wan2.1 video head is a small dose of the video-prediction objective that VPP2 builds the whole policy around
  - id: robottt
    note: Also benchmarks against GR00T N1.7 on bimanual tasks
---

## Summary

**Problem.** Egocentric human recordings are cheap, but they carry no robot joint labels. Tracked hands can only be retargeted to end-effector (EEF) targets: wrist pose plus fingertip positions.

That raises two questions:

1. How should EEF-only human data supervise a robot policy?
2. At deployment, should a dexterous robot read out EEF (then IK) or joints?

**Idea.** SHAPE (*Supervision from Human Action tokens with Parallel Executable streams*) answers each with one design choice:

| Question | SHAPE's answer |
|---|---|
| How to supervise with human data | The VLM backbone also predicts **discrete FAST tokens** of the EEF chunk (one vocabulary for human and robot), as an auxiliary loss |
| How to act | One flow-matching expert with **two executable streams**: EEF (human + robot labels) and joint (robot labels only) |

**Contribution.** Most of the paper is a matched **2×2 study** (± human data, ± L<sub>FAST</sub>) with architecture, robot data and budget fixed. It spans 1,680 real-robot trials plus RoboCasa GR-1 in sim, and adds gradient and representation analyses of *why* tokens help.

{{video: https://li-yaping.github.io/SHAPE/assets/video/overview.mp4 caption="Project page: overview video"}}

## Method

![Paper Fig. 2: architecture. Human and robot data feed a Qwen3-VL backbone that predicts FAST tokens; the action expert outputs parallel EEF and joint streams.](figs/fig2-architecture.webp)

{{viz: viz/pipeline.html height=540 caption="Pipeline: switch between pretraining and the two fine-tuning regimes; click a box for details (drawn by Claude; numbers from the paper)"}}

### Model

| Part | Details |
|---|---|
| Backbone | Qwen3-VL-4B (0.42B vision tower + 4.02B LM, 36 layers), trained end to end |
| Action expert | 0.6B flow matching, 36 layers, each reading the backbone KV at the same depth; 10 Euler steps |
| Chunk | 64 steps at 60 Hz (1.07 s); 50 executed; actions relative to the current state, in the wrist frame |
| EEF stream (55-d) | Per side: wrist 3 + rotation 6 + 5 fingertips × 3; plus 7 torso/neck |
| Joint stream (65-d) | 2 × 7 arm + 2 × 22 hand + 7 torso/neck |
| Training-only heads | FAST tokens (DCT + BPE, 1,024 vocab), Wan2.1-T2V-1.3B video head, text loss |

An attention mask keeps the two streams from seeing the instruction, the FAST tokens or each other. So FAST shapes the shared backbone, but the expert never reads the tokens.

### Loss

$$L = L_{FM}^{EEF} + m_J \, L_{FM}^{joint} + 0.1\,L_{FAST} + 1\cdot L_{video} + 0.2\,L_{text}$$

$m_J$ masks the joint loss on human samples. Human EEF flow matching is down-weighted by 0.5 to temper noisy retargeted hands.

### Data

| Source | Hours | Episodes | Tasks | Labels |
|---|---|---|---|---|
| Egocentric human (head-mounted device, MANO → retargeted) | 2,811 | 73.1k | 320 | EEF only |
| Robot teleop (2 × 7-DoF arms, 2 × 22-DoF hands) | 228 | 10.5k | 105 | EEF + joint |

Pretraining samples the two sources 1:1, for 40k steps at batch 1,152.

### Two downstream regimes

| Regime | Demos | L<sub>FAST</sub> in fine-tuning | Stream deployed |
|---|---|---|---|
| Robot demos (6 real tasks, RoboCasa GR-1) | 196–447 robot demos per real task | Kept (each model keeps its pretraining losses) | Joint, directly |
| Human-to-robot, H2R (3 real tasks) | 188–1,187 human demos, **zero robot demos** | Disabled for all models | EEF → IK |

## Key Results

![Paper Fig. 1: overview. Pretraining data, dual-stream readout, and headline results.](figs/fig1-overview.webp)

{{viz: viz/results.html height=510 caption="Results: six real tasks (toggle stream), the 2×2 ablation across four benchmarks, H2R transfer, RoboCasa GR-1 (paper Tables 2–4)"}}

### Headline numbers

| Benchmark | SHAPE | π0.5 | GR00T N1.7 | w/o both |
|---|---|---|---|---|
| Six real tasks, joint (score) | **0.80** | 0.63 | 0.51 | 0.42 |
| Strict full completions, six tasks | **76/120** | 61/120 | 51/120 | — |
| H2R, EEF (3 tasks) | **21/60 (35%)** | — | — | 0/60 |
| RoboCasa GR-1, 24 tasks | **72.2%** | 64.8% | 62.6% | 62.0% |

Both baselines are fine-tuned on the same 65-d joint actions for 30 epochs. π0.5 saw no human data in pretraining. GR00T N1.7 saw about 20k h of egocentric human video, 7× SHAPE's.

### The 2×2 (six real tasks, joint stream)

|  | no L<sub>FAST</sub> | + L<sub>FAST</sub> |
|---|---|---|
| **no human** | 0.42 | 0.64 |
| **+ human** | 0.47 | **0.80** |

- **L<sub>FAST</sub>** adds +0.22 without human data and +0.33 with it.
- **Human data** adds +0.05 without FAST but +0.16 with it (p = 0.002). On binary tasks: 76.3% → 90.0%.
- The same ordering holds for H2R (FAST +23.3 pts, p = 0.004; human +28.3 pts, p < 0.001) and GR-1 (human +7.0, FAST +2.6).

{{video: https://li-yaping.github.io/SHAPE/assets/video/tasks/close-bottle-cap_side.mp4 caption="Close Bottle Cap: SHAPE joint stream, 20/20 (project page)"}}

### Where it still fails

Connector reinsertion is the shared bottleneck. Final insertion succeeds in only 0–3 of 20 trials for every method, SHAPE included (2/20 on both USB and Type-C).

SHAPE's gain on these tasks comes from the earlier stages. Its joint stream is the only model to unplug and re-grasp in 20/20 trials on both connectors.

{{video: https://li-yaping.github.io/SHAPE/assets/video/tasks/reinsert-usb_side.mp4 caption="Reinsert USB (project page)"}}

## Which stream to deploy?

![Paper Fig. 4: H2R tasks learned from human demonstrations alone.](figs/fig4-h2r.webp)

The answer flips with the fine-tuning data.

| Fine-tuned on | Joint stream | EEF stream (via IK) |
|---|---|---|
| Robot demos | **Wins in 23 of 24 model–task pairs** (+0.17–0.28 score) | Loses |
| Human demos only | **0/240** trials across all four models | **32/240** |

**Why joint wins with robot demos.** Open-loop errors are the same: right wrist 11.6 vs 11.5 mm, fingertips 4.8 vs 4.9 mm. The authors blame IK: 15 fingertip coordinates under-constrain a 22-DoF hand, so small EEF errors become large joint errors in closed loop.

**Why joint fails with human demos.** Retargeted human arm postures are out of distribution for the robot.

- No retargeted human posture is within 10° of a robot posture: median nearest distance 38° vs 6° between robot episodes.
- Replaying the joint offsets Δq leaves the hand 10.3 cm from the grasp target.
- The joint stream replays the demo motion and barely adapts to object position. The EEF stream reaches for wherever the object is.

{{video: https://li-yaping.github.io/SHAPE/assets/video/h2r/pick-eggplant_human.mp4 caption="Pick Eggplant: one of the human demonstrations used for H2R fine-tuning (project page)"}}

{{video: https://li-yaping.github.io/SHAPE/assets/video/h2r/pick-eggplant_side.mp4 caption="Pick Eggplant on the robot after human-only fine-tuning: SHAPE EEF stream, 10/20 (project page)"}}

Most H2R failures happen at the grasp: the hand reaches the object but closes too loosely to lift it.

## Why tokens? Gradients and representations

![Paper Fig. 6: matched-task nearest neighbors and probes across backbone layers.](figs/fig6-representations.webp)

### FAST tokens keep action gradient flowing into the backbone

- At 30k steps L<sub>FAST</sub> carries **70% (human) / 93% (robot)** of the LM's gradient energy, and never below 47% during training.
- It does not fight flow matching: the cosine between the FAST and FM gradients on the LM stays between −0.15 and +0.28.
- On the expert, the EEF and joint FM gradients align more over training (cosine +0.25 → +0.84). That fits the claim that human data reaches the joint stream through shared weights.

### Representations become more action-aware and more cross-domain

| Metric (backbone prefix mean) | w/o FAST | SHAPE |
|---|---|---|
| Linear probe R² on human actions | 0.089 | 0.143 |
| Robot→human probe transfer r | 0.205 | 0.281 |
| Human frame's 10 nearest robot frames from the same task (chance 33%) | 37% | **57%** |

### Control: is it just gradient magnitude?

A fixed-weight continuous L1 head lets its gradient fade to 0.11–0.13× that of L<sub>FAST</sub>. So the authors rescale it 7–10× to match L<sub>FAST</sub>'s gradient throughout pretraining.

{{viz: viz/tokens-vs-continuous.html height=550 caption="Gradient-matched continuous head vs FAST tokens: probes vs closed loop (paper Table 5, Table S9)"}}

The continuous head wins the linear probes, but cross-domain task structure (40% vs 57% neighbors) and every closed-loop test follow SHAPE:

| Closed-loop test | Cont. head | SHAPE | p |
|---|---|---|---|
| H2R | 18.3% | 35.0% | 0.055 |
| Robot demos, 3-task score | 0.35 | 0.75 | < 0.001 |
| GR-1 | 68.9% | 72.2% | 0.001 |

Decoding SHAPE's own FAST tokens as actions at test time is worse than the expert: 15% of robot windows are invalid, and on valid ones the right wrist is 1.4 mm worse. Tokens work as a training target, not an output.

## Limitations (per the authors)

The paper has no limitations section. Constraints it states elsewhere:

- **No tactile feedback** and no close-up servoing, so millimeter-tolerance connector insertion stays at 0–3/20 for every method.
- H2R failures are mostly loose grasps, from **morphology and kinematic gaps that retargeting doesn't bridge**.
- The joint stream **can't learn from human-only demos**; human data reaches it only through shared weights.
- Future work: scale to larger human video corpora and more robot embodiments.

## Claude's Take

> [!claude] The headline "beats π0.5" is mostly FAST + human data together, not either alone
> Without human data, SHAPE's joint stream only ties π0.5 (0.64 vs 0.63). Without FAST, human data barely helps on the real robot (+0.05).
>
> The win needs both. That makes the paper's framing ("tokens are how you learn from human data") better supported than a generic "human data helps" claim.

> [!claude] The real-robot FAST effect also includes fine-tuning
> For the six robot-demo tasks, each model keeps its pretraining losses when fine-tuning. So "w/o FAST" lacks L<sub>FAST</sub> in *both* stages, and the +0.22–0.33 isn't purely a pretraining effect.
>
> The clean pretraining-only tests are H2R (+23.3 pts, L<sub>FAST</sub> off for all) and GR-1 (+2.6 pts). Those are smaller and noisier, but they point the same way.

> [!claude] The stream result is the most transferable finding
> Equal open-loop error (11.6 vs 11.5 mm) but a large closed-loop gap is a useful warning: offline action error is a poor proxy for which output space to deploy.
>
> Keeping both streams costs little and lets the same checkpoint serve robot-demo and human-demo pipelines. The IK explanation is plausible but not tested directly (e.g. with a better-constrained IK or more EEF keypoints).

> [!claude] H2R is a proof of concept, not yet a capability
> 35% over three pick/stack tasks, with Stack Cups at 3/20 and up to 1,187 human demos per task. That shows transfer is possible, but this is far from the contact-rich tasks in the robot-demo set.
>
> The more convincing H2R number is the contrast: 0/60 without both ingredients.

> [!claude] More human video isn't the explanation
> GR00T N1.7 pretrains on roughly 7× more egocentric human video (about 20k h) and still trails both SHAPE and π0.5 on the real robot (0.51). How the human data supervises the backbone seems to matter more than how much of it there is.
>
> The caveat: GR00T also differs in architecture and robot data, so this isn't a controlled comparison.

> [!question] Which hand and how the human data was captured
> The paper says 22-DoF hands and the authors are from Sharpa, but it never names the hand model. It says only "head-mounted device" for the human recordings. Neither the device nor the dataset is identified, and no code or data release is linked.

## Discussion Log

- **2026-12-10**: Initial write-up.

## My Notes

## Related Work to Read

- FAST (Pertsch et al., RSS 2025): the DCT + BPE action tokenization SHAPE uses as its auxiliary target
- Knowledge Insulating VLAs (Driess et al., NeurIPS 2025): discrete-token backbone training paired with a flow-matching expert, on robot data
- Emergence of Human to Robot Transfer in VLAs (Kareer et al., RSS 2026): also trains a VLA backbone on discrete action tokens from human data, but alongside flow matching without separating the two, which is the gap SHAPE's 2×2 targets
- EgoMimic (Kareer et al., ICRA 2025): co-training on egocentric human data

## TODO

- [ ] Read Knowledge Insulating VLAs: how much of SHAPE's FAST effect is already known on robot-only data?
- [ ] Compare SHAPE's H2R tasks with [[wam-ttt]]'s human-video steering on matched task difficulty
