---
type: paper
title: "SimSure: Towards Behavior Guarantees for Interactive 3D Assets"
short: SimSure
authors: [Snehal Jauhri, Katharina Schmid, Matthias Nießner, Angela Dai]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2612.04156
website: https://sjauhri.github.io/simsure/
code: https://github.com/sjauhri/simsure
categories: [simulation-real2sim, datasets-benchmarks]
keywords: [sim-ready assets, articulated objects, behavior specification, physics verification, collision geometry, MuJoCo, Newton, asset generation, data generation, interaction profile]
tldr: "Defines a behavior specification for 3D assets (settles, doesn't tip, doors stay shut but open under a plausible force, colliders don't jam) and tests it in MuJoCo/Newton. Failing assets get targeted fixes: carved colliders, joint friction, rest pose, authored joints. Across 8 public datasets (145K assets) only 2% pass as released and 36% after adding colliders and masses; refinement raises this to 80%, giving SimSure-100K (104,904 verified assets). Selecting objects by their measured interaction profile roughly doubles downstream policy success (pick & place 45% vs 23%)."
status: to-read
tier: A
tier_why: "A testable definition of 'sim-ready' for assets; colliders, not physics parameters, are the main failure"
idea: assets-as-code
added: 2026-12-11
reviewed: 2026-12-11
cover: figs/fig1-overview.webp
related:
  - id: snehaljauhri-simsure
    note: First author's announcement thread on X
  - id: robocodeverse
    note: Also verifies articulated assets in MuJoCo (joint sweep, gravity, gripper opening), but for LLM-written new assets; SimSure repairs existing datasets at 145K scale
  - id: affordart
    note: Image-to-articulated-asset generator judged on geometry and joint metrics; SimSure's point is that such outputs must also pass simulated behavior tests
  - id: infinigen-sim
    note: Procedural articulated generators; another route to sim-ready assets, versus testing and repairing public 3D data
  - id: real2worlds2real
    note: Agentic Real2Sim2Real pipeline that needs exactly this kind of verified, sim-ready asset supply
  - id: robosimstudio
    note: Human/agent toolkit for building individual real2sim scenes; SimSure is the dataset-scale asset check
  - id: agentic-real2sim2real
    note: Coding agent builds per-task MuJoCo scenes; asset failures like jammed colliders are what SimSure's tests catch
  - id: robocasa365
    note: Simulation benchmark built on curated assets; SimSure-style interaction profiles could drive its object sampling
  - id: articraft
    note: Agent-written articulated assets checked only geometrically (overlap, connectivity); exactly the gap SimSure's behavior tests address
---

## Summary

**Problem.** A 3D asset can look right and still break in a simulator. A cabinet tips when its door is pulled, a drawer jams on its own colliders, a dishwasher door falls open under gravity. Existing "sim-ready" datasets are checked by VLM judges on rendered videos or by light file-standard tests, not by how the asset actually behaves.

**Idea.** Write down what "behaves correctly" means, test it in a physics simulator, and repair what fails.

![Paper Fig. 1: SimSure tests and refines assets (left), yields SimSure-100K (middle), and enables image-to-3D and robot task generation (right).](figs/fig1-overview.webp)

**Contributions.**

| Piece | What it is |
|---|---|
| Behavior spec | 6 classes (standing / unposed / mounted × rigid / articulated), 20 tests in 4 groups |
| Refinement | Targeted fixes per failure: colliders, rest pose, joint friction/range/direction, authored joints |
| SimSure-100K | **104,904** verified assets from 8 public datasets, 26,076 articulated (45,020 joints), MJCF + USD |
| Applications | Image-to-3D model that predicts joints and colliders; robot task generator that matches objects to robots |

## Method

![Paper Fig. 3: a VLM assigns each asset a specification class; class-specific tests run in simulation; each failure triggers a matching refinement.](figs/fig3-spec-refine.webp)

**1. Classify.** A VLM (Qwen3.8) picks the rest type from four renders. The movement type comes from the joints in the URDF/MJCF/USD file.

**2. Test.** Three kinds of tests, all judged from numbers, not renders:

| Kind | Example |
|---|---|
| Static | Collider overlap at rest ≤ max(5 mm, 2.5% of object size); plausible density |
| Dynamic (MuJoCo, Newton) | Hands-off 10 s rollout with gravity: a hinge may drift < 5°; door opens to 95% under ≤ 16× its gravity torque |
| Plausibility (VLM) | Two blind judges check that an authored joint moves a part that really moves |

Thresholds scale with the object: 1 cm of overlap is nothing for a wardrobe but blocks a small box lid.

**3. Refine and re-test.**

- Every asset gets CoACD colliders and a material class, and mass = density × volume.
- Colliders are carved clear of each moving part's swept volume (1.5 mm clearance).
- Joint friction is set to 1.2× the gravity load, so lids stay shut but open easily.
- Assets that tip get a stable rest pose; joints that open inward are flipped.
- Rigid Objaverse objects that should articulate get joints authored by an agent loop (Qwen3.8 authors; Opus 5.5 and GPT 6.1 Sol review).

**4. Profile.** The tests also record an **interaction profile** per asset: size, mass, tipping angle, handle geometry, and the force to open each part.

## Key Results

{{viz: viz/results.html height=600 caption="Results explorer: pass rate per source dataset (Fig. 2, Table S2), specification accuracy (Table 1), image-to-3D (Table 2) and robot task generation (Table 3)"}}

![Paper Fig. 2: the eight source datasets, their pass rates as released / with colliders and mass / after refinement, and example failures.](figs/fig2-dataset.webp)

**Verification and refinement (145,316 source assets)**

| Stage | All assets | Articulated |
|---|---|---|
| As released | 2% (only SimReadyCentral, Palatial) | — |
| + colliders & mass | 36% | 7.5% |
| After refinement | **80%** | **74%** |

Every source ends at 67–97%. Cost: about 6,200 CPU-hours per run plus about 1,450 GPU-hours of VLM time.

**Specification accuracy (200 human-checked assets, Table 1)**

| Method | Precision | Recall | F1 |
|---|---|---|---|
| PhysX-Bench (VLM judge, best of 3) | 48–50 | 51–72 | 50–58 |
| NVIDIA SimReady spec | 51 | 48 | 49 |
| **SimSure** | **88** | **96** | **92** |

**Image-to-3D (850 held-out objects, Table 2):** joint accuracy 0.19 vs 0.08 for the best baseline (PhysX-Omni). Verified outputs: 117 vs 50.

**Robot task generation (Table 3)**, same 6,000-try budget per pool:

| Task | UniPhys-40K by category | SimSure by category | **SimSure by profile** |
|---|---|---|---|
| Pick & place (Franka) | 23% | 23% | **45%** |
| Tabletop open (Franka) | 3% | 9% | **18%** |
| Mobile open (RBY1) | 5% | 4% | **11%** |

![Paper Fig. 6: category sampling picks a 270 N fridge, a too-wide jar and a too-heavy vase; profile matching keeps feasible ones.](figs/fig6-task-generation.webp)

## What the other benchmarks miss

- **SimReady.** Its joint test drives the part with a stiff position drive and passes if it moved at all. A drawer whose colliders overlap the body gets pushed 0.27 m through the overlap and passes. Gravity is off during the joint test, so a self-opening lid passes too. Half of SimReady passes (492 of 1,028) fail SimSure.
- **PhysX-Bench.** A VLM scores videos of a kinematic sweep with no contacts. Its score separates SimSure passes from failures at AUC 0.52–0.56, near chance. Qwen3.8 calls 78% of mirrored, inward-opening hinges correct.
- **NVIDIA's own SimReadyCentral MuJoCo files**: 78% of its 643 articulated assets have parts overlapping at rest.

## Limitations (per the authors)

- Rigid and articulated objects only; no soft or deformable objects (cloth, cables).
- Image-to-3D is still hard: errors compound across layout, shape, joints and colliders. Only 117 of 850 outputs pass from an image alone.
- Of SimSure's 12 false passes in the 200-asset audit, 6 had floating or disconnected parts, or more than one object.

## Claude's Take

> [!claude] The contribution is the spec, not the dataset size
> "100K assets" is the headline, but the durable piece is a behavior specification with numeric, simulator-judged pass criteria. It makes "sim-ready" a testable claim. Table 1 shows the alternatives are near coin-flips (precision 48–51), so most prior "sim-ready" labels in the field were mostly unverified.

> [!claude] Colliders, not physics parameters, are the main failure
> Adding colliders and mass alone gets rigid assets to 62% but articulated ones to only 7.5%. The jump to 74% comes mostly from carving colliders against each joint's swept volume. It resolves 59% of parts that won't open and 75% of parts that open by themselves. Off-the-shelf convex decomposition makes things *worse* (stuck parts 10% → 14%). Anyone importing articulated assets into MuJoCo should take this seriously.

> [!claude] The robot-learning gain is mostly from feasibility filtering
> Profile matching rejects objects the robot physically can't handle (too heavy, too wide, needs > 119 N). So more tries succeed and more demos are collected from the same budget. The same-size control in Sec. S8 helps: SimSure assets with UniPhys-40K's object and demo counts reach 32% on pick & place, not 45%. So roughly half the gain is more demos, half is better objects. Absolute success stays low (11–18% on opening tasks).

> [!claude] "Plausible force" is a design choice baked into the refinement
> Joint friction is set to 1.2× the gravity load so parts stay shut. Real cabinet doors don't follow that rule. The refined dataset therefore has idealised, easy-to-open joints (median 5.9 N to start opening). That's good for training data volume, but the interaction profiles describe the *refined* asset, not the real object it depicts.

> [!question] Which asset count is the release?
> The paper says 104,904 verified assets (26,076 articulated). The GitHub README (fetched 2026-12-11) says the Hugging Face release has **106,191**, of which 24,522 are articulated, split into 3dailab/SimSure-100K (85,482, open) and 3dailab/SimSure-100K-terms (20,709 from ShapeNet-family datasets and 3D-FUTURE, behind terms). Neither source explains the difference; the README count may also change over time.

## Discussion Log

- **2026-12-11**: Initial write-up.

## My Notes

## Related Work to Read

- PhysX-3D / PhysX-Anything / PhysX-Omni (Cao et al.): the VLM-judged physics datasets and the PhysX-Bench judge SimSure compares against
- NVIDIA SimReady specification and benchmark: the industry standard SimSure argues is too light on behavior
- PhysForge (ICML 2026) and UniPhysGen (arXiv 2607.13586): image-to-simulatable-asset baselines
- TaskVerse and MolmoBot (Ai2): the task generator and expert planners SimSure's robot experiments build on
- SceneSmith (ICML 2026) and Artisan (arXiv 2610.13947): scene- and object-level simulation feedback in agentic 3D generation

## TODO

- [ ] Pick a few SimSure-100K MJCF assets (e.g. a cabinet) and check their interaction profiles in MuJoCo
- [ ] Compare with [[robocodeverse]]'s MuJoCo verification tests: same failure types, different asset source
