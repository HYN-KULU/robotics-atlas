---
type: paper
title: "SimToolReal: An Object-Centric Policy for Zero-Shot Dexterous Tool Manipulation"
short: SimToolReal
authors: [Kushal Kedia, Tyler Ga Wei Lum, Jeannette Bohg, C. Karen Liu]
year: 2026
venue: RSS 2026
arxiv: https://arxiv.org/abs/2602.16863
website: https://simtoolreal.github.io/
code: https://github.com/tylerlum/simtoolreal
video: https://www.youtube.com/watch?v=N0SO7YFG5eU
categories: [dexterous-manipulation]
keywords: [dexterous hand, tool use, sim-to-real, goal-conditioned RL, procedural generation, in-hand rotation, human video, SAPG, asymmetric actor-critic, benchmark]
tldr: One LSTM RL policy is trained in IsaacGym to move procedurally generated handle-plus-head primitives to random goal poses, seeing only the object pose and a grasp box. At test time it follows tool poses tracked from one human RGB-D video, with no per-tool or per-task training. On 24 real tasks (120 rollouts, 22-DoF Sharpa hand on a KUKA arm) Task Progress ranges from 37.9% to 100% per task, and on a brush task it beats a fixed-grasp baseline 98.0 vs 61.0 (no rotation) and 82.7 vs 10.8 (90° rotation).
status: to-read
tier: A
tier_why: "Representative: reduce tool use to 'move the object to a goal pose', train one RL policy, follow poses tracked from a human video"
idea: object-goal-dex-rl
added: 2026-12-09
reviewed:
cover: figs/fig1-teaser.webp
related:
  - id: play2perfect
    note: Same four authors and the same recipe (random 6D goal poses, SAPG, keypoint reward, FoundationPose). Play2Perfect fine-tunes that play prior per assembly task; SimToolReal uses it zero-shot for tool use
  - id: scaffolding-dex
    note: Also task-agnostic RL tracking of a goal trajectory on a KUKA iiwa 14 (with Lum, Bohg). There a VLM writes the plan and a residual policy is trained per task; here a human video gives the poses and one policy serves all tasks
  - id: grasps-to-dexterity
    note: Opposite route to dexterous tool use. G2D pretrains on simulated grasps, then imitates 100 demos per task; SimToolReal uses no demos and no per-task training, but only tracks a rigid tool's pose
  - id: force-modulated-dexterity
    note: Same 22-DoF Sharpa hand on a 7-DoF arm, used for force-controlled tool use (screwdriving, cutting) from teleop demos; SimToolReal names high-force interaction as a limitation
  - id: wm-craftnet
    note: Also sim-to-real RL on a 22-DoF Sharpa hand with an asymmetric critic. WM-Craftnet solves in-hand rotation only, with touch and depth; SimToolReal grasps, rotates and uses tools from pose alone
---

## Summary

**Problem.** Dexterous tool use needs three skills in a row: grasp a tool lying flat, rotate it in the hand into a working pose, then use it without losing the grasp. Teleop data for this is hard to collect. Sim-to-real RL usually needs a new object model and a new reward for every task.

**Core idea.** Treat any tool task as *moving the tool through a sequence of goal poses*. Then one goal-reaching policy can serve every task:

- **Train** one policy in simulation to move random primitive "tools" to random goal poses.
- **Deploy** it on real tools, feeding it the pose trajectory of the same tool in one human video.

**What the policy sees about the object.** Only its 6D pose and a coarse **grasp bounding box** (the handle). No images, no mesh. This is what lets it skip the visual sim-to-real gap.

**Contributions.**

1. SimToolReal: one RL policy for many tools and tasks, no per-task reward or training.
2. A perception pipeline (SAM 2, SAM 3D, FoundationPose) that recovers pose and grasp box for a new tool.
3. **DexToolBench**: 24 real tool tasks, 12 tools, 6 categories, each with a human RGB-D video and a sim twin.

![Paper Fig. 1: one policy, zero-shot on novel tools (top); grasp → in-hand rotation → tool use (bottom)](figs/fig1-teaser.webp)

*Paper Fig. 1.*

## Method

{{viz: viz/pipeline.html height=590 caption="Pipeline from the paper, click each box for details (drawn by Claude)"}}

![Paper Fig. 2: training on primitives with random goals (top); zero-shot inference following goal poses from a human video (bottom)](figs/fig2-overview.webp)

*Paper Fig. 2.*

### Training in simulation

| Design choice | What they do |
|---|---|
| Objects | Procedural handle + head, each a box or capsule; head denser than handle (Appendix B) |
| Task | Grasp from the table, then reach a chain of random goals; each new goal ≤0.1 m and ≤90° from the last |
| Reward | Grasp shaping, then progress-only goal reward (best distance so far) plus a success bonus of 1000 |
| Distance | Max over 4 keypoints spread 14 × 3 × 3 cm, so the long axis dominates |
| Policy | LSTM[1024] + MLP; outputs 29 joint targets at 60 Hz (7 arm deltas, 22 hand absolutes) |
| RL | SAPG (population-based PPO variant), asymmetric critic with privileged state, 24,576 envs |
| Sim-to-real | Pose noise and delay, action and observation delay, random object pushes, matched joint gains |

**Why an LSTM.** The policy is never told the tool's mass or full shape. It has to infer them from how the object moves when pushed.

**Why only progress is rewarded.** The goal term pays only when the distance beats the best so far. Hovering near the goal earns nothing.

### Deployment on a real tool

1. Record one human using the tool (RGB-D, ZED 1).
2. **SAM 2 + SAM 3D** → metric mesh. Real depth replaces predicted depth for scale.
3. User clicks handle vs head → **grasp box** on the handle, +x toward the head.
4. **FoundationPose** tracks the tool through the video → goal poses, downsampled 30 → 3 Hz, trimmed to start at lift-off.
5. On the robot, FoundationPose tracks the tool live at 30 Hz. The policy chases the current goal and advances only when it gets within ε.

![Paper Fig. 3: human-video processing (left) and inference-time pipeline (right)](figs/fig3-deployment.webp)

*Paper Fig. 3.*

{{video: https://simtoolreal.github.io/static/videos/Train_in_Sim_1080p_compressed.mp4 caption="Project page: training environment; green mesh is the current goal pose"}}

## Key Results

**Metric.** Task Progress = % of the demonstrated goal poses reached, within ε = 2 cm, closed loop. It measures pose tracking, not whether the nail was hit or the floor swept.

**Hardware.** 22-DoF Sharpa five-fingered hand on a 7-DoF KUKA iiwa 14.

{{viz: viz/results.html height=690 caption="Real-world results: 24 tasks with every rollout, baselines, failure causes (redrawn by Claude from Table II, Fig. 5 and Sec. IV-A)"}}

### Zero-shot on 24 real tasks (Table II)

| Category | Needs in-hand rotation? | Per-task Task Progress |
|---|---|---|
| Eraser | No | 100 / 100 / 100 / 100 |
| Hammer | Yes, 90° | 77.5 – 100 |
| Marker | No, but thin | 66.2 – 90.6 |
| Spatula | Yes, up to 180° flip | 46.1 – 95.5 |
| Brush | Yes, 90° | 51.1 – 100 |
| Screwdriver | Yes, plus 360° spin | 37.9 – 75.6 |

What drives difficulty, per the authors:

- **Thin tools** are harder: spoon spatula (~3 cm thick) beats flat spatula (~1 cm).
- **Heavy tools** are harder: 36 g claw hammer beats 331 g mallet.
- **Head geometry** matters: each brush is easier in the sweep direction that suits its head.

### Against baselines (one task, real)

Red brush, sweep forward, 5 rollouts per cell (Fig. 5):

| Method | #1: no rotation needed | #2: 90° rotation needed |
|---|---|---|
| **SimToolReal** | **98.0** | **82.7** |
| Fixed Grasp | 61.0 | 10.8 |
| Kinematic Retargeting | 8.1 | 0 |

- **Fixed Grasp**: SimToolReal grasps and lifts, then the hand is frozen and the arm is planned with collision-free trajectory optimization (PyRoki). In #2 the arm alone cannot rotate the brush without hitting the table.
- **Kinematic Retargeting**: HaMeR hand poses + ICP + IK. It copies human motion with no notion of contact, so it cannot hold the brush.

![Paper Fig. 5: baselines on two variations of the brush sweep](figs/fig5-baselines.webp)

*Paper Fig. 5.*

### Against per-task specialists (simulation)

Six specialists, one per category, each trained on one tool (Obj A) and one trajectory (Traj A) with the same architecture and reward (Fig. 6, Appendix J).

| Test setting | Specialist | SimToolReal |
|---|---|---|
| Obj A / Traj A (specialist's own task) | ≈ 100 | ≈ 98 |
| Obj A / new Traj B | ≈ 10 | ≈ 92 |
| new Obj B / Traj A | ≈ 3 | ≈ 94 |

*Values read off the Fig. 6 bar chart by eye; approximate. 10 rollouts per specialist per setting.*

The specialist tracks only the first few lift goals on a new trajectory. Even a sibling tool (red → blue brush) breaks it.

## What matters: training signal and RL choices

**The proxy objective predicts the real one (Fig. 7).** Across checkpoints, reward on random primitives and Task Progress on unseen DexToolBench tools (in sim) rise together. This is the paper's core bet: random goal reaching on primitives covers the skills tool use needs.

**Both RL tricks are needed (Fig. 8, 5 seeds).**

| Variant | Training reward |
|---|---|
| SAPG + asymmetric critic (full) | Keeps rising, highest |
| PPO + asymmetric critic | Stays far lower |
| SAPG + symmetric critic | Stays far lower |

The authors' reading: PPO's exploration saturates with this many parallel envs, and the critic needs privileged state because the actor's view is so partial.

**Failure causes on real rollouts (Sec. IV-A).**

| Cause | Share of failures |
|---|---|
| Pose tracking lost | 43.7% |
| Object dropped (mostly heavy tools) | 34.5% |
| In-hand rotation incomplete (mostly thin tools) | 18.2% |
| Grasp failed | 3.6% |

When it drops a tool that stays in view, the policy tries to re-grasp it.

{{video: https://simtoolreal.github.io/static/videos/Failures_1080p_compressed.mp4 caption="Project page: failure cases"}}

## Limitations (per the authors)

- Tracks goal poses but does **not guarantee task success**, especially for high-force interaction.
- Pose goals are **environment-blind**: collisions are possible in clutter.
- Assumes **rigid tools**; pose cannot describe scissors.
- The goal sequence is **fixed**, never replanned.
- Perception: FoundationPose loses small, symmetric or low-contrast tools under hand occlusion.

## Claude's Take

> [!claude] "+37%" is one task, and it is the gentlest gap
> The only number pair I can find that gives 37 is 98.0 − 61.0: SimToolReal vs Fixed Grasp on the *easy* brush variation. The other gaps on the same task are larger (71.9 vs Fixed Grasp, 82.7–89.9 vs retargeting). So the headline is conservative, but it rests on **one task × 5 rollouts** per method. It is not an average over DexToolBench.

> [!claude] Task Progress is pose tracking, and roll is loosely checked
> The metric counts waypoints reached within 2 cm in keypoint distance, not hammers that hit nails.
>
> With keypoints spread 14 cm along the tool and 3 cm across, a 2 cm threshold tolerates roughly 56° of roll about the long axis but only about 16° of pitch or yaw (computed below).
>
> The screwdriver "spin 360°" tasks are mostly roll, so 3 Hz waypoints there are checked loosely.

{{viz: viz/tolerance.html height=570 caption="Illustrative · not paper data: rotation error allowed by the 1 cm and 2 cm keypoint tolerances (computed by Claude from Appendix A)"}}

> [!claude] The real contribution is the reduction, not the RL
> The training stack is [[play2perfect]]'s play stage, almost piece for piece: random goals, keypoint reward, SAPG, delta-arm and absolute-hand actions with EMA.
>
> What is new is *what plays the goal source at test time*. A human video replaces CAD waypoints, and a 3-number grasp box replaces object identity. That is why no per-tool training is needed.

> [!claude] The specialist comparison flatters generalists by design
> Specialists see one object and one trajectory, so near-zero scores on new ones are expected. It shows that diversity is necessary. It does not show the generalist is as good as a specialist tuned to a hard task: on their own tasks the two tie near 100% in sim. Also, this comparison is simulation only.

> [!claude] The bottleneck is now perception
> Tracking loss causes more failures (43.7%) than drops or incomplete rotations. The grasp box and pose interface is cheap to estimate, but it is only as good as a single third-person FoundationPose track under hand occlusion. Multi-view or tactile state seems the obvious next lever, and the authors name extra views as future work.

> [!question] Training tolerance 1 cm vs evaluation 2 cm
> Table I lists success tolerance ε = 1 cm, but Task Progress uses ε = 2 cm (Sec. IV). Does the real robot also advance goals at 2 cm? A looser real-world threshold would raise Task Progress and make the pipeline easier than training.

> [!question] Retargeting on Variation #1
> The text says Kinematic Retargeting "fails to grasp the brush in both variations", yet Fig. 5 reports 8.1% on Variation #1 with the caption "Fails to maintain contact with brush". Presumably it touched a few early waypoints, but the paper does not say.

> [!question] Failure denominators and compute
> The failure shares (43.7 / 34.5 / 18.2 / 3.6%) are given without a failure count. Wall-clock training time and GPU type are also not stated; Fig. 7's x-axis runs to roughly 120B env steps.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **Same group**: [[play2perfect]] (play prior → assembly); "Crossing the Human-Robot Embodiment Gap with Sim-to-Real RL using One Human Demonstration" (Lum et al. 2025, ref. [46]): per-demo RL that SimToolReal replaces with one zero-shot policy
- **Training stack**: DexPBT (the Kuka Allegro reorientation env they build on); SAPG (Singla et al., ICML 2024)
- **Grasp-only abstraction**: DexFunc (Agarwal et al., ref. [1]) and RMA, cited as the spirit of the minimal object input
- **Perception**: FoundationPose; SAM 3D

## TODO

- [ ] Try the browser MuJoCo demo on the project page (https://simtoolreal.github.io/demo.html)
- [ ] Check in the code whether real-robot goal advancement uses ε = 1 cm or 2 cm
