---
type: paper
title: "Scaffolding Dexterous Manipulation with Vision-Language Models"
short: VLM Scaffolding
authors: [Vincent de Bakker, Joey Hejna, Tyler Ga Wei Lum, Onur Celik, Aleksandar Taranovic, Denis Blessing, Gerhard Neumann, Jeannette Bohg, Dorsa Sadigh]
year: 2025
venue: NeurIPS
arxiv: https://arxiv.org/abs/2506.19212
website: https://sites.google.com/view/vlm-scaffolding/home
code: https://github.com/vdebakker/vlm-scaffolding
categories: [dexterous-manipulation, agentic-robotics]
keywords: [dexterous hand, VLM, residual RL, trajectory tracking, keypoint plans, PPO, sim-to-real, in-context learning, reward shaping, domain randomization]
tldr: Gemini 2.5 Flash Thinking points to task keypoints and writes a coarse 3D plan for them and the wrist; a residual PPO policy learns in sim to track it, rewarded only by keypoint distance and fingertip contact. No demos, no task rewards. 8 Allegro-hand sim tasks average 72% zero-shot, 81% few-shot (oracle plans 98%); 3 real tasks 65–90%.
status: to-read
tier: B
tier_why: "VLM keypoint plan + residual RL tracker; a division of labor, mostly power grasps"
idea: object-goal-dex-rl
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: play2perfect
    note: Same hardware stack (KUKA iiwa 14 + FoundationPose keypoints, sim-to-real RL); Play2Perfect eases exploration with a play prior, this paper with a VLM-drawn path
  - id: wm-craftnet
    note: Dexterous RL with a hand-designed task reward (in-hand rotation); the kind of per-task reward engineering this paper tries to remove
  - id: galbot-astra-policies
    note: The opposite split; a frontier VLM driving the hand directly fails on contact-rich control, while here the VLM only draws the path and RL handles contact
  - id: agentic-robotics-behind-schedule
    note: Names real-time control as an open problem for frontier VLMs emitting poses; this paper sidesteps it by planning once and tracking with a learned closed-loop policy
  - id: code-as-policies
    note: The trajectory prompt asks the VLM to "Use code to generate the output" with code execution on; waypoints are effectively code-generated
  - id: voxposer
    note: Also turns language into 3D spatial targets with a frozen LLM/VLM, but executes them open-loop with a planner instead of a trained residual policy
  - id: force-modulated-dexterity
    note: The demonstration route this paper avoids; FOMO-Dex improves hand teleoperation with force-aware compliance, and the authors list force/torque signals as future work for scaffolds
  - id: pld
    note: Same residual-RL pattern (a small learned correction on top of a fixed base), with a VLA instead of a VLM plan as the base
---

## Summary

### Problem

Dexterous RL usually needs a hand-crafted reward per task. Tracking-based RL avoids that by rewarding the policy for following a reference trajectory.

But reference trajectories normally come from human demonstrations, which are hard to collect for hands and must be re-collected when the scene changes.

### Core idea

The reference does not need to be precise, because RL refines it anyway. A coarse plan, a "scaffold", only has to be good enough to give a dense reward and point exploration the right way.

A VLM can produce such a plan from one image and an instruction, for any new scene, with no demonstrations.

### Contribution

- A two-level system: VLM keypoint plan on top, residual RL tracker below.
- A task-agnostic reward: keypoint tracking plus fingertip contact.
- 8 simulated Allegro-hand tasks and 3 real ones, with oracle, baseline and failure analyses.

![Paper Fig. 1: a VLM turns "Hammer once" and an image into keypoint and wrist plans; residual RL learns to track them](figs/fig1-overview.webp)

## Method

{{viz: viz/pipeline.html height=560 caption="Pipeline and reward explorer (drawn by Claude, clickable; the explorer tab is illustrative)"}}

![Paper Fig. 2: (a) training, VLM plans feed a residual PPO tracker; (b) inference, new plans for a frozen policy](figs/fig2-pipeline.webp)

### High level: the VLM plan

The VLM is Gemini 2.5 Flash Thinking. It is queried in three steps.

| Step | What happens |
|---|---|
| Keypoint detection | Names and points to task keypoints in the image, e.g. hammer handle and head |
| 2D → 3D lift | Back-projects the points with depth and camera parameters |
| Trajectory generation | Writes n = 20 waypoints for each keypoint and the wrist, as JSON |
| Interpolation | Linearly upsamples the waypoints to the full horizon T |

- The trajectory prompt gives initial positions in metres, the axis convention and a step list (approach, grasp, lift, place).
- It ends with "Use code to generate the output", and code execution is enabled (App. A.3, App. H).
- The plan only gives the wrist path, not finger joints.

### Few-shot feedback

Plans that the trained policy executed successfully are fed back as in-context examples. The few-shot variant uses three.

The main fix is the Fridge task, where zero-shot plans often flip the world axes.

### Low level: residual RL tracker

| Design choice | Setting |
|---|---|
| Action | Wrist target = plan wrist + clipped offset Δw; fingers absolute |
| Finger control | One open/close action for the whole hand; per-finger (4-D) only for scissors and pliers |
| Observation | Proprioception, fingertip poses, current keypoints, next 15 plan steps; no images, no contact forces |
| Reward | exp(−β · mean keypoint error) + exp(−1/(N_contact + ε)) |
| Termination | End episode when keypoint error > δ; δ anneals linearly from δ_init to δ_init/2 |
| Network / algorithm | 3×512 MLP, ELU; PPO with 2048 envs |
| Training plans | 100 initial states, each with a sampled VLM plan |

- The wrist is not rewarded for tracking. The plan's wrist path enters only through the residual action.
- δ_init ranges from 3 cm (Scissors) to 20 cm (Fridge) (Table 5).
- Training takes 1.5–6 hours per task (App. G).

### Real-world deployment

- Hardware: 16-DoF Allegro hand on a 7-DoF KUKA LBR iiwa 14, one ZED 1 stereo camera.
- The policy is trained in a digital twin. The table was tape-measured (about 5 minutes) and objects scanned with a LiDAR app (about 3 minutes each).
- Wrist residuals are turned into arm joint targets by damped least-squares IK (λ = 0.5).
- FoundationPose tracks the objects; keypoints are assumed fixed in the object frame.
- Changes for real: trajectories twice as long, action smoothing γ = 0.98, wrist kept above table height.

## Key Results

{{viz: viz/results.html height=520 caption="Results redrawn from the paper's numbers (Claude; hover rows, table view under each tab)"}}

### Simulation suite

Success %, mean of 3 seeds, 100 new initial states × 20 trials each (Paper Fig. 4).

| Task | Pre-recorded | IKER | Ours zero-shot | Ours few-shot | Oracle plans |
|---|---|---|---|---|---|
| Apple | 13 | 45 | 84 | 87 | 95 |
| Bottle | 25 | 63 | 88 | 86 | 96 |
| Drawer | 49 | 23 | 87 | 92 | 100 |
| Fridge | 5 | 19 | 12 | 64 | 100 |
| Sponge | 27 | 6 | 87 | 84 | 100 |
| Hammer | 7 | 53 | 67 | 75 | 96 |
| Scissors | 9 | 21 | 67 | 76 | 99 |
| Pliers | 20 | 29 | 80 | 86 | 99 |
| **Mean** | 19 | 32 | 72 | 81 | 98 |

- Few-shot beats zero-shot on 6 of 8 tasks; Bottle and Sponge drop slightly.
- Pre-recorded = reuse training plans at test time. Its failure shows plans must be regenerated per scene.
- IKER = a VLM writes reward-function parameters instead of a plan, with the same keypoints.

![Paper Fig. 4: simulation success rates for all methods](figs/fig4-sim-results.webp)

### Real robot

20 trials per task: 4 VLM plans, each run 5 times (App. C.3).

| Task | Success |
|---|---|
| Place Bottle onto Plate | 90% (18/20) |
| Slide Box to Bottle | 85% (17/20) |
| Hammer Three Times | 65% (13/20) |

![Paper Fig. 8: real-world rollouts with the planned paths](figs/fig8-real-world.webp)

### Baselines in the appendix

| Comparison (mean over 8 tasks) | Success |
|---|---|
| RL, simple reward (oracle keypoints) | 33% |
| RL, complex hand-crafted reward + success signal | 62% |
| Ours + keypoint oracle | 80% |
| Diffusion Policy, 10 / 20 / 50 demos | 44% / 60% / 85% |

- Source: Paper Fig. 9 (RL) and Fig. 10 (Diffusion Policy).
- The complex reward gets 0% on Fridge, Sponge and Hammer. The scaffold gets 26%, 96% and 81% there.
- Diffusion Policy demos are successful oracle-RL rollouts, so this is a best case for imitation.

## What Fails, and Where

### Failure decomposition (Fig. 6)

Over all sim rollouts of the 72% system:

| Source | Share of rollouts |
|---|---|
| Incomplete trajectory tracking | 26% |
| Incorrect keypoints | 5% |
| Fully tracked but still failed | 3% |

- Tracking is the biggest bottleneck. The authors cannot tell whether the plans were unrealistic or the policy was weak.
- Some partially tracked rollouts still succeed.

### Oracle swaps (Fig. 7 right)

| Task | Ours zero-shot | Traj. oracle | Keypoint oracle |
|---|---|---|---|
| Apple | 84 | 91 | 90 |
| Drawer | 87 | 99 | 82 |
| Sponge | 87 | 91 | 96 |
| Pliers | 80 | 90 | 85 |

- Drawer is limited by planning, Sponge by keypoints.

### Waypoints and noise

- 10 waypoints saturate 3 of 4 tasks; Hammer needs 20 because of repeated motion (Fig. 7 left).
- Only 3 or 5 waypoints hurt clearly.
- Gaussian noise on waypoints is also ablated (Fig. 11); the text gives no numbers.

### Open VLM (Table 6)

| Model | Drawer kp / traj | Hammer kp / traj | Pliers kp / traj |
|---|---|---|---|
| Molmo | 100 / 0 | 100 / 0 | 100 / 0 |
| Gemini 2.5 Flash Thinking | 100 / 87 | 87 / 67 | 90 / 80 |

- Molmo grounds keypoints fine but none of its 10 trajectories per task were executable.

## Limitations (per the authors)

- Rigid objects only; deformables would need non-rigid keypoint tracking.
- Orientation comes implicitly from three non-collinear keypoints, which is weak for small objects.
- The VLM plans without knowing what the low-level controller can do.
- VLM reasoning takes 1–2 minutes per plan.
- New tasks or object categories remain hard to generalize to.
- Sim-to-real is still hard for high-precision tasks.

## Claude's Take

> [!claude] The real result is Fig. 9, not Fig. 4
> Fig. 4's "near oracle" story compares against plans that are also scaffolds. The stronger evidence is the RL baseline.
>
> A hand-crafted reward with a success signal gets 0% on Fridge, Sponge and Hammer. The scaffold gets 26–96% there with a two-term reward. That supports the core claim that a coarse path mainly solves exploration.

> [!claude] "Dexterous" is mostly a power grasp on a VLM wrist path
> On 6 of 8 tasks the whole hand is one open/close action. Only scissors and pliers get one action per finger.
>
> So most tasks are a wrist trajectory plus grasp timing. There is no in-hand reorientation, unlike [[wm-craftnet]] or [[play2perfect]]. The framework may extend, but the paper does not test fine finger control.

> [!claude] Read the headline numbers carefully
> The text says few-shot averages 72%, but Fig. 4 shows 72% for zero-shot and 81% for few-shot.
>
> Diffusion Policy with 50 oracle demos averages 85%, above both. "Comparable" is fair for the demo-free claim, not for outperforming imitation.
>
> The real-robot rate uses only 4 distinct VLM plans per task. It measures repeatability more than plan diversity.

> [!claude] A useful division of labor for VLMs
> [[galbot-astra-policies]] shows a frontier VLM failing at contact-rich hand control when it drives the hand itself. Here the VLM never touches contact; it outputs 20 waypoints, partly by writing code.
>
> It also sidesteps the real-time-control gap that [[agentic-robotics-behind-schedule]] names as open: the VLM plans once (1–2 minutes), and a learned policy runs the loop.
>
> The plan is a [[code-as-policies]]-style output, consumed by an RL tracker rather than by motion primitives.

> [!claude] The cost hides in per-task training
> Each task gets its own policy, 100 sampled plans and 1.5–6 GPU-hours. Real deployment adds a digital twin with scanned objects.
>
> "No demonstrations" is true, but this is not zero-shot to new tasks. The authors list new tasks and categories as a limitation.

> [!question] Is Fig. 4's few-shot already the iterated version?
> Sec. 4.1 says few-shot uses three successful plans in context. The iterative-refinement paragraph then says success "improves to 81%" after iteration.
>
> 81% is also Fig. 4's few-shot mean. The paper does not make clear whether these are the same runs.

> [!question] Which system does the failure breakdown describe?
> Fig. 6 ends at 72% success, which matches the zero-shot mean. The paper does not say so explicitly.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- Chen et al., *Object-centric dexterous manipulation from human motion data* (CoRL 2024): the demo-tracking residual RL this paper replaces.
- Lum et al., *Crossing the human-robot embodiment gap with sim-to-real RL using one human demonstration* (2025): same group, one demo as the scaffold.
- Patel et al., *IKER: VLM-generated iterative keypoint rewards* (2025): the main baseline.
- Huang et al., *ReKep* (2024): VLM keypoint constraints, executed open-loop.

## TODO

- [ ] Check the code repo for β, ε and the plan noise used during training.
- [ ] Watch the real-world videos on the project page, especially hammer failures.
