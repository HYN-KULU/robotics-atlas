---
type: paper
title: "Dex4D: Task-Agnostic Point Track Policy for Zero-Shot Dexterous Manipulation"
short: Dex4D
authors: [Yuxuan Kuang, Sungjae Park, Katerina Fragkiadaki, Shubham Tulsiani]
year: 2026
venue: CoRL
arxiv: https://arxiv.org/abs/2602.15828
website: https://dex4d.github.io/
code: https://github.com/Dex4D
categories: [dexterous-manipulation, reinforcement-learning, world-action-model]
keywords: [dexterous hand, sim-to-real, goal-conditioned RL, point tracking, object-centric policy, video generation, teacher-student distillation, DAgger, zero-shot transfer, PPO]
tldr: "Trains one task-agnostic 'Anypose-to-Anypose' policy in Isaac Gym (3,200 UniDexGrasp objects, xArm6 + LEAP hand) that moves any rigid object to a target pose given as 3D point tracks, encoding each current point concatenated with its target point (Paired Point Encoding). At test time Wan2.6 generates a task video, which is lifted to object point tracks and followed closed-loop with CoTracker3. Zero-shot on real tasks it gets 45/80 vs 24/80 for the best baseline; decoupling the point sets instead drops simulated success from 0.60 to 0.20."
status: to-read
tier: B
tier_why: "Any-pose-to-any-pose policy conditioned on point tracks; same reduction"
idea: object-goal-dex-rl
added: 2026-12-10
reviewed: 2026-12-10
cover: figs/fig1-overview.webp
related:
  - id: simtoolreal
    note: Same "move the object to a goal pose" object-centric RL controller idea; Dex4D uses sparse point tracks (no mesh or grasp box) and 3,200 general objects instead of tool primitives
  - id: simduoreal
    note: Extends the SimToolReal goal-pose recipe to two hands; Dex4D is the single-hand, point-track, video-planned variant
  - id: galatea
    note: Also uses a video model as planner and a sim-trained dexterous tracker as executor; GALATEA tracks reconstructed hand–object trajectories, Dex4D only object point tracks
  - id: do-as-i-do
    note: Human or generated video → dexterous robot motion, but via hand-object reconstruction and retargeting rather than an object-only goal interface
  - id: scaffolding-dex
    note: VLM keypoint plans tracked by a residual RL policy; a language-model planner instead of a video planner over a similar object-centric interface
  - id: opendexgrasp
    note: "Complementary halves: OpenDexGrasp chooses a task-appropriate grasp, Dex4D handles task-agnostic post-grasp control"
---

## Summary

**Problem.** Dexterous generalist policies need data that is expensive to teleoperate, and simulating many task-specific environments with shaped rewards is also expensive.

**Core idea.** Don't learn tasks; learn one *task-agnostic* skill in simulation: **Anypose-to-Anypose (AP2AP)**, i.e. move any rigid object from any pose to any target pose. Get the task from a **video generation model**: generate a video of the task, lift it to 3D object point tracks, and feed those tracks as goals.

**Contributions.**

- AP2AP formulation, trained on 3,200 objects with no task rewards.
- **Paired Point Encoding**: each current object point is concatenated with its own target point (6-D) before a PointNet, keeping correspondence.
- A transformer student that also predicts next joint state (a small "dynamics action model").
- Real zero-shot deployment from generated videos: 45/80 vs 24/80 for the best baseline.

![Dex4D overview: video planner → object point tracks → task-agnostic sim-to-real policy; real task gallery](figs/fig1-overview.webp)
*Paper Fig. 1. Left: generated video + 4D reconstruction give object-centric point tracks. Right: the AP2AP policy, trained only in sim. Bottom: zero-shot real tasks.*

## Method

### Pipeline at deployment

| Step | Component | Output |
|---|---|---|
| 1 | Wan2.6 (first frame + Chinese prompt) | 5 s, 30 fps, 720p task video |
| 2 | SAM2 mask + CoTracker3 2D tracks | object 2D point tracks |
| 3 | Video Depth Anything (relative depth, calibrated to the first real depth frame) | 3D object point tracks = waypoint goals |
| 4 | CoTracker3 online + RealSense depth | current object 3D points |
| 5 | AP2AP student policy | 22-D action at each step; advance to the next waypoint when mean paired distance < threshold |

Relative depth calibrated once beats metric video depth: fewer floaters, smoother tracks (appendix Fig. 11).

### Training in simulation

![Teacher and student networks](figs/fig2-teacher-student.webp)
*Paper Fig. 2. (a) PPO teacher with privileged state and full paired points. (b) Transformer student on proprioception + masked paired points, trained with DAgger plus next-joint-state prediction.*

- **Robot**: xArm6 + 16-DoF LEAP hand. Action = 6 arm *delta* joints + 16 hand *absolute* joints.
- **Episodes**: lift to a first goal, then keep sampling nearby goals (≤10 cm, ≤0.5 rad).
- **Teacher**: PPO, 4,096 envs, 128 object points, point-distance rewards (not 6D pose error), 3-stage curriculum (bottles only for the first 25k steps, then all objects at 5 Hz). 2–3 days on one A6000.
- **Student**: 64 points, 4 self-attention layers, ~20 h of DAgger. Loss = L1 to teacher action + L1 on next joint angle/velocity.
- **Occlusion masking**: drop one half of the object (random plane through the centroid), then 90% of points above a random height. This stands in for single-view, finger-occluded real observations.

### Why paired points

![Paired vs decoupled vs MLP point encoding](figs/fig3-paired-points.webp)
*Paper Fig. 3. MLP encoding keeps correspondence but not permutation invariance; decoupled PointNets keep invariance but lose correspondence; paired points keep both.*

{{viz: viz/paired-points.html height=600 caption="Illustrative · not paper data: rotate a symmetric object's goal by 180° and a correspondence-free encoder thinks it is already there"}}

## Key Results

{{viz: viz/results.html height=520 caption="Simulation (Table 1), real robot (Table 3), ablations (Table 2) and the real-trial failure funnel (Fig. 5)"}}

**Simulation**, 6 unseen tasks × 100 trials, average SR / TP:

| Method | Closed loop | SR | TP |
|---|---|---|---|
| LVP | no | 0.143 | 0.373 |
| NovaFlow | no | 0.345 | 0.448 |
| NovaFlow-CL | yes | 0.437 | 0.608 |
| **Dex4D** | yes | **0.600** | **0.712** |

**Real robot**, 4 tasks × 20 trials, all objects unseen, no real demos:

| Method | LiftToy | Broccoli2Plate | Meat2Bowl | Pour | Total |
|---|---|---|---|---|---|
| LVP | 9 | 6 | 7 | 0 | 22/80 |
| NovaFlow-CL | 10 | 7 | 7 | 0 | 24/80 |
| π0.5-DROID* (gripper) | 5 | 6 | 9 | 0 | 20/80 |
| **Dex4D** | **14** | **10** | **13** | **8** | **45/80** |

- 45 vs 24 is the paper's "87.5% relative gain." Dex4D's overall Wilson 95% CI is [0.45, 0.67].
- **Pour** is where closed-loop point tracking pays off: with the hand occluding the cup, Kabsch pose fitting fails (0/20 for all baselines).
- Qualitative extras without numbers: in-hand reorientation and non-prehensile flicking emerge; the same training transfers to an XHand; 4 seeds train stably.

## What matters: Ablations

| Student variant | SR | TP |
|---|---|---|
| MLP point encoding | 0.057 | 0.172 |
| Decoupled point encoding | 0.203 | 0.363 |
| w/o self-attention | 0.490 | 0.675 |
| w/o dynamics modeling | 0.570 | 0.683 |
| **Dex4D** | **0.600** | **0.712** |

- **Correspondence is the design choice**: 0.20 → 0.60 SR from pairing alone.
- The dynamics head is worth only +0.03 SR, and self-attention +0.11.
- Point robustness (Fig. 4, plotted only): 48 or 32 points lose little vs 64; the policy still works with under 10 visible points.

## Limitations (per the authors)

- No human grasp priors; the LEAP hand is large and four-fingered, which limits functional behaviour.
- Single rigid objects only (no articulated or deformable).
- The loop is reactive to the object only: it doesn't see the target or obstacles. Replanning (regenerating the video) would fit the interface but isn't implemented.

## Claude's Take

> [!claude] The policy, not the planner, is the bottleneck
> The failure funnel (Fig. 5) has 35 failed real trials: 8 video hallucinations, 10 online-tracker losses, and **17 from the policy itself** (14 grasp + 3 execution). The paper stresses that video hallucination is the *only* planning failure, which is true, but the largest single loss is the learned grasp. That fits the LEAP-hand limitation the authors name.

> [!claude] The simulation table measures post-grasp control only
> All baselines are adapted to use *Dex4D's own grasp* first, and sim goals are hand-defined waypoints plus noise rather than generated videos. So Table 1 compares what happens after a shared grasp, on clean goals. That makes it a fair controller comparison, but not a test of the full video-to-action system. Hammer is a tie (0.28 vs 0.27).

> [!claude] π0.5-DROID is a context row, not a competitor
> It runs on a different robot (Franka + Robotiq gripper), with no task-specific data, zero-shot. Its 20/80 says "open-world VLAs don't solve these instructions either," not that the dexterous policy beats π0.5 on equal terms.

> [!claude] Where it sits next to SimToolReal and GALATEA
> Three variants of one idea are now in the library: a sim-trained, object-centric goal-reaching controller driven by a planner. [[simtoolreal]] tracks object poses from human video with a grasp box; [[galatea]] tracks full hand–object trajectories from generated video; Dex4D needs only sparse object point tracks, so no mesh, no hand reconstruction. The trade-off is that nothing in the goal says *how* to hold the object; [[opendexgrasp]] is the missing half.

## Discussion Log

- **2026-12-10**: Initial write-up. arXiv v1 is Feb 2026; v2 (Oct 2026) is the CoRL 2026 version used here.

## My Notes

## Related Work to Read

- NovaFlow (actionable flow from generated videos), the main baseline
- Large Video Planner (LVP)
- DyWA: the "decoupled point encoding" the paper contrasts with

## TODO

- [ ] Check whether the released code includes the AP2AP teacher curriculum and the point-masking scheme
