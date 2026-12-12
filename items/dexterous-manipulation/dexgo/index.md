---
type: paper
title: "DexGO: Dexterous Grasp Transition with Object Relocation"
short: DexGO
authors: [Jiaxin Li, Hui Zhang, Mark Zander, Mirko Meboldt]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.36195
website: https://egoista0326.github.io/dexgo/
code:
categories: [dexterous-manipulation, reinforcement-learning]
keywords: [dexterous hand, grasp transition, regrasping, goal-conditioned RL, curriculum learning, reward shaping, PPO, in-hand rotation, tool use, MANO]
tldr: "One PPO policy (Isaac Lab, 26-DoF MANO hand, 48 h on one RTX 4090) takes only a final target grasp plus a desired object world pose and must switch grasp while relocating the object, with no reference motion. A prerequisite graph over four capabilities (reorient, translate, grasp-type change, relocate) unlocks the 15 combination tasks progressively, and each task anneals its own kernel-reward width. On 46 unseen sim objects it reaches 92.1% on same-grasp-type goals and 67.8% on grasp-type changes, where the adapted DexterityGen gets 44.0% and 0.2%. Simulation only."
status: to-read
tier: B
tier_why: "Grasp switching while relocating the object; per-task reward precision"
idea: object-goal-dex-rl
added: 2026-12-11
reviewed:
cover: figs/fig1-screwdriver.webp
related:
  - id: hui-zhang-dexgo
    note: Author's announcement tweet (Hui Zhang, Nov 30) with the teaser video
  - id: simtoolreal
    note: Cited as the "relocate the object to a goal pose" line that does not control which grasp it ends in; DexGO adds the target grasp
  - id: play2perfect
    note: Cited for the same reason; Play2Perfect refines SimToolReal-style goal reaching for precise assembly but leaves the final grasp free
  - id: dex4d
    note: Also one goal-conditioned sim-RL policy for "any pose to any pose" object motion; Dex4D specifies only the object, DexGO also the hand-object relation and finger configuration
  - id: simduoreal
    note: Object-goal RL where in-hand adjustment emerges; DexGO instead makes the target grasp an explicit goal and organizes training by capability
  - id: dexformer-2
    note: Same week, also a single dexterous RL policy that runs on several hands (including Sharpa); DexFormer 2.0 shares one network across 24 arm–hand pairs, DexGO just retrains the same recipe per hand
  - id: opendexgrasp
    note: Generates task-oriented target grasps from language; that is exactly the input DexGO needs but currently takes from a precomputed grasp library
---

## Summary

**Problem.** Tasks need different grasps: lift a screwdriver with a fist, switch to a fingertip pinch to drive the screw, switch back to put it away. DexGO studies **grasp transition with object relocation**. Given only the final goal, the hand must reach a target grasp *and* bring the object to a desired world pose.

**Why it's hard.**

- The goal says nothing about the motion in between: no reference trajectory, no contact sequence.
- Goal difficulty spans a huge range, from a small in-hand slide to a grasp-type change plus a 60 cm move.

**Core idea.** One RL policy, trained with a curriculum organized by *capability*, plus a reward whose precision tightens per task as that task gets solved.

**Result.** On 46 unseen sim objects: 92.1% on same-grasp-type goals and 67.8% on grasp-type changes under a 5 mm / 5° criterion. The closest prior RL method (DexterityGen, adapted) gets 0.2% on type changes.

![Paper Fig. 1: one policy lifts a screwdriver, switches to a pinch, drives the screw, switches back and places it](figs/fig1-screwdriver.webp)

{{video: https://egoista0326.github.io/dexgo/assets/clips/teaser_1080p_crop.mp4 caption="Teaser (project page)"}}

## Method

**Goal.** $K = ({}_wG^\star, {}_hC^\star, q^\star)$: object world pose, object pose relative to the hand, finger configuration. Initial and target grasps come from a precomputed **grasp library** per object.

**Four capabilities → 15 tasks.**

| Capability | What changes | Sampled range |
|---|---|---|
| R: in-hand reorientation | object pose in hand (about long axis) | up to 150° |
| T: in-hand translation | object slides along its long axis | 1–10 cm |
| G: grasp type change | pinch ↔ enveloping (fingers *and* relative pose) | ~90° relative rotation, ~30° mean joint change |
| L: object relocation | object world pose | up to 60 cm and 120° |

Every non-empty subset is a task (R, RT, …, RTGL).

**Prerequisite graph.** Start with the 4 single-capability tasks. A task unlocks only once **all** its subsets with one fewer capability are learned. Among unlocked tasks, sampling weight is $1 - p_i$ (harder tasks get more environments).

**Task-wise annealed kernel reward.** $r = \exp(-E^2 / 2\sigma^2)$ on a scalar goal distance $E$. Each task has its **own** σ: it starts at 10 and steps down a fixed schedule whenever that task's success at the current σ exceeds 40%. Below σ = 2 the task counts as learned.

{{viz: viz/kernel.html height=600 caption="Illustrative · not paper data: the kernel reward at each step of the paper's σ schedule"}}

**Two encoding tricks.**

- **Wrist-error compression in E**: wrist errors grow logarithmically past a threshold, so a long relocation does not drown out the hand-object error.
- **Nonlinear observation encoding**: position/rotation errors and hand-to-surface vectors are mapped through a log curve. Small deviations are magnified and large ones compressed.

**Setup.** PPO in Isaac Lab, 8,000 parallel envs, 26-DoF MANO hand (20 finger joints + 6-DoF floating wrist), 20 Hz, about 48 h on one RTX 4090. Objects are 123 randomly generated elongated shapes (10–32 cm); 46 more are held out for testing.

![Paper Fig. 2: single policy, grasp library and the prerequisite graph](figs/fig2-overview.webp)

## Key Results

**Success on 46 unseen test objects** (every goal includes relocation L):

| Goal group | DexGO default | DexGen default | DexGO relaxed | DexGen relaxed |
|---|---|---|---|---|
| Same type (TL, RL, RTL) | **92.1** | 44.0 | **94.7** | 81.2 |
| Type change (GL, TGL, RGL) | **67.8** | 0.2 | **70.6** | 0.5 |
| Full (RTGL) | **60.5** | 0.1 | **63.1** | 0.4 |

Default = within 5 mm / 5° on both object world pose and hand-object pose, finger error ≤ 0.5 (~12°), ≥ 2 fingers in contact, object nearly still, all for 5 steps. Relaxed = 10 mm / 10°.

**Generalization.**

- **20 everyday objects, zero-shot:** 88.9 / 60.1 / 48.9% (same type / type change / full). Cucumber (11.2% on type change) and water bottle (34.8% same type) fail badly.
- **Sharpa Wave hand (28 DoF), same recipe and no tuning:** 88.5 / 66.2 / 59.5%, within about 4 pp of MANO.

{{viz: viz/results.html height=940 caption="DexGO vs DexterityGen (Table 1), ablations (Table 4), everyday objects (Supp. Table S4) and the Sharpa hand (Table 3)"}}

![Paper Fig. 4: same start and same object goal, different target grasps produce different motions](figs/fig4-target-grasps.webp)

## What matters: Ablations

Default criteria, MANO hand:

| Setting | Same type | Type change | Full |
|---|---|---|---|
| Fixed σ = 2 | 83.3 | 4.0 | 1.4 |
| Fixed σ = 6 | 68.4 | 34.8 | 28.2 |
| Fixed σ = 10 | 52.9 | 13.3 | 9.6 |
| W/o unlocking | 89.9 | 61.0 | 50.5 |
| W/o graph (one shared σ) | 88.6 | 38.6 | 35.5 |
| Linear encoding | 84.8 | 59.5 | 48.2 |
| **DexGO** | **92.1** | **67.8** | **60.5** |

- **Narrow fixed σ** solves easy goals but never learns type changes (4.0%); wide fixed σ learns them but imprecisely.
- **Per-task σ is the big lever**: sharing one σ across all goals ("W/o graph") drops type changes to 38.6%, versus 61.0% when only unlocking is removed.
- **Unlocking** adds a smaller final gain (+6.8 pp on type change) but speeds learning (Fig. 7, three seeds).

## Limitations (per the authors)

The paper has no limitations section. From the setup:

- **Simulation only**, with a floating 6-DoF wrist and no arm. There is no real-robot experiment.
- Objects are all **elongated**, rigid, 0.15–0.30 kg. Only two grasp types (pinch and enveloping), and target grasps must come from a precomputed library.
- Everyday-object failures come from flat handles, curved axes (banana) and wide bodies (water bottle).

## Claude's Take

> [!claude] The main contribution is per-task reward precision, more than the graph
> Removing the graph's unlocking costs 6.8 pp on type changes, but collapsing to a single shared σ costs 29.2 pp. A shared width shrinks as soon as easy goals succeed, starving hard goals of signal. Giving each capability combination its own annealing schedule is the simple, reusable idea here.

> [!claude] The DexGen comparison shows what was missing, not a fair fight
> Per the paper, DexterityGen targets local adjustments around the initial grasp and does not control the wrist. Only its RL grasp-transition stage is retrained here, in DexGO's setting with the same budget. Its 0.2% on type changes says local adjustment does not stretch to pinch ↔ envelope switches, not that DexGen is a weak method.

> [!claude] The goal interface is the interesting part for a larger system
> The input is a target grasp plus an object pose, i.e. a hand-object relation, not a trajectory. That fits naturally under a planner or a grasp generator (e.g. [[opendexgrasp]]'s task-oriented grasps) and chains into long-horizon tool use without demos. The gap is that the target grasp must come from a library built per object with separate grasping policies.

> [!claude] Read the numbers as a sim upper bound
> A floating MANO wrist removes arm reachability and dynamics, success requires a perfectly known object pose, and no perception or sim-to-real is attempted. The Sharpa run shows the recipe ports across hand models, still only in sim.

## Discussion Log

- **2026-12-11**: Added. Main points: per-task σ annealing is the biggest lever; DexGen comparison shows local adjustment can't switch grasp types; target-grasp interface composes with grasp generators; sim-only, floating wrist.

## My Notes

## Related Work to Read

- DexterityGen (Yin et al., RSS 2025): the baseline, "foundation controller for unprecedented dexterity".
- DexHOT (Gui et al., arXiv 2611.05119): RL grasp transitions toward hand-object configurations, local adjustments only.
- UniCross (Zhang et al., arXiv 2607.28198): same group; used for the hand-link-to-surface observation and for generating the grasp library.

## TODO

- [ ] Check whether code or the grasp library is released on the project page
- [ ] Compare against DexHOT once it is in the library
