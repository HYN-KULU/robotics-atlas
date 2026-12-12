---
type: paper
title: "Procedural Generation of Articulated Simulation-Ready Assets"
short: Infinigen-Sim
authors: [Abhishek Joshi, Beining Han, Jack Nugent, Max Gonzalez Saez-Diez, Yiming Zuo, Jonathan Liu, Hongyu Wen, Stamatis Alexandropoulos, Karhan Kayan, Anna Calveri, Tao Sun, Gaowen Liu, Yi Shao, Alexander Raistrick, Jia Deng]
year: 2025
venue: arXiv
arxiv: https://arxiv.org/abs/2505.10755
website:
code:
categories: [simulation-real2sim, datasets-benchmarks]
keywords: [articulated objects, procedural generation, asset generation, PartNet-Mobility, movable part segmentation, reinforcement learning, PPO, imitation learning, sim-to-real, data generation]
tldr: "Infinigen-Articulated (first released as Infinigen-Sim) adds revolute/prismatic joint nodes to Blender's Geometry Nodes, plus an exporter to URDF / USD / MJCF, and ships procedural generators for 18 articulated categories. Mixing in its images lifts movable-part segmentation on unseen PartNet assets from 48.23 to 50.13 mAP (doubling PartNet: 48.46), RL policies trained on its assets average 2.86× the success of PartNet-Mobility ones, and zero-shot real Franka policies go from 3/90 to 39/90 successes."
status: to-read
tier: B
tier_why: "Procedural articulated generators; know it exists as an asset source"
idea: assets-as-code
added: 2026-12-10
reviewed: 2026-12-10
cover: figs/fig1-categories.webp
related:
  - id: robocodeverse
    note: Automates what Infinigen-Sim does by hand — an LLM writes Blender programs for articulated assets, verified in simulation
  - id: affordart
    note: Opposite route to articulated assets — generate one from a single image instead of from a hand-written procedural generator
  - id: grail
    note: Uses the original Infinigen scene generator for its rooms (not the articulated generators)
  - id: robocasa365
    note: Another large source of sim-ready articulated kitchen fixtures
  - id: simtoolreal
    note: Also trains on procedurally generated objects (tool primitives) to get sim-to-real generalization
  - id: articraft
    note: An LLM writes one program per object instead of hand-written generators per category (245 vs 18 categories); compares against Infinigen-Sim in its Table 1
---

## Summary

**Problem.** Articulated-object datasets (PartNet-Mobility / SAPIEN, AKB-48, MultiScan) are hand-annotated: a few thousand assets, joint axes sometimes wrong, little variation in the parameters that decide a robot's trajectory (e.g. handle-to-hinge distance), and small parts like buttons and switches often missing.

**Core idea.** Don't annotate — **generate**. Write one procedural generator per category in Blender, where joints are nodes in the procedural graph. Every sampled instance then has exact joints, semantic part names and physical properties for free.

**Contribution.**

- Joint nodes (hinge, slide, duplicate-jointed-part) for Blender Geometry Nodes, plus a self-collision checker.
- An automatic exporter to URDF, USD and MJCF via a kinematic tree.
- Generators for **18 categories** (doors, ovens, fridges, dishwashers, lamps, toasters, faucets, pliers, windows, ...).
- Three experiments: part segmentation, RL generalization, zero-shot sim-to-real.

![Paper Fig. 1: samples from the 18 procedural generators](figs/fig1-categories.webp)

## Method

![Paper Fig. 2: Blender node graph → transpiled Python → kinematic tree → simulator export](figs/fig2-pipeline.webp)

| Step | What happens |
|---|---|
| Build | Artist or programmer builds the asset in Geometry Nodes; joint nodes take two geometries and set pivot, axis, range (often computed from the geometry itself) |
| Transpile | Infinigen's transpiler turns the node graph into editable Python with parameter distributions (e.g. `log_uniform(0.25, 0.5)`) |
| Sample | Random parameters → instance; injected attribute nodes label each rigid part |
| Export | Depth-first walk of the kinematic tree; each part saved as a mesh, collision via CoACD; joints, materials, friction, density written to URDF / USD / MJCF |

What procedural generation buys, per the paper:

- **Dense coverage of task-relevant parameters**, e.g. handle length × handle-to-hinge distance for doors (Fig. 3).
- **Combinatorial parts**: swap handle styles, vary counts (1–5 fridge drawers).
- **Small and occluded parts**: toaster buttons, lamp pull chains, dishwasher racks, double-jointed handles.

## Key Results

{{viz: viz/results.html height=760 caption="Infinigen-Sim results: part segmentation deltas and zero-shot sim-to-real (paper Tables I–II)"}}

**Movable-part segmentation** (Mask R-CNN, evaluated on unseen PartNet assets, Table I):

| Training data | Overall mAP |
|---|---|
| P15k (PartNet only) | 48.23 |
| P30k (PartNet only, 2× images) | 48.46 |
| **P15k + 15k Infinigen images** | **50.13** |

Same image budget as P30k; the gains concentrate on small parts (dishwasher button 24.6 → 31.0, lamp switch 11.5 → 17.4, toaster lever 59.8 → 64.3, door handle 41.1 → 45.0).

**RL generalization** (PPO in ManiSkill3, RGB + EE pose, 3 tasks): **2.86×** average success over PartNet-Mobility in the last 1M steps. Only reported as curves:

![Paper Fig. 5: RL success curves, Infinigen-Sim vs PartNet vs both](figs/fig5-rl-curves.webp)

**Zero-shot sim-to-real** (ACT on a Franka, scripted demos in IsaacGym, Table II):

| Task | PartNet-Mobility | Infinigen-Articulated |
|---|---|---|
| Open door | 3/30 | **18/30** |
| Push toaster lever | 0/30 | **11/30** |
| Pull fridge door | 0/30 | **10/30** |

## Limitations (per the authors)

- Joints are independent: no coupled mechanisms (e.g. a trash-can pedal that opens the lid).
- CoACD collision meshes can be detailed enough to slow simulation; generating primitive colliders from the node graph is future work.

## Claude's Take

> [!claude] The segmentation test is the cleanest evidence
> It is evaluated only on unseen **PartNet** assets — out of distribution for the procedural data — and compares against PartNet at the *same image count* (P30k). Doubling PartNet adds +0.23 mAP and actually hurts the small parts; procedural images add +1.90. That isolates the value of diversity from the value of quantity.

> [!claude] The RL and sim-to-real tests favor the procedural assets
> The RL eval set is 5 unseen Infinigen + 5 unseen PartNet assets, so half of it is in-distribution for the Infinigen policy. The sim-to-real numbers are strong (39/90 vs 3/90), but the paper does not say how many assets each training set had or how close the real door/toaster/fridge are to either distribution. The 2.86× figure has no table behind it (only Fig. 5 curves), and for door and fridge PartNet is on par or better early in training.

> [!claude] The bottleneck moved, it didn't disappear
> No per-asset annotation, but each category needs a hand-built Blender generator. That is why there are 18 categories, not 180. [[robocodeverse]] is essentially the next step: have an LLM write the Blender program and let a simulator check it.

> [!question] Venue and naming
> The text gives no venue (arXiv v3, Oct 2025). The tool is called Infinigen-Articulated in the paper body but "Infinigen-Sim" in the v1 title and in the Fig. 5 legend; the note uses the short name Infinigen-Sim.

> [!question] Fridge success threshold
> RL "Open Fridge Door" counts success at 9° (π/20), while the real fridge task needs 45°. The two fridge results are not comparable to each other.

## Discussion Log

- **2026-12-10**: Initial write-up.

## My Notes

## Related Work to Read

- Infinigen Indoors (Raistrick et al., CVPR 2024): the base system this extends.
- SAPIEN / PartNet-Mobility (Xiang et al., CVPR 2020): the dataset it is compared against.
- Articulate-Anything (Le et al., 2024) and URDFormer (Chen et al., 2024): learned / real-to-sim routes to articulated assets.
- scene_synthesizer (Eppner et al., 2024): the closest procedural prior work (primitive-based, Python-only).

## TODO

- [ ] Find the released code / generator list (project page and repo are not named in the paper)
- [ ] Compare generator coverage with [[robocodeverse]]'s generated categories
