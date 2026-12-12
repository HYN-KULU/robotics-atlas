---
type: paper
title: "Real-to-Sim Robot Policy Evaluation with Gaussian Splatting Simulation of Soft-Body Interactions"
short: Real2Sim-Eval
authors: [Kaifeng Zhang, Shuo Sha, Hanxiao Jiang, Matthew Loper, Hyunjong Song, Guangyan Cai, Zhuo Xu, Xiaochen Hu, Changxi Zheng, Yunzhu Li]
year: 2026
venue: ICRA 2026
arxiv: https://arxiv.org/abs/2511.04665
website: https://real2sim-eval.github.io/
code: https://github.com/kywind/real2sim-eval
categories: [datasets-benchmarks, simulation-real2sim]
keywords: [policy evaluation, real-to-sim, Gaussian splatting, digital twin, spring-mass simulation, deformable object manipulation, system identification, sim-and-real evaluation, diffusion policy, pi0]
tldr: "Builds a per-task simulator from a phone scan (Gaussian Splatting, aligned in pose and color to the robot cameras) and PhysTwin spring-mass twins fit to one interaction video, then scores real-trained ACT, DP, SmolVLA and Pi-0 checkpoints in it. Sim and real success correlate at Pearson r = 0.944 / 0.901 / 0.915 on toy packing, rope routing and push-T. An IsaacLab baseline reaches 0.237 on rope."
status: to-read
tier: B
tier_why: "Physics twin from a phone scan ranks real policies; the replay test is convincing"
idea: wm-evaluation
added: 2026-12-09
reviewed:
cover: figs/fig1-teaser.webp
related:
  - id: ctrl-world
    note: Cited alternative for evaluating policies in imagination with a learned video world model; this paper uses explicit physics + GS rendering instead
  - id: robolab
    note: Also scores real-trained policies in simulation (Isaac Sim, hand-made tasks); this paper builds a per-scene twin and measures sim–real correlation directly
  - id: robodojo
    note: Benchmark pairing sim and real evaluation on a standardized rig; a different answer to the same "is sim predictive?" question
  - id: agentic-real2sim2real
    note: Same first author and lab; real-to-sim used to train sim-only policies with a coding agent rather than to evaluate real-trained ones
  - id: worldlabs-r2s2r
    note: World Labs blog on the R2S2R engine "from SceniX", the company where this paper was partly done; it reports the same sim-preserves-real-ranking check at larger scale on ALOHA
  - id: interactive-world-sim
    note: Same lab (Yunzhu Li); a learned per-task video world model used for policy evaluation (r = 0.85–0.99) instead of GS + spring-mass physics
  - id: 3d-world-simulator
    note: Same lab; a learned particle-voxel world model rendered as Gaussians, also checked by sim-vs-real policy correlation
  - id: worldlabs-atlas
    note: Learned 3D scene generation with Gaussian-splatting-style outputs; a possible route to replacing the per-task phone scan
---

## Summary

**Problem.** Real-world policy evaluation is slow, costly and hard to reproduce. Simulation could replace it, but only if sim success *predicts* real success. Standard simulators fail at this for deformable objects, both in how they look and how they move.

**Idea.** Close both gaps for each task scene:

- **Appearance:** 3D Gaussian Splatting from a phone scan, with automatic pose alignment to the robot URDF and a learned color map to the RealSense cameras.
- **Dynamics:** PhysTwin spring-mass digital twins fit to one video of a person handling the object, running in a custom NVIDIA Warp engine.

**Test.** Train ACT, Diffusion Policy, SmolVLA and Pi-0 on real demos only. Evaluate many checkpoints in both sim and real from the same initial states. Measure the correlation.

**Result.** Pearson r > 0.9 on all three tasks (toy packing, rope routing, push-T). Removing color alignment or physics optimization lowers it, and IsaacLab does much worse.

![Correlation and tasks](figs/fig1-teaser.webp)
*Paper Fig. 1: sim vs real success across policies (left); the three tasks in real and sim (right)*

{{video: https://real2sim-eval.github.io/files/final.mp4 caption="Project overview video (has sound; project page)"}}

## Method

![Framework](figs/fig2-framework.webp)
*Paper Fig. 2: framework*

{{viz: viz/pipeline.html height=580 caption="The simulator pipeline, step by step; red-outlined steps are the ones removed in ablations (drawn by Claude; click a step)"}}

### Appearance: Gaussian Splatting, aligned

| Step | How |
|---|---|
| Scan | Scaniverse (iPhone) scan of the workspace, then each object separately |
| Segment | Robot / objects / background split in SuperSplat (once per task) |
| Robot pose | ICP + RANSAC between robot Gaussians and URDF points (2,000 per link); each Gaussian inherits its nearest link so the arm can move |
| Color | Quadratic RGB → RGB map fit with robust IRLS on 5 image pairs, mapping iPhone colors to RealSense colors |

### Dynamics: PhysTwin in Warp

- Objects are **spring-mass systems**. PhysTwin fits spring stiffness per spring from one multi-view RGB-D video of a hand interacting with the object.
- The T-block is a "rigid" PhysTwin: uniform stiffness 3×10⁴.
- The custom **Warp** engine adds collisions with the robot and scene meshes.
- **Grasping is pure friction.** Object nodes are never attached to the gripper; the gripper stops closing at a force threshold.
- Gaussians follow the physics: rigid transforms for rigid parts, Linear Blend Skinning for deformables.
- Speed: **5–30 FPS on one GPU**, depending on contact.

{{video: https://real2sim-eval.github.io/files/phys-concat-rope.mp4 caption="Rope routing, same robot trajectory: w/o physics optimization (left), with it (middle), real (right) (project page)"}}

### Evaluation protocol

- **Shared initial states.** A grid over object (x, y, θ) is generated in sim. In the real world an overlay of the sim render on the live camera feed helps the operator place objects to match.
- **Episodes per checkpoint:** 20 (toy), 27 (rope), 16 (push-T).
- **Success:** human-judged in real; computed from sim state in sim.
- **Metrics:** Pearson r and MMRV (ranking errors, following SIMPLER) across checkpoints; Clopper–Pearson intervals.

### Setup

| | |
|---|---|
| Robot | UFactory xArm 7, gripper or 3D-printed pusher |
| Cameras | RealSense D405 (wrist) + D455 (fixed) |
| Demos | 39 toy, 56 rope, 60 push-T (GELLO teleop) |
| Policies | ACT, DP (LeRobot); SmolVLA (LeRobot); Pi-0 (original code) |
| VLA fine-tuning | Action head only, vision-language encoder frozen |
| Sim co-training | None: real data only |

## Key Results

![Correlation plots](figs/fig3-correlation.webp)
*Paper Fig. 3: sim (y) vs real (x) success per checkpoint; right panel pools rope + push-T against IsaacLab*

{{viz: viz/correlation.html height=540 caption="Sim–real agreement: ablations, alternative protocols, per-episode replay, and an illustrative note on episode counts (redrawn by Claude from paper Table I, Table VIII and Appendix Figs. 9–10)"}}

### Correlation (Table I)

| Simulator | Toy r | Rope r | Push-T r | Toy MMRV | Rope MMRV | Push-T MMRV |
|---|---|---|---|---|---|---|
| IsaacLab | – | 0.237 | 0.649 | – | 0.270 | 0.196 |
| Ours w/o color alignment | 0.805 | 0.714 | 0.529 | 0.200 | 0.343 | 0.354 |
| Ours w/o physics optimization | 0.694 | 0.832 | 0.905 | 0.241 | 0.248 | **0.100** |
| **Ours** | **0.944** | **0.901** | **0.915** | **0.076** | **0.174** | 0.108 |

*IsaacLab could not simulate the plush toy stably, so toy packing has no baseline. Its rope is an articulated chain. Pooled over rope + push-T (Fig. 3 right): r = 0.904 vs 0.268.*

### Robustness of the correlation (Appendix II)

| Check | Toy r | Rope r | Push-T r |
|---|---|---|---|
| Main: closed loop, shared initial states | 0.944 | 0.901 | 0.915 |
| 200 random sim episodes per checkpoint | 0.897 | 0.918 | 0.950 |
| Open-loop replay of real commands | 0.880 | 0.887 | 0.944 |
| Replay: episodes where sim = real outcome | 79.3% | 87.2% | 90.6% |

*Agreement % computed from Table VIII. Replay errs optimistic on toy packing (37 false successes vs 25 false failures) and pessimistic on push-T (1 vs 17).*

### Training curves track

![Per-policy curves](figs/fig4-training-curves.webp)
*Paper Fig. 4: sim (blue) and real (orange) success across training iterations*

- **Toy packing, DP:** both sim and real peak at iteration 5,000 and drop by 7,000.
- **Rope routing, Pi-0:** both peak around 20,000.
- **Where levels differ** (toy/SmolVLA, rope/ACT), the trend still matches.

So the paper pitches the simulator for **checkpoint selection** and tracking training, not only for final scores.

## What matters: Ablations

![Fidelity comparison](figs/fig5-fidelity.webp)
*Paper Fig. 5: real vs ours vs ablations vs IsaacLab, same policy and initial state*

| Removed | What breaks | Biggest hit |
|---|---|---|
| Physics optimization (one global stiffness; push-T: altered friction) | Toy limbs don't fit into the box; rope slips before routing | Toy r 0.944 → 0.694 |
| Color alignment (raw iPhone colors) | Policy perceives the scene differently, pushes the T-block differently | Push-T r 0.915 → 0.529 |

Different tasks are sensitive to different gaps: the deformable tasks to dynamics, push-T to color.

## Limitations (per the authors)

- Only three tasks and four policy families; scaling up tasks and policies is future work.
- Remaining appearance and dynamics gaps, plus 16–27 episodes per checkpoint, explain cases where absolute sim and real rates differ.
- Replay shows the sim overestimates toy-packing success (simplified contact/friction) and misses some real push-T successes (friction and initial-state mismatch).

## Claude's Take

> [!claude] r > 0.9 is across checkpoints, many of them weak
> The correlation is computed over checkpoints from 1k to 30k iterations, including near-zero early ones. A spread of 0–100% success makes high r easy.
>
> The harder question is whether sim can rank *good* checkpoints against each other. MMRV speaks to that, and Fig. 3 (read by eye) shows real scatter at the top end: several rope points sit at real ≈ 0.8–0.9 with sim from 0.55 to 0.95.
>
> For checkpoint selection among strong models, I'd trust it less than r = 0.9 suggests.

> [!claude] The ablations are partly confounded by the policies' training data
> "w/o color alignment" means rendering in iPhone colors for policies trained on RealSense images. That tests the policies' color robustness as much as the simulator.
>
> Push-T falls hardest (0.529), even though the policies were trained with color augmentation (brightness/contrast ±20%, saturation ×0.5–1.5, hue ±0.05).
>
> This shows real-trained policies are fragile to small appearance shifts, which is itself the main argument for doing real-to-sim rendering this carefully.

> [!claude] The replay test is the most convincing evidence
> Replaying real commands open-loop takes the policy out and tests physics alone. Sim agrees with the real outcome in 79–91% of episodes, and the errors have a direction (optimistic on the plush toy, pessimistic on push-T).
>
> That tells you which way to correct a sim score. I'd want this bias reported next to every sim score.

> [!claude] The cost is per scene, not per task family
> Each new scene needs a phone scan, manual segmentation and coarse alignment in SuperSplat, a multi-view RGB-D interaction video per deformable object, and PhysTwin fitting.
>
> Compared with [[robolab]] or [[robodojo]], this is a twin of *your* setup, not a shared benchmark. Compared with learned simulators ([[ctrl-world]], [[interactive-world-sim]]), it is slower to build but physically grounded.
>
> In [[agentic-real2sim2real]] the same lab hands the reconstruction step to a coding agent, which could cut this cost.

> [!question] Inconsistent numbers in the appendix
> Table VI lists PaliGemma (Pi-0) with "260B" vision parameters, surely a typo (PaliGemma is ~3B). Table VIII's toy-packing cells sum to 300 episodes, but the text says 16 checkpoints × 20 episodes = 320.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **Foundations:** PhysTwin (Jiang et al., ICCV 2025), the spring-mass twin this builds on
- **Sim-based evaluation (cited):** SIMPLER (Li et al., CoRL 2024; source of MMRV), RobotArena ∞, Real-is-sim
- **GS simulators (cited):** SplatSim, RoboGSim, GSWorld
- **Evaluation practice:** Kress-Gazit et al., *Robot learning as an empirical science* (2024)
- **In the library:** [[ctrl-world]], [[robolab]], [[robodojo]], [[agentic-real2sim2real]], [[worldlabs-r2s2r]], [[interactive-world-sim]], [[3d-world-simulator]]

## TODO

- [ ] Read PhysTwin to see how the spring-mass fit handles friction and self-collision for rope vs plush
- [ ] Check whether the released Hugging Face artifacts (data + checkpoints) include per-checkpoint sim/real success tables
