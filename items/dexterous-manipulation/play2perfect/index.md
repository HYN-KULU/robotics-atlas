---
title: "Play2Perfect: What Matters in Dexterous Play Pretraining for Precise Assembly?"
short: Play2Perfect
authors: [Tyler Ga Wei Lum, Kushal Kedia, C. Karen Liu, Jeannette Bohg]
year: 2026
venue: CoRL (Best Paper Finalist)
arxiv: https://arxiv.org/abs/2606.26428
website: https://play2perfect.github.io/
code: https://github.com/kushal2000/play2perfect
type: paper
categories: [dexterous-manipulation, reinforcement-learning]
keywords: [dexterous hand, RL pretraining, play data, precise assembly, tight insertion, sim-to-real, sparse reward, SAPG]
tldr: A multi-fingered hand first "plays" in simulation, moving 1000 objects to random 6D goal poses to learn a general in-hand manipulation prior, then is finetuned to precise assembly with sparse rewards only. This is 33x more sample-efficient than training from scratch (even with dense rewards) and reaches 60% zero-shot success on real 0.5 mm-clearance insertion.
status: read
tier: A
tier_why: "Goal-pose 'play' as a pretraining prior, then sparse-reward finetuning for precision"
idea: object-goal-dex-rl
added: 2026-12-05
reviewed: 2026-12-05
cover: https://play2perfect.github.io/static/images/interactive-preview.png
related: []
---

## Summary

**Contact-rich precise assembly is hard to learn from scratch with RL**: rewards are sparse, success depends on fine in-hand adjustment with multiple fingers, and the task is sensitive to disturbances. Play2Perfect's answer is to first do **task-agnostic play pretraining** (moving diverse objects in the air to diverse 6D goal poses), yielding a prior that can grasp, reorient in hand, and reach goals, and then "polish" it into a specific assembly task with RL using **only sparse rewards**.

The "What Matters" in the title is the main contribution: the paper systematically ablates four design axes of play pretraining (object diversity, training objective, trajectory diversity, goal precision) to answer "what kind of play transfers to precise assembly".

## Method: Two-Stage Pipeline

Click the boxes in the figure to see each component's details and how it fares in the ablations.

{{viz: viz/pipeline.html height=560 caption="Two-stage pipeline (drawn by Claude, clickable)"}}

Key design choices:

- **Unified goal interface**: the observation contains only "current keypoints + goal keypoints". In play, goals are randomly sampled 6D poses; in finetuning, they are replaced by waypoints derived from CAD disassembly, with no change to the policy network. This is what lets the prior transfer directly.
- **Assembly-by-disassembly**: disassembling the assembled CAD model in reverse automatically yields waypoints such as pre-insertion poses and a screwing offset every 90°, replacing hand-designed multi-stage dense rewards.
- **Sparse finetuning reward**: only a smoothness term and a waypoint bonus. Shaping rewards like grasping and lifting are removed, since the prior already knows how to do that.

Original pipeline video:

{{video: https://play2perfect.github.io/static/videos/pipeline.mp4 caption="Project page: two-stage pipeline"}}

## Key Results

{{viz: viz/results.html height=520 caption="Key results (redrawn by Claude from the paper's numbers, hoverable, with table view)"}}

| Metric | Play2Perfect | Baseline |
|---|---|---|
| Training time to high success on fixtured insertion | ~2–5 h | From scratch + dense reward >100 h (**33×**); from scratch + sparse reward: no progress in 24 h |
| Success under 10 N external force disturbances | Still >75% at the largest disturbance | From scratch (dense reward) ~20%, 0 under larger disturbances |
| Real Tight-Insertion 0.5 mm | 6/10 | Play-only 0/10 |
| Real Assemble-Beam end-to-end | 12/20 | — |
| Real Screw-Leg end-to-end | 5/10 | — |
| Everyday insertion in sim (iPhone plug / YCB fork) | 90% / 90% | finetune 8.4 h / 2.8 h |

Original Fig. 4 (project page version):

![Success rate vs. training time on four assembly tasks](https://play2perfect.github.io/static/videos/2a.png)

## What Matters: Four Ablations

| Axis | What was tried | Finding |
|---|---|---|
| Object diversity | 10 / 100 / **1000** objects | More is better, monotonically |
| Training objective | Translation only / rotation only / **full 6D pose** | Translation-only fails to learn orientation control; rotation-only is ~10 points below 6D |
| Trajectory diversity | Fixed 10 / fixed 100 / **online random** | 10 and 100 are similar; online random learns fastest and plateaus highest |
| Goal precision | 10 cm / 5 cm / **1 cm** | 10 cm does not transfer; 5 cm plateaus at ~60% |

The authors' through-line: **pretraining must force the fingers to do in-hand manipulation**, rather than grasping the object and just moving the arm. Translation-only goals, loose tolerances, and too few trajectories all permit the "fixed grasp + move the arm" shortcut, so they transfer poorly.

The illustrative animation below shows the effect of tolerance and goal source intuitively (not paper data):

{{viz: viz/goal-chain.html height=640 caption="Illustration: goal chains, goal tolerance, and trajectory coverage (drawn by Claude)"}}

Original Fig. 6 (project page version):

![Ablations over four pretraining design axes](https://play2perfect.github.io/static/videos/pretraining_ablations.svg)

## Limitations (per the authors)

- Each skill has a short horizon: step ordering, part selection, and goals are all given externally.
- A separate policy is finetuned per task (or task family). A unified policy in the appendix performs comparably, but it is not the main result.
- The policy **cannot see the fixture or surrounding geometry**; it relies only on object and goal poses. The authors list visual or tactile input as future work.
- Relies on FoundationPose tracking, which fails under occlusion or fast motion.
- The real fixture is taped down and has some compliance that is not modeled in simulation.

## Claude's Take

> [!claude] Read the denominator of "33×" carefully
> The 33× is relative to from-scratch training **on fixtured insertion** **with a dense multi-stage reward** (>100 h). That comparison is fair in itself, since the authors did design rewards for the baseline. But it excludes the cost of play pretraining: 24,576 environments × 7 days. A more accurate framing: *a one-time pretraining cost amortized over roughly 1 day of finetuning per new assembly task*. With only one task, the total cost is actually higher.

> [!claude] The real contribution is "what kind of play helps"
> Using play pretraining to speed up RL is not new (Learning Latent Plans from Play, MimicPlay, etc.). This paper's value is decomposing the **design space** of dexterous play into four axes with clear conclusions. The most memorable one is "goal tolerance 1 cm vs 5 cm": the precision demanded during pretraining directly sets the ceiling on downstream precision.

> [!claude] Where does the precision come from?
> 0.5 mm-clearance insertion is achieved by repeated closed-loop micro-adjustments (see the slow-motion and recovery videos on the project page), not by a single precise alignment. The policy cannot see the hole and only knows the goal pose, so all perceived "error" comes from object pose estimation and CAD waypoints. This means the system's precision ceiling is set by **pose tracking accuracy**, which the 4 tracking-loss failures in the failure analysis also confirm.

> [!claude] The sim-to-real details are worth borrowing
> SDF meshes are used only in contact-critical regions, balancing accuracy and parallel throughput. Domain randomization includes random external forces and torques, which is likely the direct cause of the strong disturbance robustness. Also, delta actions for the arm, absolute actions for the hand, plus EMA smoothing is a combination worth trying in my own system.

## Discussion Log

<!-- After each discussion with Claude, append conclusions here with the date -->

- **2026-12-05**: First write-up.

## My Notes

## Related Work to Read

- **Play learning**: Learning Latent Plans from Play; MimicPlay; Dex4D; SimToolReal
- **Dexterous RL and sim-to-real**: DextrAH-G; DeXtreme; Visual Dexterity; DexterityGen; Emergent Dexterity via Diverse Resets
- **Assembly**: IndustReal; AutoMate; Fabrica; FurnitureBench; FMB; JUICER
- **Algorithms**: SAPG

## TODO
