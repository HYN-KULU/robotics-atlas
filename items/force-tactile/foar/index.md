---
type: paper
title: "FoAR: Force-Aware Reactive Policy for Contact-Rich Robotic Manipulation"
short: FoAR
authors: [Zihao He, Hongjie Fang, Jingjing Chen, Hao-Shu Fang, Cewu Lu]
year: 2025
venue: RA-L (IROS 2025)
arxiv: https://arxiv.org/abs/2411.15753
website: https://tonyfang.net/FoAR/
code: https://github.com/Alan-Heoooh/FoAR
video: https://youtu.be/XylnqvIt25s
categories: [force-tactile]
keywords: [contact-rich manipulation, force feedback, imitation learning, diffusion policy, point cloud, multimodal fusion, contact prediction, robustness evaluation, teleoperation]
tldr: Adds a 100 Hz force/torque branch to the RISE point-cloud policy, but lets a separate future-contact predictor decide how much of it reaches the action head; in free space the force slot is replaced by a learned neutral embedding. At deployment the same contact probability triggers a simple position nudge (6 mm) when contact is expected but too little force is felt. With 50 demos it scores 0.875 vs 0.500 (RISE) on wiping and 0.756 vs 0.377 on peeling.
status: to-read
tier: B
tier_why: "Force is phase-dependent: gate it with a contact predictor"
idea: force-as-output
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: force-policy
    note: Successor from the same group (Hongjie Fang first author). Replaces FoAR's gated fusion + position nudge with a separate 50 Hz force policy and explicit hybrid force-position control; FoAR is a baseline there and finishes 10–60%
  - id: force-modulated-dexterity
    note: Both add force feedback on top of position commands. FOMO-Dex corrects with an admittance law along hand-picked directions during teleop; FoAR learns when contact matters and nudges the action chunk at deployment
---

## Summary

### The problem

Vision-only policies cannot tell "touching" from "almost touching": RGB and point clouds barely change at contact (Fig. 1, left). Force/torque makes it obvious.

But force is useful only in some phases. In wiping, only the wipe needs it; picking up and placing the eraser do not. Feeding noisy F/T into every step can hurt those phases.

### The idea

Learn **when** force matters, and use that signal twice:

1. **During inference of the policy**: a future-contact probability $\phi$ gates the force feature. Low $\phi$ → force is swapped for a learned neutral embedding.
2. **During execution**: if $\phi$ says contact is expected but the sensor feels too little, push the action chunk slightly further along its direction.

The base policy is RISE (point-cloud diffusion policy from the same lab).

![FoAR overview](figs/fig1-overview.webp)
*Paper Fig. 1: vision alone struggles to tell contact from non-contact; FoAR predicts actions plus a future-contact probability ϕ, and reactive control refines the actions.*

### Main claims

| Claim | Evidence |
|---|---|
| Force helps contact-rich tasks | Table I (wiping, peeling), Table II (chopping) |
| Contact-gated fusion beats naive fusion | Force-token and force-concat variants in Table I |
| Predictor, reactive control and 100 Hz F/T all matter | Table III ablation |
| Robust to disturbances | Table IV, rewrite / move the whiteboard |

## Method

{{viz: viz/pipeline.html height=500 caption="FoAR architecture (click a block) and a step-through of Alg. 1 reactive control with the paper's thresholds (drawn by Claude)"}}

### Architecture

| Component | Design |
|---|---|
| Scene encoder | RISE: sparse 3D encoder + Transformer on the point cloud → $h^s_t$ (512-d) |
| Force encoder | Each 6-D F/T reading → 3-layer MLP token; 200 tokens (100 Hz, ~2 s) → Transformer → $h^f_t$ |
| Future contact predictor | ResNet-18 on the RGB image + MLP on F/T → concat → linear → $\phi \in [0,1]$ |
| Fusion | $h_t = [h^s_t;\ \phi\cdot h^f_t + (1-\phi)\cdot h^*]$, $h^*$ a learnable embedding |
| Action head | Diffusion head (as in RISE) → end-effector action chunk |

![FoAR architecture](figs/fig2-architecture.webp)
*Paper Fig. 2: point cloud encoder, force/torque encoder, future contact predictor and diffusion action head; scene and force features are fused under the predictor's guidance.*

### Training

- **Contact labels come for free.** A timestep is labeled "contact" if F/T exceeds a threshold $\delta_{demo}$ within a window around it.
- **Loss**: $\mathcal{L} = \mathcal{L}_{action} + \alpha\,\mathcal{L}_{predictor}$ (BCE), with $\alpha = 0.1$.
- **Why RGB for the predictor?** Lighter, and the paper says it determines contact as well as point clouds. F/T is added so the predictor can correct itself on unexpected contact.

### Reactive control (Alg. 1)

At each inference step:

1. If $\phi < 0.9$ → non-contact: store the chunk in the normal temporal-ensemble buffer.
2. If $\phi \ge 0.9$ → contact phase:
   - If force < 8 N **and** torque < 5 N·m, the contact is too weak.
   - Compute the chunk's average direction from the current pose, and shift the chunk by $\epsilon$ = 0.006 m along it.
   - Store it in a separate **contact buffer**.
3. Execute from whichever buffer matches the phase.

Two buffers keep contact and non-contact chunks from being averaged together.

![Algorithm 1](figs/alg1-reactive-control.webp)
*Paper Alg. 1: FoAR inference with reactive control.*

## Key Results

{{viz: viz/results.html height=520 caption="Wiping/peeling, chopping, ablations, disturbances, and FoAR's later results as a baseline in Force Policy (redrawn by Claude from the papers' tables, hoverable, with table views)"}}

### Setup

| Item | Value |
|---|---|
| Robot | Flexiv Rizon, Dahuan AG-95 gripper |
| F/T sensor | OptoForce, between flange and gripper |
| Camera | One RealSense D435 in front of the workspace |
| Workspace | 45 cm × 60 cm × 40 cm |
| Demos | 50 per task (40 for chopping), haptic teleoperation (RH20T system) |
| Trials | 20 per method (wiping, peeling); 10 for chopping, FoAR and RISE only |

![Tasks](figs/fig3-tasks.webp)
*Paper Fig. 3: Wiping (grasp eraser, wipe, place), Peeling (grasp peeler, peel cucumber, place), Chopping (grasp knife, cut pepper, place). Wiping (General) allows any whiteboard orientation.*

### Wiping and peeling (Paper Table I)

| Method | Wiping | Wiping (General) | Peeling |
|---|---|---|---|
| ACT | 0.275 | 0.250 | 0.120 |
| Diffusion Policy | 0.400 | 0.350 | 0.386 |
| RISE | 0.500 | 0.500 | 0.377 |
| RISE (force-token) | 0.575 | 0.600 | 0.487 |
| RISE (force-concat) | 0.475 | 0.675 | 0.524 |
| FoAR (3D-cls) | 0.175 | 0.200 | 0.270 |
| **FoAR** | **0.875** | **0.850** | **0.756** |

Scores: wiping 1 / 0.5 / 0 for full / partial / no erasure. Peeling = peeled fraction, normalized by the demo average (0.778).

- FoAR has 100% action success on grasping and on the contact operation in all three tasks.
- Naive force fusion gives small or mixed gains. Force-token *lowers* grasp success on wiping (85% vs 100% for RISE).
- **FoAR (3D-cls)**, which shares RISE's 3D encoder with the predictor, is worse than RISE. The paper's guess: the predictor and the policy need different visual features.

{{video: https://tonyfang.net/FoAR/static/videos/wipe_foar.mp4 caption="Project page: FoAR wiping"}}

### Chopping (Paper Table II)

| Method | # segments ↑ | Avg. norm. length ↓ | Std. ↓ | Place ASR |
|---|---|---|---|---|
| RISE | 1.8 ± 0.6 | 0.727 | 0.411 | 30% |
| **FoAR** | **3.9 ± 0.9** | **0.353** | **0.094** | **70%** |
| Demos (oracle) | 5.0 ± 0.0 | 0.200 | 0.056 | 100% |

Normalized length = segment length / pepper length. Lower and more uniform = better chopping.

{{video: https://tonyfang.net/FoAR/static/videos/chop_foar.mp4 caption="Project page: FoAR chopping"}}

## What matters: Ablations

### Design choices on Wiping (Paper Table III)

| F/T rate | Predictor | Reactive | Score | Wipe ASR |
|---|---|---|---|---|
| 100 Hz | – | ✓ | 0.650 | 85% |
| 100 Hz | ✓ | – | 0.650 | 80% |
| 2 Hz | ✓ | ✓ | 0.625 | 85% |
| 10 Hz | ✓ | ✓ | 0.800 | 100% |
| **100 Hz** | **✓** | **✓** | **0.875** | **100%** |

- Removing the predictor or the reactive step costs the same 0.225.
- The text says a contact *detection* variant "occasionally fails to make contact"; this is presumably the no-predictor row.
- 10 Hz is close to 100 Hz; 2 Hz is clearly worse. The paper calls 100 Hz a balanced compromise.

### Disturbances (Paper Table IV, Wiping General)

After the robot wipes, figures are rewritten, the board is moved, or both:

| Method | Original | Rewrite | Move | Rewrite + Move |
|---|---|---|---|---|
| RISE | 0.500 | 0.500 | 0.600 | 0.500 |
| RISE (force-token) | 0.600 | 0.450 | 0.500 | 0.600 |
| **FoAR** | **0.850** | **0.800** | **0.850** | **0.800** |

FoAR keeps 100% grasp and wipe success in every condition.

{{video: https://tonyfang.net/FoAR/static/videos/wipe_rewrite.mp4 caption="Project page: wiping after the figures are rewritten"}}

## Limitations (per the authors)

- Static force/torque thresholds may not hold in more complex environments.
- Plain end-effector position control limits adaptability; compliance or hybrid force/position control is future work.
- Only one arm and a parallel gripper; dual-arm, humanoid and dexterous-hand versions are future work.

## Claude's Take

> [!claude] The lasting idea is "force is phase-dependent"
> Gating force by predicted contact is simple and well supported. Naive token/concat fusion changes RISE's score by −0.03 to +0.18; the gated version adds 0.35–0.38.
>
> The 3D-cls result is the subtle one: the predictor needs its *own* encoder. A shared one is worse than no force at all (0.175 vs 0.500 on wiping).

> [!claude] "Reactive control" is a 6 mm nudge
> The deployment-time controller has no force target. It pushes the chunk 6 mm further when force is under 8 N and torque under 5 N·m, with all thresholds hand-set.
>
> Yet it is worth 0.225 score on wiping (0.650 → 0.875). So a sizable part of the headline gain comes from a hand rule, which the authors list as a limitation.
>
> This is exactly what [[force-policy]] replaces: a predicted frame, mask and reference wrench executed by a real hybrid controller.

> [!claude] Small evaluation, one baseline on chopping
> Chopping has 10 trials and compares only FoAR and RISE. Ablations and disturbance tests are on wiping only.
>
> The disturbance caption does not give trial counts. Treat Tables III–IV as directional.

> [!claude] How it aged
> In [[force-policy]] (same group), FoAR is re-run as a baseline on harder tasks with 6-DoF flange F/T. It reaches contact every time but finishes only 60% / 10% / 40% / 20%.
>
> Its Fig. 5 force curve on Sticker Hard fluctuates well below the demo force. The successor's diagnosis: low-frequency force-aware pipelines like FoAR lack reactivity for fast contact transients.

> [!question] Contact label window and thresholds
> The demo contact labels use a threshold $\delta_{demo}$ "within a surrounding time window around the current timestep", but neither $\delta_{demo}$ nor the window size is given. Whether the window looks only forward (true *future* contact) or both ways is unclear; check the code.

> [!question] Which "force" is thresholded?
> Alg. 1 compares force(f_t) < 8 N and torque(f_t) < 5 N·m. The paper does not say whether these are vector norms or a single axis.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

| Group | Papers |
|---|---|
| Base policy and data | RISE; RH20T (haptic teleoperation) |
| Multi-sensory fusion | Play to the Score (stage-guided fusion); See, Hear, and Feel; ManiWAV |
| Force in imitation learning | Adaptive Compliance Policy (ACP); ForceMimic; Bi-ACT |
| Successor | [[force-policy]] |

## TODO

- [ ] Check the code for $\delta_{demo}$, the label window and whether the thresholds use norms
- [ ] Watch the RISE vs FoAR peeling clips to see where RISE loses contact
