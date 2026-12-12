---
type: paper
title: "OpenDexGrasp: Open-vocabulary Task-Oriented Dexterous Grasping"
short: OpenDexGrasp
authors: [Jiyao Zhang, Junhan Wang, Tianyu Wang, Zeyuan Chen, Anthony Bolton, Yitong Peng, Hao Dong]
year: 2026
venue: CoRL
arxiv: https://arxiv.org/abs/2609.18117
website: https://opendexgrasp.github.io/
code: https://github.com/opendexgrasp/OpenDexGrasp
categories: [dexterous-manipulation, datasets-benchmarks]
keywords: [dexterous hand, task-oriented grasping, functional grasping, open-vocabulary, affordance, flow matching, VLM, grasp synthesis, teleoperation, data generation]
tldr: "Generates a 22-DoF dexterous grasp directly from a free-form task instruction, three object views and a point cloud: Qwen3-VL-4B hidden states condition a flow-matching DiT, and a point-level affordance head supervises the same latent only at training time. Trained 'coverage then alignment' on 1.24M auto-synthesized, VLM-labelled grasps then 27.4k teleoperated + transferred ones; beats a CLIP-conditioned DexGraspNet 2.0 on penetration volume (≈4× lower) and simulated hold success (68.1% vs 50.9% functional-seen), and 72% vs 59% grasp-and-lift on a real Sharpa Wave hand."
status: to-read
tier: B
tier_why: "Instruction-conditioned dexterous grasp generation; grasp stability, not task success"
added: 2026-12-10
reviewed: 2026-12-10
cover: figs/fig1-overview.webp
related:
  - id: grasps-to-dexterity
    note: Also scales synthetic dexterous grasps (Dexonomy) for learning; G2D turns them into trajectories, OpenDexGrasp labels them with task language
  - id: affordart
    note: Affordance as supervision over object geometry; AffordArt bakes grasp affordances into generated assets, OpenDexGrasp uses them as an auxiliary training head
  - id: shape
    note: Same backbone recipe (Qwen3-VL-4B + flow-matching action expert) and Sharpa hands, but for full manipulation policies instead of one-shot grasp poses
  - id: do-as-i-do
    note: Both target the 22-DoF Sharpa Wave hand; Do as I Do gets functional hand–object poses from human video rather than teleop + VLM labels
  - id: dex4d
    note: "Complementary halves: Dex4D learns task-agnostic post-grasp control from point tracks, OpenDexGrasp picks the task-appropriate grasp"
---

## Summary

**Problem.** Dexterous grasp generators are good at *holding* things, not at holding them *the right way for a task* (kettle by the handle to pour, knife away from the blade). The paper asks for open-vocabulary, task-oriented grasp generation: instruction + images + geometry → one executable high-DoF grasp.

**Core idea.** Treat affordance and grasp pose as two supervision views of one shared latent, not as a cascade. The affordance map is predicted only during training; at test time the grasp is generated directly, with no affordance-then-optimize step.

**Contributions.**

| Piece | What it is |
|---|---|
| OpenDexVerse | Dual-source data: OpenDex-Scale (1.24M synthetic grasps, VLM-labelled) + OpenDex-Align (27.4k teleop + transferred grasps) |
| C2A recipe | Pretrain on Scale ("coverage"), continue on Align ("alignment"); same model and losses |
| OpenDexGrasp | Qwen3-VL-4B + PointNet++ + flow-matching DiT action expert + auxiliary point affordance head |

![OpenDexGrasp overview: OpenDexVerse data, open-vocabulary instruction, task-oriented grasps on a real arm](figs/fig1-overview.webp)
*Paper Fig. 1. Two data sources feed one generative model that outputs task-oriented grasps.*

## Method

### Data: coverage then alignment

![OpenDexVerse construction pipeline](figs/fig2-data-pipeline.webp)
*Paper Fig. 2. Top: BODex synthesis + 3-view rendering + VLM labels. Bottom: Manus-glove teleop on one instance, then DeepSDF shape interpolation transfers contacts to sibling instances.*

| Subset | Source | Categories | Instances | Grasps | Functional share |
|---|---|---|---|---|---|
| OpenDex-Scale | BODex synthesis + VLM annotation | 105 | 1.11k | 1.24M | 44.93% |
| OpenDex-Align | Teleop + category transfer | 95 | 2.77k | 27.42k | 68.02% |

- **Objects** come from Omni6DPose (153 categories → 105 graspable), split by size into 185 category–size pairs.
- **Scale labels**: a GPT model sees 3 grasp views + 3 object views + per-link contact percentages and returns functional yes/no, 5 grasp descriptions, 5 task instructions.
- **Align**: 159 pairs × 10 teleop grasps = **1,590 actually teleoperated**. OakInk-style transfer (DeepSDF latent interpolation, contact transfer, refinement, 300-step SAPIEN settle) adds **25,835**. So ~94% of "Align" is transferred, not demonstrated.

### Model

![OpenDexGrasp architecture](figs/fig4-architecture.webp)
*Paper Fig. 4. Images + instruction → Qwen3-VL hidden states; point cloud → geometry token; the action expert cross-attends to the VLM and outputs the grasp.*

- **Action**: 31-D = wrist translation (3) + 6D rotation (6) + 22 joints. Horizon 1 (a single pose).
- **Action expert**: 18-block DiT, π0-style. Even blocks cross-attend to 18 selected Qwen layers; odd blocks self-attend over [geometry token, 8 query tokens, noisy action]. 32 Euler steps at inference.
- **Affordance head**: the geometry token queries VLM features, gets propagated back to PointNet++ point features, decoded to per-point scores. Loss = focal + Dice, weight λ_aff = 0.3.
- **Training**: 2M steps, AdamW; the Qwen interface gets a 60× smaller learning rate (5e-7 vs 3e-5).

## Key Results

{{viz: viz/results.html height=510 caption="Simulation (Table 2), ablations (Tables 3, 7) and real-robot results (Table 4); switch metric with the buttons"}}

**Simulation (functional splits).**

| | SIV ↓ | PD ↓ | SR ↑ | GPT-5 ↑ | Human ↑ |
|---|---|---|---|---|---|
| DexGraspNet 2.0*, seen | 5.12 | 1.04 | 50.88 | 6.48 | 6.10 |
| **Ours, seen** | **1.28** | **0.39** | **68.07** | **7.43** | **7.85** |
| DexGraspNet 2.0*, unseen | 6.86 | 1.62 | 43.22 | 5.87 | 5.37 |
| **Ours, unseen** | **1.39** | **0.48** | **62.96** | **6.98** | **6.62** |

- Penetration volume is about 4× lower (3.7–4.9× across splits); the baseline's grows on unseen objects, ours barely moves.
- **Direct generation beats affordance → optimization** (appendix Table 7): 71.65% vs 49.15% SR, 0.93 s vs 2.84 s per grasp, with the *same* predicted affordance.
- **Real robot** (Franka + Sharpa Wave, 10 objects × 10 trials): 72.0% vs 59.0% grasp-and-lift. GPT-5 score 7.5 vs 6.7, human 7.7 vs 6.5.

![Qualitative comparison with DexGraspNet 2.0*](figs/fig5-qualitative.webp)
*Paper Fig. 5. Same instruction, both methods. The baseline often grasps the object stably but not at the functional part.*

## What matters: Ablations

| Removed | SR change | Human score change | Reading |
|---|---|---|---|
| Pretrained VLM (→ CLIP) | −14.4 | −1.52 | Biggest physical hit: SIV 1.31 → 5.15 |
| Scale data (reduced) | −11.1 | −0.89 | SD jumps 1.20 → 9.76 cm |
| Affordance head | −4.2 | −1.05 | Mostly semantic |
| Align stage | −2.3 | −1.64 | Barely changes stability, biggest drop in naturalness |

The pattern is clean: **Scale data and the VLM buy physics; Align data buys "looks like a human would hold it."**

## Limitations (per the authors)

- Part-grounding errors from the VLM propagate to the grasp.
- Open-loop: one grasp pose, no tactile feedback or closed-loop correction.
- OpenDex-Align is small relative to household-tool diversity.
- Failure cases: thin objects (keyboard, frisbee, flower pot) get penetration; fine functional regions (the shampoo pump) are approached but fingertips miss the exact spot.

## Claude's Take

> [!claude] "SR" is grasp stability, not task success
> Simulated SR freezes the hand at the predicted pose and checks whether a 0.1 kg object moves < 0.2 m in 2 s. Real SR is "grasp and lift." Neither tests whether the grasp *supports the task*. The only functional signal is the perceptual score (GPT-5 + raters). The headline 68% vs 51% is a better grasp generator, not demonstrated better tool use.

> [!claude] The functional judge shares a family with the labeller
> OpenDex-Scale's functional labels and instructions come from a GPT annotator. The functional evaluation is GPT-5 plus "internal lab members" (20 participants, 30 sampled groups). A model trained to match GPT-written task descriptions being scored by GPT-5 is partly circular. The human scores agree in direction, but raters are in-house.

> [!claude] One baseline, built by the authors
> The only comparison is DexGraspNet 2.0 with CLIP features concatenated, trained by the authors on their data. That baseline has no VLM, so part of the gap is "Qwen3-VL-4B vs CLIP" (the own ablation shows CLIP costs 14 SR points). The cleaner result is the appendix one: same affordance, generate vs optimize, 71.65% vs 49.15% and 3× faster.

> [!claude] The real-robot protocol is generous
> Predicted poses that would hit the table are discarded by hand until 10 valid ones exist, and every grasp gets a fixed +0.05 rad squeeze. Per-object n = 10, so most per-object gaps are one or two trials; Small Bucket is a tie on SR and the baseline wins its perceptual scores.

> [!question] How much was "reduced OpenDex-Scale"?
> Table 3's scale ablation doesn't say what fraction of the 1.24M grasps was kept, so the data-scaling claim has one unlabelled point.

## Discussion Log

- **2026-12-10**: Initial write-up.

## My Notes

## Related Work to Read

- DexGraspNet 2.0 (the adapted baseline) and BODex (the synthesis pipeline behind OpenDex-Scale)
- OakInk: the contact-transfer recipe used to expand teleop grasps
- [[dex4d]]: what to do after the grasp

## TODO

- [ ] Check the released OpenDexVerse on Hugging Face for the functional/non-functional label quality
