---
type: paper
title: "WAM-TTT: Steering World-Action Models by Watching Human Play at Test Time"
short: WAM-TTT
authors: [Yusen Feng, Bingchen Han, Jiangran Lyu, Kai Liu, Yixin Zheng, Yuxuan Wan, Weiheng Liu, Sun Han, Ruiqin Li, Yulong Zhang, Fangfu Liu, Xuesong Shi, Yizhou Wang, Libin Liu, Zhizheng Zhang, He Wang]
year: 2026
venue: CoRL
arxiv: https://arxiv.org/abs/2607.06988
website: https://wam-ttt.github.io
code:
categories: [world-action-model]
keywords: [world action model, test-time training, fast weights, human video, egocentric video, meta-learning, video prediction, bimanual manipulation, dexterous hand, cross-embodiment]
tldr: "Adds fast-weight (TTT) layers to a world action model's video expert and meta-trains them on paired human–robot episodes, so one SGD step of video prediction on unlabeled human videos steers the frozen policy. On 9 real tasks in household scenes: 46.2% progress vs 32.5% (backbone), 14.8% (π0.5) and 7.1% (same videos in context)."
status: to-read
tier: B
tier_why: "Test-time training on human video steers a frozen WAM"
idea: world-action-models
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: robottt
    note: Same TTT-layer machinery in a robot policy, used for a different job; RoboTTT stores the robot's own long history in fast weights, WAM-TTT stores a human demonstration
  - id: vpp
    note: Earlier world-action-style policy that acts from a video model's predictive representation; WAM-TTT exploits the same shared video–action representation to steer actions through the video stream
  - id: vpp2
    note: A larger world action model (Wan2.1-14B video backbone + action expert); WAM-TTT's fast-weight branch is backbone-agnostic in principle and could sit in such a video expert
  - id: ctrl-world
    note: Another use of a video world model at deployment; Ctrl-World imagines rollouts to evaluate and improve policies, WAM-TTT adapts the model from human video instead
  - id: galbot-astra-policies
    note: Also from Galbot (an author affiliation here); two of WAM-TTT's three robots are Galbot platforms
---

## Summary

### Problem

A robot foundation model is hard to redirect after deployment. New behaviour usually means more robot demos or fine-tuning.

Human videos are a cheap way to show a task. Existing uses need hand poses, retargeting or co-training, or they condition on long raw videos in context.

### Idea

Treat human videos as **memory written at test time**, not as trajectories to imitate.

- A world action model (WAM) couples video prediction with action generation.
- So a change to the video stream can steer actions.
- WAM-TTT adds small **TTT fast-weight layers** to the WAM's video expert.
- At deployment, it runs one gradient step of human-video prediction on those fast weights only. The robot then acts with the adapted memory.

### Contributions

1. Frames human-video steering of a WAM as a test-time training problem.
2. A plug-in TTT memory plus a **human–robot meta-training** stage (with a key–value memory reconstruction loss) that makes the memory useful for control.
3. Real-robot results on 9 tasks and 3 embodiments, against in-context, co-training and VLA baselines.

![](figs/fig1-overview.webp)
*Paper Fig. 1: human videos from new scenes are absorbed into TTT fast weights; the pretrained WAM stays frozen.*

## Method

{{viz: viz/pipeline.html height=560 caption="WAM-TTT stages and which parameters move in each (click a stage; drawn by Claude)"}}

![](figs/fig2-pipeline.webp)
*Paper Fig. 2: WAM backbone, meta-training of the TTT layer, and test-time training.*

### Backbone

- Built on **LDA** (the authors' LDA-1B, not in the library), a pretrained WAM.
- Qwen3-VL-4B-Instruct VLM plus a 16-block DiT-L MMDiT.
- Each block has a **video expert** and an **action expert** that share joint attention.

### The TTT layer

- A residual branch is added to the **video expert only**: $z^{(\ell+1)} = \hat z^{(\ell+1)} + \Delta z_{TTT}$.
- The action stream gets no residual. The change reaches actions through later joint blocks.
- Readout: $\Delta z = \theta_O\, f_W(\theta_Q z)$, where $f_W$ is a small MLP (head dim 48, hidden 128).
- Slow parameters: projections $\theta_{K,V,Q,O}$ and the initialization $W_{init}$. Fast parameters: $W$.

### Meta-training (paired human–robot data)

Each robot frame is paired with the human frame at the same normalized phase $t/T$.

| Loop | Data | Loss | Updates |
|---|---|---|---|
| Inner | Human clip (action-free) | Video prediction + λ·KV reconstruction | Fast weights $W$, 1 SGD step, η = 0.1 |
| Outer | Paired robot episode | LDA video + action diffusion loss + λ·KV reconstruction at $W_N$ | WAM Θ, $\theta_{K,V,Q,O}$, $W_{init}$ |

- **KV reconstruction loss**: $\lVert f_W(K_h) - V_h\rVert^2$, i.e. the fast weights should map human keys to human values.
- Robot video tokens are the **queries** that read this memory.
- Fast weights are reset to $W_{init}$ after every example.
- Appendix A shows that in the linear case this loss makes $f_W$ a linear-attention readout over the human keys and values.

### Test time

- Input: a small batch of unlabeled egocentric human videos from the target scene.
- Same inner objective; **1 SGD step**, η = 0.01, on fast weights only.
- Everything else (WAM, action expert, slow projections, $W_{init}$) is frozen.
- The adapted $W_N$ stays fixed during the robot rollout.

### Training setup

| Setting | Value |
|---|---|
| Paired episodes | 2,286 (G1 600, Galbot gripper 544, Galbot sharpa 1,142) |
| Default mix | 100 robot + 100 human episodes per task |
| Human capture | GoPro, egocentric, no pose estimation |
| λ (KV reconstruction) | 0.04 |
| Meta-training | 100k steps, global batch 128, 8× H800 |

## Key Results

{{viz: viz/results.html height=560 caption="Main results (Orig. vs New), per-task heatmap and ablations, from Paper Tables 1–3, C.1, E.1 and E.3"}}

### Setup

| Embodiment | Tasks |
|---|---|
| Unitree G1 (humanoid, three-finger dex hand) | Table Bussing, Pour Water, Deliver Drink |
| Galbot gripper (bimanual two-finger) | Transfer Bottle, Stamp Paper |
| Galbot sharpa (bimanual dexterous, 22 DoF per hand) | Swap Place, Pyramid Stacking, Flip Steak, Multi-step Steak |

- **Orig.**: the robot cubicle where the robot data was recorded.
- **New**: household scenes with lighting, table height and objects changed together.
- Metric: **progress (%)**, partial credit from per-task milestone rubrics (Appendix D). 25 trials per cell, as stated.

### Main comparison (9-task average)

| Method | Orig. | New |
|---|---|---|
| **WAM-TTT** | **61.1** | **46.2** |
| LDA (backbone, no human data) | 50.2 | 32.5 |
| WAM-ICL (human videos in context) | 48.4 | 7.1 |
| π0.5 | 31.8 | 14.8 |
| EgoScale (re-implementation) | 30.1 | 15.0 |
| WAM-CoTrain (human data in the WAM loss) | 29.8 | 25.3 |

- On New, WAM-TTT is best on 6 of 9 tasks.
- It loses Transfer Bottle to LDA (55.6 vs 56.0) and Pyramid Stacking to WAM-CoTrain (10.4 vs 12.0).
- It is far below LDA on Stamp Paper (8.3 vs 33.3).
- WAM-ICL is good in the cubicle (48.4) and collapses in new scenes (7.1).

### Human-video interfaces (unseen Sharpa Swap Place)

| Interface | Progress (%) |
|---|---|
| WAM-TTT (fast-weight write) | 66.7 |
| LingBot-style ICL (full context) | 50.0 |
| WAM, no adaptation | 44.4 |
| UniSkill-style (ISD skill latent) | 15.2 |
| XSkill-style (+SAT) | 10.4 |

These are re-implemented interfaces inside the same backbone, not the original systems.

### Generalization under perturbation (Deliver Drink)

| Perturbation | π0.5 | LDA | WAM-ICL | WAM-TTT |
|---|---|---|---|---|
| Lighting | 28.0 | 54.0 | 12.0 | 66.0 |
| Spatial | 0.0 | 28.0 | 20.0 | 56.0 |

{{video: https://wam-ttt.github.io/videos/prediction/pyramid_stacking.mp4?v=clean caption="Project page: video prediction on Pyramid Stacking"}}

![](figs/fig4-rollouts.webp)
*Paper Fig. 4: human demonstration used as test-time key/value (left) and the robot rollout (right) for unseen tasks.*

## What matters: Ablations

### Protocol (Table 3, 10 trials per cell, New setting)

| Variant | Table Bussing | Swap Place |
|---|---|---|
| WAM-TTT | 100.0 | 88.9 |
| w/o Memory Recon. | 66.7 | 72.0 |
| w/o TTT | 40.0 | 74.1 |
| WAM-LoRA (LoRA instead of fast weights) | 30.0 | 0.0 |
| w/o Meta Training | 9.0 | 0.0 |

- Meta-training is the load-bearing part: without it, test-time adaptation scores below no adaptation at all (9.0 and 0.0).
- Generic LoRA adaptation on the same videos is worse than no adaptation.

### Robot/human data mix (Table E.1, 3-task average)

| (robot, human) per task | Progress (%) |
|---|---|
| (100, 0) | 59.5 |
| (10, 190) | 51.4 |
| (100, 100), default | 74.1 |
| (200, 0) | 73.7 |
| (100, 200) | 73.3 |

- At a fixed 200 episodes, swapping 100 robot episodes for human ones costs nothing (74.1 vs 73.7).
- Mostly-human data (10, 190) is clearly worse. Robot grounding is still needed.

### Pseudo-actions hurt (Table E.3, 4-task average)

- Adding MANO-retargeted pseudo-actions with a forward-dynamics loss on the human side: 72.3 → 28.9.
- The authors blame noisy single-view hand fits and the missing gripper open/close signal.

### Backbone (Table E.2, Table Bussing, 10 trials)

| VLM backend | Progress (%) |
|---|---|
| Pretrained, unfrozen (default) | 100.0 |
| Not pretrained | 80.0 |
| No VLM (DiT only) | 72.0 |
| Pretrained, frozen | 54.0 |

## Limitations (per the authors)

- Phase pairing assumes the human and robot episodes cover the same skill phases. Misalignment degrades the signal silently.
- Adaptation is bounded by the fast-weight network and the meta-trained projections. How far the deployment task can drift is not measured.
- Only egocentric RGB is used; hand pose, contact and 3D cues are left out.

## Claude's Take

> [!claude] "Unseen" is weaker than it sounds
> The meta-training data covers the same 9 tasks that are evaluated.
> Appendix B also says the paired human videos were recorded **in the household scenes later used as the New setting**.
> So at test time the human side is neither a new task nor a new scene for the meta-trained memory. The New split mainly tests robot-side scene shift.

> [!claude] The real contribution is the interface, not the test-time step
> Test-time training here is a single SGD step on a small MLP.
> The ablations say meta-training does the work: without it, Swap Place drops to 0. LoRA on the same videos is also bad.
> Read this as "learn a human-to-robot memory interface offline, then fill it at deployment".

> [!claude] The WAM-ICL collapse is the most interesting number
> In-context human video goes from 48.4 (cubicle) to 7.1 (household), below every other baseline.
> The authors suggest the backbone was never pretrained to condition on long human videos. If so, the comparison mostly shows that ICL needs pretraining, which [[robottt]]-style long-context training would address.

> [!claude] Text and tables disagree in places
> The text says WAM-TTT wins 7 of 9 tasks and ties Flip Steak at 10.0. Table 1 shows 6 wins and Flip Steak at 34.3 vs 34.2.
> The conclusion says it "matches or exceeds online-adaptation baselines", but no online-adaptation baseline is reported.
> Single-cell numbers should be read with care.

> [!question] Do the progress numbers fit 25 trials?
> Several cells (66.7, 55.6, 88.9, 44.4) look like ninths or thirds.
> With the Appendix D rubrics, a 25-trial mean can't be 66.7 for Deliver Drink (steps of 0.4 points) or 89.0 for Table Bussing with one item (steps of 2 points).
> The trial count or rubric used may differ from what is stated.

> [!question] What is "w/o TTT" in Table 3?
> It gets 74.1 on Swap Place, while "WAM (no adapt.)" in Table 2 and LDA in Table 1 get 44.4 on the same task.
> Possibly "w/o TTT" is the meta-trained model with no test-time step, but the paper calls it "the frozen WAM".

> [!question] How many human videos at test time?
> The paper says "a small batch" of in-scene human videos but gives no count or length.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- LDA-1B (Lyu et al., 2026): the backbone WAM, arXiv 2602.12215.
- Spatial-TTT (Liu et al., 2026): the fast-weight layer design WAM-TTT follows.
- MimicDroid (Shah et al., 2025): in-context learning from human play videos.
- EgoScale (Zheng et al., 2026): VLA scaled on egocentric human data; a baseline here.

## TODO

- [ ] Check the project page videos for the New-scene rollouts.
- [ ] Read LDA-1B to see how its video expert is trained.
