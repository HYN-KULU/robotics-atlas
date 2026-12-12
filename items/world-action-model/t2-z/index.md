---
type: paper
title: "T2-z: Test-Time Optimization of Environment Latents for Robotic World Models"
short: T2-z
authors: [Chenyuan Zhou, Yining Hong, Huang Huang, Yunfan Jiang, Wenlong Huang, David Held, Vitor Campagnolo Guizilini, Yue Wang, Li Fei-Fei, Jiajun Wu, Leonidas Guibas, Yejin Choi]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2610.22364
website: https://t2-z-latent-optimization.github.io
code: https://github.com/T2-z-latent-optimization/T2-z
categories: [world-action-model]
keywords: [world model, action-conditioned video prediction, test-time adaptation, system identification, environment latent, latent optimization, flow matching, video diffusion model]
tldr: "Gives a video world model (Wan2.2-5B via BWM) one free 32-D latent per environment, trained by alternating model and latent updates. At test time the model is frozen and only a new latent is fitted from 1–2 random-action trajectories. Action success rises from 37.9% to 74.2% in 7 simulated tasks and from 26.5% to 70.8% in 4 real ones."
status: to-read
tier: B
tier_why: "A tiny per-environment latent fitted at test time"
idea: world-action-models
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: wam-ttt
    note: Also adapts a video world model at test time, but by writing human video into fast weights; T2-z fits a 32-D latent instead, and its fast-weight baseline (TTT-KQV) loses to it here
  - id: robottt
    note: Same author circle (Yunfan Jiang); fast-weight TTT layers in a VLA action head, the family T2-z's TTT-KQV baseline represents
  - id: ctrl-world
    note: Uses an action-conditioned video world model as a simulator for policies; T2-z adds a handle for hidden physics (friction, mass) that a frame-and-action-conditioned model cannot see
  - id: vpp
    note: Video-prediction-based policy; T2-z stays on the world-model side and uses predictions only to rank candidate actions
  - id: vpp2
    note: Large Wan-based world action model; T2-z's latent conditioning (extra cross-attention token + timestep-modulation offset) could in principle bolt onto such a backbone
  - id: code-as-world
    note: The explicit alternative; Code-as-World recovers named physical parameters in MuJoCo code, T2-z leaves them unnamed inside a learned latent
---

## Summary

### Problem

Two scenes can look the same and still respond differently to the same push. Friction, mass distribution or a hidden rule (which button turns the lamp on) decides the outcome.

A plain video world model sees only pixels, so it predicts the **same future for all of them**.

System-identification methods like RMA fix this with a list of named factors, ground-truth values and a learned history encoder. That does not scale to unknown or combined factors.

### Idea

"Analysis by synthesis": let the world model's own prediction error tell you what the hidden factors are.

- Give each training environment a free **32-D latent z<sub>e</sub>**, with no labels.
- Train the world model and the latents **alternately** on the same flow-matching loss.
- At test time, freeze the model and **optimize a new z** on 1–2 observed trajectories. Then use it to predict other actions.

### Contributions

1. Environment-latent conditioning for a video world model, learned purely through prediction error, with no factor list and no encoder.
2. Inference as optimization: any number of test trajectories, not tied to the count used in training.
3. 7 simulated + 4 real-robot tasks, against LoRA, encoder and fast-weight adaptation on the same backbone. PCA shows the latents recover the factor structure (1-D for one factor, 2-D for mass × friction).

![](figs/fig1-overview.webp)
*Paper Fig. 1: (a) the same observation and action, different hidden masses, different predictions once z is fitted; (b) emergent 2-D latent structure; (c) real tasks; (d) one latent structure across visual backgrounds.*

## Method

{{viz: viz/pipeline.html height=1010 caption="T2-z stages, which parameters move in each, and a toy of test-time latent fitting (click a stage; drawn by Claude)"}}

![](figs/fig3-framework.webp)
*Paper Fig. 3: Stage I (world model), Stage II (latents), and test-time adaptation to a new environment.*

### Backbone

- **BWM**, an action-conditioned world model built on **Wan2.2-TI2V-5B**.
- Input: one RGB frame plus a sequence of 14-D robot actions. Output: the future video.
- Text conditioning is off.

### How z enters the model

Two separate small MLPs (32 → 128 → 3072) turn z into model-width vectors:

| Path | What z becomes | Effect |
|---|---|---|
| Cross-attention | One extra token next to the action tokens | Every video patch can attend to it |
| Modulation | An offset added to the timestep embedding | Changes every block's adaptive-norm shift, scale and gate |

There is **no observation-to-latent encoder** and no supervision from the true physical values.

### Training: alternate slow and fast

| | Stage I · world model | Stage II · latents |
|---|---|---|
| Frozen | All z<sub>e</sub> | World model |
| Updated | DiT, action encoder, projectors | One z<sub>e</sub> per environment |
| LR | 1e-5 (AdamW) | 0.03 |
| Steps | 300 first, then 200 per round | 200 per round |

- Latents start from U(0,1) and are clipped to [0,1].
- Because θ is frozen in Stage II, the only way to lower one environment's loss is to move its z. Environments with different outcomes drift apart in latent space.

### Test time

1. Collect K trajectories with **random actions** in the new environment (K = 1 for 7 tasks, K = 2 for Light Switch, Mass Balance, Door Close, Stick Balance).
2. Initialize a new z and take **40 gradient steps** on the flow-matching loss, with LR 3.0 → 1.5 → 0.5 → 0.15 (10 steps each).
3. Reuse the fitted z to predict the outcome of each candidate action. Pick the one that reaches the goal and execute it.

Query outcomes never enter the update.

## Key Results

{{viz: viz/results.html height=760 caption="Per-task results, ablations and compute from Paper Tables 1–3, 11, 12 and Figs. 10–11"}}

### Setup

| | Simulation | Real world |
|---|---|---|
| Platform | LIBERO-based sim, Franka Panda, 224×224 @ 20 fps | Franka + one fixed RealSense D435i (RGB only) |
| Tasks | Friction, Gravity, Mass Collision, Light Switch (hidden rule), Mass Balance, Mass × Friction, Diverse Backgrounds (30 scenes) | Door Close (spring stiffness), Ball Friction (steel-bead mass), Stick Balance (end masses), Soft Pull (tube stiffness) |
| Training envs | 12–84 per task | 8–10 per task |
| Compute | 2–4 H200 × 24–48 h per method per task | 2 H200 × 24 h per method per task |

Baselines, all on the same backbone and given the same test trajectories:

- **Standard WM**: no latent, no adaptation.
- **LoRA TTA**: rank-8 LoRA on attention, 50 updates on the test trajectories.
- **DINOv2 Context**: a learned encoder maps trajectories to a 32-D context (amortized, no gradient at test time).
- **TTT-KQV**: fast-weight TTT modules in 8 DiT blocks.

### Headline numbers

| Setting | Metric | Standard WM | Best baseline | T2-z |
|---|---|---|---|---|
| Sim (7 tasks) | Action success | 37.9% | 51.8% (DINOv2) | **74.2%** |
| Sim (7 tasks) | Physical error, mean | 12.86 | 8.15 (DINOv2) | **4.80** |
| Real (4 tasks) | Action success | 26.47% | 43.97% (LoRA) | **70.80%** |
| Real (4 tasks) | Tracked-state error, mean (px) | 19.30 | 17.50 (DINOv2) | **10.85** |
| Real (4 tasks) | LPIPS | 0.05194 | 0.04694 (TTT-KQV) | **0.04341** |

- T2-z has the best action success on **all 11 tasks**.
- It is not best on every error metric. On Gravity, DINOv2 Context has lower physical error (5.93 vs 7.34). On Soft Pull, TTT-KQV has lower mean error (18.23 vs 18.71) and T2-z has the worst LPIPS.
- The real-world gain over Standard WM (+44.3 points) is larger than in simulation (+36.3). The authors read this as T2-z mattering more when variation is less controlled.

### Emergent latent structure

![](figs/fig4-latent-pca.webp)
*Paper Fig. 4: PCA of learned latents (circles = training environments, triangles = test environments; colour/size = true factor, never shown to the model).*

- **One factor** (Friction, Ball mass): the latents line up along one axis, ordered by the true value.
- **Two factors** (Mass × Friction): a 2-D layout appears, x roughly friction and y roughly mass. The model was never told there are two factors.
- **30 backgrounds**: latents organize by friction, not by scene appearance.

![](figs/fig6-qualitative.webp)
*Paper Fig. 6: same actions in different environments; baselines predict nearly the same motion, T2-z follows the environment-dependent ground truth.*

## What matters: Ablations

All on Friction unless noted (Table 3's T2-z row equals Table 1's Friction row).

| Change | Physical error (mean) | Action success |
|---|---|---|
| **T2-z default** | **3.85** | **72%** |
| Alternate 400/400 instead of 200/200 | 4.31 | 68% |
| Init U(−0.05, 0.05) | 4.81 | 60% |
| Alternate 100/100 | 5.41 | 56% |
| Joint training (no alternation) | 7.03 | 68% |
| Optimize the full 3072-D token directly | 94.50 | 24% |

Other ablations:

- **Latent size** (Table 12): 32-D is best (ADE 3.85). 8, 16, 64 and 128-D give 6.9–8.9.
- **Test-time steps** (Fig. 5b): improves up to 40, then saturates.
- **LR schedule** (Fig. 5a): constant max, constant min, or the schedule ×10 / ÷10 all do worse.
- **Number of trajectories K** (Table 11): Light Switch needs 2 (success 50.0% at K=1, 87.5% at K=2). Door Close too (22.2% → 55.6%). Soft Pull is flat at 81.8% from K=1.

### Compute (one H200, Friction)

| | T2-z | LoRA TTA | TTT-KQV (cached) | Standard WM |
|---|---|---|---|---|
| 1 adaptation + 5 query videos | 18.09 s | 32.73 s | 37.57 s | 6.17 s |

Training-side, a T2-z world-model step costs 4.17 s and 54.3 GiB; a latent step 1.60 s and 30.4 GiB. TTT-KQV needs 9.08 s and 125.3 GiB per update.

## Limitations (per the authors)

The paper has no limitations section. Its conclusion only restates the method and results.

## Claude's Take

> [!claude] The real move is a tiny bottleneck, not test-time training
> T2-z is classic latent-code optimization ("auto-decoder" style system ID) applied to a 5B video DiT.
> - The ablation that matters most: optimizing the full 3072-D conditioning token directly collapses (physical error 94.5, success 24%).
> - The 32-D latent behind fixed projectors is what makes fitting from one trajectory well-posed.
> - LoRA and fast-weight TTT adapt far more parameters from the same one or two clips, and both do worse.

> [!claude] The abstract's averages mix units
> "15.20 → 7.00" is the mean over all 11 tasks. Even the 7-task simulation average (12.86 → 4.80) mixes pixels, degrees (Mass Balance) and lamp-score percentage points (Light Switch).
> The direction holds on almost every task, but the averaged magnitude is not a physical quantity. Read the per-task panels in the viz instead.

> [!claude] One model per task, few environments
> - Each task gets its own trained world model (Table 5: 2–4 H200 × 24–48 h per method per task).
> - Training uses 12–84 sim environments or 8–10 real ones; test environments are held-out values of the same factor.
> - So this shows "fit a hidden parameter inside a known family", not one general model adapting to arbitrary new physics. Useful for a robot, but narrower than the title suggests.

> [!claude] Action success is a ranking test with friendly candidate sets
> - The world model only ranks sampled candidate actions, and every candidate set contains at least one correct action.
> - Stick Balance picks uniformly among actions the model predicts will balance.
> - So success measures whether predictions rank actions correctly, not closed-loop control. A fair world-model test, but not comparable to policy success rates elsewhere in the library.

> [!claude] The opposite design choice to WAM-TTT
> [[wam-ttt]] writes a demonstration into fast weights so a world action model *behaves* differently. T2-z writes interaction evidence into 32 numbers so the world model *predicts* differently.
> Here the fast-weight baseline (TTT-KQV, the same family as [[robottt]] and WAM-TTT) loses on action success on all 11 tasks. For hidden physics, a low-dimensional latent looks like the better memory.

> [!question] How many decisions are behind each action-success number?
> - Tables 7 and 9 give query-video counts (24–130 per task), but not how many action decisions were scored.
> - Friction's 72% is over 25 decisions (Table 12).
> - Values like 55.56%, 62.50% and 83.33% fit denominators of 9, 8 and 6 (my inference, not stated). If so, one decision moves a real-world number by 11–17 points.

> [!question] Affiliations differ between paper and project page
> The PDF lists Stanford, Amazon, Toyota Research Institute and USC. The project page lists Stanford, CMU, TRI and USC.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- RMA: Rapid Motor Adaptation for legged robots (Kumar et al., RSS 2021): the system-ID baseline T2-z positions against.
- SCOUT: test-time policy adaptation via action-outcome feedback (Li et al., CoRL 2026, David Held's group): also optimizes a belief latent from forward prediction error, but for a policy.
- BWM: low-cost high-fidelity world simulator for robot learning (BWM Team, arXiv:2607.29302): the backbone.
- SlowFast-VGen (Hong et al., 2024): the slow/fast learning view the alternating schedule borrows.
- AdaJEPA: an adaptive latent world model (Wang, Bounou, LeCun, Ren, 2026).

## TODO

- [ ] Check the released code for how many action decisions each success number uses
- [ ] Compare with SCOUT once read: same latent-from-prediction-error idea, policy vs world model
