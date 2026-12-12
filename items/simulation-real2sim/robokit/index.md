---
type: paper
title: "RoboKit: Accelerating Parallel Differentiable Optimization for Robot Learning"
short: RoboKit
authors: [Jianglong Ye, Xuanbin Peng, Conor Mc Gartoll, Changwei Jing, Lai Wei, Jiali Chen, Xueyan Zou, Xiaolong Wang]
year: 2026
venue: CoRL 2026 (Spotlight)
arxiv: https://arxiv.org/abs/2611.20185
website: https://openrobokit.com/robokit
code:
categories: [simulation-real2sim, dexterous-manipulation]
keywords: [differentiable optimization, GPU parallelism, inverse kinematics, trajectory optimization, motion retargeting, grasp synthesis, camera calibration, model predictive control, MuJoCo, teacher-student distillation]
tldr: A Warp-based GPU toolkit that solves many robot optimization problems (IK, trajectory optimization, hand and humanoid retargeting, grasp synthesis, rendering-based calibration, sampling MPC through MuJoCo Warp) with one multi-seed solver, swappable optimizers and composable PyTorch-differentiable costs. It is 2–60× faster than task-specific baselines (e.g. 4,096 grasps in 2.97 s vs 178.45 s for Dex1B; IK 7.1 vs 86.2 ms at batch 2000 vs PyRoKi), and policies distilled from its costs run 9–240× faster than the optimizer.
status: to-read
tier: B
tier_why: "GPU optimization toolkit (IK, retargeting, grasp synthesis); a tool to know about"
added: 2026-12-10
reviewed:
cover: figs/fig1-teaser.webp
related:
  - id: do-as-i-do
    note: Do as I Do retargets human video with SPIDER-style sampling MPC in MuJoCo Warp; RoboKit runs the same SPIDER benchmark with only the optimizer changed and raises OakInk ADD-AUC 51.3 → 65.8 at 5.6× the speed
  - id: fingr
    note: Same group (Xiaolong Wang, UCSD); FINGR is a learned dexterous policy, RoboKit is the optimization layer such policies use for retargeting and data generation
  - id: grasps-to-dexterity
    note: Both start from optimization-made dexterous grasps; G2D turns 9.5M Dexonomy grasps into trajectories, RoboKit makes the grasp optimizer itself 60× faster and distills it into a policy
  - id: robosimstudio
    note: Another NVIDIA-Warp-era toolkit at CoRL 2026; RoboSimStudio builds simulated scenes (real2sim), RoboKit optimizes robot configurations and controls inside them
---

## Summary

**Problem.** Classical optimization hides inside almost every robot learning pipeline: IK during teleop, retargeting for data generation, grasp synthesis, MPC through physics. Existing tools each cover a slice (cuRobo for motion planning, PyRoKi for kinematics, SPIDER for physics retargeting), and the slow ones bottleneck data generation.

**Core idea.** One GPU toolkit with three layers:

- a **task-agnostic parallel solver** (many random seeds × a choice of optimizer per task);
- **accelerated geometry, rendering and physics** (cheap coarse queries, exact queries only where they matter);
- **distillation** of the optimizer's cost terms into fast policies, plus RL on the same parallel physics.

**Contribution.** Broadest task coverage of any toolkit in their comparison (paper Table 1), and faster than the specialist tool on every one of its seven benchmark tasks.

![RoboKit teaser](figs/fig1-teaser.webp)
*Paper Fig. 1. Example tasks run with RoboKit: whole-body grasping, trajectory optimization, whole-body retargeting, rendering-based calibration.*

## Method

![RoboKit overview](figs/fig2-overview.webp)
*Paper Fig. 2. 20+ cost terms, 5+ optimizers, acceleration structures, and distillation.*

**1. Parallel solver (implemented in NVIDIA Warp).**

| Piece | What it does |
|---|---|
| Particle sampler | Many initial seeds, refit and resample; keeps the best few |
| Optimizer library | Gradient descent, Adam, L-BFGS, Gauss-Newton / Levenberg–Marquardt, MPPI |
| Per-task choice | LM for IK, L-BFGS for trajectory optimization, MPPI for physics |
| Costs | Sum of squared residuals with analytic Jacobians (sparse COO format) |

Curvature-based steps typically converge in 16–64 iterations.

**2. Accelerated structures.** All four follow the same pattern: a cheap coarse query everywhere, the exact query only near contact.

- **Hybrid SDF:** read a precomputed voxel SDF, switch to the exact mesh SDF within a band of 4 voxels from the surface.
- **Coarse-to-fine collision:** one bounding sphere per link; per-sphere queries only for links near the scene.
- **Coarse-to-fine rendering:** for calibration, start at low resolution with blur and many seeds, then sharpen and prune.
- **Coarse-to-fine physics:** larger timesteps and fewer contacts in early MPC iterations.

**3. Distillation.**

- *Offline:* run the solver on many instances, filter bad solutions, then supervised learning.
- *Online:* backprop the differentiable cost terms straight into the policy weights. The solver itself is never differentiated.
- *Hybrid:* offline warm start, then online fine-tuning, for non-convex tasks like grasping.

## Key Results

{{viz: viz/results.html height=640 caption="Speedups, IK scaling, distilled policies and ablations (paper Tables 2–7, 10)"}}

**Optimizer vs specialist baselines** (one RTX 4090):

| Task | Baseline | Time: baseline → RoboKit | Quality |
|---|---|---|---|
| IK, batch 2000 | PyRoKi | 86.20 → 7.12 ms | Same ~99.9% success |
| Motion planning | cuRobo | 56.6 → 16.3 ms | 99.65 vs 99.57% success |
| Hand retargeting | PyRoKi | 33.19 → 1.25 ms | Pinch 99.7 vs 35.7% |
| Humanoid retargeting | GMR | 7.91 → 2.00 ms | MPJPE 8.08 vs 9.26 cm |
| Grasp synthesis (4,096) | Dex1B | 178.45 → 2.97 s | Success 46.83 vs 23.63%; Q1 lower |
| Calibration (realistic) | EasyHEC | 458.5 → 2.0 s | 1.10 cm vs no convergence (96.43 cm) |
| Physics retargeting (OakInk) | SPIDER | 610 → 109 ms/frame | ADD-AUC 65.8 vs 51.3 |

**Beyond the main table:**

- Go2 locomotion MPC vs DIAL-MPC: matches or beats it on trot, jumps and crate climbing, 2.1–8.3× faster (Table 10).
- RL with PPO on mjlab's own tasks: reaches mjlab's final score 1.3–2.1× sooner (Table 4).

![Distilled policies](figs/fig3-distilled.webp)
*Paper Fig. 3. Distilled policies: trajectory optimization, hand and human retargeting, grasp synthesis.*

**Distilled policies** (Table 3; 0.44–1.71 ms per query):

- Trajectory optimization: 239× faster at nearly the same success (96.72 → 95.90%), but smoothness gets worse (0.256 → 0.588).
- Hand retargeting: *more* accurate than the optimizer (7.79 → 4.80 mm). It also beats the learned GeoRT on DexYCB (tip error 37.4 → 23.0 mm).
- Humanoid retargeting: 15× faster, error up 7.15 → 9.92 cm.
- Grasp synthesis: 71.3% success vs 63.7% for Dex1B's learned policy and 43.6% for UGG.

## What matters: Ablations

| Ablation | Result |
|---|---|
| PyTorch kernels instead of Warp (IK) | 77× slower (1.82 → 139.59 ms) |
| Numerical instead of analytic Jacobians | ~10× slower (17.93 ms) |
| No multi-seed sampling | Barely faster, success drops to 72.6% |
| Voxel SDF instead of mesh BVH (grasp) | 5.6× faster (16.61 → 2.97 s), success 48.49 → 46.83% |
| Unfiltered offline grasp demos | 23.83% vs 57.91% filtered |
| Offline + online (grasp) | 65.48% vs 57.91% offline only |

## Limitations (per the authors)

- Built for GPU-parallel workloads. For a single IK solve on CPU, kernel-launch overhead dominates and a C++ solver would be faster.
- Trajectory optimization has no graph-search stage, which current benchmarks don't stress.
- No inverse dynamics yet.

## Claude's Take

> [!claude] The headline speedups are mostly engineering, which is the point but worth knowing
> The paper says so itself: against PyRoKi both use the same LM solver, seeds and iteration budget, so the 12× IK gap is Warp vs JAX overhead. The trajectory-optimization benchmark uses only boxes, so the geometry tricks aren't exercised. Even for grasping, the voxel SDF explains only 5.6× of the 60× over Dex1B (mesh-SDF RoboKit is still 16.6 s vs 178 s). That doesn't diminish the toolkit, but "60×" is not a new-algorithm claim.

> [!claude] Retargeting with physics is the most interesting row
> On SPIDER's own benchmark, with SPIDER's retargets, scenes and configurations and only the optimizer swapped, ADD-AUC goes 51.3 → 65.8 and success 59 → 86% at 5.6× speed. That makes RoboKit a drop-in upgrade for pipelines like [[do-as-i-do]] that rely on SPIDER-style sampling MPC (SPIDER is from [[chaoyi-pan]] and [[guanya-shi]]'s line of work).

> [!claude] Distillation can beat its own teacher, and the paper shows why
> The hand-retargeting policy is more accurate than the optimizer (4.80 vs 7.79 mm). Online distillation from the cost terms alone does better still (2.71 mm, Table 5a), since on-policy samples avoid the solver's local minima. For grasping, the reverse holds: pure online training diverges and unfiltered demos give a policy worse than the optimizer. "Distill the optimizer" is a recipe, not a guarantee.

> [!question] Grasp numbers don't line up across tables
> Table 3 reports the grasp optimizer at 31.25% and the distilled policy at 71.3% (caption: "all methods use offline training"). Table 5b's best grasp policy, offline + online, is 65.48%, and offline-only is 57.91%. Table 2e has the optimizer at 46.83%. The note says Table 3 follows a different protocol on an RTX A5000, but which protocol gives 71.3% for an offline-only policy, above the hybrid's 65.48%, isn't explained.

## Discussion Log

- **2026-12-10**: Initial write-up.

## My Notes

## Related Work to Read

- PyRoKi (Kim et al., IROS 2025): main kinematics baseline, JAX-based.
- cuRobo (Sundaralingam et al., ICRA 2023): GPU motion generation; source of the collision-sphere idea.
- SPIDER (Pan et al., 2025): physics-informed dexterous retargeting with sampling MPC.
- Dex1B (Ye et al., RSS 2025): same first author; the grasp-synthesis baseline and benchmark.
- mjlab (Zakka et al., 2026): GPU RL framework on MuJoCo Warp used for the RL comparison.

## TODO

- [ ] Check whether the code is released at openrobokit.com and which tasks ship with it
- [ ] Resolve the grasp success numbers across Tables 2e, 3 and 5
