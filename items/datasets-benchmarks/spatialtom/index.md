---
type: paper
title: "SpatialToM: Modeling Multi-Agent Theory of Mind for Embodied Spatial Intelligence"
short: SpatialToM
authors: [Han Yin, Yining Hong, Jiageng Liu, Jieneng Chen, Ruohan Zhang, Manling Li, Li Fei-Fei, Jiajun Wu, Tianmin Shu, Leonidas Guibas, Yejin Choi]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.36849
website: https://spatialtom-bench.github.io/
code:
categories: [datasets-benchmarks]
keywords: [benchmark, theory of mind, spatial reasoning, VLM, frontier VLM, perspective taking, belief attribution, multi-agent coordination, VirtualHome, agent memory]
tldr: A VirtualHome VQA benchmark (1,172 questions, 14 tasks in Perception / Cognition / Action tiers) where a model watching agent i's egocentric video must infer what another agent j can see, knows, believes and will do. The best setup, Gemini4-Argon with a CoT memory, reaches 71.65% macro accuracy; Belief Revision tops out at 71.4% and Information Selection at 62.1%. Giving GPT6-Astra the simulator's records instead of video lifts it from 61.1% to 87.1%, but belief uncertainty stays unsolved.
status: to-read
tier: B
tier_why: "Theory-of-mind VQA; perception-side prerequisite"
idea: benchmarks
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: rci
    note: Same group (Hong, Guibas, Fei-Fei, Choi); RCI asks when agents holding split information gain from sharing it, SpatialToM asks whether a model can infer what another agent has seen
  - id: quantiphy
    note: Another VLM benchmark from Fei-Fei Li's lab that separates perception errors from reasoning failures in physical and spatial scenes
---

## Summary

**The problem.** Spatial-reasoning benchmarks treat the world as solitary: one viewer, one scene. Theory-of-Mind benchmarks are mostly text puzzles. Real collaboration needs both: *what can my partner see from there, and what does it therefore believe?*

**The benchmark.** The model sees agent i's first-person video (i = "you, the camera") and reasons about another agent j.

| | |
|---|---|
| Size | 1,172 questions, 812 unique video clips |
| Simulator | VirtualHome, 10 fps at 640 × 480 |
| Tiers | **L0 Perception** (502), **L1 Cognition** (530), **L2 Action** (140) |
| Tasks | 14 (6 / 5 / 3 per tier) |
| Labels | computed from simulator geometry, visibility masks and action logs |
| Format | multiple choice or exact set match |

**The main findings.**

- Models recover some spatial relations but struggle to reconstruct what j knows.
- Explicit memory (CoT or graph) helps some tasks for some models; nothing helps everywhere.
- With the simulator's ground-truth records instead of video, GPT6-Astra jumps from 61.1% to 87.1%. Errors that remain are about **belief uncertainty**.

{{video: https://spatialtom-bench.github.io/assets/spatialtom-overview-aligned.mp4 caption="Project overview video (project page)"}}

![SpatialToM overview](figs/fig1-overview.webp)
*Paper Fig. 1: (a) j has seen only books B and D, so "the book on the table" must be D; (b) the 14 task types*

## Method

### The three tiers

Each tier builds on the one below:

| Tier | Inference | Tasks |
|---|---|---|
| **L0 Perception** | i's beliefs + history → estimate of **j's view** | Viewpoint Inference, Ref. Frame Transformation, Visibility Judgment, Occlusion Reasoning, Visibility Tracking, Viewpoint Attribution |
| **L1 Cognition** | + j's actions and goal → **j's beliefs** (with uncertainty) | Knowledge Attribution, Action-Based Inference, Belief Revision, Spatial Correspondence, Reference Resolution |
| **L2 Action** | + both goals → **what j thinks i knows**, guidance, or a complementary action | Route Guidance, Information Selection, Multi-Agent Collaboration |

{{viz: viz/taxonomy.html height=710 caption="The 14 tasks: click one for what it asks, its inputs and answer format, an example question, and the four models' Direct accuracy"}}

### How a question is built

1. **Scene and objects.** Pick focal objects, containers and landmarks from VirtualHome's scene graph.
2. **Routes and interactions.** Sample routes, or have GPT6-Astra / Codex propose them, then execute them in the simulator. Failed routes go back to the planner.
3. **Render and measure.** Use instance masks, depth and camera geometry to decide who saw what, and when.
4. **Compute the answer** with explicit perception and belief-update rules. Uncertainty is kept where the evidence is incomplete.
5. **Verify from i's side.** Every answer must be supported by what i actually observed. A human then reviews samples during task design.

**Rules stated in the questions.** Several tasks give j an explicit policy so the answer is computable:

- **ABI:** collect every target seen, then close containers.
- **IS:** j credits i with knowledge only if j saw i open or close a cabinet.
- **MAC:** j takes the nearest bottle it has seen, and i takes the unseen bottle farthest from j's choice.

### Three inference conditions

| Condition | What the model does |
|---|---|
| **Direct** | one call on all frames |
| **Explicit CoT** | updates a narrative memory over video prefixes (soft cap 700 words), then answers |
| **Explicit Graph** | updates an attributed scene graph (`has_seen`, `belief_holder = i / j`, evidence frames), then answers |

Memory updates come every 10 s of video (at most five) for Qwen, Astra and Claude, and every 5 s for Gemini.

![Direct vs. Explicit CoT vs. Explicit Graph](figs/fig3-inference-conditions.webp)
*Paper Fig. 3: Direct vs. Explicit CoT vs. Explicit Graph*

## Key Results

### Overall (macro accuracy over 14 tasks, %)

| Model | Direct | CoT | Graph |
|---|---|---|---|
| Qwen3.8-27B | 36.57 | 37.84 | 38.14 |
| Gemini4-Argon | 64.95 | **71.65** | 69.06 |
| GPT6-Astra | 61.77 | 60.29 | 59.21 |
| Claude Opus 5.5 | 47.17 | 50.27 | 50.45 |
| Human pilot (70 Qs, authors) | 93.57 | | |

{{viz: viz/results.html height=640 caption="Results explorer: full Table 2 heatmap (toggle change vs. Direct), World-GT dumbbells, frame-rate study and the human pilot"}}

### What helps, what doesn't

| Intervention | Effect | Where |
|---|---|---|
| Graph memory | Ref. Frame Transformation ↑ for 3 models, Route Guidance ↑ for all 4 | perspective alignment |
| Graph memory | Occlusion Reasoning ↓ for all 4 | visibility errors persist in memory |
| CoT memory | Knowledge Attribution and Belief Revision ↑ for 3 models; Gemini BR 42.86 → 71.43 | keeping observation history |
| Denser frames (Astra) | Spatial Correspondence 35% → 50% at ≥ 2 fps; no consistent effect elsewhere | cross-agent matching |
| World GT records (Astra) | 61.1% → 87.1% overall; all Perception tasks and SC up | removes perception errors |

### Errors that survive perfect perception

Even with World GT, two calibration failures remain:

- **Over-confident:** On Belief Revision, Astra keeps "uncertain" in only 5 of 14 questions that need it, and gives definite locations instead.
- **Under-confident:** On Reference Resolution, Astra answers "unsure" on all 20 questions, including 10 that are determinate from timing and distance.

### The planning gap (one qualitative case)

In paired videos, GPT6-Astra correctly predicts j's destination when asked. Its direct plan for i still picks the same cabinet in both videos, so in one video it duplicates j's choice. The model can attribute knowledge when asked, but doesn't use it spontaneously.

![Representative Direct failures](figs/fig4-failures.webp)
*Paper Fig. 4: representative Direct failures (misread actions, unconfirmed visual access, uncertain source, left–right in j's frame, timing)*

## Limitations (per the authors)

- **Memory gains can't be pinned on the format.** CoT and Graph add state updates and model calls.
- **The frame-rate study and the World-GT study change two things at once:** representation (video → text) and information access (partial → complete).
- **The planning study is qualitative.** Plans were not executed in the simulator.
- **The human baseline is an internal pilot** (70 questions, the authors themselves, no ethics review).

## Claude's Take

> [!claude] The World-GT ablation is the best part of the paper
> Swapping video for simulator records separates "can't see" from "can't mentalize". Perception tasks go to 85–100%. What is left (BR 45%, RR 50%) is pure belief reasoning: Astra is over-confident where the evidence is ambiguous, and under-confident where timing decides the answer. That is a sharper diagnosis than the main table.

> [!claude] Small cells: read per-task differences with care
> Information Selection has 29 questions, so one question is 3.4 points. The frame-rate and World-GT studies use 20 questions per task (5 points each) with one model and one call. So "IS 45 → 25 at 2 fps" is four questions. Only large moves, like Gemini's BR jump of 20 questions out of 70, are clearly real.

> [!claude] Cross-model comparisons are not quite matched
> Gemini4-Argon gets 5 fps packed into 4×4 frame grids with 5-second memory updates. The others get 10-second updates. Claude Opus 5.5's frames are re-encoded at lower JPEG quality to fit request limits. Gemini's lead may partly be input processing.

> [!claude] Some tasks test rule-following as much as Theory of Mind
> ABI, IS, MAC and RR answers come from policies and timing models stated in the question, e.g. "j credits i only if j saw i open the cabinet". A model can fail by misapplying the convention, not by lacking ToM. The labels are clean because of these rules, but they are narrower than everyday belief reasoning.

> [!claude] For robotics, this is a perception-side prerequisite
> Human-robot and multi-robot collaboration need L2-style reasoning: what does my partner know, and what should I tell it? The benchmark is VQA, not interaction. The planning case suggests the gap that matters most is between answering ToM questions and acting on the answers.

> [!question] Data and code release
> The project page lists both as "Coming soon" (checked 2026-12-09). Until then, results can't be reproduced or extended to other models.

## Discussion Log

- **2026-12-09**: Initial write-up from the arXiv PDF (v2, 2 Dec 2026, with supplementary) and project page.

## My Notes

## Related Work to Read

- ESI-Bench (Hong et al., arXiv 2605.18746): the same group's benchmark where the observer acts to resolve unobservable spatial properties
- Theory of Space (Zhang et al., 2026): spatial belief construction and revision through active exploration
- MuMA-ToM (Shi et al., AAAI 2025) and MMToM-QA (Jin et al., ACL 2024): multimodal ToM in household videos
- SoMi-ToM (Fan et al., NeurIPS 2025): ToM from first- and third-person views of embodied social interaction

## TODO

- [ ] Check whether the dataset/code release adds a leaderboard or interactive (non-VQA) split
- [ ] Read ESI-Bench to compare its active-perception tasks with SpatialToM's L2 tier
