---
type: paper
title: "ForceVLA: Enhancing VLA Models with a Force-aware MoE for Contact-rich Manipulation"
short: ForceVLA
authors: [Jiawen Yu, Hairuo Liu, Qiaojun Yu, Jieji Ren, Ce Hao, Haitong Ding, Guangyu Huang, Guofan Huang, Yan Song, Panpan Cai, Wenqiang Zhang, Cewu Lu]
year: 2025
venue: NeurIPS
arxiv: https://arxiv.org/abs/2505.22159
website: https://sites.google.com/view/forcevla2025
code: https://github.com/ft-robotic/ForceVLA
categories: [force-tactile, foundation-model]
keywords: [VLA, force feedback, contact-rich manipulation, mixture of experts, multimodal fusion, flow matching, pi0, VLA post-training, teleoperation]
tldr: Fine-tunes π0 with one 6-axis force token, fused with the VLM's output tokens by a small transformer + 4-expert top-1 MoE (FVLMoE) and added to the action expert's input. On five real contact-rich tasks it averages 60.5% vs 37.3% for π0 without force and 40.2% with naive force. Adding force before the VLM fails (MoE before the VLM scores 0%).
status: to-read
tier: B
tier_why: "Force as one input token to π0; shows naive force can hurt"
idea: force-as-output
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: fp2
    note: Opposite design for force in foundation models. FP2 freezes π0/π0.5/GR00T and adds a separate 50 Hz force-control policy; ForceVLA fine-tunes π0 end-to-end with a force token and keeps outputting pose targets
  - id: t-rex
    note: Also a VLA with a dedicated expert for contact signals, and cites ForceVLA. Same lesson about naive fusion (π0.5 + tactile in the state drops 17 → 6 there; π0-fast + force drops 31 → 14.2 here)
  - id: foar
    note: Same group of ideas in a non-VLA policy. FoAR gates its force branch with a contact predictor; ForceVLA lets an MoE router decide per token. Both are SJTU (Cewu Lu) work
  - id: force-policy
    note: Force Policy outputs hybrid force-position control parameters; ForceVLA only uses force as an input and still commands pose targets
  - id: mate
    note: MATE runs the force policy at its own faster rate and composes it with the vision policy; ForceVLA reads one force sample per π0 action chunk
  - id: omnitactune
    note: Keeps the vision-only base policy (π0.5 among others) frozen and adds a tactile residual with real-world RL, instead of retraining the VLA with a new modality
  - id: omnivta
    note: Visuo-tactile alternative using fingertip touch and a tactile world model, vs ForceVLA's single wrist wrench
  - id: rdp
    note: Also uses the Flexiv-estimated TCP wrench on peeling and wiping, but reads it at 24 Hz in a fast decoder under a slow Diffusion Policy; ForceVLA reads one sample per π0 action chunk
  - id: adaptive-compliance-policy
    note: Uses force to set learned stiffness for an admittance controller; ForceVLA only reads force as an input and commands pose targets
  - id: pld
    note: Another way to improve a VLA on precise tasks without new sensors (residual RL + distillation); a useful contrast for how much of ForceVLA's gain needs force at all
  - id: 3d-vitac
    note: Same fusion lesson with touch instead of force. A separate tactile-image branch can hurt (Hex Key 0.65 → 0.50), and fusing in a shared space helps
---

## Summary

**Problem.** VLAs like π0 see images and text, not force. On insertion, wiping or peeling, they can't feel misalignment or contact pressure, especially under occlusion.

**Idea.** Treat the 6-axis wrench as its own modality, but add it **after** the pretrained VLM, not inside it. A small fusion block (FVLMoE) mixes one force token with the VLM's output tokens. Its output is added to the inputs of π0's flow-matching action expert.

**Contributions.**

| | What |
|---|---|
| ForceVLA | π0 + FVLMoE: a transformer layer + 4-expert, top-1 sparse MoE that fuses force with vision-language features |
| ForceVLA-Data | 244 teleop trajectories, ~140k synchronized timesteps, 5 tasks, vision + proprio + F/T (released on Hugging Face) |
| Evaluation | 5 real tasks, plus 5 generalization settings, fusion-point ablation, router analysis and a multi-task run |

**Headline.** 60.5% average success vs 37.3% (π0 without force). The paper calls this "+23.2%"; it is **percentage points**.

![Paper Fig. 1: without force (left) the policy inserts with a pose error and fails; with force (right) it notices the bad initial insertion and corrects it](figs/fig1-overview.webp)

## Method

{{viz: viz/pipeline.html height=700 caption="Where the force token enters π0, and the Table 3 score of each fusion point (click a strategy or a block; drawn by Claude)"}}

### Inputs and robot

| Input | Details |
|---|---|
| Vision | Third-person RealSense D435 + wrist RealSense D415, resized to 480×640 |
| Language | Task instruction |
| State $s_t$ | TCP pose (xyz + Euler) + gripper width (7-D) |
| Force $f_t$ | **Estimated** external wrench at the TCP, world frame, 6-D. One current reading, no history |
| Action | Chunk of target TCP poses + gripper widths |

Robot: Flexiv Rizon 7-DoF arm with a Dahuan adaptive gripper. Teleoperation with a Quest 3 VR headset.

### FVLMoE, step by step

1. **Force token.** `Linear(6 → 2048)` turns the wrench into one token.
2. **Concatenate.** Append it to the VLM's $N_{VL}$ output tokens.
3. **Shared layer.** One transformer encoder block (8 heads, head dim 256, MLP expansion 1).
4. **Sparse MoE.** 4 MLP experts (2048 → 2048), router 2048 → 4, **top-1 per token**, residual connection.
5. **Project.** `Linear(2048 → 1024)` to the action expert's width.
6. **Inject.** The last $H$ tokens are **added element-wise** to the action expert's suffix tokens (state + noisy action) at every denoising step.

![Paper Fig. 3: VLM → V-L features + force tokens → FVLMoE → F-V-L features → π0 action expert; new force is read after each executed chunk](figs/fig3-architecture.webp)

### Training

| Setting | Value |
|---|---|
| Base | π0-base (PaliGemma VLM + flow-matching action expert) |
| Demos | ~50 per task |
| Optimizer | Adam (β = 0.9, 0.95), lr 2.5e-5 → 2.5e-6, grad clip 1.0, bf16 |
| Single-task | 1 × RTX 4090, 10k steps, ~9 h |
| Multi-task | 2 × RTX 4090, 30k steps, ~12 h, global batch 16 (2048 effective with gradient accumulation) |

## Key Results

{{viz: viz/results.html height=560 caption="Main results, generalization, multi-task and peeling (paper Fig. 5, Tables 1, 2, 5; hover, with table views)"}}

![Paper Fig. 4: the five tasks: insert USB, pump bottle, insert plug, peel cucumber, wipe board](figs/fig4-tasks.webp)

### Main results (single-task, Fig. 5)

| Method | USB | Plug | Pump | Wipe-1 | Wipe-2 | Peel | **Avg** |
|---|---|---|---|---|---|---|---|
| **ForceVLA** | **25** | **80** | 67 | 64 | 27 | **100** | **60.5** |
| π0-base w/ F | 5 | 60 | **83** | 0 | 0 | 93 | 40.2 |
| π0-base w/o F | 5 | 45 | 33 | 45 | 9 | 87 | 37.3 |
| π0-fast w/o F | 0 | 25 | 25 | **91** | **45** | 0 | 31.0 |
| π0-fast w/ F | 0 | 30 | 25 | 20 | 10 | 0 | 14.2 |

- Wipe-1 = performs the wiping motion; Wipe-2 = fully erases the marks.
- **Peeling (Table 1):** 14.12 cm per stroke and 7 strokes to clean, vs 13.17 cm / 10 (π0 w/ F) and 10.27 cm / 14 (π0 w/o F).

### Generalization (Table 2)

| Setting | ForceVLA | Best baseline |
|---|---|---|
| Object Gen. 1 (bottle type) | 80 | 80 (π0-fast w/o F) |
| Object Gen. 2 (plug type) | 40 | 35 (π0-fast w/o F) |
| Height Gen. | 88.89 | 88.89 (π0-fast w/o F) |
| Visual Occlusion | **90** | 60 (π0-base w/o F) |
| Unstable Socket | 20 | **30** (π0-fast w/ F) |
| **Average** | **63.78** | 52.78 (π0-fast w/o F) |

The occlusion result (90 vs 60) is the clearest case where force replaces missing vision.

### Multi-task (Table 5, App. D)

One policy on four tasks: ForceVLA **67.5%**, π0-base w/ F 42.5%, π0-base w/o F 5%, both π0-fast variants 0%.

## What matters: Where to add force (Table 3)

| Fusion strategy | Success |
|---|---|
| π0 baseline (no force) | 45% |
| Linear projection, before VLM | 55% |
| MoE, before VLM | **0%** |
| Concatenate, after VLM | 60% |
| **FVLMoE, after VLM (ForceVLA)** | **80%** |

- **Before the VLM is risky.** The authors say it disturbs the VLM's pretrained feature distribution.
- **After the VLM works**, and the MoE fusion adds 20 points over plain concatenation.
- The baseline, concat and ForceVLA numbers equal the Insert Plug column of Fig. 5 (45, 60, 80), so this is very likely the plug task.

### Router behaviour (App. C)

![Paper Fig. 9: average top-1 routing probability per expert over task progress, for the five tasks](figs/fig9-router.webp)

- Expert 0 takes about half of the routing mass in every task.
- The authors see phase specialization in Insert Plug and Peel Cucumber, and one dominant expert in Wipe Board.
- Measured open-loop on ~10 test episodes per task.

## Limitations (per the authors)

- The force is an **estimated** external wrench, not a dedicated high-fidelity F/T sensor.
- Experiments used a costly arm with integrated force-torque sensing; they are testing cheaper platforms with retrofitted sensors.

## Claude's Take

> [!claude] "+23.2%" is points, and it is measured against the no-force baseline
> 60.5 − 37.3 = 23.2 points. Against π0 with naive force (40.2), the gain is 20.3 points. The text also mislabels the 37.3% baseline as "π0-base w/ F" once.

> [!claude] The win is uneven across tasks
> ForceVLA loses Pump Bottle to π0 w/ F (67 vs 83) and wiping to π0-fast (64 vs 91, 27 vs 45). Its average is lifted by Peel (100) and Plug (80). Wipe Board is counted twice in the average, which helps π0-fast more than anyone.

> [!claude] The router plot does not really show "phase-aware" experts
> In Fig. 9 the expert shares are nearly flat over task progress, with Expert 0 at about half. Also, routing is averaged over all tokens, and only 1 of the $N_{VL}+1$ tokens is force. So the plot mostly shows how VL tokens are routed.
>
> There is no ablation that replaces the MoE with a dense MLP of the same size. The gain could come from the extra attention layer over force + VL, not from routing.

> [!claude] Force is an input here, not a control target
> ForceVLA still outputs TCP pose targets for a position controller, from one force sample per chunk. [[fp2]] and [[force-policy]] instead output force-control parameters at 50 Hz, and [[adaptive-compliance-policy]] outputs stiffness. [[foar]], [[mate]] and [[rdp]] run force faster than vision.
>
> ForceVLA is the "just give the VLA a force token" end of the design space. Its strength is that it needs no controller changes.

> [!claude] Naive force can hurt a pretrained VLA
> π0-fast drops from 31.0 to 14.2 with force concatenated, and in Table 2 both π0 variants get worse with naive force. [[t-rex]] reports the same for π0.5 + tactile (17 → 6), and [[3d-vitac]] for a separate tactile-image branch on Hex Key (0.65 → 0.50). How you fuse the new modality matters as much as having it.

> [!claude] Small evaluations, single runs
> 10–20 trials per cell, one training run, no error bars. The ablation is one task. Gaps under ~15 points (e.g. 40 vs 35 on Object Gen. 2) should be read as ties.

> [!question] Trial counts don't match the percentages
> §5.1 says 20 trials for pumping and 10 for wiping. But Pump Bottle values (33, 83, 67, 25) look like twelfths, and Wipe Board values (91, 45, 64, 27, 9) look like elevenths. Either the counts differ from the text, or some trials were dropped.

> [!question] Which tokens are added to the action expert?
> §4.2 takes "the final $H_{action}$ tokens" of the FVLMoE output, a sequence of $N_{VL}$ VL tokens + 1 force token. That would be the force token plus the last $H-1$ VL tokens. The code would settle what is actually used.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- ForceVLA2 (arXiv 2603.15169, CVPR 2026, per a web search): a follow-up with a cross-scale MoE and hybrid force-position control. Not yet in the library.
- TLA: Tactile-Language-Action model (Hao et al., 2025), the tactile counterpart cited here.
- ForceMimic (Liu et al., 2024): force-centric imitation learning from the same SJTU group.

## TODO

- [ ] Check in the repo which FVLMoE output tokens are added to the action expert, and whether the MoE gets a load-balancing loss
- [ ] Read ForceVLA2 to see if it fixes the "force only as input" limitation
