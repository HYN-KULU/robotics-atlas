---
type: paper
title: "Video Prediction Policy: A Generalist Robot Policy with Predictive Visual Representations"
short: VPP
authors: [Yucheng Hu, Yanjiang Guo, Pengchao Wang, Xiaoyu Chen, Yen-Jen Wang, Jianke Zhang, Koushil Sreenath, Chaochao Lu, Jianyu Chen]
year: 2025
venue: ICML 2025 (Spotlight)
arxiv: https://arxiv.org/abs/2412.14803
website: https://video-prediction-policy.github.io/
code: https://github.com/roboterax/video-prediction-policy
categories: [world-action-model, foundation-model]
keywords: [video diffusion model, video prediction, predictive visual representation, Stable Video Diffusion, inverse dynamics, diffusion policy, generalist robot policy, CALVIN, MetaWorld, dexterous hand]
tldr: Fine-tunes Stable Video Diffusion into a text-guided manipulation video predictor, then uses a single forward pass of it (no denoising loop) as the vision encoder for a Video Former + DiT diffusion policy, running at 7–10 Hz. It reaches 4.33 Avg. Len on CALVIN ABC→D (best baseline RoboUniview 3.65; 3.25 with 10% of the data) and 60.5% vs 32.8% for the best baseline on unseen dexterous-hand tasks.
status: to-read
tier: B
tier_why: "Origin of 'one forward pass of a video model as the policy encoder'"
idea: world-action-models
added: 2026-12-07
reviewed:
cover: figs/fig2-architecture.webp
related:
  - id: vpp2
    note: Direct successor from the same group (Yanjiang Guo et al.)
  - id: ctrl-world
    note: Later work by the same co-first author (Yanjiang Guo); also a robot video model, but used as an action-conditioned world model rather than as a policy's vision encoder
---

## Summary

Generalist robot policies usually see the world through a vision encoder pre-trained on single images or image pairs (MAE reconstruction, contrastive learning: R3M, VC-1, Voltron). Such encoders describe the **current** frame only. The paper's hypothesis: the internal features of a **video diffusion model (VDM)** that predicts the future from (current frame, instruction) contain both the present and the predicted dynamics, so a policy conditioned on them only has to learn an *implicit inverse dynamics model* ("track where the arm goes in the predicted future").

**Video Prediction Policy (VPP)** has two stages:

1. Fine-tune **Stable Video Diffusion (1.5B)** into a text-guided video prediction (TVP) model for manipulation, on 375k trajectories of human (Something-Something-v2), internet robot (OXE subsets), simulated and self-collected video. Then freeze it.
2. Use the TVP as an **encoder, not a denoiser**: one forward pass from pure noise, aggregate the up-sampling features, compress them with a **Video Former**, and decode actions with a **DiT diffusion policy**.

Because no video is actually denoised, the policy runs closed-loop at 7–10 Hz on an RTX 4090. That speed is what separates it from UniPi/SuSIE-style "generate the future, then act" methods.

![VPP architecture](figs/fig2-architecture.webp)
*Paper Fig. 2: Stage 1 learns the predictive representation; Stage 2 learns actions from it.*

## Method

{{viz: viz/pipeline.html height=620 caption="VPP pipeline with clickable components and the TVP data mix (drawn by Claude from Sec. 4, Tables 4, 8, 10–13)"}}

- **TVP model.** SVD conditions on the first frame only, so VPP adds CLIP text features via cross-attention and reduces the output to 16×256×256. Loss: diffusion reconstruction of the clip, with per-source weights $\mathcal{L}_\text{video} = \lambda_H \mathcal{L}_{D_H} + \lambda_R \mathcal{L}_{D_R} + \lambda_C \mathcal{L}_{D_C}$ (human, internet robot, self-collected). One TVP model is trained on all sources, including CALVIN-ABC, MetaWorld and both real platforms (Table 8); 2–3 days on 8× A100. FVD on Bridge: 41.4 vs 246.3 for Seer (Table 9).
- **Predictive representation.** Input the current frame concatenated with the final noised latent (typically white noise); take the features of every up-sampling layer, interpolate them to one spatial size, and stack on channels: $F_p \in \mathbb{R}^{T\times(\sum_m C_m)\times W_p\times H_p}$. Each camera (static, wrist) is encoded separately.
- **Video Former.** $T\times L$ learnable tokens do spatial attention to each frame's static + wrist features, then temporal attention and an FFN (6 layers). This reduces latency from ~450 ms to ~140 ms (Table 4).
- **Action head.** MDT-style DiT diffusion policy cross-attending to the tokens, 10 sampling steps, 10-step action chunks (10×7 for CALVIN/Franka, 10×18 for the XHand). Stage 2 takes 6–12 h on 4× A100.

![One-step representation](figs/fig4-one-step-representation.webp)
*Paper Fig. 4: input (yellow), ground truth (green), 30-step denoised prediction (red), and the single forward pass the policy actually uses (blue). The one-step "video" is blurry but already shows arm and object motion.*

## Key Results

{{viz: viz/results.html height=560 caption="CALVIN, MetaWorld, ablations and real-world results (redrawn by Claude from Tables 1–4, 6–7, 10–12; hoverable, with table views)"}}

| Benchmark | Metric | VPP | Best baseline |
|---|---|---|---|
| CALVIN ABC→D | Avg. Len (of 5) | **4.33** | 3.65 (RoboUniview); GR-1 3.06 |
| CALVIN ABC→D, 10% data | Avg. Len | **3.25** | 1.41 (GR-1, 10%) |
| MetaWorld, 50 tasks | Avg. success | **68.2%** | 57.4% (GR-1) |
| Franka, seen / unseen | Avg. success | **85.6% / 73.7%** | 56.3% / 46.3% (Susie) |
| XHand, seen / unseen | Avg. success | **74.9% / 60.5%** | 45.0% / 32.8% (Susie) |
| XHand, tool use (4 tools) | Avg. success | **68%** | 23% (Susie) |

*Paper Tables 1, 2, 6, 7. Real-world baselines are Diffusion Policy, Susie and GR-1 only.*

- **CALVIN success on the 5th chained task** is 76.9% for VPP vs 50.7% (RoboUniview) and 40.1% (GR-1). The gap grows with chain length.
- **Real world:** 2,000 Franka trajectories over 30+ tasks; the dexterous-hand set is 100+ tasks with tool use (spoon, hammer, drill, pipette). Unseen = new object or new background. On the hand, all three baselines score 0 on cup-upright and unplug.

![Predictions vs executions on unseen tasks](figs/fig6-unseen-predictions.webp)
*Paper Fig. 6: denoised predictions (red) vs real executions (green) on unseen objects (tennis ball, Coca-Cola, spoon).*

## What matters: Ablations

All on CALVIN ABC→D, Avg. Len (VPP = 4.33):

- **Encoder swap (Table 3):** Stable-VAE 2.58, Voltron 1.54, VC-1 1.23. VC-1 and Voltron were fine-tuned on the same video data; Stable-VAE was not.
- **Video pretraining & data (Table 4):** without internet data 3.97; without CALVIN video in TVP training 3.31; without internet data *and* SVD pretraining 1.63.
- **Architecture (Tables 4, 10, 12):** final-layer features only 3.60; best single layer (Layer-9) 4.29; no Video Former 3.86 (and ~3× latency); no temporal attention 4.18; 2 denoising steps instead of 1: 4.19 at ~2× time; static camera only 3.58.

## Limitations (per the authors)

The paper has no limitations section. What it acknowledges in passing:

- The one-step representation is imprecise: "the textures and details are not precise" (Fig. 4); the authors argue it is still enough for action learning.
- Fully denoising the predicted video, which would give sharper futures, is too slow for closed-loop control. That's why VPP doesn't do it, and also why it gains nothing from more steps (Table 12).

## Claude's Take

> [!claude] The headline percentages don't agree with each other
> The arXiv v2 abstract says **18.6%** relative improvement on CALVIN (4.33 vs RoboUniview's 3.65). The introduction says **41.5%** (that's vs GR-1's 3.06), and Sec. 5.1 says the previous SOTA was **3.35**, a number that isn't in Table 1 (probably 3D Diffuser Actor, which is cited in the text but missing from the table). The real-world "**31.6%** increase" can't be reproduced from Tables 5–7 under any obvious definition. Use the raw table numbers, not the percentages. The dexterous dataset is also reported three ways: 4,000 trajectories / 13 categories (Sec. 5.3, project page), 2.5k / 10 categories (Appendix A.2), 2,476 (Table 8).

> [!claude] The clean evidence is the encoder ablation, not the leaderboard
> Table 1 mostly copies baseline numbers from other papers with different pretraining budgets; VPP's encoder has seen 375k trajectories of video, including CALVIN-ABC itself. Table 3 is the controlled comparison: the same head and the same video data with VC-1/Voltron, and the VDM wins by 4.33 vs ≤ 1.54. That is a large, convincing effect. Note one asymmetry: the strongest alternative, Stable-VAE (2.58), was the one *not* fine-tuned.

> [!claude] "Predictive" is asserted, not isolated
> The story is that the policy uses the *future* frames in the representation. No ablation tests that directly: there is no variant that keeps the same fine-tuned VDM but feeds only the current-frame slice ($T=1$), or shuffles the future slices. The Video Former ablation (no temporal attention: 4.18) suggests the time axis helps a little. But the big win could also come from "a 1.5B video-pretrained, domain-fine-tuned encoder" alone. Also notable: dropping CALVIN clips from TVP training (3.31) hurts nearly 3× more than dropping all internet data (3.97). In-domain video fine-tuning, not internet-scale physics, carries most of the CALVIN result.

> [!claude] What is genuinely new, and the real-world caveat
> The useful engineering idea is reading a video model's **first forward pass** as features. It keeps the "imagine the future" prior of UniPi/SuSIE without paying for denoising, so control stays closed-loop at 7–10 Hz. Compared with VidMan (3.42), which also uses VDM features but without fine-tuning the video model on downstream data, VPP's main addition is that fine-tuning plus multi-layer aggregation. On the real robots, the margins are large but trial counts are small (10 per tool-use task; 10–20 per unseen non-pick category). Several baselines sit at exactly 0 on hand categories, so how well they were tuned for an 18-D action space matters and isn't reported.

> [!question] How is the real-world "31.6%" computed?
> Neither absolute nor relative gaps in Table 5 give 31.6% (e.g. hand unseen: 60.5 vs 32.8 is +27.7 points; hand seen: +29.9 points; Franka seen: +29.3 points). It may come from an earlier version of the tables.

> [!question] What is the "time-step" in Table 11?
> Table 11 reports Avg. Len for "diffusion time-step" 10 / 20 / 30 (4.21 / 4.33 / 4.25), but Sec. 4.2 describes the input as the final, fully noised latent. It's unclear whether this is the diffusion timestep embedding passed to the UNet or something else.

## Discussion Log

- **2026-12-07**: Initial write-up.

## My Notes

## Related Work to Read

- **Generate-then-act**: UniPi (Du et al., 2024); SuSIE (Black et al., 2023); Seer (Gu et al., 2023)
- **Joint video + action**: GR-1 (Wu et al., 2023); PAD: Prediction with Action (Guo et al., NeurIPS 2024, same group)
- **VDM features for policies**: VidMan (Wen et al., 2024); Gupta et al. 2024 (text-to-image diffusion representations for control)
- **CALVIN baselines**: RoboUniview; MDT; 3D Diffuser Actor
- **Follow-ups in this library**: [[vpp2]], [[ctrl-world]]

## TODO

- [ ] Check the code release for the meaning of the Table 11 "time-step" and whether one TVP checkpoint serves all four settings
- [ ] Read [[vpp2]] and note what changed relative to VPP
