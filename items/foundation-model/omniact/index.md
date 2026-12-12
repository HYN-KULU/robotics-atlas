---
type: paper
title: "OmniAct: One Policy, One Million Manipulators"
short: OmniAct
authors: [Xiang Fan, Yuheng Wang, Jiayuan Yan, Bohan Fang, Wisdom Oluchi Ikezogwo, Ainaz Eftekhar, Max Argus, Zhongzheng Ren, Jiafei Duan, Ranjay Krishna]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.33158
website: https://omniact.github.io/
code: https://github.com/worldio/omniact
categories: [foundation-model, simulation-real2sim]
keywords: [cross-embodiment, procedural generation, embodiment scaling, kinematic graph, flow matching, zero-shot transfer, sim-to-real, MolmoSpaces]
tldr: "One 400M flow-matching policy is trained on ~1M simulated trajectories from ~800K procedurally generated, filtered 6–8-DoF arms, and conditions on a scene-grounded kinematic graph (each joint's position and axis in every camera frame). On held-out arms and scenes it gets 63.0% vs 57.9% for a UMI baseline with the same data and 17.8% for π0.5; zero-shot on real robots it gets 14/20 on Franka (tying DROID-trained models) and 13/20 on an unseen OpenYAM, where the YAM-trained MolmoAct2 gets 7/20."
status: to-read
tier: A
tier_why: "One policy from ~1M procedurally generated arms controls unseen real robots; the data engine is a new route to cross-embodiment"
added: 2026-12-11
reviewed: 2026-12-11
cover: figs/fig1-overview.webp
related:
  - id: djiafei-omniact
    note: Jiafei Duan's announcement thread on X
  - id: dexformer-2
    note: The dexterous-hand counterpart — one RL policy across 18 arm–hand pairs with a kinematic-tree-biased Transformer; OmniAct does the same for arms + parallel grippers at 1M scale with imitation
  - id: embodiverse
    note: Also many embodiments, but as a benchmark that frontier VLMs drive through tools; OmniAct trains one policy over them
  - id: galbot-astra-policies
    note: Another test of GPT-6 Astra as a direct policy; here Astra trails OmniAct by 23.6 points on unseen arms at equal steps
  - id: self-adaptive-vla
    note: Same question at small scale — adapting one policy to hardware that differs from training (joint offsets vs whole new arms)
  - id: molmo3
    note: Same Ai2 / UW group (Zhongzheng Ren, Ranjay Krishna); OmniAct's data comes from Ai2's MolmoSpaces and its main baselines are MolmoAct2 / MolmoBot
  - id: infinigen-sim
    note: Procedural generation applied to objects; OmniAct applies it to the robots themselves
---

## Summary

**Problem.** Cross-embodiment policies usually transfer through a shared action space (end-effector poses, latent actions). That moves *task* knowledge across robots, but each robot then gets the same strategy, even when its reach or wrist makes another grasp better.

**Idea.** Make the policy *embodiment-native*:

- Tell it the robot's kinematics directly, as a graph of joints placed in each camera's 3D frame.
- Let it output motions per joint, so any arm with 6–8 DoF can be driven.
- Train it on so many procedurally generated arms that a new real arm looks like one more sample.

**Contributions.**

| Piece | What it is |
|---|---|
| Scene-grounded kinematic graph | One token per joint/fingertip per camera: camera-frame position, motion axis, joint type, proprioception, graph distance as attention bias |
| Variable-DoF action head | Per-node relative joint motion + relative EE pose, both flow-matched, left-padded to 12 slots |
| OmniAct-1M | 1,029,605 successful sim trajectories (2,740 h) on 800,196 generated arms in MolmoSpaces scenes |
| OmniAct-Bench | Episodes whose arm *and* scene were held out from training |

{{viz: viz/embodiments.html height=560 caption="The million arms: where the two real test arms fall in the training distribution (Table 4) and how the corpus was filtered (Section 2.3, Table 1)"}}

## Method

![Paper Fig. 2: architecture](figs/fig2-architecture.webp)
*Paper Fig. 2. Multi-view RGB (frozen SigLIP 2), language (frozen Qwen2.5-VL text backbone) and the kinematic-graph tokens go into a flow-matching Transformer that predicts per-node joint actions and EE poses.*

**Kinematic graph, grounded in the camera.**

- Each node (revolute/prismatic joint, gripper driver, tip, TCP) is described *in each camera's coordinates*: its center, a point one unit along its motion axis, and a 6D-rotation pose.
- The graph tokens share a view embedding with that camera's image tokens. There's no explicit projection to pixels; attention has to learn the correspondence.
- Joint positions are centered on the middle of their limits and put in common units (radians / decimeters).

**Actions.** Nodes are ordered along the chain and left-padded so the end-effector always sits in the last slots. Each slot predicts a relative joint motion plus a relative EE pose. The policy predicts 31 steps and executes 8.

**Making a million arms.**

- Each arm comes from a random seed: morphology, joint limits, link geometry, mass, actuator gains and appearance.
- Screening is harsh: 84.4% self-collide, and 97.5% of the rest can't solve IK for simple grasps.
- A local planner in MolmoSpaces then collects two scene-task episodes per arm, with randomly rotated grasp poses. Only successes are kept.

**Scale.** 400M parameters, batch 128, 520K steps.

## Key Results

{{viz: viz/results.html height=640 caption="Unseen arms in sim (Table 3), real robots (Table 5), the Franka sim benchmark (Table 2), and scaling/ablations (Table 6)"}}

| Setting | OmniAct | Best baseline | Notes |
|---|---|---|---|
| OmniAct-Bench, unseen arm + scene (500 steps) | **63.0%** | 57.9% UMI (all views) | π0.5-DROID 17.8%; same-data UMI with wrist view only 21.1% |
| Same, Pick/PnP/Open only | **64.7%** | 41.1% GPT-6 Astra | Astra gets 54.8% with 1,000 steps |
| MolmoSpaces, Franka (seen by all baselines, not OmniAct) | **69.1%** | 63.0% MolmoBot | π0.5 28.2%, MolmoAct2 22.5% |
| Real Franka, 20 pick-and-place setups | 14/20 | 15/20 DreamZero | MolmoAct2 14/20, π0.5 13/20 |
| Real OpenYAM + unseen fine-tip gripper | **13/20** | 7/20 MolmoAct2-BimanualYAM | every other baseline 0/20 or unsupported |

![Paper Fig. 1: overview](figs/fig1-overview.webp)
*Paper Fig. 1. (1) procedural arms, (2) kept trajectories, (3) one policy, (4–5) sim and real results.*

## What matters: Ablations

All on OmniAct-Bench at 500 steps (Table 6):

| Change | Success | Δ |
|---|---|---|
| Full model | 63.0% | — |
| 1/2 of the embodiments | 56.5% | −6.5 |
| 1/8 of the embodiments | 36.2% | −26.8 |
| No scene-grounded graph | 57.9% | −5.1 |
| No graph and no external cameras (wrist only) | 21.1% | −41.9 |

- **More arms is the biggest lever.** The curve is still rising at the full corpus, but only three sizes were run.
- **The graph matters most off-distribution.** In sim it is worth 5 points. On the real OpenYAM, the same-data UMI baseline without it scores 0/20 against OmniAct's 13/20.

## Strategy adaptation (qualitative)

![Paper Fig. 5: grasp strategies](figs/fig5-strategies.webp)
*Paper Fig. 5. (a) Same OpenYAM arm: top-down grasp on a cube, wrist pitched flat to grasp a knife from the side. (b) Same task: top-down on OpenYAM, a ~20° side approach on the short-reach Lite6 at the edge of its workspace.*

- On OpenYAM it sometimes swings the long final link and rotates the gripper about Z to reach a nearby bowl, instead of lifting and dropping.
- The authors attribute this to the data: every trajectory was planned for its own body with randomized grasp orientations, so no single canonical grasp is retargeted.
- These are observations, not measured rates.

## Limitations (per the authors)

The paper has no limitations section. Its discussion names only scope:

- Single arms with parallel or flange grippers only. Bimanual arms, humanoids, and tools or vehicles as "embodiments" are left for future work.
- The authors note the graph's contribution is small in distribution and "appears much larger" far from it, based on one real arm.

## Claude's Take

> [!claude] The two UMI baselines are, numerically, the ablations
> UMI (all views) scores 57.9%, exactly the "w/o scene-grounded graph" ablation (63.0 − 5.1). Wrist-only UMI scores 21.1%, exactly "w/o graph & w/o exo views" (63.0 − 41.9). Both are trained on OmniAct's own sim data. So the honest sim comparison is **63.0 vs 57.9**, and it measures the graph, not the policy class. Almost all of the gap to π0.5 / MolmoAct2 / DreamZero comes from training on 1M in-domain MolmoSpaces arms.

> [!claude] The external baselines can't really play on OmniAct-Bench
> π0.5-DROID, MolmoAct2-DROID and DreamZero were trained on a Franka and real DROID images. On randomly generated arms in MolmoSpaces renders they face both an unknown body and a sim-visual gap, so 4–18% is expected. Those rows show the task is hard for Franka policies, not that OmniAct beats them on equal terms. The Franka sim benchmark (Table 2) and the real Franka (14/20 vs 13–15/20) are the fairer comparisons, and there OmniAct is roughly tied.

> [!claude] The real-world headline rests on one arm and 40 trials
> OmniAct's real edge is entirely OpenYAM: 13/20 vs 7/20, a single pick-and-place task, 20 setups. That's a meaningful signal (every same-data baseline gets 0/20). But the confidence intervals are wide, and MolmoAct2-BimanualYAM was also facing an unseen fine-tip gripper. Lite6 appears only in qualitative grasp figures.

> [!claude] The real contribution is the data engine
> The striking parts are how much the procedural pipeline throws away (6-DoF pass rate 0.016%) and that ~36% of planned episodes succeed for any arm that passes. Embodiment count scales monotonically: 36.2 → 56.5 → 63.0 for 1/8 → 1/2 → all. The graph is a sensible conditioning choice, but the paper's own numbers say scale carries it in distribution.

> [!question] "One million" arms
> The title and abstract say one million embodiments. Table 1 reports 1,029,605 trajectories on 800,196 embodiments, and 18.3% of embodiments end up held out or unseen. The site title says "One Million Embodiments" while the paper says "Manipulators". Presumably ~1M were generated *after* screening and ~800K yielded at least one successful trajectory, but the paper doesn't state this directly.

## Discussion Log

- **2026-12-11**: Initial write-up.

## My Notes

## Related Work to Read

- MolmoSpaces: the sim environment and planner the trajectories come from (ref. [22])
- UMI-on-Air: the embodiment-aware UMI variant used as a baseline
- LAP-3B: language-action pretraining for zero-shot cross-embodiment transfer (0/20 on OpenYAM here)
- [[dexformer-2]]: the dexterous-hand analogue

## TODO

- [ ] Check whether the released code includes the embodiment generator and OmniAct-1M
- [ ] Check whether later versions report more than one real task on OpenYAM (or Lite6 success rates)
