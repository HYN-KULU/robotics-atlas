---
type: paper
title: "FINGR: Learning Dexterous Hand Control for Real-World Rubik's Cube Solving"
short: FINGR
authors: [Yutong Liang, Quanquan Peng, Matthew Kim, Xiaolong Wang]
year: 2026
venue: CoRL 2026 Dex Workshop
arxiv: https://arxiv.org/abs/2609.33973
website: https://www.lyt0112.com/projects/FINGR
code: https://github.com/EmptyBlueBox/FINGR
categories: [dexterous-manipulation, force-tactile]
keywords: [dexterous hand, Rubik's cube, imitation learning, flow matching, teleoperation, tactile sensing, contact-rich manipulation, finger-relative geometry, future prediction, long-horizon manipulation]
tldr: A flow policy for real-world layer turns of a 2×2×2 Rubik's cube on an xArm7 + 22-joint Sharpa hand, learned from 435 teleoperated turns. Two additions to a transformer encoder. Each finger sees the cube as points relative to its fingertip, and learned future tokens are trained (training only) to predict contact-force change, turn progress and joint motion 0.1/0.5/1.0 s ahead. Layer-turn success rises from 79.7% (Base Flow) to 99.0% over 300 attempts, and with a solver plus scripted regrasp the system solves 10/10 scrambles in 136.63 s on average.
status: to-read
tier: B
tier_why: "Per-finger geometry for a Rubik's-cube flow policy; narrow task"
added: 2026-12-10
reviewed:
cover: figs/fig1-layer-turn.webp
related:
  - id: rotating-without-seeing
    note: Cited prior work from Xiaolong Wang's group. Touch-only in-hand rotation by sim RL; FINGR turns one layer of a cube against the rest, from real teleop data
  - id: simtoolreal
    note: Cited; same 22-DoF Sharpa hand, but SimToolReal is sim RL on whole-object poses while FINGR imitates real demos of an articulated object
  - id: dexforesight
    note: Both condition a dexterous policy on predicted futures. DexForesight distills a frozen world model into VLA queries; FINGR trains small future tokens jointly as an auxiliary loss and drops the prediction head at deployment
  - id: simduoreal
    note: Same hand family; both represent the object as points, but SimDuoReal uses sim RL and object goals while FINGR encodes points relative to each fingertip
  - id: t-rex
    note: Also Sharpa Wave hands with fingertip tactile, also imitation; T-ReX targets tactile reactivity, FINGR targets in-hand articulation of a cube
  - id: force-modulated-dexterity
    note: Another Sharpa Wave teleop + imitation system where predicted or sensed contact force shapes the policy
  - id: play2perfect
    note: Contrasting route to precise in-hand dexterity (sim play prior then fine-tune) on a single hand
---

## Summary

**Problem.** Turning one layer of a Rubik's cube in hand is a hard real-world dexterous task: two fingers must hold the cube while three others rotate a layer, the cube is articulated, and small misalignment jams the turn.

**Core idea.** Keep a standard flow-matching transformer policy trained on teleop data, and add two things to its observation encoder:

| Addition | What it does |
|---|---|
| **Finger-relative geometry** | Each finger sees the 32 cube points as offsets from *its own* fingertip, encoded by a small shared point net |
| **Future tokens** (training-only head) | Learned queries predict contact-force change, layer-turn progress and finger joint motion at +0.1 / +0.5 / +1.0 s |

**Result.** Layer-turn success goes from 79.7% to **99.0%** (300 attempts each). Plugged into a solver with a scripted regrasp, the hand solves **10/10** scrambled 2×2×2 cubes, **136.63 s** on average.

{{video: https://cdn.lyt0112.com/projects/fingr/videos/a38decf500db/fingr.mp4 caption="FINGR overview video (project page)"}}

![Paper Fig. 1: a single U layer turn executed by FINGR](figs/fig1-layer-turn.webp)

## Method

**Setup.** xArm7 + 22-joint Sharpa hand, 2×2×2 cube (52 mm) with coded markers tracked from multiple views. Thumb and middle finger hold the cube; index, ring and little fingers (13 joints) do the turn. Only two move types are learned: **U** and **L** quarter turns.

**Observations (9 tokens).**

- 5 finger tokens: joint position/velocity/torque, 6-channel fingertip force/torque, fingertip xyz (24 dims each)
- 3 tactile deformation images (96×96) through a shared CNN with FiLM
- 1 global cube token (max-pooled point net over 32 points: 24 face centers + 8 corners)
- plus the move label (U/L) and remaining angle $r_t$

**Finger-relative geometry.** For finger $i$ and cube point $j$: $d_{ij} = (p_j - f_i)/\ell$ with $\ell = 0.05$ m, in palm-aligned axes. A shared point net (3→64→64) mean-pools the offsets, and the result is added to that finger's token. It is order-invariant, so it does not depend on which cubie is which.

**Future tokens.** Three learned queries (one per horizon $h \in \{1, 5, 10\}$ steps at 10 Hz) join the encoder. During training an MLP head reads them and predicts a 23-D target:

- $c_{t+h} - c_t$: contact-force change of the 3 turning fingers (9-D)
- $r_t - r_{t+h}$: turn progress
- $q_{t+h} - q_t$: joint motion (13-D)

The three groups get equal loss weight. The auxiliary weight starts at 0.003 and decays to 0 halfway through training. At deployment the head is dropped, but the future tokens stay in the memory the action head attends to.

**Action head.** Flow policy (action-denoising parameterization), chunk of 20 joint-position offsets for 13 joints, 4 Euler steps. Transformer: 4 layers, width 384, 8 heads.

{{viz: viz/architecture.html height=670 caption="Clickable FINGR architecture: training-only branch vs what runs on the robot (Illustrative · not paper data)"}}

![Paper Fig. 2: FINGR architecture](figs/fig2-architecture.webp)

**Data.**

| | Count |
|---|---|
| Teleop sequences (motion-capture glove) | 36 |
| Turns / frames recorded | 576 / 25,520 |
| Turns used for action imitation | 435 (226 U, 209 L), 18,113 frames |
| Frames for future prediction | 24,943 (all 36 sequences, incl. turns excluded from imitation) |

**Complete system.** A discrete solver plans over positive U/L quarter turns only. When the needed moves need a different face up, the hand puts the cube on the table and regrasps (scripted). It re-observes and replans between turns.

## Key Results

**Layer turns** (3 rounds × 100 attempts per method, 50 U + 50 L, one checkpoint, seeds 0/1/2; success = angle error < 15° for 3 frames within 10 s):

| Method | U % | L % | All % | Timeout % | Drop % | Time (s) |
|---|---|---|---|---|---|---|
| ACT | 72.0 ± 8.7 | 83.3 ± 6.4 | 77.7 ± 6.5 | 22.3 ± 6.5 | 0.0 | 6.39 ± 0.62 |
| Diffusion Policy | 78.0 ± 11.1 | 79.3 ± 13.0 | 78.7 ± 6.7 | 20.3 ± 6.7 | 1.0 ± 0.0 | 6.06 ± 0.14 |
| Base Flow | 82.7 ± 13.0 | 76.7 ± 3.1 | 79.7 ± 8.0 | 19.7 ± 7.5 | 0.7 ± 0.6 | 5.67 ± 0.14 |
| + Local Geometry | 92.7 ± 5.8 | 92.7 ± 1.2 | 92.7 ± 2.3 | 7.0 ± 1.7 | 0.3 ± 0.6 | 5.24 ± 0.04 |
| **FINGR** | **99.3 ± 1.2** | **98.7 ± 1.2** | **99.0 ± 1.0** | **1.0 ± 1.0** | **0.0** | **5.25 ± 0.20** |

**Complete solves:** 10/10 scrambles, 136.63 ± 27.47 s (84.08–193.59 s), 12–26 planned quarter turns each, 181/185 planned turns succeed, 9 of 10 solves need one regrasp.

{{viz: viz/results.html height=490 caption="Layer-turn success vs baselines and ablation, per-solve time breakdown, and stage outcomes"}}

![Paper Fig. 4: real-world U and L turns](figs/fig4-real-turns.webp)

![Paper Fig. 6: a complete solve from scramble to solved](figs/fig6-full-solve.webp)

{{video: https://cdn.lyt0112.com/projects/fingr/videos/9864105a1703/real-setup.mp4 caption="Real setup (project page)"}}

{{video: https://cdn.lyt0112.com/projects/fingr/videos/77a970e36568/real-setup-random.mp4 caption="Real setup, randomized scramble (project page)"}}

## What matters: Ablations

| Step | All success | Timeouts (of 300) | Drops (of 300) |
|---|---|---|---|
| Base Flow | 79.7% | 59 | 2 |
| + finger-relative geometry | 92.7% (+13.0 pp) | 21 | 1 |
| + future tokens (FINGR) | 99.0% (+6.3 pp) | 3 | 0 |

- Almost all of the gain is **fewer timeouts**: the baselines rarely drop the cube; they stall mid-turn.
- Mean time per attempt barely moves once geometry is added (5.24 → 5.25 s).
- Variance shrinks too: Base Flow ranges 72–88% across seeds, FINGR 98–100%.

## Limitations (per the authors)

- One hand, one tagged 2×2×2 cube with marker-based reconstruction.
- Pickup and placement are planned/scripted, not learned.
- Only 10 complete solves; more scrambles and starting grasps are needed.

## Claude's Take

> [!claude] The headline 99% is a "no more stalling" result
> Baselines fail by timing out (59 of 300 for Base Flow), not by dropping the cube (2 of 300). FINGR's two additions cut timeouts to 3. So the contribution is mostly about finishing the turn once it has started: knowing where each fingertip is relative to the layer and how far the turn has left to go.

> [!claude] Geometry does most of the work
> Finger-relative points give +13.0 pp; future tokens add +6.3 pp on top. The geometry trick is cheap and general (any articulated object with tracked points), and it is the part I'd expect to transfer.

> [!claude] The future-token gain is partly confounded with data
> The future branch trains on all 36 sequences, including turns excluded from imitation; the Local Geometry ablation sees only the 435 imitation turns' frames. Part of the +6.3 pp may come from the extra (imperfect) data rather than from "predicting the future" per se. There is no ablation that adds the extra data without the future objective.

> [!claude] The full solve is a system, not a learned skill
> Layer turns are ~62% of summed solve time (849 of 1,366 s, Tables 3 and 6); the scripted regrasp takes 29.98 s on average. Markers, multi-view tracking, a U/L-only solver and table-assisted regrasp carry a lot. Compared with OpenAI's 2019 Rubik's cube work (3×3 cube, sim RL), this is a much smaller cube, but the learned skill comes purely from 435 real demos.

> [!claude] Small evaluation per method
> One checkpoint per method, three deployment seeds. Baseline per-seed spread is large (Diffusion Policy 73–86%, Base Flow 72–88%), so the gaps between ACT, DP and Base Flow (77.7 / 78.7 / 79.7) are not meaningful; only the jump to Local Geometry and FINGR is clearly outside the noise.

> [!question] Which Sharpa model?
> The paper says "22-joint Sharpa hand"; the HF dataset card calls it Sharpa Wave. Probably the same hand, not confirmed in the paper.

## Discussion Log

- **2026-12-10**: Added. Main points: gain = fewer timeouts; geometry > future tokens; future branch uses extra data (confound); full solve leans on scripted regrasp and markers.

## My Notes

## Related Work to Read

- OpenAI et al. 2019, *Solving Rubik's Cube with a Robot Hand* (arXiv 1910.07113): sim-RL Dactyl baseline for the whole problem; not in the library.
- Li et al. 2019 (arXiv 1907.11388), cited for Rubik's cube manipulation.
- FACT (Peng, Liang, Yan, Hansen, Wang, CoRL 2026, arXiv 2608.10232): same group, cited.

## TODO

- [ ] Read the OpenAI 2019 Rubik's cube paper and compare sensing and success protocol
- [ ] Check the FINGR code for whether future tokens are kept in memory at deployment exactly as described
