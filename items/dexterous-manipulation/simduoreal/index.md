---
type: paper
title: "SimDuoReal: Object-Centric Bimanual Policy for Emergent Dexterity"
short: SimDuoReal
authors: [Qiyang Yan, Yulin Liu, Akash Sharma, Haozhi Qi, Guanya Shi, C. Karen Liu]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.10410
website: https://simduoreal.github.io/
code:
categories: [dexterous-manipulation, reinforcement-learning]
keywords: [dexterous hand, bimanual manipulation, object-centric policy, handover, goal-conditioned RL, sim-to-real, teacher-student distillation, DAgger, asymmetric actor-critic, tool use]
tldr: Extends SimToolReal's "move the object to a goal pose" recipe to two Franka + 22-DoF Sharpa hands. Three RL experts (left, right, handover) share one object-centric reward and differ only in where goals are sampled, so grasping, in-hand adjustment and handover emerge; they are refined on each other's end states and distilled (DAgger + RL) into one policy prompted by object trajectories from VR or human video. On hardware, 61/80 (76.3%) over four tasks with unseen objects; sim barcode scanning 85.0% vs 60.4% without the handover expert.
status: to-read
tier: B
tier_why: "SimToolReal extended to two hands with handover"
idea: object-goal-dex-rl
added: 2026-12-10
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: simtoolreal
    note: Direct predecessor (shared senior author C. Karen Liu, same 22-DoF Sharpa hand). SimDuoReal reuses its primitive objects, progress-only keypoint reward, curriculum and domain randomization, and extends one arm to two arms with handover
  - id: play2perfect
    note: Same "random goal poses on primitive objects" play recipe, single hand; Play2Perfect fine-tunes the prior per assembly task, SimDuoReal composes experts into one zero-shot policy
  - id: anchorq
    note: Also Amazon FAR (Akash Sharma is on both). AnchorQ steers a frozen VLA with RL; SimDuoReal is pure sim RL with no VLA
  - id: scaffolding-dex
    note: Also follows an object/keypoint trajectory with a sim-trained RL policy, but the plan comes from a VLM and the policy is trained per task, single hand
  - id: grasps-to-dexterity
    note: Opposite route to dexterous tool use — pretrain on simulated grasps, then imitate per-task demos; SimDuoReal uses no robot demos
  - id: dex-x
    note: Also sim RL on a Franka + Sharpa Wave hand from human video, but DEX-X tracks the human hand motion per task and adds touch; SimDuoReal only tracks object poses and has no touch
  - id: force-modulated-dexterity
    note: Same Sharpa hand family on a 7-DoF arm, learned from teleop demos with force control; SimDuoReal names force- and timing-dependent behaviors as its main gap
  - id: string
    note: Also two dexterous hands driven by a target object motion taken from one human demo, but planned by a coding agent in its own simulator rather than an RL policy
---

## Summary

**Problem.** Two dexterous arm-hands must decide *which hand* acts and *when the object changes hands*. RL systems usually encode this with task-specific rewards or staged sub-goals; imitation systems with per-task demos. Either way a new behavior means new engineering.

**Core idea.** Keep [[simtoolreal]]'s object-centric interface: the task is only "move this object through these 6-DoF poses". Then shape *which bimanual behaviors are needed* by the **training environment**, not the reward:

- goals that stay inside one arm's reach → that arm must grasp and reorient;
- goals that move into the other arm's reach, with "done" requiring the receiver to touch the handle **and** the giver to let go → handover is the only way to finish.

**Contributions.**

1. Three experts with one shared reward and observation; only goal sampling, initialization and termination differ.
2. Pre-grasp pushing, in-hand adjustment, regrasping and handover emerge. Before a handover the giver learns a *transfer grasp* that exposes the region the receiver needs.
3. One distilled policy, prompted with object motion from VR or human video, runs four real tasks on unseen objects with no task-specific training.

![Paper Fig. 1: one policy, four real tasks; colored markers show the emergent behaviors along each rollout](figs/fig1-overview.webp)

*Paper Fig. 1.*

{{video: https://simduoreal.github.io/assets/barcode/brush.mp4 caption="Project page: barcode scanning with a brush (VR object goals)"}}

## Method

{{viz: viz/pipeline.html height=600 caption="Pipeline and behavior × task map, click each stage for details (drawn by Claude from Sec. III, Table I and Fig. 5)"}}

![Paper Fig. 2: (A) goal-driven experts, (B) transition-aware distillation, (C) deployment from VR or human video](figs/fig2-method.webp)

*Paper Fig. 2.*

### Three experts, one reward

| Expert | Action | Episode start | Goals |
|---|---|---|---|
| πL / πR | 29-D (one arm + hand) | Object on the table | Inside that arm's workspace, then random translations/rotations within it |
| πH | 58-D (both) | One hand already holds it | Shift from giver's workspace into receiver's, excluding the overlap |

**Observation.** Proprioception, current and goal object pose, and hand–object displacement features from GraspXL: each hand keypoint's offset to the nearest point on a *target* region S⁺ (handle) and an *avoidance* region S⁻ (head). The bimanual expert and the student add inter-hand keypoint offsets.

**Reward.** Same for all three:

- pose progress: max distance over object keypoints, paid only when it beats the best so far (as in SimToolReal);
- target-contact progress for the hand that should hold it;
- separation for the actor that should let go (the table, or the giver), plus a one-off transfer bonus when roles switch;
- success bonus, joint-velocity penalty, and a factor that scales reward down when the arms get close.

**RL.** EPO with an asymmetric critic (privileged sim state), two-part primitive objects with random geometry and inertia, SimToolReal's tolerance curriculum and domain randomization.

{{video: https://simduoreal.github.io/assets/experts/handover.mp4 caption="Project page: the cross-workspace (handover) expert in simulation"}}

### Refine the hand-offs, then distill

- **Transition-aware refinement.** Chaining experts with a workspace rule leaves the next expert starting from hand configurations it never saw. End states at switches go into a pool, and each expert is re-trained from its predecessors' end states with its original reward.
- **Distillation.** One student πU, two objects in every scene. Scene mix 0.4 cross-workspace expert scenes / 0.4 end-to-end pick → transfer → place / 0.2 concurrent two-arm. A rule routes each state to the right teacher (training only). Loss = DAgger + policy gradient on the same reward.

### Deployment

- Goals from a **Meta Quest 3** (virtual object copies streamed at 60 Hz) or from **human RGB-D video** (FoundationPose → waypoints).
- Two Franka Research 3 arms, two 22-DoF Sharpa Wave hands, policy at 60 Hz.
- Perception: three ZED cameras, FoundationPose + Cutie per view, fused with fixed-lag smoothing on an SE(3) pose graph. Meshes from AR Code (iPhone) or SAM3D; SAM 2 splits handle and head.

## Key Results

{{viz: viz/results.html height=420 caption="Real-robot results, simulation ablations, and expert vs end-to-end training (redrawn by Claude from Tables I–II and Fig. 6)"}}

### Real robot (Table I)

20 trials per task, unseen objects at random poses, one policy.

| Task | Handover | Two objects | Precision | Success |
|---|---|---|---|---|
| Barcode scanning | ✓ | | ✓ | 15/20 |
| Peg insertion | ✓ | ✓ | ✓ | 15/20 |
| Cleaning | ✓ | ✓ | | 16/20 |
| Cooking | | ✓ | | 15/20 |
| **Average** | | | | **76.25%** (61/80) |

No baseline was run on hardware.

![Paper Fig. 5: emergent handover with in-hand adjustment, pre-grasp pushing, in-hand reorientation](figs/fig5-emergent.webp)

*Paper Fig. 5.*

{{video: https://simduoreal.github.io/assets/dexterity/handover-adjustment.mp4 caption="Project page: giver reorients the brush before, during and after the handover"}}

{{video: https://simduoreal.github.io/assets/dexterity/pregrasp-manipulation.mp4 caption="Project page: pre-grasp reorientation from an ungraspable pose"}}

### Simulation ablations (Table II)

Barcode scanning, 3,072 envs, unseen primitive objects, 7 waypoints each.

| Variant | SR % | Prog. % | Time (s) |
|---|---|---|---|
| Teachers, no handover expert (put down + regrasp) | 60.4 | 79.6 | 9.2 ± 4.9 |
| Teachers, + handover expert, no refinement | 79.4 | 88.1 | 9.1 ± 4.4 |
| Teachers, refined | 84.3 | 89.8 | 8.7 ± 4.0 |
| Student, no expert scenes | 68.3 | 84.8 | 8.8 ± 4.4 |
| Student, no RL loss | 81.6 | 89.5 | 9.0 ± 4.2 |
| **SimDuoReal student** | **85.0** | **90.8** | **8.6 ± 3.9** |

What each step buys:

- **Handover expert: +19.0** (60.4 → 79.4). Without it, failures are mostly timeouts and drops during put-down and regrasp.
- **Refinement: +4.9** (→ 84.3), and 0.4 s faster.
- **RL in distillation: +3.4** over DAgger alone (81.6 → 85.0), slightly above the teachers.
- **Dropping expert scenes costs 16.7**: composition scenes alone don't keep handover alive.

### Experts vs end-to-end (Fig. 6)

One RL policy trained from scratch on all three regimes, same budget and 3 seeds, plateaus at episode reward **369**; the cross-workspace expert reaches **2665**.

![Paper Fig. 6: expert training vs end-to-end training reward curves](figs/fig6-expert-vs-e2e.webp)

*Paper Fig. 6.*

## Limitations (per the authors)

- Needs accurate object meshes and multi-view pose tracking.
- A 6-DoF pose goal can't express force- or timing-dependent behavior.
- Goal trajectories come from outside (VR operator or video); the system doesn't generate them.

## Claude's Take

> [!claude] "Emergent" means emergent from the environment design, not from nothing
> No behavior has its own reward, but the handover is engineered in two places:
>
> - πH's episodes **start with the object already grasped**, and its goals are sampled outside the giver's reach;
> - the success test **requires receiver contact and giver release**.
>
> That makes handover the *only* way to score. The honest claim is "specify the environment, not the motion", and the 2665 vs 369 gap (Fig. 6) shows that without this split, joint RL doesn't find it.

> [!claude] The real numbers have no baseline, and the humans are in the loop
> The 76.3% is with an operator moving virtual objects in VR at 60 Hz. The operator can slow down, wait, or re-pose a goal when the hands struggle. Neither the success protocol nor how often goals were corrected is reported.
>
> All comparisons (handover expert, refinement, RL loss) are in **simulation** on one task, with linearly interpolated rule-based trajectories. The human-video interface is described but not evaluated with numbers.

> [!claude] The contribution is the composition recipe; single-arm skill is SimToolReal's
> Reward terms, keypoint distance, primitive objects, curriculum and randomization are taken from [[simtoolreal]]. What is new and measurable:
>
> - **contact roles** (S⁺/S⁻, giver/receiver) that make "pass it over" expressible as an object goal;
> - **refining each expert on its predecessor's end states** (+4.9);
> - **DAgger + RL**, which lets the student slightly beat its teachers (85.0 vs 84.3).
>
> Of these, the handover expert itself is by far the largest effect.

> [!claude] Small margins at the top of Table II
> Student vs refined teacher is 85.0 vs 84.3, and full vs no-RL-loss is 85.0 vs 81.6. With 3,072 envs the sampling error is small, but only one seed per row is shown, so seed variance is unknown.

> [!question] Which venue gave the oral?
> The poster is marked "Oral", but the arXiv v1 and the (anonymous) project page name no venue. Fill in `venue:` once known.

> [!question] Does the human-video interface work on hardware?
> Sec. III-D describes FoundationPose waypoints from human demos, and the project page says "VR or human video", but every reported real trial uses VR goals. No success count is given for video-prompted runs.

## Discussion Log

- **2026-12-10**: Initial write-up.

## My Notes

## Related Work to Read

- **Sequential Dexterity** (Chen, Wang, Fei-Fei, Liu, CoRL 2023): chaining dexterous policies with terminal-state fixes, the precursor of the transition-aware refinement.
- **Twisting Lids Off with Two Hands** (Lin, Yin, Qi, Abbeel, Malik, CoRL 2024): bimanual dexterous RL with task-specific rewards, the contrast case.
- **GraspXL** (ECCV 2024): source of the hand–object displacement features.
- **EPO: Evolutionary Policy Optimization** (Wang et al., 2025): the RL algorithm used for the experts.
- **Object-Centric Dexterous Manipulation from Human Motion Data** (Chen, Wang, Yang, Liu, 2024).

## TODO

- [ ] Find which venue gave the oral and update the venue field
- [ ] Watch the regrasp-recovery clips on the project page and check how often handovers fail
