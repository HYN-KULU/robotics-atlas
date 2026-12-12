---
type: paper
title: "Focus4Dex: Action-Guided Visual Information Selection and Utilization for Dexterous Manipulation"
short: Focus4Dex
authors: [Wensi Huang, Yangkun Zhu, Tutian Tang, Wanli Xing, Xingyu Ji, Yang Li, Feng Zhao, Kaifeng Zhang, Qiaojun Yu, Weinan Zhang]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.38172
website: https://0309hws.github.io/Focus4Dex.github.io/
code:
categories: [dexterous-manipulation, foundation-model]
keywords: [dexterous hand, VLA, pi0.5, active perception, visual attention, perturbation attribution, AdaRMS, tool use, deformable object manipulation, bimanual manipulation]
tldr: "Gives π0.5 a high-resolution crop of the one image region that matters. Offline, blurring each of 256 windows on a fine-tuned π0.5 and measuring the action shift finds an 'action-sensitive visual region' (AVR). A small head learns to predict that box online, and the crop plus box geometry modulate the action expert through gated AdaRMS while the VLM prefix stays untouched. On a 65-DoF Sharpa North doing paper folding, cutting, unfolding and thread cutting (50 trials each), mean success is 50.5% vs 38.0% for the matched π0.5, at 152.7 vs 131.2 ms per inference."
status: to-read
tier: A
tier_why: "Two borrowable techniques for any π0.5-style VLA: mine 'where to look' by perturbing a trained policy, and inject extra conditioning via AdaRMS on the action expert, not the VLM prefix (25% → 60% across routes)"
added: 2026-12-12
reviewed:
cover: figs/fig1-teaser.webp
related:
  - id: tempo
    note: "Same recipe shape: a perceptual blind spot of single-frame π0.5 (TEMPO, motion; Focus4Dex, resolution) fixed by adding a small conditioning input and keeping the rest of the VLA"
  - id: t-rex
    note: The opposite bet for precise bimanual dexterity on Sharpa hands, fast touch instead of sharper vision; the paper argues force is "not universally the primary bottleneck"
  - id: fingr
    note: Also a Sharpa-hand precision task with an extra, task-local input (finger-relative cube points vs an image crop)
  - id: dexforesight
    note: Same Sharpa North platform and same idea of bolting a training-derived signal onto a VLA; DexForesight distills a spatial world model, Focus4Dex distills a perturbation-attribution map into a box head
  - id: shape
    note: Sharpa's dexterous π0.5-style VLA; Focus4Dex starts from plain π0.5 and only fixes visual resolution
---

## Summary

**Problem.** Precise dexterous work on thin things (a cut line, a thread, a crease) is often a *vision* problem, not a force problem. A head camera downsampled to 224×224 for π0.5 shrinks a printed contour or a thread to a few pixels, so the policy literally can't see the blade–line alignment it needs.

**Idea.** Ask a trained policy where it is looking, then give it a sharper view of exactly that.

1. **AVR Discovery (offline).** Fine-tune π0.5 on the demos, freeze it, and blur each of 256 overlapping 64×64 windows. The window whose blur moves the predicted action chunk most marks the **Action-sensitive Visual Region (AVR)**. No human labels.
2. **AVR Localization (online).** A tiny head on the VLM prefix tokens regresses that box in one pass, so no perturbations are needed at run time.
3. **Action-conditioned Visual Modulation.** The native-resolution crop plus the box geometry become one vector that modulates the action expert's normalization (gated AdaRMS). The global views keep flowing through the VLM unchanged.

**Result.** 50.5% mean success over four real tasks on a 65-DoF Sharpa North (two 22-DoF Sharpa hands), +12.5 points over the matched π0.5.

{{video: https://0309hws.github.io/Focus4Dex.github.io/assets/demo.mp4 caption="Project page demo video"}}

## Method

![Paper Fig. 2 — AVR discovery (a), online AVR localization (b), and AdaRMS modulation of the action expert (c)](figs/fig2-pipeline.webp)

| Stage | What happens | Key details |
|---|---|---|
| Reference policy | π0.5 fine-tuned on task demos, frozen | 2 epochs, batch 16 |
| AVR Discovery | Clean pass vs 256 blurred passes on the head image | 16×16 grid of 64×64 Gaussian-blurred windows; same initial noise, 10 denoising steps; $d_j$ = RMS action change over first K=20 steps × 65 DoFs |
| Map → box | Soft-mask weighted map, smoothing, min–max | Threshold max(Q0.85, 0.8·max), 8-connected peak component, +24 px pad clipped to [88, 156], squared, ×1.2 |
| AVR Localization | LayerNorm + attention pooling + MLP on VLM prefix tokens | Smooth-L1 + GIoU; trained last, with the whole policy frozen (8 epochs) |
| Local branch | Native-res crop → shared SigLIP → 4×4 tokens → mean-pool; plus (cx, cy, w, h, valid) embedding | RMS capped at 1; crop dropout 0.3 with a learned null |
| Injection | $c_{t,\tau} = e(\tau) + \tanh(\gamma)\, f_{AVR}(\bar z_t, b_t)$ into AdaRMS of all 18 action-expert blocks | γ initialized to 0, so training starts as π0.5 |

$$d_j = \sqrt{\frac{1}{K \cdot 65}\sum_{k=1}^{K}\sum_{a=1}^{65}\left(A^{(j)}_{ka}-A^{(0)}_{ka}\right)^2}, \quad K = 20$$

{{viz: viz/avr-discovery.html height=830 caption="Illustrative · not paper data. How a perturbation map becomes a crop, and why it beats an object box"}}

![Paper Fig. 3 — discovered AVRs and their native-resolution crops on the four tasks](figs/fig3-avrs.webp)

## Key Results

{{viz: viz/results.html height=470 caption="Paper Tables 1 and 2, task by task"}}

**Main comparison** (Table 1, 50 trials per task and method; all trained per task on identical demos):

| Policy | Folding | Cutting | Unfolding | Thread | Mean |
|---|---|---|---|---|---|
| LingBot-VA | 16 | 0 | 10 | 42 | 17.0 |
| OpenWAM | 18 | 0 | 12 | 48 | 19.5 |
| DM0.5 | 42 | 0 | 26 | 12 | 20.0 |
| π0 | 60 | 22 | 12 | 34 | 32.0 |
| π0.5 | 62 | 36 | 18 | 36 | 38.0 |
| **Focus4Dex** | **76** | **42** | **30** | **54** | **50.5** |

- Largest gain on **thread cutting** (+18 over π0.5), smallest on **paper cutting** (+6), where Fig. 5 shows cleaner cut edges than the binary metric reflects.
- **Latency**: 152.7 ms vs 131.2 ms for matched π0.5 (RTX 4090, batch 1, 10 denoising steps, 100 calls). The global prefix is encoded once; only the box head and crop encoding are extra.
- Data: 510 / 780 / 1,061 / 554 demos for folding / cutting / unfolding / thread.

## What matters: where to focus and how to inject

Table 2 (20 trials per task, all rows predict regions online):

| Configuration | Mean |
|---|---|
| Prefix Concatenation (256 crop tokens in the VLM) | 25.00 |
| Prefix Resampler (16 tokens in the VLM) | 33.75 |
| Suffix Tokens (16 tokens before the noisy actions) | 38.75 |
| Suffix Cross-Attention | 45.00 |
| Suffix AdaRMS, object-centric SAM3.1 box | 52.50 |
| **Suffix AdaRMS, AVR (Ours)** | **60.00** |

- **How to inject** spans 35 points. Anything that touches the VLM prefix is worst; the authors' reading is that extra tokens disrupt pretrained multimodal pathways.
- **Where to focus**: AVR beats object boxes by 7.5 points. The object box wins folding by one trial (90 vs 85), and AVRs win the three tool/edge tasks.

## Limitations (per the authors)

- Binary success misses execution quality (cut accuracy, crease alignment); they show it only qualitatively.
- Synchronous execution; they say it could plug into Real-Time Chunking without changes, but don't test it.
- Tables 1 and 2 come from separate campaigns (lighting, tool placement differ) and should only be compared within a table.

## Claude's Take

> [!claude] The conditioning ablation is the most portable result
> Whatever extra signal you want to add to a π0.5-style VLA (a crop, touch, a goal), Table 2 says: put it into the **action expert's AdaRMS** with a zero-init gate, not into the VLM prefix. 25% → 60% with the same crop and data is a large, clean spread. Caveat: 20 trials per cell, one platform, and the gap between AdaRMS and cross-attention (60 vs 45) comes mostly from paper cutting (35 vs 0) and unfolding (45 vs 30).

> [!claude] Read 50.5% and 60.0% as the same checkpoint in two campaigns
> Focus4Dex scores 50.5% in Table 1 and 60.0% in Table 2. The supplement says it's the same checkpoint evaluated at different times; so a ~10-point swing comes from campaign conditions alone. That is the same size as the headline +12.5 over π0.5, which is well matched within its table but reminds you how noisy real dexterous evaluation is.

> [!claude] Perturbation attribution as a label source is the clever part
> The AVR is "what this trained policy is sensitive to", not "where the object is". That's why it lands on the blade–line intersection instead of the whole sheet. It costs 257 forward passes per training frame offline and then disappears into a box regressor. The same trick would give free supervision for any "where to look" module (active cameras, foveation, wrist-camera selection).

> [!claude] The world-model baselines are not the point
> LingBot-VA, OpenWAM and DM0.5 score 0% on paper cutting and ~20% mean; they were trained per task on ~500–1,000 demos with the authors' setup. The meaningful comparison is π0.5, which shares backbone, data and training. The others mostly show these tasks are hard for current models.

> [!question] How big is the regressor's error at run time?
> The localization head is trained on teacher AVRs, but no box accuracy (IoU against the teacher) or failure analysis of wrong crops is reported. Failure categories in Supp. C are all physical (contact, slip, geometry).

## Discussion Log

- **2026-12-12**: Initial write-up.

## My Notes

## Related Work to Read

- Seeker (Zhuang et al., "Attention from action, for action", CoRL 2026): action-supervised attention bottleneck, the closest prior.
- Look, Focus, Act (Chuang et al., ICRA 2026): gaze-guided foveated ViT.
- Embodied interpretability / ISS (Zhang et al., ICML 2026): the perturbation attribution AVR Discovery builds on.

## TODO

- [ ] Check whether the code release includes AVR Discovery and the AdaRMS conditioning patch for openpi.
