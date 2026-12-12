---
type: paper
title: "AffordArt: Generating Interaction-Ready Articulated 3D Assets for Robotic Manipulation"
short: AffordArt
authors: [Yuhan Gao, Shuhan Jiang, Zhi Jing, Jicong Ao, Peng Liu, Chenjia Bai]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2612.10836
website: https://affordart.github.io/
code:
categories: [simulation-real2sim, datasets-benchmarks]
keywords: [articulated objects, 3D asset generation, affordance, PartNet-Mobility, flow matching, real-to-sim, sim-to-real, data generation, Isaac Sim, cross-embodiment]
tldr: "From one image, its 2D part masks and the part count K, generates an articulated 3D asset (mesh, parts, joints) plus voxel-level prehensile / non-prehensile contact regions, trained on 2,347 PartNet-Mobility assets it re-annotates semi-automatically. Beats PhysX-3D / PhysX-Anything / Articulate-Anything mainly on parts and kinematics (Part IoU 66.4 vs 44.9, joint-type F1 84.4 vs 60.0). Its contact regions give 73.8% trajectory-collection success in Isaac Sim (uniform part sampling 55.3%), and 120/120 sim trajectories replay successfully on 6 real objects."
status: to-read
tier: B
tier_why: "Single image to articulated asset + contact regions; generation, not a new idea"
idea: assets-as-code
added: 2026-12-10
reviewed: 2026-12-10
cover: figs/fig1-overview.webp
related:
  - id: robocodeverse
    note: "Concurrent work: LLM-written articulated assets verified in simulation"
  - id: agentic-real2sim2real
    note: Also builds sim assets from the real scene to collect trajectories, but with a coding agent and per-task MuJoCo scenes instead of a learned generator
  - id: real2sim-eval
    note: Another real-to-sim pipeline, for policy evaluation of deformables rather than data collection on articulated objects
  - id: robocasa365
    note: The kind of articulated-fixture simulation data generation (MimicGen) that a generator like this could feed with more object variety
  - id: robotwin-2
    note: Sim data engine that also depends on a large asset library with annotated interaction points
  - id: voxposer
    note: Earlier voxel-level affordance maps for manipulation, composed by an LLM at test time instead of generated with the asset
  - id: grasps-to-dexterity
    note: Articulated-object manipulation benchmark (DexCraft) on the policy side; AffordArt is the asset side
  - id: articraft
    note: Agentic code-based articulated asset generation (10K assets, 245 categories); the coding-agent alternative to a learned generator
---

## Summary

**Problem.** Simulated data collection on drawers, lids and faucets needs *interaction-ready* articulated assets: correct geometry, correct joints, **and** where to touch. Existing generators give geometry and joints; the few that give affordances (PhysX-3D, PhysX-Anything) only label whole parts.

**Idea.** Generate local contact regions together with the asset. Each surface voxel is labelled *prehensile* (grasp to pull/rotate), *non-prehensile* (push/press) or *none*.

**Contributions.**

| Piece | What it is |
|---|---|
| Data | Voxel-level affordance labels for **2,347 PartNet-Mobility assets, 46 categories** (rules + manual review) |
| Model | PhysXGen-style dual branch: frozen TRELLIS geometry + an articulation branch with a **Part-Aware Module (PAM)** and **part visual tokens** |
| Use | Contact regions + joints → action frames → interpolated trajectories in Isaac Sim, replayed on a real arm |

{{viz: viz/pipeline.html height=600 caption="Click-through pipeline: annotation → VAE → generation → trajectory collection (schematic drawn by Claude)"}}

## Method

![Paper Fig. 2: semi-automatic annotation. Rule-based candidates by joint type, then human review.](figs/fig2-annotation.webp)

**Annotation.** Labels are drawn only on exposed surfaces. The rules depend on the joint type:

- drawers get push faces and protrusions;
- doors and lids get rims and distance bands around the axis;
- handles are labelled separately.

Every asset is then manually reviewed.

![Paper Fig. 3: architecture. (a) affordance-aware articulated VAE with PAM; (b) two flow-matching DiTs for the geometry and articulation latents.](figs/fig3-architecture.webp)

Three design choices:

- **Geometry is borrowed.** The geometry VAE is frozen pretrained TRELLIS. All learning goes into the articulation branch.
- **PAM.** Voxels are soft-pooled into K part slots, and a part Transformer mixes them. Joints (type, parent, axis, origin, range) are predicted per part. The part context is scattered back to voxels for the 3-way affordance classifier.
- **Part visual tokens.** DINOv2 features pooled inside each part mask. The same kind of token feeds the VAE encoder and conditions generation, so encoding and sampling see the same part cue.

**Inputs at test time:** image + part masks + K. For real photos the masks come from SAM *plus manual merging and correction*.

## Key Results

{{viz: viz/results.html height=540 caption="Results explorer: Table 1 by metric and test subset, Table 3 ablation, Table 2 trajectory collection"}}

**Asset generation (full test set, Paper Table 1)**

| Metric | AffordArt | Best baseline |
|---|---|---|
| F-score (%) ↑ | **89.21** | 88.45 (PhysX-3D) |
| Surface Part IoU (%) ↑ | **66.42** | 44.86 (PhysX-3D) |
| Joint type F1 (%) ↑ | **84.40** | 60.00 (PhysX-Anything) |
| Parent F1 (%) ↑ | **91.86** | 73.25 (PhysX-Anything) |
| Axis error (rad) ↓ | **0.2177** | 0.3078 (PhysX-Anything) |

On the seen-category subsets, Part IoU is 60.61 vs SINGAPO's 22.37, and 66.75 vs URDF-Anything+'s 31.82.

**Trajectory collection (Isaac Sim, 53 tasks / 20 generated assets, ARX AC one, Paper Table 2)**

| Contact source | Fixed-pos. SR | Coverage (1 cm³ cells) | Varying-pos. SR |
|---|---|---|---|
| Part-level (uniform on part) | 55.33 | 127.55 | 67.66 |
| Manual (5 points / task) | **78.49** | 4.72 | 63.54 |
| **AffordArt** | 73.76 | **128.28** | **73.99** |

![Paper Fig. 5: successful contact regions (red) per method on three example tasks; numbers are SR (%) / coverage.](figs/fig5-contact-coverage.webp)

**Real-to-sim-to-real:** 6 real objects, 20 sim-successful trajectories each → **120/120 replayed successfully** on the real ARX AC one.

![Paper Fig. 8: sim (top) vs real (bottom) replay on six objects.](figs/fig8-real2sim2real.webp)

**Cross-embodiment:** the same affordances and action frames run on ARX AC one, Galaxea R1 Pro and RealMan RM75. This is shown qualitatively (Fig. 7) with no numbers.

## What matters: Ablations

Paper Table 3, full test set:

| Config | Part IoU ↑ | Type F1 ↑ | Parent F1 ↑ | Axis err ↓ |
|---|---|---|---|---|
| neither | 58.16 | 65.09 | 85.38 | 0.2449 |
| PT only | 56.50 | 70.20 | 87.13 | 0.3592 |
| PAM only | 63.99 | 83.87 | 86.94 | 0.2496 |
| PAM + PT | **66.42** | **84.40** | **91.86** | **0.2177** |

- **PAM is the main lever.** It takes joint-type F1 from 65.1 to 83.9.
- **Part tokens only help on top of PAM.** Alone they lower Part IoU and worsen axis error.
- **Geometry metrics stay flat** across all four configs, as expected with a frozen geometry branch.

No ablation isolates the affordance head, e.g. part context vs voxel features only.

## Limitations (per the authors)

The paper has no limitations section. Things the setup itself makes explicit:

- **Not single-image in practice.** The method needs 2D part masks and the total part count K. For real images the masks are hand-corrected SAM output.
- **The real-world part is open-loop replay.** Scale, placement and initial articulation are manually matched to the real setup.
- **Simple trajectories.** They are interpolated from the action frame along the joint motion; no policy is trained on the collected data.

## Claude's Take

> [!claude] The headline win is kinematics, not geometry
> Geometry is a near tie with PhysX-3D (F-score 89.2 vs 88.5, CD 0.0251 vs 0.0254). That is expected, since both sit on TRELLIS-style priors and AffordArt freezes its geometry VAE. The real gains are Part IoU (+21.6 pts) and joint-type F1 (84.4 vs 60.0), and the ablation credits them mostly to PAM. "Outperforms in geometry" is technically true but nearly free.

> [!claude] Read the SR table as a coverage–success trade-off
> Hand-picked points win at a fixed pose (78.5%) but give ~5 distinct contacts, which is useless for diverse demonstrations. Uniform part sampling gives coverage but fails often (55.3%). AffordArt gets part-level coverage at near-manual success. The varying-position column (74.0 vs 67.7 / 63.5) matters most for data generation.
>
> Note the part-level baseline is *better* with varying positions (67.7) than at the fixed pose (55.3). The paper doesn't comment on this.

> [!claude] "Single image" hides two manual inputs
> At test time the model needs per-part 2D masks and the total part count K. Real-image masks are SAM output with manual merging and correction. That is fine for building a curated asset library, but it is not the "photo → sim asset" automation the framing suggests. Compare [[robocodeverse]], where a coding model writes the asset and the simulator verifies it, with no masks.

> [!claude] 120/120 replay is a feasibility check, not a sim-to-real result
> The replayed trajectories were already sim-successful. The real scene was hand-aligned to the generated asset (scale, placement, initial joint state). The tasks are short articulation motions on household objects (bucket, dispenser, laptop, toaster, carton box, stapler). The result shows the generated joints are geometrically right enough. It says nothing about policies trained on this data, which the paper never trains.

> [!question] Are the 20 Isaac Sim assets from held-out categories?
> Sec. 4.3 uses "20 generated assets" for 53 tasks but doesn't say which input images produced them: test-set PartNet-Mobility renders, or new images. It also doesn't say whether their categories overlap with training. Fig. 5's examples (cabinet, laptop) are PartNet-Mobility categories.

## Discussion Log

- **2026-12-10**: Initial write-up.

## My Notes

## Related Work to Read

- PhysX-3D / PhysX-Anything (Cao et al., NeurIPS 2025 / CVPR 2026): the dual-branch base and part-level-affordance baselines
- URDF-Anything+ (arXiv 2603.14010) and SINGAPO (ICLR 2025): the other articulated-asset baselines
- AffordCraft (arXiv 2610.06643): task-ready simulation assets from single images, cited as motivation
- [[articraft]] (arXiv 2605.15187): agentic code-based articulated asset generation, closest in spirit to [[robocodeverse]]

## TODO

- [ ] Check whether code and the 2,347-asset affordance annotations get released (project page lists Code / Dataset as not yet available)
- [ ] Compare with [[robocodeverse]] once both are read: learned generator + masks vs LLM-written code + sim verification
