---
type: paper
title: "Semantically Aligned Latent Actions Enable Dual-Axis Scaling of Embodied Foundation Models"
short: SALA
authors: [Jiachun Jin, Zetong Zhou, Haonan Wang, Zhijie Deng]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.17110
website: https://sala-vla.github.io/
code: 
categories: [foundation-model, dexterous-manipulation]
keywords: [VLA, latent action, human video, egocentric video, cross-embodiment, action representation, bimanual manipulation, dexterous hand, RoboTwin, flow matching, robot pretraining data]
tldr: A latent-action tokenizer trained on unpaired human and robot clips, where a robot-only action decoder grounds robot latents and a language-similarity soft-neighbourhood loss pulls human latents onto robot latents with the same atomic action. Its latents then supervise a Qwen3-VL-4B VLA on 2,678 h of human video. SALA reaches 64.4% average on RoboTwin 2.0 (π0.5 58.7%, WAMs collapse to 3–4% on Random) and 72.5% on four real dexterous bimanual tasks (OpenWAM-α 63.75%, GR00T N1.7 41.25%).
status: to-read
tier: B
tier_why: "Latent actions aligned across human and robot clips; language still does better at retrieval"
idea: human-data-vla
added: 2026-12-10
reviewed: 2026-12-10
cover: figs/fig1-overview.webp
related:
  - id: shape
    note: Same Sharpa/SJTU group, same Qwen3-VL-4B + 0.6B expert and Sharpa North platform; SHAPE bridges humans via retargeted EEF + FAST tokens, SALA via language-aligned latent actions with no hand tracking
  - id: touchwam
    note: Another Sharpa-hand foundation model mixing human video and robot data, but through a world action model with touch
  - id: t-rex
    note: Same two 22-DoF Sharpa Wave hands; tactile VLA with egocentric-video midtraining
  - id: dap
    note: Same Sharpa North + Sharpa Wave hardware; agentic alternative to training a VLA
  - id: wam-ttt
    note: Uses human video via a world action model; SALA argues latent actions avoid predicting pixels and stay robust under randomization
  - id: vpp2
    note: Video-prediction (WAM) route to using video; WAM-style baselines in SALA's Table 2 collapse on RoboTwin Random
  - id: robotwin-2
    note: Benchmark for SALA's simulation study (50 tasks, Clean and Random)
  - id: exploratory-midtraining
    note: Also a pre/mid/post-train VLA recipe; β-DATA changes what mid-training robot data covers, SALA adds a human-video pre-training stage
---

## Summary

**Problem.** Human video is cheap and huge, but it has no robot actions. Latent action models (LAMs) fill the gap by inferring a code z from two frames, but reconstruction-only latents mostly encode *what the scene looks like*, not *what the hand did*. A human "grasp" and a robot "grasp" end up far apart.

**Idea.** Use language once, at tokenizer time, as a bridge. Each clip gets a short atomic-action description ("the right hand grasps the cup"). Human latents are pulled toward robot latents whose descriptions are similar, while robot latents are anchored by an action decoder and held fixed with a stop-gradient.

**Result.** The frozen tokenizer labels any video with latent actions, so a VLA can pre-train on 2,678 h of human video. The paper calls this "dual-axis scaling": more general human video in pre-training, and more task human demos in post-training, both help.

![Paper Fig. 1. Human and robot clips of the same atomic action map to nearby latents; the VLA then scales along two data axes.](figs/fig1-overview.webp)

## Method

Two stages: train and freeze the tokenizer, then train the VLA against its labels.

{{viz: viz/pipeline.html height=780 caption="Pipeline (click any box) and an illustrative toy of why alignment matters (drawn by Claude)"}}

**Tokenizer** (one shared encoder for both embodiments):

| Piece | What it does | Data |
|---|---|---|
| Encoder + SoftVQ | DINOv2 features of (o<sub>t</sub>, o<sub>t+k</sub>) → 8 tokens, 256-code SoftVQ | human + robot |
| Visual decoder G<sub>v</sub> | Predicts DINOv2 features of o<sub>t+k</sub> | human + robot |
| Action decoder G<sub>a</sub> | Predicts the action chunk (Huber) | robot only |
| Alignment L<sub>align</sub> | CE between language-similarity and latent-similarity softmaxes over robot clips in the batch | human latents only (stop-grad on robot) |

$$\mathcal{L}_{tok} = \tfrac12(\mathcal{L}^H_{vis} + \mathcal{L}^R_{vis}) + \lambda_{act}\mathcal{L}_{act} + \lambda_{align}\mathcal{L}_{align}$$

with λ<sub>act</sub> = 5, λ<sub>align</sub> = 0.005 in the real world (10 and 0.001 in sim). Text encoder: Qwen3-Embedding-4B (real) or CLIP ViT-B/32 (sim). Real-world descriptions come from a VLM (Doubao-Seed-2.0-Pro) that segments trajectories into atomic actions (median 1.50 s).

**Policy.** π0-style: Qwen3-VL-4B + a 0.6B Qwen3-style action expert. Eight learnable latent queries predict the teacher's token distributions (KL loss, weight 0.1); the noisy action tokens attend to them. Human clips train only the latent queries.

| Stage | Data | Loss |
|---|---|---|
| Pre-train | General human video (up to 2,678 h) | latent only |
| Mid-train | 888 h Sharpa North teleop | flow matching + latent |
| Post-train | Per-task teleop + per-task human demos | flow matching (robot) + latent (both) |

![Paper Fig. 2. Left: tokenizer with robot-anchored alignment. Right: VLA with latent queries.](figs/fig2-method.webp)

**Data** (Table 1):

| Setting | Human / proxy-human | Robot |
|---|---|---|
| Sim (RoboTwin 2.0) | 27,000 ARX-X5 trajectories, 68.0 h | 2,500 Aloha-AgileX trajectories, 9.2 h |
| Real | 2,678 h human video (983 h annotated for the tokenizer) | 888 h Sharpa North teleop |

> [!note] Hardware
> Sharpa North wheeled humanoid: two 7-DoF arms, two 22-DoF Sharpa Wave hands (tactile sensors unused). 63-D joint actions, 32-step chunks at 60 Hz; head stereo + two wrist fisheye cameras.

## Key Results

{{viz: viz/results.html height=620 caption="All headline numbers, with table views (Paper Tables 2, 4, 5, 6 and Fig. 4)"}}

**RoboTwin 2.0** (50 tasks, 100 rollouts each; Table 2):

| Method | Robot-pretrained init | Clean | Random | Avg |
|---|---|---|---|---|
| π0.5 | ✓ | 70.7 | 46.6 | 58.7 |
| LingBot-VA | ✓ | 75.8 | 38.4 | 57.1 |
| InternVLA-A1.5 | × | 67.8 | 40.1 | 54.0 |
| OpenWAM | × | 86.8 | 3.9 | 45.4 |
| FastWAM | × | 79.4 | 3.2 | 41.3 |
| UniVLA (LAM) | ✓ | 48.6 | 5.6 | 27.1 |
| **SALA** | × | 80.2 | **48.6** | **64.4** |

**Real robot** (4 dexterous bimanual tasks, 20 trials each; Table 4):

| Method | Gear | Pour | Flower | Spoon | Avg |
|---|---|---|---|---|---|
| Vanilla VLA | 8 | 5 | 4 | 5 | 27.50% |
| GR00T N1.7 | 9 | 10 | 6 | 8 | 41.25% |
| OpenWAM-α | 12 | 15 | 8 | 16 | 63.75% |
| **SALA** | 15 | 16 | 11 | 16 | **72.50%** |

{{video: https://sala-vla.github.io/demo/SALA_all_tasks_4x.mp4 caption="All four real tasks (4× speed), project page"}}

## Dual-axis scaling

| Axis | Setting | Result |
|---|---|---|
| Pre-training human video | 0 / 473 / 1,103 / 2,678 h | Validation action L1 falls at every step; −2.21% vs 0 h, −4.10% vs vanilla VLA |
| Post-training human demos | 10% / 50% / 100% | 53.75 / 60.00 / 72.50% average success |

Even the 0 h variant beats the vanilla VLA on L1, so part of the gain is the latent-action objective itself, before any pre-training video.

## What matters: Ablations and latent analysis

| Variant (RoboTwin) | Clean | Random |
|---|---|---|
| Full SALA | 80.2 | 48.6 |
| − L<sub>align</sub> | 75.5 | 36.8 |
| − stop-gradient | 73.5 | 46.8 |

- **Hard VQ instead of SoftVQ:** the alignment loss stays near its uniform-prediction value, while reconstruction is comparable (Fig. 7).
- **What the latents encode** (median R², Fig. 5b): scene 0.14 → 0.04, action 0.41 → 0.67.
- **Human → robot retrieval** (Table 6): same atomic action in sim 41.3% → 78.2% (all 47 tasks improve). In the real world, same task 3.8% → 34.2%, versus 55.0% when retrieving by language directly.

![Paper Fig. 5. Latent organization: alignment shifts variance from scene to action.](figs/fig5-latent-organization.webp)

![Paper Fig. 6. Nearest robot clips for human queries, reconstruction-only vs SALA.](figs/fig6-retrieval.webp)

## Limitations (per the authors)

- The tokenizer needs atomic-action descriptions for its training clips (from task programs in sim, a VLM in the real world).
- Scaling is shown only up to 2,678 h of human video.

## Claude's Take

> [!claude] The Random column is the real story
> On Clean, WAMs win (OpenWAM 86.8 vs SALA 80.2). On Random they collapse to 3.2–3.9%, while SALA holds 48.6, above π0.5 (46.6) without any robot-pretrained init. Latents of DINOv2 features seem far more robust to clutter and texture shifts than predicted pixels. Caveat: the sim "human" data is another *robot* arm (ARX-X5) rendered in the same simulator, so the sim study tests cross-embodiment transfer, not the human-to-robot gap.

> [!claude] The pre-training axis is weak evidence
> "Dual-axis scaling" rests on two very different curves. Post-training human demos move success by 18.75 points. Pre-training on 2,678 h moves offline action L1 by only 2.21%, with no success rates reported, and the exact L1 values appear only in a plot. I would not cite this as proof that human-video pre-training scales.

> [!claude] The 45-point gap over the vanilla VLA is confounded
> The vanilla VLA has the same architecture minus latent actions, so it also cannot use human demos. SALA's 72.5 vs 27.5 therefore mixes "latent actions help" with "7.9–13.4 h of extra human demos per task". The cleaner read is the 10% human-demo point: 53.75%, already twice the vanilla VLA.

> [!claude] Alignment helps, but language is still better at retrieval
> Real-world same-task retrieval jumps from 3.8% to 34.2%, yet retrieving by the language descriptions themselves gets 55.0% (same verbs of both hands: 17.0% vs 66.4%). The latents are a lossy copy of the language signal. The point is that the policy can produce them from frames alone, at deployment and on unlabelled video.

> [!claude] Compared with SHAPE
> Same lab, backbone and robot as [[shape]]. SHAPE needs hand tracking and retargeting to give humans explicit EEF actions; SALA needs only frames, plus language on a ~983 h annotated subset. SALA's human signal is weaker (it never becomes an executable action), but it scales to any video. A head-to-head on the same tasks would settle which bridge is better.

> [!question] Open questions
> - Exact pre-training L1 values are only plotted (Fig. 4), not given in the text.
> - The paper says SALA "requires a substantially lower training cost" than OpenWAM-α but gives no number.
> - How does a vanilla VLA do when post-trained on the same human demos through some other route (e.g. as video co-training)? Without it, the share of the gain from latent actions alone is unclear.

## Discussion Log

- **2026-12-10**: Initial write-up.

## My Notes

## Related Work to Read

- UniVLA (task-centric latent actions) and LAPA/Genie-style LAMs, the reconstruction-only baselines SALA improves on.
- OpenWAM-α, the strongest real-world baseline (also uses human demos).

## TODO

- [ ] Check the code release (project page: "Code soon") for the atomic-action annotation prompt.
- [ ] Add UniVLA to the library to compare latent-action designs.
