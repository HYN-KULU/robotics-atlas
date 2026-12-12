---
type: paper
title: "Molmo3: Unifying Visual Grounding and 3D Understanding in a Fully Open Vision-Language Model"
short: Molmo3
authors: [Chris Dongjoo Kim, Sangho Lee, Christopher Clark, Heeseung Yun, Jaehyeon Son, Suhwan Choi, Yeonseok Jung, Taira Anderson, Sangkyu Lee, Weikai Huang, Savya Khosla, Yue Yang, Vincent Shao, Jaemin Cho, Rohun Tripathi, Zhongzheng Ren, Jae Sung Park, Winson Han, Zsolt Kira, Gunhee Kim, Ranjay Krishna, Noah A. Smith]
year: 2026
venue: Ai2 tech report
arxiv:
website: https://allenai.org/blog/molmo3
code: https://github.com/allenai/molmo3
categories: [foundation-model]
keywords: [VLM, open-weight models, 3D perception, metric depth, spatial grounding, spatial reasoning, affordance, open-vocabulary segmentation, VLA backbone, embodied reasoning]
tldr: "Ai2's fully open 4B/8B VLM (Qwen3 LLM + SigLIP 2) that answers with points, masks, depths, surface normals, motion directions and 3D boxes through a pointing head rather than text coordinates, trained on 11 new point-level-verified 3D and grounding datasets. Molmo3-8B gets 83.0 point-to-depth δ1.25 vs 62.0 for Gemini 4 Argon (89.0 vs ≤51.5 on robot images) and is the best open model on embodied reasoning, but still trails the frontier APIs there (75.8 vs 88.9 avg). As a drop-in 4B VLA backbone it ties Qwen on LIBERO and leads on RoboTwin 2.0 Hard (28.7% vs 16.3% with OFT)."
status: to-read
tier: B
tier_why: "Open VLM that answers with points, depths and 3D boxes; the output format is the robotics hook"
added: 2026-12-11
reviewed: 2026-12-11
cover: figs/fig1-capability-radar.webp
related:
  - id: allen-ai-molmo3
    note: "Ai2's launch tweet for this report (Dec 3, 2026), with demo video"
  - id: far-1
    note: "The other recent 'perception-first' robotics base model: FAR-1 (62B, closed) also outputs segmentation and metric depth; Molmo3 is the small fully open take, and FAR-1's ERQA comparison includes Molmo2-ER"
  - id: gap
    note: "Uses MolmoAct2 as a VLA baseline; GaP's skill graphs are the kind of system Molmo3's pointing/depth outputs could be a node in"
  - id: cap-x
    note: "Code-as-policies stacks call Molmo pointing as a perception primitive; Molmo3 adds depth, normals and 3D boxes to that tool"
  - id: embodied-turing-machines
    note: "Compared Molmo as a keypoint grounder (it grounds keypoints but none of its trajectories were executable): the gap Molmo3's DoPoints motion directions start to address"
  - id: scaffolding-dex
    note: "Gemini points to task keypoints for a residual RL hand policy; Molmo3 is an open model that does the same kind of affordance/keypoint pointing"
  - id: solve
    note: "Grounds keyposes from a few queried pixels via triangulation or Depth Anything; Molmo3's point-to-depth / multi-view pointing is a single-model alternative"
  - id: robotwin-2
    note: "Benchmark where swapping in the Molmo3-4B backbone gives the largest VLA gain (Hard split)"
  - id: libero
    note: "Backbone comparison benchmark; all 4B backbones are saturated (~98%)"
  - id: opendexgrasp
    note: "Another affordance-from-language model, but conditions a dexterous grasp generator on Qwen3-VL-4B rather than pointing"
---

## Summary

**Problem.** VLMs describe scenes well but get metric 3D wrong: distances, surface orientation, which point in view A is the same point in view B. The models best at this are closed, and spatial supervision is scattered across many formats (depth, normals, boxes, QA).

**Idea.** One open VLM that *answers in geometry*:

| Output | How it is produced |
|---|---|
| 2D points | MolmoPoint-style pointing head (attention over image locations), not text coordinates |
| Segmentation masks | New `<SEG_MASK>` token reusing the pointing keys, plus a 2-step learned "diffusion" smoothing |
| Depth / normal / motion direction | A point, a validity flag, then the number(s) as text |
| 3D boxes | 2D anchor point → projected 3D center → log-depth, size, 6D rotation as text |
| Camera FoV | Text |

**Contribution.** 11 new datasets (22.3M unique stage-2 examples), with labels checked **point by point** against geometry; a 2D-to-3D augmentation that lets 2D grounding data train 3D boxes; 4B and 8B models, data and code released.

{{viz: viz/results.html height=680 caption="Molmo3 vs frontier APIs, open models and specialists on 3D perception, robot-scene depth, embodied reasoning, and as a VLA backbone (paper Tables 3–5, 7–9, 30, 48–50)"}}

## Method

![Paper Fig. 2: data pipelines. Point-level verification (top) builds DepthPoints, NormPoints and MultiViewPoints from 30+ sources; other pipelines build masks, 3D boxes, DoPoints, and spatial/embodied QA.](figs/fig2-data-pipelines.webp)

**Architecture.** Molmo2 base: Qwen3-4B-Instruct-2507 or Qwen3-8B, SigLIP 2 encoder, 2×2 pooling connector. Image tokens attend bidirectionally only *within* a frame (cheaper than Molmo2's full bidirectional attention).

**Grounding confidence.** Every point/mask/box/depth carries the "stop-pointing" probability as a presence score, with a user threshold (default 0.50). Useful for robotics: the model can say "there is none".

**Depth as optional input.** 255 log-spaced bins (0.1–250 m) plus a validity channel, added to ViT patch features. Training with depth costs nothing when depth is absent at test time (86.1 vs 83.9 δ1.25 on robot images), and helps a lot when given (+10.7 on robot images, Table 58).

![Paper Fig. 4: the segmentation head. Keys from the image, queries from a single mask token, scored at patch / subpatch / location granularity.](figs/fig4-segmentation-head.webp)

**Data that matters for robotics:**

- **DepthPoints / NormPoints / MultiViewPoints.** Labels kept only if each point passes geometric checks; sources include robot data (AgiBot, RH20T) and simulation (MolmoSpaces).
- **DoPoints** (human-annotated). Step-by-step "how to use this" guides where each step has a point and a motion type: hold, move in a direction, press in, pull out. 24K object images + 23K Ego4D/Action100M task frames, 552 annotators.
- **ObjectAffordance.** Free-form "where would you hold this to pour?" questions, progressively stripped of part and object names.
- **Molmo3-ER.** 3.9M examples distilled from a 12.9M public pool (pointing, spatial referring, 2D trajectories, planning, task progress), 3.3× smaller at comparable accuracy.

**Training.** Stage 1 images only (12.9M examples); stage 2 adds video and multi-image (40.5M draws). 4.1K / 4.9K B300 GPU-hours for 4B / 8B.

## Key Results

**3D perception (Molmo3-8B vs best frontier API):**

| Benchmark | Molmo3-8B | Best API | Best specialist |
|---|---|---|---|
| Point-to-depth, δ1.25 | **83.0** | 62.0 (Argon) | 63.9 (MoGe-2) |
| Normals, % < 11.25° | **74.7** | 56.7 (Astra) | 72.4 (Metric3D v2) |
| 3D multi-view pointing, Loc. J | **66.6** | 12.3 (Astra) | — |
| Referring 3D boxes, LET F1 | **61.7** | 22.6 (Fable 5.2) | 28.7 (WildDet3D) |
| Omni3D AP3D | 32.1 | 16.3 (Fable 5.2) | **38.9** (LocateAnything3D) |
| PixMoPoints2 pointing F1 | 86.8 | **89.0** (Argon) | 57.6 (SAM 3) |

**On robot images specifically** (Table 30): 89.0 depth δ1.25 vs 51.5 for the best API and 31.2 for MoGe-2. On MolmoSpaces sim renders: 95.5 vs 66.8.

**Embodied reasoning** (Tables 5, 48): best open model (75.8 avg over 12 benchmarks vs 73.9 for Qwen3.8-27B with thinking), but **behind every frontier API** (Argon 88.9, Fable 5.2 82.9, Astra 82.3). It leads only where the answer is a point or motion: affordance 87.3 vs 82.4, DoPoints SUS 39.8 vs 36.3.

![Paper Fig. 13: random high-level examples. Affordance pointing, DoPoints step guides (numbered points, blue arrows show predicted motion), embodied and spatial QA.](figs/fig13-high-level-examples.webp)

**As a VLA backbone** (4B, same action head and recipe):

| Benchmark | Molmo3-4B | Qwen3.5-4B | Qwen3-VL-4B |
|---|---|---|---|
| LIBERO (OFT) | 98.2 | 98.3 | 97.9 |
| RoboTwin 2.0 Hard (OFT) | **28.7** | 16.3 | 9.3 |
| RoboTwin 2.0 Hard (π0 head) | **25.0** | 20.5 | 21.8 |
| RoboSPA-Spatial (OFT) | **62.8** | 58.0 | 56.2 |

**Real robot** (DROID platform, same data and compute as MolmoBot-Img): 30/40 vs 21/40 over four pick-and-place tasks; MolmoSpaces-Bench "Next-To" 51.2% vs 21.0%.

## What matters: Ablations

From Table 10 (stage-1 4B or single-task fine-tunes):

- **Point-level verification pays.** Swapping half the depth-sensor normal labels for ones the checks rejected costs 7.1 points on Normal-Eval: more than removing half of all NormPoints data.
- **2D-to-3D augmentation is what makes referring 3D boxes work.** RefDet3D F1 67.7 → 48.0 without it; Omni3D unchanged (40.4 vs 40.7).
- **Simulation supplies the 3D multi-view signal.** Removing sim data drops 3D MVP from 64.9 to 29.7, and even real-source 3D from 66.5 to 58.4.
- **Humans beat VLMs at placing DoPoints.** Task SUS 42.0 (human points and motions) vs 28.4 (Gemini 3.8 Flash), almost all from motion direction (Svec 74.0 vs 50.5).
- **Pointing head beats text coordinates** (PixMo-Points2 F1 86.5 vs 83.7).

## Limitations (per the authors)

- 3D detection only for objects, not regions ("area behind the chair" can be pointed to but not boxed); in-the-wild 3D data comes only from COCO and V3Det.
- Masks can be blocky with imprecise borders.
- In-the-wild normal precision is bounded by the teacher models (MoGe-2, Metric3D v2).
- **DoPoints motion is direction only**: one unit vector per step, no magnitude, path, rotation axis or force; twist-then-pull must be split into steps.
- Small drop on long-video benchmarks (no long-context stage, no cross-frame bidirectional attention).
- Model card: does **not** support predicting robot actions directly, nor coding, tool use or agentic tasks.

## Claude's Take

> [!claude] The robotics value is the output format, not the benchmark wins
> For a robot stack, a 4–8B open model that returns metric depth, normals, cross-view correspondences and a calibrated "it's not there" is more useful than another few points of VQA. It slots in as a perception tool for harnesses like [[cap-x]] or [[gap]], replacing a SAM + depth-model + triangulation chain with one call.

> [!claude] Read "beats Gemini 4 Argon" narrowly
> The headline wins are on low-level 3D (depth, normals, multi-view, 3D boxes), where Molmo3 trained on held-out splits of the same sources as its benchmarks, and the robot/sim depth sources are in its training data. On embodied QA and planning the frontier APIs are still well ahead (ERQA 53.5 vs 87.2 for Argon). Several benchmarks (Depth-Eval, Normal-Eval, MVP-Eval, RefDet3D-Eval, DoPoints-Eval, Aff-Eval) are new and built by the authors.

> [!claude] The VLA-backbone result is real but small
> On saturated benchmarks the backbone doesn't matter (LIBERO all ~98%). The RoboTwin 2.0 Hard gain is +12.4 with OFT but only +3.2 with a π0-style head, one seed each. The real-robot comparison is 40 trials in one scene. Consistent direction, modest evidence.

> [!claude] DoPoints is the interesting bridge to action
> Point + motion direction per step is a cheap, human-labelable action sketch, close to what keypoint-plan methods like [[scaffolding-dex]] get from Gemini. The ablation shows humans beat a VLM labeller mostly on *direction*, which suggests motion is exactly what current VLMs don't know.

> [!question] How much does robot-domain depth rely on in-domain training?
> AgiBot, RH20T and FMB appear in both DepthPoints training data and Depth-Eval (held-out splits), and the paper doesn't report a robot dataset held out entirely. The three fully held-out sets (ScanNet++, iBims-1, ETH3D) are not robot data, and ETH3D drops to 52.9 for the 8B model.

## Discussion Log

- **2026-12-11**: Initial write-up from the Ai2 tech report (no arXiv version found).

## My Notes

## Related Work to Read

- MolmoPoint (Clark et al., 2026): the pointing-head architecture Molmo3 builds on.
- MolmoBot (Deshpande et al., 2026) and MolmoSpaces (Kim et al., 2026): Ai2's DROID-platform policy and sim benchmark used for the robot results.
- MolmoAct2: Ai2's action-reasoning model, already a baseline in [[gap]].
- Embodied-R1.5 (Yuan et al., 2026): the specialist that still beats Molmo3 on trajectory prediction and planning.

## TODO

- [ ] Check whether the 11 datasets are actually released (model card says "a set of new datasets we will release").
- [ ] Try Molmo3-4B as the perception tool in a code-as-policies harness: depth + normal at a pointed grasp location.
