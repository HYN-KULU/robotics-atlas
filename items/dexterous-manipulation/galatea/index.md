---
type: paper
title: "Grounding Generated Video Plans in Simulation Towards Versatile Dexterous Controllers"
short: GALATEA
authors: [Tianyue Wu, Boyuan An, Shuqi Zhao, Heyu Guo, Wanli Xing, Yi Ma, Kaifeng Zhang, Ruihai Wu, Masayoshi Tomizuka]
year: 2026
venue: CoRL 2026 Scaling H2R Workshop
arxiv: https://arxiv.org/abs/2609.10050
website: https://boyuan-an.github.io/GALATEA/
code: https://github.com/boyuan-an/GALATEA
categories: [dexterous-manipulation, world-action-model, reinforcement-learning]
keywords: [dexterous hand, video generation, human video, hand-object reconstruction, trajectory tracking, motion retargeting, SAPG, asymmetric actor-critic, teacher-student distillation, DAgger, sim-to-real]
tldr: Uses Seedance 2.0, prompted with a real first frame and an instruction, to generate hand–object videos, reconstructs them into metric MANO + 6-DoF object trajectories (83% of 2,500 clips usable), and trains SAPG tracking experts in Isaac Gym for a Franka FR3 + 22-DoF Sharpa Wave hand, distilled into one controller. On a 10-object benchmark the experts reach 77.4% mean success and beat ManipTrans on every object; at deployment the video model is the planner, and the tracker succeeds on 27/40 real trials from unseen video plans.
status: to-read
tier: A
tier_why: "Representative: generated video → metric hand–object trajectories → RL tracking; the yield (83% usable) is the result"
idea: video-to-dex
added: 2026-12-10
reviewed: 2026-12-10
cover: figs/fig1-overview.webp
related:
  - id: dex-x
    note: Closest sibling (cited as [36], shared Sharpa authors, same FR3 + Sharpa Wave setup). Both reconstruct HOI from video and train RL trackers in sim; DEX-X uses real human videos and adds simulated touch, GALATEA generates its videos and scales to many objects and trajectories with one tracker
  - id: simtoolreal
    note: Same "train a general tracker in sim, prompt it with motion from video" pattern on a Sharpa hand, also with SAPG. SimToolReal tracks object pose only on procedural tools; GALATEA tracks hand + object references reconstructed from generated videos
  - id: simduoreal
    note: Also distills several sim RL experts (DAgger) into one object-trajectory-prompted dexterous policy, bimanual and goal-conditioned instead of reference tracking
  - id: scaffolding-dex
    note: Another "something else plans, RL in sim tracks" recipe for dexterous hands. There a VLM writes keypoint plans; here a video model generates the whole hand–object motion
  - id: string
    note: Also turns a visual demonstration into dexterous robot motion via simulation, but with a coding agent and its own simulator rather than a trained tracker
  - id: harnesseval-w
    note: Seedance 2.0, GALATEA's video planner, tops HarnessEval-W's world-model benchmark (75.5 overall)
  - id: do-as-i-do
    note: Reconstruction and tracking baseline here, and the source of the 100DOH audit (2,000 → 187 → 83) GALATEA cites to motivate generated video. Do as I Do retargets each real-video reference by sampling in sim; GALATEA trains one RL tracker
---

## Summary

**Problem.** Simulation-based HOI tracking can turn a kinematic hand–object reference into physically feasible robot control. What it lacks is *references*: motion capture is small, and in-the-wild human video is mostly unusable (a DO AS I DO audit found 4.2% reconstructable).

**Core idea.** Let a video generation model propose the references. During training, generated videos supply many diverse motions for one multi-object, multi-trajectory tracker. At deployment, the same video model is the *planner*: generate a video from the current scene, reconstruct it, track it.

**What they build (GALATEA).**

| Stage | Key pieces |
|---|---|
| Generate | Seedance 2.0, conditioned on a real first-frame image + instruction; 3 types: grasp-and-move, push-and-pull, pose-adjust |
| Reconstruct | Stereo-anchored MoGe-2 depth → SAM2 / FoundationPose / WiLoR / HOI-DETR → joint hand–object optimization |
| Ground | 5× augmentation, SAPG RL tracking experts on FR3 + Sharpa Wave in Isaac Gym |
| Deploy | BC + DAgger distillation into one controller; video model plans each new task |

**Headline numbers.**

| Result | Value |
|---|---|
| Generated clips → usable references | 2,500 → 83% (≈2,000) |
| Trajectories grounded by sim experts | > 1,500 |
| Experts, 10-object benchmark (mean / median) | 77.4% / 81.0% |
| Two-stage variant vs ManipTrans | +13.2 pts average, better on every object |
| Real robot, unseen video plans | 27/40 |

![GALATEA real-world executions of generated references](figs/fig1-overview.webp)
*Paper Fig. 1. One tracking controller executing grasp-and-move, push-and-pull and pose-adjust references on a Franka FR3 + Sharpa Wave hand.*

{{video: https://boyuan-an.github.io/GALATEA/videos/pipeline-showcase/mouse/pipeline-hq.mp4 caption="Pipeline showcase: generated video → reconstruction → sim tracking → real execution (project page)"}}

{{video: https://www.youtube.com/watch?v=PQu57V2XnlM caption="Full project video (YouTube)"}}

## Method

{{viz: viz/pipeline.html height=580 caption="GALATEA pipeline (click a stage) and the data funnel vs DO AS I DO's in-the-wild audit (drawn by Claude)"}}

![GALATEA overview](figs/fig2-method.webp)
*Paper Fig. 2. Training (solid) and inference (dashed) share the generate → reconstruct path; RL grounding happens only in training.*

### 1. Generate videos from real first frames

- Seedance 2.0 (proprietary) gave far more plausible manipulation than open-source models in their tests.
- They condition on a **real** RGB image, not a sim render: rendered images led to physically inconsistent interactions.
- A stereo camera records first-frame depth, which becomes the metric anchor.

### 2. Reconstruct metric hand–object trajectories

![HOI reconstruction pipeline](figs/fig3-reconstruction.webp)
*Paper Fig. 3. First-frame depth fixes metric scale; masks, hand and object estimates and contact intervals feed the joint optimization.*

- **Depth.** MoGe-2 per frame, then a trimmed least-squares scale/offset fit on static-background pixels against the stereo depth.
- **Initial estimates.** SAM2 masks, FoundationPose object pose, WiLoR MANO hand, HOI-DETR contact frames.
- **Joint optimization** of per-frame rigid corrections, six loss terms:

| Loss | What it does |
|---|---|
| $\mathcal{L}_{FP}$ | Keep object reprojection close to FoundationPose (high weight) |
| $\mathcal{L}_{kp}$ | Keep MANO joints on WiLoR 2-D keypoints |
| $\mathcal{L}_{sil}^{O}, \mathcal{L}_{sil}^{H}$ | Match rendered silhouettes to masks, ignoring pixels occluded by the other part |
| $\mathcal{L}_{con}$ | Pull contact hand segments onto the object surface (only in contact frames) |
| $\mathcal{L}_{temp}$ | Penalize velocity and acceleration |

### 3. Ground the references with RL in simulation

- **Augmentation.** 5 variants per trajectory: perturb the approach (fading out at contact) and the post-contact motion (shared by hand and object, so the grasp is kept), 30% of the source range. IK + slow-down screens infeasible ones.
- **Observation.** Noisy object pose, wrist/fingertip state, current tracking errors, reference fingertip–surface distances, BPS shape code. No velocities, forces or mass. Critic gets clean privileged state.
- **Action.** 29-D (7 arm joint deltas, 22 absolute hand targets), EMA-smoothed, 30 Hz PD.
- **Reward.** Hand + object tracking, plus contact shaping (fingertip-near, multi-contact), a lift bonus and effort/smoothness penalties. Two gates: object tracking only after contact; hand tracking switched off when the reference lifts but the object doesn't.
- **Optimizer.** SAPG (several PPO agents with different exploration, one aggregated update) + domain randomization.
- **Initialization.** Wrist from the reference, but all 22 fingers start open: retargeted finger poses can start inside the object and blow up the physics.

### 4. Distill and deploy

- ≤ 2 experts per object category, each ~40 source trajectories (~200 after augmentation).
- Experts → one policy by behaviour cloning, then DAgger.
- On the robot: RealSense D455 + FoundationPose for the object, forward kinematics for the hand. A separate D435 only takes the conditioning picture.

## Key Results

{{viz: viz/results.html height=500 caption="Simulation, tracking-error, reconstruction and real-robot results, five tabs (drawn by Claude)"}}

### Reconstruction (Paper Table I)

40 RGB-D clips each from H2O and HO-Cap, which have 3-D ground truth. Lower is better.

| Method | H2O ADD-S (cm) | H2O MRRPE (mm) | H2O CDev (mm) | HO-Cap ADD-S | HO-Cap MRRPE | HO-Cap CDev | Avg. rank (H2O / HO-Cap) |
|---|---|---|---|---|---|---|---|
| **Ours** | **4.82** | 84.82 | 91.29 | **3.88** | 54.87 | 41.36 | **1.67 / 1.67** |
| w/o depth align. | 5.14 | 86.97 | **85.97** | 6.01 | 57.04 | **39.34** | 2.33 / 2.67 |
| w/o joint opt. | 5.10 | 127.56 | 143.54 | 4.02 | 102.08 | 112.43 | 3.67 / 4.33 |
| VideoManip | 11.62 | 166.20 | 184.89 | 5.09 | 84.75 | 100.59 | 6.00 / 4.00 |
| EgoInfinity | 5.47 | 102.96 | 149.00 | 7.73 | 81.52 | 118.32 | 4.33 / 5.00 |
| DO AS I DO | 5.52 | **71.83** | 95.88 | 14.50 | **46.53** | 78.96 | 3.00 / 3.33 |

- Runtime per clip (RTX 5880): Ours 12.3 / 6.7 min, DO AS I DO 114.9 / 112.4 min.
- On generated videos (no ground truth), 4 reviewers ranked 120 clips blind: Ours mean rank **1.17**, VideoManip 2.16, DO AS I DO 2.88, EgoInfinity 3.47. Ours was first in 417 of 480 judgments.

### Simulation tracking (Paper Fig. 5, Fig. 6)

![Success rate statistics](figs/fig5-success.webp)
*Paper Fig. 5. Success rate per method; black dots = 42 training objects, coloured = 10 benchmark objects, diamonds = 5 novel objects.*

| Setting | Mean | Median |
|---|---|---|
| Experts, 42 training objects | 78.6% | 80.5% |
| Experts, 10-object benchmark | 77.4% | 81.0% |
| Distilled policy (drop vs experts) | −4.2 | −6.0 |
| Distilled, 300 unseen trajectories | 66.6% | 68.8% |
| Distilled, 5 novel objects | 54.2% | 52.2% |

Per-object, on the 8 benchmark objects printed in Fig. 6, Ours beats ManipTrans, ReGrind and DO AS I DO on all 8. The widest gap is Soap Bottle: 85.6 vs 60.0 / 9.7 / 10.2.

### Tracking error (Paper Table II)

| Method | Obj. pos. (mm) | Obj. rot. (°) | Hand (mm) |
|---|---|---|---|
| **Ours** | **10.2** | 17.4 | **36.2** |
| PPO | 11.6 | 26.4 | 39.3 |
| w/o lift reward | 11.4 | **13.3** | 39.1 |
| Two-stage | 23.6 | 25.8 | 42.6 |
| ManipTrans | 25.8 | 23.6 | 39.7 |
| ReGrind | 17.7 | 14.0 | 76.8 |
| DO AS I DO (floating) | 35.3 | 7.1 | 36.9 |

DO AS I DO's rotation error is not comparable: it cannot plan many pose-adjust trajectories, and those are excluded.

### Real world (Paper Table III)

![Real-world executions](figs/fig7-real-world.webp)
*Paper Fig. 7. Generated human references (left of each pair) and robot executions. All shown references are unseen during training.*

| Task | Type | Success |
|---|---|---|
| Jar neck | Pose-adjust | 6/10 |
| Jar top | Grasp-and-move | 6/10 |
| Mug rim | Push-and-pull | 7/10 |
| Mug handle | Push-and-pull | 8/10 |
| **Overall** | | **27/40** |

The video plan decides the grasp: the jar-neck plan uses a small power grasp that leaves the opening free, the jar-top plan a multi-finger pinch. The authors use this to argue for keeping hand motion in the reference rather than object-only references.

{{video: https://boyuan-an.github.io/GALATEA/videos/highlights/mouse-real-world-sync.mp4 caption="Generated video and real execution, synchronized (project page)"}}

## What matters: RL ablations

On the 10-object benchmark (Fig. 5 text):

| Change | Objects where success drops |
|---|---|
| SAPG → PPO | 10/10 |
| Remove lift reward | 7/10 |
| Two-stage training (hand-only imitation, then residual; ManipTrans-like) | 10/10 |

- Two-stage sometimes learns faster early, but the authors think noisy hand–object relations from stage one trap later exploration.
- ManipTrans was designed for clean mocap data, which they suggest explains its drop here.
- Reconstruction ablations (Table I): without depth alignment, HO-Cap ADD-S goes 3.88 → 6.01 cm; without joint optimization, H2O MRRPE goes 84.8 → 127.6 mm.

## Limitations (per the authors)

- Some generated motions are plausible for a human but hard for the robot hand, e.g. lifting large objects with palm friction far from force closure.
- Flat or thin objects grasped near the table fail for all methods.
- Contact transitions are sensitive to the sim-to-real gap; the controller has basic retry behaviour but often fails once it leaves the reference.
- No systematic in-hand manipulation: it shows up only incidentally in generated videos, and reconstruction noise hides fine finger–object motion.

## Claude's Take

> [!claude] The real result is the yield, not the tracker
> 83% of generated clips reconstruct, against 4.2% for in-the-wild video in DO AS I DO's audit. The reason is control over the input: a fixed camera, a real first frame with stereo depth, a known object mesh, and an instruction picking one of three motion types. The paper itself says the criteria differ, so read this as "generation removes most of the filtering work", not as a measured 20× gain.

> [!claude] "Generated" still needs a lot of real-world scaffolding
> Each clip needs a real scene photo, stereo depth and a metric object mesh, and the object must also exist in simulation. So the diversity comes from motions on objects you already have, not from new objects. Novel objects drop to 54.2% in sim.

> [!claude] The "+25 points over baselines" headline mixes things
> The abstract's "over 25 percentage points higher" compares full GALATEA against re-implemented baselines on its own noisy generated references. The cleaner comparison in the text is two-stage vs ManipTrans (+13.2), which isolates the reward and optimizer. ManipTrans and ReGrind were also built for per-reference or clean-mocap settings and were adapted here.

> [!claude] Real-world evidence is thin
> 40 trials on two objects (a jar and a mug), four tasks, no hardware baseline. Every task's plan comes from the video model, so 27/40 measures the whole stack (generation + reconstruction + tracking) without saying which stage failed.

> [!claude] Close to DEX-X, but the two papers answer different questions
> [[dex-x]] keeps real human videos and adds simulated touch. GALATEA drops real human video and scales the number of references. Both use a Franka FR3 + Sharpa Wave hand, reconstruct HOI and train RL trackers in sim. Together they suggest a single tracker could take both kinds of reference.

> [!question] How is "pass the reconstruction quality check" defined?
> The 83% yield depends on it, but the paper does not state the criteria.

> [!question] Distilled-policy numbers on the training set
> Only the drop is reported (−4.2 mean, −6.0 median). It is not clear whether "unseen trajectories" (66.6%) uses the same distilled policy and the same success thresholds as the expert numbers.

## Discussion Log

## My Notes

## Related Work to Read

- **ManipTrans** (Li et al., 2025): two-stage hand imitation + residual policy; the main RL baseline.
- [[do-as-i-do]] (Paliwal et al.): per-reference MPPI retargeting and the in-the-wild video audit. Now in the library.
- **ReGrind** (Feng et al.): minimalist retargeting-guided RL recipe for dexterous manipulation.
- **SAPG** (Singla et al., 2024): the split-and-aggregate policy-gradient optimizer.
- **LUCID** (Gupta, Shi, Yuan): embodiment-agnostic intent models from human video, cited as a video-imitation planner.

## TODO

- [ ] Watch the project-page rollout gallery for failure cases of the four real tasks
- [ ] Check whether the code release includes the reconstruction pipeline and the 2,000 references
