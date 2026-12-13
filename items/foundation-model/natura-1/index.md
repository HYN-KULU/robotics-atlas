---
type: blog
title: "The Will to Act: Natura-1"
short: Natura-1
authors: [Nature Will Team]
source: Nature Will technical report (NW-TR-2026-001)
url: https://www.naturewill.com/blog/natura-1
date: 2026-10-13
categories: [foundation-model, dexterous-manipulation]
keywords: [robot foundation model, human video, egocentric video, dexterous hand, mixture of experts, scaling law, flow matching, world action model, zero-shot transfer, bimanual manipulation]
tldr: "Nature Will's first model: a single 50B MoE transformer pretrained on 1M hours of egocentric human video (61.7M episodes), modelling whole episodes of language, image, video and action tokens, then post-trained on a 'limited amount' of robot data to drive two 20-DoF Wuji hands in a 100 ms loop. On its own 12-dimension benchmark it scores 53.4 (Base) / 59.1 (Agentic) with hands; π0.5 and GPT-6 Astra score 13.5 / 16.7 with grippers and nothing with hands. Going from ~44k to 1M hours cuts real-robot action MSE by 67.7% with no robot retraining."
status: to-read
tier: A
tier_why: "Largest human-data pretraining in the library (1M h, ~40× T-Rex's 22.9k h) with a data-scaling result on the real robot; company-run benchmark, no weights"
idea: human-data-vla
added: 2026-12-12
reviewed:
cover: figs/tray-transport.webp
related:
  - id: hint
    note: Nature Will's earlier real-world RL post (on π0.5, Oct 2025–Feb 2026); explicitly not built on Natura-1
  - id: nature-will-funding
    note: The company's funding news (¥4B valuation within months of founding)
  - id: shape
    note: Same idea at 1/350 the scale — dexterous VLA pretrained on 2.8k h egocentric human data + 228 h robot teleop
  - id: sala
    note: Human video into a dexterous VLA via latent actions (2,678 h); Natura-1 instead uses estimated 3D hand poses directly
  - id: t-rex
    note: Previously the largest human-video pretraining in the library (22,889 h, EgoScale recipe) for a dexterous tactile VLA
  - id: touchwam
    note: Also pools egocentric human video (4,500 h labelled with estimated touch) into a video-action model for dexterous hands
  - id: flomo
    note: Also jointly flow-matches video (scene flow) and action with human egocentric data, at ~81 h
---

## Summary

The first release from **Nature Will** ([[nature-will]]), a Beijing physical-AI start-up founded in January 2026 by Tsinghua's Ning Ding. It is a long web technical report (no arXiv, no weights, no API).

**Claim:** dexterous robot skill can be pretrained almost entirely from *human* first-person experience, if model and data are scaled together the way LLMs were. The robot only appears at post-training.

| | |
|---|---|
| Model | One **50B mixture-of-experts** transformer (active params not given) |
| Pretraining data | **1M hours** of egocentric human data: 61,702,471 episodes, 317,842 tasks, 14,286 scenes |
| Robot data | "a limited amount of robot manipulation data" (no number) |
| Robot | Two ROKAE AR5 arms + **20-DoF Wuji hands** |
| Control | 100 ms observation-to-action loop |
| Compute | "hundreds of GPUs", MFU > 50% |

> [!quote] From the report
> "Natura-1 is a 50-billion-parameter mixture-of-experts (MoE) model pretrained on more than one million hours of egocentric human experience."

## Key Points

### Model: whole episodes as one sequence

- "Natura-1 models an entire episode autoregressively as one sequence of language, image, video, and action tokens."
- Video and action are trained "using flow matching and joint denoising", with a separate loss per modality.
- It predicts future video as part of a world model and uses past video as memory, so it sits between a VLA and a [[flomo|world action model]].
- Fine-grained captions, so that "a difference in stated intent yields a different predicted future."

### Data: the real product

- Mostly controlled collection from data vendors, plus internet ego video; monocular, stereo, multi-camera and wrist views.
- 3D hand poses recovered from video; the motion labels claim a **41% lower MPJPE** than open-source estimators (internal mocap benchmark, no absolute number).
- Ingestion runs at **350,000 h of ego video per week** into a "tens of PB" lakehouse; cleaning by dedup, hand-visibility checks, quality models and VLM scoring; annotation by an agentic goal → subtask → step workflow.
- How human hand motion maps to the robot hand is not described; the report only says anthropomorphic hands "offer the closest correspondence available today."

![Wontons, 1 min 12 s uncut (task-specific tuning). Report video still](figs/wontons.webp)

### Results

{{viz: viz/results.html height=440 caption="Benchmark, data-scaling result and human-data scale vs other items in the library (redrawn by Claude from the report; hoverable, with table views)"}}

**Benchmark (company-run, 12 capability dimensions, four zero-shot tasks not in post-training):** tray loading and transport; tissue extract-wipe-dispose; sugar and stirring; preparing a pot.

| Policy | End effector | Score |
|---|---|---|
| **Natura-1 Agentic** | 20-DoF hands | **59.1** |
| **Natura-1 Base** | 20-DoF hands | **53.4** |
| GPT-6 Astra | grippers (ARX AC One) | 16.7 |
| π0.5 (fine-tuned on gripper demos) | grippers | 13.5 |
| π0.5 / GPT-6 Astra | 20-DoF hands | no score |

**Data scaling (~44k → 1M hours, teacher forcing):**

| Held-out set | Action MSE | Action MAE |
|---|---|---|
| Human data | −47.7% | −37.3% |
| Real robot (same weights, no further training) | **−67.7%** | −49.3% |

**Demos:** six uncut long-horizon workflows (wontons, shipping box with taping/label/barcode, tea, calligraphy, screen protector up to 3:01, yogurt bowl), **all with task-specific tuning** (†). Everything else is one set of weights: ten zero-shot instruction-following trials (negation, size ordering, moving targets, hand-to-hand passing) and a ~30-minute single-take video.

**"Emergent" behaviours:** using a rod to pull a basket closer, sliding a card over a box edge to pick it up, pressing a laptop spacebar (no laptops in robot data), rotating the wrist ~180° when cups are picked up upside down, and folding a shirt from the collar after a recovery (the demo folds from the bottom).

### Infrastructure

- Custom attention kernels at ~1,200 TFLOP/s, "over 6×" a tuned FlexAttention baseline.
- Over 1.7× end-to-end training speedup and 2× inference speedup; 98% GPU utilization; Rust control plane for inference.

## Claude's Take

> [!claude] The baselines aren't on the same task
> The headline 53.4/59.1 vs 13.5/16.7 compares Natura-1 **with hands** against π0.5 and GPT-6 Astra **with grippers**, on a benchmark Nature Will designed and scored. The authors admit there's no like-for-like dexterous baseline. Read it as "the baselines can't use 20-DoF hands at all," not as a 4× better policy.

> [!claude] The scaling result is the real contribution
> A 67.7% drop in real-robot action MSE from more *human* data alone is the strongest public evidence yet that egocentric human data scales into robot hands. But it is one pair of endpoints (~44k and 1M h), teacher-forced MSE rather than task success, and no intermediate points or curve values are given in the text.

> [!claude] The moat is the data engine, not the architecture
> The architecture (MoE + autoregressive video/action + flow matching) is close to what others publish. What's new is 1M curated hours and 350k h/week ingestion. That's ~40× [[t-rex]] and ~350× [[shape]], so it's the reference point for "how far does human data go."

> [!question] How much robot data, and how is the hand retargeted?
> Post-training robot data is only "limited", and the human-to-Wuji-hand mapping isn't described. Both decide how much of the result really comes from human data.

> [!question] Different robots in the videos
> The benchmark names ROKAE AR5 arms + Wuji hands, but the wonton demo still shows a white humanoid upper body. The report doesn't say whether all demos use the same platform.

## Discussion Log

- **2026-12-12**: Initial write-up from the web report (sections 1–5) and press coverage.

## My Notes

## TODO

- [ ] Watch the ~30-minute single-take video and the four benchmark clips on the report page
- [ ] Check whether Nature Will publishes the 12 benchmark dimensions or a paper version
