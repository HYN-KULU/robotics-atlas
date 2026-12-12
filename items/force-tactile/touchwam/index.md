---
type: paper
title: "TouchWAM: Unification Unlocks Scale for Tactile Dexterous World Action Models"
short: TouchWAM
authors: [Jianyi Zhou, Yunhao Li, Jiangbo Pei, Feiyang Hong, Maosheng Sun, Kai Tang, Junyu Qu, Daoxuan Zhang, Yujie Wei, Yongjue Cen, Xushi Wang, Weisheng Dai, Ziteng Gao, Kaiyu Hu, Weili Guan, Shuo Yang]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2612.09653
website: https://touchwam.phanes-ai.com/
code: https://github.com/PhanesAI/TouchWAM
categories: [force-tactile, world-action-model, dexterous-manipulation, foundation-model]
keywords: [world action model, tactile sensing, visuotactile, dexterous hand, cross-embodiment, tactile representation learning, egocentric video, robot pretraining data, flow matching, contact-rich manipulation]
tldr: "Pools 29 robot and human datasets (8,048 h) by writing touch, hand joints and arm motion in three shared formats (67 tactile regions read by one encoder, 24 anatomical hand slots, FLU end-effector deltas), labels 4,500 h of egocentric video with estimated touch, and adds a tactile stream to an OpenWAM video-action DiT, plus a sim-trained tactile reflex. It leads all four sim benchmarks (e.g. HandsOn 43.0 vs 29.1, DexJoCo 80.4 vs 65.3) and averages 60.1% vs 45.8% (OpenWAM) on 10 real tasks; unified formats are worth +9.8 real points at full data."
status: to-read
tier: B
tier_why: "Pools 29 datasets with shared touch/hand formats; unification evidence vs a weak baseline"
idea: human-data-vla
added: 2026-12-09
reviewed: 2026-12-09
cover: figs/fig1-overview.webp
related:
  - id: t-rex
    note: Closest tactile dexterous policy (Sharpa Wave hands, human-video pretraining, fast tactile expert); a UniVTAC baseline here (81.3 vs 93.0), and T-Rex's Sharpa data is in TouchWAM's encoder pretraining
  - id: omnivta
    note: Also predicts future touch to guide a policy, but for one gripper sensor; TouchWAM's related work names it as a single-sensor tactile WAM
  - id: vt-wm
    note: Visuo-tactile latent world model with one tactile sensor (Digit 360) used for planning; TouchWAM predicts touch inside a policy across 17 sensors
  - id: vpp2
    note: Same recipe family (Wan-based video world action model with a coupled action expert); TouchWAM adds touch as a third stream and builds on OpenWAM instead
  - id: wam-ttt
    note: Another world action model leaning on human video; WAM-TTT adapts at test time from human video, TouchWAM pretrains on it with estimated touch
  - id: dex-x
    note: Both fill in touch that human video lacks; DEX-X simulates it by replaying demos, TouchWAM estimates it from pixels with TouchAnything-v2
  - id: rdp
    note: Slow plan + fast tactile correction, like TouchWAM's reflex; RDP's reactive decoder is trained on real demos, TouchWAM's reflex is a gated sim-trained module
  - id: 3d-vitac
    note: Its 3D-ViTac pads (via Touch in the Wild) are one of the 17 sensors that pretrain TouchWAM's tactile encoder
  - id: omnitactune
    note: Adds touch on top of a frozen vision policy as a residual; TouchWAM instead trains touch into the backbone and adds a gated reflex
  - id: 3d-world-simulator
    note: Another world model that predicts touch (tactile particles) alongside vision, used for policy evaluation rather than as the policy
---

## Summary

**Problem.** Tactile dexterous data are scarce *and* split into islands. Each sensor reports a different signal, each hand lists its joints differently, each dataset stores arm poses in its own frame.

Pooled naively, the same number means different things in different sources. The largest natively poolable island in this corpus is SharpaDex at 296 h.

**Idea.** Make the data commensurable first, then scale:

| Format | What it standardizes | Size |
|---|---|---|
| Unified tactile latent | Tactile images, deformation maps, force signals | 67 body regions, 4 tokens each, one 23.9 M encoder |
| Unified hand slots | Any multi-fingered hand's joints | 24 anatomical axes, fixed signs, per-hand mask |
| Unified arm frame | Arm motion | FLU axes, end-effector deltas, 80-D state/action vector |

To get more touch, **TouchAnything-v2** estimates palmar contact and relative intensity from egocentric video. That turns 529 h of measured touch into 5,029 h (62% of the corpus).

**Contribution.** An 8,048 h corpus (3,425 h robot, 4,623 h human) and a world action model that predicts video, actions and touch. At run time a separate **tactile reflex** compares measured with predicted touch and corrects the action chunk when they diverge.

The paper releases data, checkpoints, format specs and the encoder.

{{video: https://media.phanes-ai.com/touchwam/preview-media/48307156f2d0a6b4/touchwam-full.mp4 caption="Project page: full video"}}

## Method

{{viz: viz/pipeline.html height=700 caption="Pipeline: click a box for details (drawn by Claude; all numbers from the paper)"}}

![Paper Fig. 8: TouchWAM architecture](figs/fig8-architecture.webp)
*Paper Fig. 8: video DiT and action DiT share joint attention; six tactile flow blocks read from and write to them.*

Key design choices:

- **Backbone = OpenWAM.** A Wan2.2 TI2V-5B video DiT (5.0 B) and a 1.0 B action DiT, joined by joint self-attention in every layer. Starting from OpenWAM's video-action weights beats video-only Wan2.2 by +1.6 points mean across the four sim benchmarks (Table 4).
- **Touch as a side stream, not more tokens.** A width-256 tactile stream sits next to the backbone. After every 5th layer, future-touch tokens *read* video and action tokens, which *write* back through tanh-gated cross-attention.
  - Samples without touch simply skip these blocks.
  - The tactile history is dropped with p = 0.1, so one model runs with or without sensors.
- **Inputs and targets in one latent.** The frozen tactile encoder makes both the history tokens and the future targets, so predicted touch can be compared directly with measured touch.
- **Encoder alignment comes from shared physics heads.** Masked latent prediction alone is not enough. Linear heads shared by every sensor (log force, contact map, centroid, force change, contact events) force a glove and a deformation map into one arrangement.
- **Reflex.** A 3-layer Transformer trained in MuJoCo with a simulated Sharpa hand, by imitating a privileged-state controller and then DAgger.
  - Its gate opens when the largest per-region distance between measured and predicted touch exceeds a calibrated threshold.
  - It then corrects the remaining actions and asks for an immediate replan.
- **Execution.** 10 denoising steps, run 16 of 32 actions, asynchronous real-time chunking at 30 Hz. Backbone latency on an RTX 5090 is 100.4 ms median after optimization.

### The corpus

| Tier | Hours | Supervises |
|---|---|---|
| Egocentric video (EgoDex, EgoVerse, Egocentric-10K) | 4,500 | video + estimated touch |
| Tactile gloves (TouchScale, Xspark) | 123 | video + measured touch |
| Gripper robots (DROID, AgiBot World, …) | 2,670 | video + actions |
| Dexterous hands, no touch (13 datasets) | 349 | video + actions |
| Tactile robots (mostly SharpaDex, WujiTacData) | 406 | all three |

Every source passed a written spec and per-episode quality checks; failure rates ranged from under 0.1% to 11.6% per source. The audit itself is a finding:

- Vendor joint signs disagree with a common convention for 41% of finger side-swing joints.
- Six robots store poses in a frame other than the one the field name claims.

## Key Results

![Paper Fig. 1: unified formats, corpus, model and headline results](figs/fig1-overview.webp)
*Paper Fig. 1. Panel (d) shows the headline numbers; orange bars are frontier-model agents.*

| Suite | TouchWAM | Strongest baseline | Uses touch? |
|---|---|---|---|
| HandsOn Core-50 (50 bimanual tasks) | **43.0** | 29.1 (OpenWAM) | no |
| Bench2Dex (26 tasks, 12 hands) | **69.3** | 65.4 (UniTacWAM) | yes |
| UniVTAC (8 gel-gripper tasks) | **93.0** | 90.3 (PhysWord) | yes |
| DexJoCo (11 tasks) | **80.4** | 65.3 (ME-Dex 1.0) | no |
| Real robot (10 tasks, 520 trials/method) | **60.1** | 45.8 (OpenWAM) | yes |

Frontier-model agents, quoted from public leaderboards:

- HandsOn: GPT-6.2 Astra 9.2, Claude Fable 5.2 5.2, GPT-6 5.2.
- Bench2Dex: GPT-6 Astra 61.5, PyRUA-Dex 60.6.
- On HandsOn Transfer-16, where no model gets demos, the agents lead: 1.9–3.1 vs TouchWAM 1.1.

{{viz: viz/results.html height=560 caption="Results: benchmarks, real tasks, touch ablations, reflex, unified-format tests, encoder alignment (paper Tables 5–15, Figs. 12–13)"}}

## What matters: Ablations

![Paper Fig. 12: scaling with and without unified formats](figs/fig12-scaling.webp)
*Paper Fig. 12: native formats stall on hand-joint error and real success. The tags give the gap at 8,048 h.*

| Question | Result |
|---|---|
| Unified vs native formats, 8,048 h, OpenWAM init | Real success 60.1 vs 50.3 (+9.8). MSE −18% end-effector, −32% hand joints. |
| Same, video-only init | +22.1 real points |
| Unseen hand (Orca, RH5DG2), unified vs native | 10 demos: 22.5 vs 8.5. 30 unified demos (57.5) beat 50 native (51.0). |
| Touch on Bench2Dex | 69.3 vs 63.9 vision-only; better on 11 of 12 hands |
| Touch on 4 real contact tasks | Live 48.8, masked 37.5, never trained 35.0 (20 trials/cell) |
| Reflex, simulated Sharpa hold | Push 4×: 38.3 vs 24.3. Vibration 1 g: 100 vs 45.0. |
| Reflex in TouchWAM's loop (DexJoCo, 4× push) | 62.0 vs 53.1; gate-and-replan without the correction gives no gain |
| Encoder, readout across sensors | Force r 0.99 vs 0.81 (LingBot-Touch) and 0.68 (FTP-1) |

![Paper Fig. 10: tactile reflex rollout](figs/fig10-tactile-reflex.webp)
*Paper Fig. 10: a pushed can. With the reflex, the gate opens, the grip tightens and a new plan arrives; without it, the can drops before the scheduled replan.*

## Limitations (per the authors)

The paper has no limitations section. Caveats it states along the way:

- Estimated touch is a per-source, dimensionless intensity with no shear. The authors expect it to teach *when and where* the hand touches more reliably than *how hard*.
- Subtask captions are model-generated and not manually verified, so they are used only for conditioning.
- The reflex is trained and evaluated in simulation.
- Deformable tasks in HandsOn Transfer-16 remain unsolved by every model, and TouchWAM reaches only 1.1% on held-out tasks.
- Arm dimensions stay masked where the kinematic model, torso pose or arm-base transform is unknown.

## Claude's Take

> [!claude] The unification evidence is real, but the "native" baseline is weak
> Fig. 12 and Fig. 13 are the paper's strongest results: +9.8 real points at full data, and 30 demos of an unseen hand beating 50.
> But "native format" means vendor-order joint padding, per-sensor tactile arrays and each dataset's own arm frame. That is close to no alignment at all.
> The ablation shows that aligning beats not aligning. It does not show that *these* 24 slots and 67 regions beat other shared spaces, such as fingertip keypoints or a learned action tokenizer.

> [!claude] The biggest margins don't involve touch
> The largest gains over baselines are on HandsOn (+13.9) and DexJoCo (+15.1), and TouchWAM runs both with no tactile input. Those margins come from the corpus and the OpenWAM backbone.
> Touch itself adds +5.4 on Bench2Dex and +11.3 on the real contact tasks. That is meaningful, but the real figure is 39 vs 30 successes out of 80 trials.
> The real-robot table points the same way: LingBot-Touch + LingBot-VLA *with* live touch (22.8) is far below touch-free OpenWAM (45.8).

> [!claude] "Surpasses frontier-model agents" compares different protocols
> On Bench2Dex, GPT-6 Astra ran only the Full channel with 3 episodes per task, a 10× execution budget and in-context learning. That is why its per-task scores are all 0, 33.3, 66.7 or 100.
> Astra scores higher than TouchWAM on 13 of the 26 tasks. The 69.3 vs 61.5 gap is a mean over mismatched protocols.
> On HandsOn the agents get zero demonstrations while TouchWAM is fine-tuned on Core-50. On the held-out Transfer-16 tasks, the agents lead (3.1 vs 1.1).

> [!claude] The 4,500 h of estimated touch is never ablated
> TouchAnything-v2 supplies about 90% of the touch-supervised hours (4,500 of 5,029). Its accuracy is reported only against HOPE: Full F1 54.26, with a false-contact rate still at 25.65%.
> No experiment trains the world model with and without the estimated touch. It is therefore unclear whether "tactile experience scales with video volume" helps downstream, or whether the video alone does the work.

> [!question] Was the tactile reflex on during the 10 real tasks?
> The reflex is described as trained and evaluated in simulation. The serving section mentions returning predicted latents "when the reflex is active", but neither Table 10 nor the touch ablation (Table 12) says whether it was on.

> [!question] Which hand is on the real robot?
> The platform has "two 22-DoF hands with fingertip tactile sensors". That matches the Sharpa Wave hand, which supplies the corpus's main tactile data (SharpaDex) and is the reflex's simulated hand, but the hand is never named.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- OpenWAM: the open video-action backbone TouchWAM starts from, and its strongest baseline.
- ME-Dex 1.0 / 1.5: a tactile world action model with force fields, mostly from simulation. Strongest DexJoCo baseline.
- FTP-1 and LingBot-Touch: the two cross-sensor tactile encoders compared in Table 15.
- TouchAnything (v1) and HOPE: estimating touch from video.
- HandsOn and Bench2Dex: the dexterous benchmarks where frontier-model agents are on the leaderboard.

## TODO

- [ ] Check whether the released TouchWAM code or data includes an ablation without TouchAnything-v2 estimated touch
- [ ] Compare TouchWAM's 24-slot hand format with T-Rex's and ME-Dex's action spaces
