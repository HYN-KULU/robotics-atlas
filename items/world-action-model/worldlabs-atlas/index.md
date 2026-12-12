---
type: paper
title: "Atlas: Autoregressive View Synthesis from Reconstruction to Generation"
short: Atlas (World Labs)
authors:
  - Keunhong Park
  - Justin Johnson
  - Ben Mildenhall
  - Panini Bhamidipati
  - Jason Bunk
  - Minhao Chen
  - Zeyi Chen
  - Jen-Hao Cheng
  - Karan Desai
  - Mohamed El Banani
  - Raghav Garg
  - Nikunj Gupta
  - Winnie Lin
  - Baqiao Liu
  - Bailey Miller
  - Eryn Qian
  - Katja Schwarz
  - Gowthami Somepalli
  - Chris Wendler
  - Chao-Yuan Wu
  - Chongjie Ye
  - Hao Zhang
  - Bingbing Zhuang
  - Daniel Chao
  - Mukesh Hira
  - Yi Hua
  - Eunjae Kim
  - Neilson Koerner-Safrata
  - Oscar Lorentzon
  - Anushka Sagar
  - Joned Sarwar
  - Madhumitha Sivaraj
  - Vibhaa Sivaraman
  - Andreas Sundquist
  - Zach Teed
  - David Tian
  - Jos van der Westhuizen
  - Yunhua Zhang
  - Yufeng Zhou
  - Martin Casado
  - Bardienus Duisterhof
  - Sheldon Lewis
  - Alexander Mcneilly
  - David Pantera
  - Li Fei-Fei
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2612.12474
website: https://worldlabs.ai/blog/atlas-paper
code:
categories: [world-action-model]
keywords: [world model, novel view synthesis, 3D reconstruction, autoregressive video generation, video diffusion model, teacher forcing, camera encoding, Gaussian splatting, metric depth, distribution matching distillation]
tldr: World Labs' 14B autoregressive diffusion model generates posed views one at a time, conditioned on any prefix of text, images, depth and earlier views, so reconstruction and generation become one task. Best LPIPS at every count from 2 to 128 input views on Mip-NeRF 360 and DL3DV-140; 85.8 overall on Orbia vs 80.9 for the next model.
status: to-read
tier: B
tier_why: "Novel-view generation model; marginal for robotics"
added: 2026-12-09
reviewed:
cover: figs/fig1-spectrum.webp
related:
  - id: far-1
    note: Another large "omni" foundation model that also outputs multi-view depth; FAR-1 is a discrete any-to-any MoE with geometry decoders, Atlas a view-diffusion model post-trained for depth and splats
  - id: ctrl-world
    note: Both are pose-conditioned multi-view video generators; Ctrl-World conditions on robot actions with pose-based memory retrieval, Atlas on camera poses with KV-cached keyframes
  - id: agentgarten
    note: Same toolbox (autoregressive video diffusion distilled with DMD plus an adversarial loss), used there as a real-time renderer of engine depth maps; Atlas-3D also generates views from depth maps
  - id: vpp2
    note: Video world model for robots built on a pretrained video model; both compare against Cosmos3, and Atlas shows camera control is where general video models fall short
---

## Summary

**Problem.** 3D reconstruction (many views in, the same scene out) and world generation (text or one image in, a new scene out) are usually separate fields with separate models.

**Core idea.** Both are *view synthesis* with different amounts of input. Atlas is one framewise autoregressive diffusion model: it generates one posed view at a time, conditioned on everything earlier in the sequence.

![Paper Fig. 1](figs/fig1-spectrum.webp)
*Paper Fig. 1. One model, three regimes: 64 input images (dense reconstruction), one image (sparse), text only (generation). Inputs blue, outputs orange.*

**What is new.**

- The task is set only by how the sequence is composed (text, images, depth maps, scale anchors in any order).
- **Teacher forcing** on a double sequence instead of diffusion forcing, so training matches KV-cached inference.
- **RICE**, a camera encoding inside attention that is SE(3)-invariant, works per ray (so fisheye and distorted lenses work) and can say "no camera".
- **Scale anchors**: optional tokens that give the depth of a few pixels to fix the scale of single-image generation.
- **Atlas-3D**: post-training adds depth maps and Gaussian splats as outputs.

**Who.** World Labs (Fei-Fei Li's company; project leads Keunhong Park, Justin Johnson, Ben Mildenhall). Published 2026-12-08. The blog says World Labs is now part of AMD and that code and weights are planned for early 2027.

{{video: https://wlt-ai-cdn.art/atlas/paper/media/fallback/capabilities-desktop.1c168021.mp4 caption="Project page: the capabilities figure, one input/output setup after another"}}

## Method

### Setup at a glance

| | |
|---|---|
| Size | 14B parameters (ablations: 5B) |
| Backbone | Single-stream DiT, parallel attention + SwiGLU, GQA, muP |
| Latents / text | Frozen FLUX.2 VAE (16× down, 128 ch); Qwen3-4B-FP8 text encoder |
| Context | 128 views at 1280×720 = 460K tokens (920K with teacher forcing) |
| Attention | Block-causal in every other layer; the rest attend only within a view |
| Objective | Rectified flow, x-prediction, each view with its own noise level |
| Inference | Distilled to 8 steps (self-gradient forcing + DMD + adversarial loss) |
| Data | Internal images and posed videos, native lens models (no undistortion) |

### A task is a sequence

![Paper Fig. 2](figs/fig2-sequence-tasks.webp)
*Paper Fig. 2. Image→views, text→views, depth→views and views→depth are just different block sequences (the depth rows use Atlas-3D).*

- Each block is text, a set of scale anchors, an image or a depth map. Inputs have noise level $t=0$, so any view can be an input or an output.
- Generation: denoise block $i$ from noise while attending to the clean KV cache of blocks $1..i-1$, then append it.
- The factorization is plain autoregression over blocks: $p(b_{N+1:N+M}\mid b_{1:N})=\prod_i p(b_i\mid b_{1:i-1})$.

### Teacher forcing, not diffusion forcing

![Paper Fig. 3](figs/fig3-attention-masks.webp)
*Paper Fig. 3. (a) Inference: a noisy block attends to clean cached blocks. (b) Diffusion forcing: noisy blocks attend to earlier noisy blocks, a train/test mismatch. (c) Teacher forcing: a clean and a noisy copy of each block; noisy copies see only clean history.*

- Teacher forcing costs ~1.89× the FLOPs per sample of diffusion forcing on their data mix.
- At matched FLOPs it is still better (Tab. 5: LPIPS .311 vs .319, MIND 5.84 vs 6.83).

### Worlds as posed images

**RICE (Rigid Invariant Camera Encoding).**

- Every patch gets a frame $T_i$ whose z-axis is its viewing ray.
- Queries are multiplied by $T_i^{-1}$ and keys by $T_j^\top$, so the score depends only on $T_i^{-1}T_j$ (relative pose).
- It uses 20 of the 128 channels per head; RoPE (time, rows, columns) uses the other 108.
- Because it acts per token, keys can be cached and standard fused attention kernels still work.
- A missing camera is encoded by multiplying keys by $S=\mathrm{diag}(1,1,1,-1)$. No real pair of cameras gives $\det=-1$, so "no camera" can't be confused with "same camera". This enables camera classifier-free guidance.

**Scale anchors.** One image fixes a scene only up to scale.

- During training, camera centers and anchor depths are rescaled by $\lambda$ with $\log_2\lambda\sim\mathcal U(-3,3)$; the pixels stay the same.
- The anchors are then the only scale signal. At inference they come from MoGe-2 metric depth (16 anchors).

{{video: https://wlt-ai-cdn.art/atlas/paper/media/fallback/lenses-desktop.26887a6b.mp4 caption="Project page: the same pose rendered through different lenses (RICE works per ray, not per pinhole matrix)"}}

### Rollouts beyond 128 views

Views need not be generated in temporal order.

- **Bit-reversal** order generates far-apart views first, so later views interpolate.
- **Hierarchical** rollouts generate keyframes first, then fill each segment, which only sees inputs, keyframes and its own views.

{{viz: viz/rollouts.html height=640 caption="Rollout order and context: orbits of 256–1024 views (Tab. A4) and large Zip-NeRF scenes (Fig. 9b). Click tabs and metrics; hover bars"}}

{{video: https://wlt-ai-cdn.art/atlas/paper/media/fallback/long-rollouts-desktop.4b4fb23d.mp4 caption="Project page: long rollouts"}}

### Atlas-3D

- Post-trains the 14B model so posed depth maps are a new block type, and adds a light dense head (one-step log-depth) and a per-pixel Gaussian branch.
- **View densification**: first generate extra RGB views, then predict splats from all of them.

## Key Results

### Reconstruction: 2 → 128 input views

![Paper Fig. 6](figs/fig6-two-view-nvs.webp)
*Paper Fig. 6. Two input views, PSNR/LPIPS per method. Regression methods are blurry but can still score high PSNR (LagerNVS 14.9 on Pine).*

{{viz: viz/reconstruction.html height=640 caption="Novel view synthesis vs number of input views, Atlas vs selected baselines; switch dataset and LPIPS/PSNR"}}

- LPIPS: Atlas is best at every count on both datasets (Tab. E6). The only exception is the "all views" setting on Mip-NeRF 360, where Zip-NeRF wins (.135 vs .143).
- Generative baselines GenRec and RoGe stop improving at 4–32 views and then get worse; Atlas improves at every count.

### Generation: Orbia

{{viz: viz/orbia.html height=600 caption="Orbia tier scores vs selected baselines and a static-image baseline (Tab. F1), and scores over pretraining checkpoints (Tabs. K1/K2)"}}

| Orbia (720 cases) | Cam. ctrl | Vis. qual | Input pres. | Content pers. | 3D cons. | Temp. stab. | Overall |
|---|---|---|---|---|---|---|---|
| **Atlas** | **93.3** | 77.0 | **83.6** | **90.9** | 75.3 | **91.1** | **85.8** |
| WorldCrafter-Fast | 85.8 | 73.3 | 78.2 | 84.8 | 74.7 | 86.8 | 80.9 |
| Seedance2.5∗ (best text) | 43.2 | 77.0 | 72.8 | 67.7 | 72.5 | 80.4 | 67.4 |
| Genie3∗ | 55.3 | 74.4 | 61.0 | 54.4 | 61.3 | 83.2 | 66.7 |
| Static input (repeat frame) | 19.0 | 80.2 | 81.0 | 98.9 | 93.0 | 84.4 | 69.0 |

∗ leaderboard score, no videos released.

{{video: https://wlt-ai-cdn.art/atlas/paper/media/fallback/generation-desktop.f3eaa534.mp4 caption="Project page: generation comparison along a camera trajectory"}}

### Explicit 3D (Atlas-3D)

| Depth, AbsRel ×10⁻³ (avg of 7 benchmarks) | |
|---|---|
| Atlas-3D, GT poses | **25.5** |
| π³X, GT poses | 29.1 |
| DA3, GT poses | 39.8 |
| Atlas-3D†, VGGT-Ω poses | **33.8** |
| π³ (no poses) | 35.7 |
| VGGT-Ω 1B (no poses) | 38.2 |

- Atlas-3D with GT poses wins on all seven depth benchmarks (Tab. 2).
- Splats (Tab. 3, avg over 6 datasets, 4–16 views): LPIPS .293 vs .321 for InfiniSplat v2; 2× view densification gives .284.
- But rendering Atlas's own views directly gives **.188**, far better than any splat.

### 4D (dynamic scenes)

| Tab. 4 | Cam×Time LPIPS | NVDynScene LPIPS | DyCheck MIND | AnyViewBench MIND |
|---|---|---|---|---|
| Atlas | **.189** | **.236** | **16.2** | **36.4** |
| Best other | .256 (MoVieS) | .406 (Shape of Motion) | 25.4 (Vista4D) | 36.8 (Vista4D) |

## What matters: Ablations

All on undistilled 5B models with matched FLOPs unless noted.

| Ablation | Result |
|---|---|
| Training recipe (Tab. 5) | Bidirectional joint denoising .280 LPIPS (no KV cache); teacher forcing .311; diffusion forcing .319 |
| Camera encoding (Tab. 6) | RICE: 6.29° rotation error, LPIPS .391; next best MeRoPE .406 (can't use FA4, 2.5–11× slower); Plücker raymap 11.6°, .463 |
| Camera CFG | Without it: 9.71°, .407 |
| Scale anchors, 1 view (Tab. 7) | DL3DV scale error .788 → .0682; with 4 views they barely matter |
| Data sampling (Fig. 11b) | Sequential unposed .551 → +poses .373 → +crops .369 → +covisibility .352 → +shuffling .330 |
| Pretraining for depth (Fig. 8) | AbsRel: none .136, T2I .0877, T2I + NVS .0630 |
| Rollout order (Tab. A3, 128-view orbit) | Sequential Q-SiT .657 vs bit-reversal .975 |

**Scaling.** Over 7 checkpoints of the 14B run, Mip-NeRF 360 mean LPIPS goes .484 → .254 and Orbia overall 67.2 → 83.4 (Tabs. K1/K2).

- The main text says Atlas beats prior methods after 10% of pretraining (Fig. 12, mean over view counts).
- App. K is more nuanced: at the extremes on Mip-NeRF 360 (GenRec at 2 views, Mip-Splatting at 128), the best baseline stays ahead until the 74.5% checkpoint.

## Limitations (per the authors)

- Autoregressive drift on long rollouts makes streaming inference hard. Hierarchical sampling and distillation reduce it but don't remove it.
- High-FPS video flickers between frames, perhaps because of the image (not video) VAE.
- Atlas needs camera poses as input and does not predict them (unlike VGGT-Ω).
- Hierarchical and bit-reversal rollouts need all target poses in advance, so they don't fit interactive use (App. A.5).

## Claude's Take

> [!claude] The real result is that one model wins at both ends
> Specialists win one end each: per-scene optimizers when views are dense, generative priors when they are sparse. Generative "unified" models like GenRec and RoGe get *worse* past 4–32 views.
>
> Atlas improving monotonically up to 128 views is the strongest evidence for the "reconstruction = grounded generation" claim. That matters more than the Orbia number.

> [!claude] The LPIPS story is softer under PSNR
> The paper picks LPIPS as its main metric and gives a fair reason: blur wins PSNR.
>
> But under PSNR, Atlas does not win the extremes. LagerNVS and GenRec beat it at 2 views on Mip-NeRF 360 (16.8 and 16.1 vs 15.5). Mip-Splatting beats it at 128 views (27.5 vs 26.4), and Zip-NeRF on DL3DV at 64–128.
>
> So in the dense regime, "matches SSO" is the honest reading, not "beats".

> [!claude] Orbia rewards not moving, and the paper says so
> A static video of the input frame beats every model on visual quality, content persistence and 3D consistency. Text-to-video models with little camera motion benefit the same way.
>
> Atlas's lead comes mostly from camera control (93.3 vs ≤43.2 for text models). Read its 75.3 on 3D consistency as "good while actually moving the camera". Credit to the authors for adding the static baseline and fixing the evaluator's intrinsics bug.

> [!claude] For robotics, the useful parts are RICE and teacher forcing, not the model
> There are no actions and no physics here, and it needs given camera poses. It is a world model in the "3D scene" sense, not an action-conditioned one like [[ctrl-world]] or [[vpp2]].
>
> What transfers:
> - RICE handles fisheye/wrist-camera rays, missing cameras and KV caching in one design.
> - Teacher forcing beats diffusion forcing at matched FLOPs.
> - Keyframe-first rollouts don't drift.
>
> Atlas-3D's depth results (25.5 vs 29.1 AbsRel) also suggest that view-synthesis pretraining is a good recipe for geometry backbones.

> [!question] Baselines from the future are hard to check
> Most comparison models (WorldCrafter-Fast, SolarWM-H3, GenRec, RoGe, InfiniSplat v2) are recent preprints. WorldCrafter-Fast has no size listed.
>
> The authors re-ran 24 Orbia baselines with their own evaluator fix (+2.0 to +5.1 on 3D consistency). The five leaderboard-only models (Kling3.0, Seedance2.5, HappyOyster, Genie3, Hy-Nomas) were not re-scored, so their 3D consistency is likely understated. That doesn't change the overall ranking but makes per-tier gaps uncertain.

> [!question] Training data is undisclosed
> "Internal images and videos" posed by an internal SfM pipeline. Data size and token count are not given (only relative shares of pretraining tokens), so the scaling curve can't be put on an absolute axis.

## Discussion Log

- **2026-12-09**: Initial write-up from the arXiv PDF (all main text plus appendices A–C, E–F, I, K) and the World Labs blog.

## My Notes

## Related Work to Read

- CAT3D / ReconFusion: earlier multi-view diffusion for 3D, partly the same authors (Mildenhall, Park)
- SEVA (Stable Virtual Camera): main generative NVS baseline
- Diffusion Forcing and ACDiT / BD3-LMs: the training schemes compared in Tab. 5
- Self-gradient forcing: the few-step distillation method used
- Orbia benchmark: to see how the six tiers are computed
- PRoPE / GTA / UCPE: the camera encodings RICE builds on

## TODO

- [ ] Check whether the early-2027 code/weights release includes Atlas-3D and the RICE implementation
- [ ] Read App. J (space-time control) for how timestamps and poses are separated in dynamic scenes
