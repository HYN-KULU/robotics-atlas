---
type: paper
title: "DEX-X: Learning Visual-Tactile Dexterous Manipulation From Human Videos with Simulated Interaction"
short: DEX-X
authors: [Ruoqu Chen, Feixiang Ruan, Liu Cao, Zihao Wang, Botian Xu, Shiqin Tong, Jiajun Liu, Mingzhi Pei, Chenyu Zhang, Wanli Xing, Kaifeng Zhang, Mengdi Xu]
year: 2026
venue: CoRL 2026
arxiv: https://arxiv.org/abs/2609.07747
website: https://dexx-code.github.io/dexx-code/
code: https://github.com/gcfy63821/dexx_lab
categories: [dexterous-manipulation, force-tactile]
keywords: [dexterous hand, visuotactile, human video, sim-to-real, motion retargeting, PPO, teacher-student distillation, DAgger, point cloud, tool use]
tldr: Reconstructs hand–object motion from monocular human videos, retargets it to a Franka FR3 + 22-DoF Sharpa Wave hand, and trains a demo-tracking PPO teacher in IsaacLab that feels simulated fingertip forces ("simulation as a tactile completion engine"). A DAgger student on a point cloud with embedded fingertip forces runs zero-shot on hardware. Sim teacher averages 65.9% over six task categories (ManipTrans-style 21.9%); real cube picking 28/30, squeegee table-cleaning 16/30, and cube picking drops to 11/30 without touch.
status: to-read
tier: B
tier_why: "Human videos + simulated touch for a demo-following policy; same pipeline as GALATEA"
idea: video-to-dex
added: 2026-12-09
reviewed: 2026-12-09
cover: figs/fig1-overview.webp
related:
  - id: simtoolreal
    note: Same idea of driving a Sharpa hand with RL from a human video's object trajectory (cited as [30]). SimToolReal trains one goal-pose policy on procedural tools and uses pose only; DEX-X trains on the retargeted hand motion of each demo and adds fingertip force
  - id: omnitactune
    note: Opposite answer to "human video has no touch". OmniTacTune keeps a vision-only human-video policy and learns the tactile residual with real-world RL; DEX-X gets touch from simulated contact and transfers it zero-shot
  - id: t-rex
    note: Same Sharpa Wave hand with fingertip tactile sensors, but touch is learned from 100 h of real tactile mid-training data; DEX-X has no real tactile training data at all
  - id: wm-craftnet
    note: Also sim-to-real RL with touch + depth on a 22-DoF Sharpa hand (in-hand rotation only, binary touch); DEX-X uses force magnitudes and covers grasping and tool use
  - id: rotating-without-seeing
    note: Earlier evidence that simulated touch transfers to a real hand when reduced to a coarse signal (binary contact); DEX-X makes the same bet with five scalar fingertip forces
  - id: scaffolding-dex
    note: Also RL that tracks a reference trajectory with a dexterous hand and rewards fingertip contact; there a VLM writes the keypoint plan, here a human video provides it
  - id: string
    note: Another route from one human demo to a real dexterous robot through simulation; STRING lets a coding agent rehearse in its own simulator instead of training an RL policy
---

## Summary

**Problem.** Human videos show *what* dexterous manipulation looks like, but not what it *feels* like. A policy that needs touch at deployment has no tactile labels to learn from in a video.

**Core idea: simulation as a "tactile completion engine".** Re-enact each human demo with physics in IsaacLab. The contact forces that appear there are the touch signal the video never had.

**What they build.**

- A pipeline from one monocular human video to a robot reference trajectory (FoundationPose + WiLoR/MANO, then two-stage retargeting).
- A demo-tracking RL teacher that feels five simulated fingertip forces.
- A single multi-task visual-tactile student (DAgger) on a "contact point cloud", deployed zero-shot at 30 Hz on a Franka FR3 + Sharpa Wave hand.

**Headline numbers.**

| Setting | Result |
|---|---|
| Sim teacher, 6 task categories | 65.9% avg (ManipTrans-style 21.9%, kinematic retarget 5.2%) |
| Real cube picking | 28/30 |
| Real squeegee "clean table" | 16/30 |
| Real cube picking, no tactile | 11/30 |

![Paper Fig. 1: human demos (left) are re-enacted in simulation, then the visual-tactile policy is deployed on the real robot (right)](figs/fig1-overview.webp)

*Paper Fig. 1.*

{{video: https://dexx-code.github.io/dexx-code/static/videos/demo_squeegee_1.mp4 caption="Real-world rollout, squeegee clean table (project page)"}}

## Method

{{viz: viz/pipeline.html height=540 caption="DEX-X pipeline, click each stage for details (drawn by Claude)"}}

![Paper Fig. 2: Stage 1 RL with privileged observations and 3D force; Stage 2 distillation onto the augmented point cloud; deployment at 30 Hz](figs/fig2-framework.webp)

*Paper Fig. 2.*

### 1. From video to robot reference

- **Object**: mesh prepared offline (scan or single-image reconstruction), pose per frame from FoundationPose.
- **Hand**: WiLoR, then MANO fit with temporal smoothing and a hand–object penetration penalty.
- **Retargeting**: arm tracks the wrist first, then arm + 22 hand joints match MANO keypoints (thumb and fingertips weighted most).
- **Augmentation**: shared shift of ±5 cm and yaw of ±10° per demo; variants with > 8 cm mean tracking error are dropped.

### 2. Teacher: demo-tracking RL that feels contact

- PPO + asymmetric actor-critic, 4096 envs, 30 Hz.
- Episodes start from states along the reference; the actor sees the **next reference step** at every step.
- Touch = **five scalar fingertip force magnitudes** (contact positions exist in the layout but are zeroed).
- Reward = tracking (wrist, hand, object) + contact shaping (fingertip force, approach, no-slip) + terminal success.
- Robustness: tactile noise, 5% per-finger dropout, 0–3 step action delay, object-pose noise and bias.

### 3. Student: one policy on a "contact point cloud"

The student loses the privileged object info but keeps the motion reference and forces. Its scene input is one point cloud:

| Points | Count | Channels |
|---|---|---|
| Depth scene points | 1024 | xyz, type flag, 0 |
| Hand keypoints (wrist + 5 tips) | 6 | xyz, type flag, 0 |
| Tactile points (5 per fingertip) | 25 | xyz, type flag, **force** |

The representation follows Robot Synesthesia. A PointNet encodes it to 64-d. Distillation is DAgger, 30 iterations, with teacher mixing decaying as 0.85^k.

{{viz: viz/observations.html height=380 caption="Input dimensions of teacher, critic and student (drawn by Claude)"}}

## Key Results

{{viz: viz/results.html height=590 caption="Simulation and real-world results, four tabs (drawn by Claude)"}}

### Simulation: teacher vs baselines (Paper Table 1)

| Category | DEX-X | DAPG-style | ManipTrans-style | Kin. retarget |
|---|---|---|---|---|
| Pick Up | **89.6** | 66.7 | 1.5 | 1.8 |
| Peg Insertion (<1 cm) | 43.1 | **52.8** | — | 0.0 |
| Tool Use | **74.3** | 70.1 | 35.0 | 24.1 |
| In-hand Rotation | 36.8 | 0.7 | **56.9** | 0.0 |
| In-hand Translation | **64.8** | 12.5 | 11.5 | 0.0 |
| Bimanual Handover | **86.6** | — | 4.7 | — |
| Average | **65.9** | 40.6* | 21.9 | 5.2 |

*DAPG average over its 5 single-hand categories; DEX-X on the same 5 is 61.7.

The benchmark is small: 14 demos in total (pick-up 5, tool use 3, peg 2, rotation 2, translation 1, handover 1).

### Real world (30 trials each, zero-shot)

| Task | Success |
|---|---|
| Cube picking | 28/30 |
| Cup pouring | 24/30 |
| Cup lifting | 22/30 |
| Squeegee (clean table) | 16/30 |

![Paper Fig. 5: cumulative stage reach (left) and outcome breakdown (right) for squeegee and cube](figs/fig5-real-breakdown.webp)

*Paper Fig. 5.* Squeegee loses trials at grasp acquisition (93 → 67%) and to post-grasp collisions or drops (67 → 53%).

### Unseen objects (cube-picking policy)

| Object | Success |
|---|---|
| Training cube | 28/30 |
| Thin cube | 23/30 |
| Square cube | 8/30 |
| Big duck | 8/30 |
| Small duck | 7/30 |

{{video: https://dexx-code.github.io/dexx-code/static/videos/unseen_blue_duck.mp4 caption="Unseen object, blue duck (project page)"}}

## What matters: vision and touch ablations

### Real-world modality ablation (Paper Table 2, cube picking)

All variants are distilled from the same teacher.

| Student input | Success |
|---|---|
| Full visual-tactile | 28/30 |
| No vision | 14/30 |
| No tactile | 11/30 |
| Proprioception only | 8/30 |

### Simulation scene × force ablation (Paper Fig. 4)

| Student input | Strict (3 cm) | Relaxed (5 cm) |
|---|---|---|
| Point cloud + 3D force | **44** | **58** |
| Point cloud, no force | 33 | 45 |
| Depth + force | 32 | 52 |
| Depth, no force | 30 | 47 |

Scalar force, binary contact and 3D force performed similarly, so the deployed policy uses scalar force (matching the real sensor).

![Paper Fig. 4: per-task scene-force ablation, dark = strict, light = relaxed](figs/fig4-scene-force-ablation.webp)

*Paper Fig. 4.*

### Sim-to-real check (Appendix B)

- **Wrist trajectory**: mean sim-to-real error 2.83 cm, growing from 1.1 cm (approach) to 2.7 cm (grasp) to 3.8 cm (lift). The authors attribute it to arm impedance compliance under payload.
- **Repeatability**: cross-episode std of real trajectories 0.46–0.82 cm.
- **Fingertip forces**: the authors report "remarkably similar" force patterns in sim and real.

![Paper Fig. 6: per-finger contact force over time (top) and pooled log-force distributions (bottom), sim vs real, cube picking](figs/fig6-force-sim-vs-real.webp)

*Paper Fig. 6.*

## Limitations (per the authors)

- Long-horizon interaction and broad generalization remain hard. Performance is sensitive to perception errors, controller mismatch and large geometry or category shifts.
- The deployed policy still relies on retargeted motion references.
- Scaling needs more diverse demos, more simulated interaction and more flexible task conditioning.
- Touch is only per-fingertip force magnitude: no pressure, shear, slip or contact patches.

## Claude's Take

> [!claude] "From human videos" here means 14 lab demos plus a scanned mesh
> The pipeline needs an object mesh per object and one reconstructed demo per behavior. The whole benchmark is 14 demos. The abstract's "Internet-scale human video" is a direction, not something tested.
>
> The real contribution is narrower and still useful: demo-tracking RL (the ManipTrans / DexMachina line) **plus simulated fingertip force**, distilled into a deployable visuotactile student.

> [!claude] The real-world policy is a demo follower, which explains the ablation numbers
> The student is conditioned on the next step of the retargeted reference at every step, including at deployment. Objects vary by up to ~1 cm between real episodes (Appendix B).
>
> So "proprioception only" still gets 8/30: the reference already says where to go. Vision and touch mostly correct around a fixed demo. That makes the result a statement about closed-loop correction, not about finding objects.

> [!claude] Touch beating vision on cube picking (11/30 vs 14/30) is the most interesting number
> Removing touch hurts more than removing vision on the real robot, with zero real tactile training data. That supports the core claim that simulated fingertip forces transfer.
>
> One caveat: it is one task, 30 trials per arm, and a 3-trial gap between the two ablations.

> [!claude] The sim force ablation's average hides a mixed picture
> Point cloud + force wins on average (44 vs 33 strict without force), but most of that comes from Pick Up Cup (92 vs 30). On Manip Hammer it is the worst of the four inputs (18 vs 27–30). On Trans Squeegee it trails both depth inputs (7 vs 15 and 24).
>
> The ablation also uses 3D force while deployment uses scalar force. The paper says they perform similarly but shows no numbers for it.

> [!claude] Check Fig. 6 yourself before taking "remarkably similar" at face value
> Contact onset and which fingers carry load do line up. Reading the plot, though, the real middle-finger force trace sits above the sim trace for much of the grasp, and the pooled thumb distributions look different. The paper gives no quantitative force-matching metric, so "similar" is the authors' visual judgment.

> [!question] One teacher per task or one multi-task teacher?
> Sec. 3.3 and Algorithm 1 describe "a" state expert that assigns each environment a demonstration from D. Sec. 3.4 distills into "a single multi-task student". It is not stated whether Table 1 comes from one teacher over all 14 demos or from per-category teachers.

> [!question] Which reference is used at real deployment?
> The paper does not say how a demo reference (and its augmentation offset) is chosen for each real trial, or how far the real object may be from where that reference expects it. The project page also shows real hammer and squeegee-rotation rollouts that have no success rates in the paper.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- Robot Synesthesia (Yuan et al., 2024): the tactile-points-in-the-scene-cloud representation DEX-X reuses
- ManipTrans (Li et al., CVPR 2025) and DexMachina (Mandi et al., 2025): demo-tracking RL baselines for dexterous transfer
- PTLD (Chen et al., 2026): privileged tactile latent distillation for sim-to-real
- R2S-Eval (Wang et al., 2026): real-to-sim evaluation from overlapping authors

## TODO

- [ ] Check the released code (dexx_lab) for whether Table 1 uses one teacher or per-category teachers
- [ ] Look at the DexX-Force dataset on Hugging Face (force labels annotated from DEX-X rollouts)
