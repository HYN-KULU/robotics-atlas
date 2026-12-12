---
type: paper
title: "RoboCodeVerse: Scaling Sim-Verified Articulated Assets as Code for Robot Manipulation"
short: RoboCodeVerse
authors: [Ziyao Zeng, Xinlei Yu, Yipeng Gao, Zeqing Wang, Xiatao Sun, Hao Wang, Shenyuan Gao, Ziyu Guo, Yuan Tian, Zihan Wang, Fengyu Yang, Renrui Zhang, Yunhao Ge, Heather Culbertson, Daniel Rakita]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2612.10470
website: https://adonis-galaxy.github.io/RoboCodeVerse/
code:
categories: [code-as-representation, datasets-benchmarks, simulation-real2sim]
keywords: [articulated objects, asset generation, coding agent, MuJoCo, physics feedback, data scaling, point cloud policy, MimicGen, VLA, sim-to-real]
tldr: "A coding LLM writes each articulated asset as a Blender program + URDF, and MuJoCo tests (joint sweep, gravity, a floating gripper actually opening every part) feed numeric failure reports back for up to six rounds. The simulator lifts verified assets from 7.5% to 51.0%. A point-cloud policy trained only on generated assets rises from 20.5% to 58.1% on held-out RoboCasa fixtures (3.1% → 50.6% on PartNet-Mobility) as the library grows from 10 to 10,000, and π0.5 fine-tuned on MimicGen demos goes 15.8% → 45.4% with 10 → 100 assets per task."
status: to-read
tier: B
tier_why: "Articulated assets as Blender programs verified in MuJoCo; same idea as Articraft"
idea: assets-as-code
added: 2026-12-10
reviewed: 2026-12-10
cover: figs/fig1-teaser.webp
related:
  - id: robocasa365
    note: Test fixtures and the π0.5 fine-tuning benchmark; MimicGen adapts RoboCasa's human demos to the generated assets
  - id: code-as-world
    note: Same "LLM writes a program, MuJoCo verifies it, revise" loop, applied to whole scenes for VQA labels rather than articulated assets for policies
  - id: agentic-real2sim2real
    note: Coding agent builds MuJoCo scenes for policy training from one real demo; RoboCodeVerse builds the objects from text at 10,000 scale
  - id: cleo
    note: Also a coding agent building the sim side and distilling into π0.5; there the agent builds the scene and teachers, here only the assets
  - id: affordart
    note: "Concurrent work: image-to-articulated-asset generation with affordances"
  - id: articraft
    note: "The main baseline: the same asset-as-code agent without a simulator in the loop (Articraft-10K)"
---

## Summary

**Problem.** Sim training needs many *articulated* objects (doors, drawers, lids, knobs), but curated libraries stop at hundreds to a few thousand. Generated assets often look right but don't work: a door hits its frame, a handle can't be grabbed. The authors call this the **operability gap**.

**Idea.** Treat each asset as a program and debug it like code:

- a coding LLM writes Blender geometry + a URDF;
- MuJoCo runs five tests and returns numeric failure reports ("stops at 19% of the way, blocked by oven door vs. storage drawer at 5.7 mm");
- the coder revises, up to six rounds.

Because the asset *is* a program, its joints and task regions are known. That gives free supervision for two kinds of policy.

**Contributions.**

| Claim | Number |
|---|---|
| Simulator in the loop vs not (same 200 descriptions) | 51.0% vs 7.5% verified |
| Point-cloud policy, 10 → 10,000 assets, RoboCasa held-out | 20.5% → 58.1% |
| Same, PartNet-Mobility held-out | 3.1% → 50.6% |
| π0.5 + MimicGen, 10 → 100 assets per task | 15.8% → 45.4% |
| Real microwave, zero-shot | 9/10 (3,000 assets) vs 0/10 for all-category libraries |

![Paper Fig. 1: (a) generated assets operated in sim, (b) an oven door blocked at 19% in round 0 opens fully after one round of simulator feedback, (c) policy success vs number of generated assets.](figs/fig1-teaser.webp)

## Method

![Paper Fig. 2: (a) generation loop with MuJoCo tests and structure guard; (b) independent evaluator; (c) point-cloud policy; (d) π0.5 via MimicGen.](figs/fig2-pipeline.webp)

**1. Plan → code.** A planner LLM expands a product description into parts, joints (type, axis, range), masses, friction and checkable requirements ("crisper drawers slide forward 0.35 m"). The coder writes the asset program. Collision geometry comes from convex decomposition, and inertia is scaled to the declared mass.

**2. Five MuJoCo tests per round.** An asset is *sim-ready* only if all five pass:

| # | Test |
|---|---|
| 1 | Loads, parts placed per the kinematic tree |
| 2 | No interpenetration at rest |
| 3 | Every joint driven to both limits (gravity off) |
| 4 | Stable under gravity, no actuation |
| 5 | Floating end-effectors open every part: ≥ 80% of the motion within 100 N (3 N·m for knobs); ≥ 2 of 4 effectors, including a parallel jaw |

The coder can also call the simulator as a tool mid-session, even in round 0.

**3. Structure guard.** Optimizing against tests invites cheating. Examples from the paper: deleting the glass from an oven door to reach the rack, or bolting a fake handle onto a safe. The guard diffs collision geometry against round 0, and an LLM rejects implausible edits.

**4. Independent evaluator.** It is separate from the loop and defines its own tasks, with dependencies such as opening the oven door before the rack. It tries several strategies and effectors. An asset is **verified** = operable AND structurally plausible. The evaluator is itself checked in two ways:

- **Isaac Sim replay:** 95.1% of MuJoCo passes also pass.
- **Defect injection:** a collapsed joint range, a rotated axis, a 40× heavier part and a 5 mm obstacle are each flagged on 100% of 60 assets.

**5. Two learners.**

- *Point-cloud policy*: FlowBot3D-style DGCNN that predicts per-point articulation flow, grasp score and grasp pose. Labels come from joint kinematics plus grasps that actually opened the joint in sim. Every size is trained for the same 156,300 steps.
- *VLA*: the program names joints and regions, so assets convert to RoboCasa fixtures. MimicGen then adapts RoboCasa's human demos to them for π0.5 LoRA fine-tuning.

Coding models are Gemini 3.8 Flash and Gemini 4 Argon, plus others for part of the pool. The kitchen pool has 10,000 descriptions over 80 product types.

{{viz: viz/sim-loop.html height=640 caption="Simulator-in-the-loop ablations: on vs off, removing one feedback component, and what cheaper checks miss"}}

## Key Results

**Asset quality (200 kitchen descriptions, Gemini 4 Argon).**

| | Sim on | Sim off |
|---|---|---|
| Delivered verified | **51.0** | 7.5 |
| Delivered operable | 56.5 | 26.0 |
| Delivered plausible | 81.0 | 23.5 |
| Round 0 verified | 50.0 | 29.5 |
| $ per verified asset | 10.45 | 76.61 |

- Each feedback component matters: a pass/fail bit instead of reports costs −15.5, no gripper test −14.5, no guard −23.5 (vs a 46.0% rerun).
- Static geometry + a VLM critic on renders miss **40.9%** of sim-found failures.
- A LEAP Hand that was never used in generation completes 62% of tasks on the Argon assets.

**Policy scaling (same step budget at every size).**

| Assets | 10 | 30 | 100 | 300 | 1k | 3k | 10k |
|---|---|---|---|---|---|---|---|
| Kitchen (279 tasks) | 20.5 | 33.0 | 44.0 | 51.6 | 55.1 | 52.6 | **58.1** |
| General (120 tasks) | 3.1 | – | 27.8 | 39.4 | 44.4 | 47.2 | **50.6** |

{{viz: viz/scaling.html height=740 caption="Policy results: scaling curves with every seed, failure breakdown, π0.5 fine-tuning, real robot"}}

**Vs existing libraries (300 assets each).**

| Source | Kitchen | General |
|---|---|---|
| ours, targeted | **51.6** | 39.4 (general-test types) |
| Articraft, matching categories | 41.7 | 38.9 |
| PartNet-Mobility | 34.6 | 21.1 |
| ours, *untargeted* | 29.2 | 14.4 |
| RoboCasa native (in-distribution) | 48.1 | – |

- At 10,000 assets, ours beats all 680 usable Articraft records of the general-test types by +7.5 pts, and RoboCasa's own non-test fixtures by +9.9 pts.
- Only 3 of 900 assets in our kitchen draws yield no training data. Many library assets have nothing to open or have joints that fall open under gravity.

**π0.5.** Zero-shot 0.3%. Fine-tuned on 10 / 30 / 100 generated assets per task: 15.8 / 26.5 / 45.4%, or 15.6 / 26.5 / 37.2% at equal steps. Articraft gives ≤ 11.3%, and RoboCasa training fixtures give 63.4% (in-distribution).

![Paper Fig. 5: (a) policy on held-out RoboCasa fixtures (right two are failures); (b) one asset repaired in a single round.](figs/fig5-rollouts-and-repair.webp)

## What matters: grasping, and targeting

- **The gain is grasping.** "No proposed grasp holds" falls from 59.1% to 24.3% on the kitchen test, while slips stay at 11–16% (Table S16). With oracle geometric grasps on the true shape, success is already 63–84% at every size (Table S17). Grasp proposal is the bottleneck, not flow.
- **Targeting matters more than scale at 300.** Untargeted generated assets score 29.2 / 14.4, *below* Articraft's all-category draw. Generating for the target product types adds +22.5 / +25.0 points.
- **Sliders gain most.** Kitchen drawers and racks go 1.4% → 49.3%, doors 29.9% → 62.4% (Table S14).

## Limitations (per the authors)

- The policy only opens one joint given a point prompt, and only on tasks an oracle executor can complete. Joints that open under gravity are excluded.
- Scaling evidence is strongest below 300 assets.
- The real-robot test uses one microwave. Each VLA arm is a single run and relies on RoboCasa human demos via MimicGen.
- Structural plausibility is judged by an LLM from collision-geometry diffs. Assets are not compared to real products.
- The verification gripper has no arm, so reachability and arm–scene collisions are untested. Friction, springs and latches are declared, not measured.

## Claude's Take

> [!claude] The 51.0 vs 7.5 headline is mostly the structure guard and the definition of "verified"
> The "off" arm removes the simulator *and* the structure guard, and "verified" requires passing that guard's plausibility judgement. On **operability alone** the gap is 56.5 vs 26.0: still large, but about 30 points, not 43.5. The cleaner evidence for physics feedback is the component ablation, where the pass/fail bit and the gripper test each cost ~15 points of verified, mostly through operability.

> [!claude] Asset quality → policy quality is a much weaker link than the asset metrics suggest
> With the same 200 descriptions, simulator-on assets train a policy only **+4.3 points** better (51.9 vs 47.6, CI [+0.2, +8.5]). The label pipeline already keeps only grasps that actually opened a joint, so broken assets still contribute their working joints. For policy learning, what matters most is **count and domain targeting**; the verification loop matters most for whoever wants a clean asset library.

> [!claude] "Scaling" is real but log-flat above 300
> Every step up to 300 holds seed by seed. Above that, adjacent sizes overlap, and the kitchen curve *dips* at 3k (52.6 < 55.1). The 300 → 10k gain is +6.5 (kitchen) / +11.1 (general), about 33× more assets for under 12 points. The figure's log axis makes this look smoother than it is. The likely ceiling is grasping: the policy's flow is already good (the oracle grasp gives 80%+).

> [!claude] The real contribution is the asset-as-program supervision path
> Program-defined joints and regions are what turn 10,000 LLM-written objects into flow labels and MimicGen-ready RoboCasa fixtures, with no human annotation. The π0.5 result (0.3% → 45.4% on held-out fixtures, Articraft ≤ 11.3%) is the most transferable finding. Caveats: one run per arm, and it is fine-tuning on RoboCasa's own human demos retargeted, evaluated in a RoboCasa kitchen.

> [!question] Model names and cost reproducibility
> All generation runs on Gemini API models served Oct–Nov 2026 (3.8 Flash, 4 Argon/Hydrogen/Neon/Carbon). A rerun of the same Argon loop verified 46.0% vs 51.0%, and costs "are comparable only across runs made at the same time". The paper says code, assets and models "will be released"; none were linked at the time of writing.

## Discussion Log

- **2026-12-10**: Initial write-up.

## My Notes

## Related Work to Read

- [[articraft]] (agentic articulated-asset library; the main baseline)
- Artisan (arXiv 2610.13947): concurrent, adds MuJoCo collision/gravity feedback to generation
- RFW-A (arXiv 2610.40333): agentic procedural generation of 400K articulated assets
- 3DCodeVerse (arXiv 2610.22341): the harness this builds on
- FlowBot3D / ArticuBot: the point-cloud policy family used here
- [[affordart]]: concurrent image-to-articulated-asset generation

## TODO

- [ ] Check the project page for the released assets/code and the generated-asset viewer
- [ ] Compare with Artisan and RFW-A once read: do their assets help policies as much?
