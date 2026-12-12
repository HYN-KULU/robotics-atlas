---
type: paper
title: "3D-ViTac: Learning Fine-Grained Manipulation with Visuo-Tactile Sensing"
short: 3D-ViTac
authors: [Binghao Huang, Yixuan Wang, Xinyi Yang, Yiyue Luo, Yunzhu Li]
year: 2024
venue: CoRL
arxiv: https://arxiv.org/abs/2410.24091
website: https://binghao-huang.github.io/3D-ViTac/
code: https://github.com/binghao-huang/3d-vitac-training-code
categories: [force-tactile, dexterous-manipulation]
keywords: [tactile sensing, visuotactile, point cloud, diffusion policy, bimanual manipulation, imitation learning, contact-rich manipulation, multimodal fusion, teleoperation]
tldr: Puts cheap (~$20) 16×16 piezoresistive pads on soft bimanual grippers and turns each sensing unit into a 3D point (via forward kinematics) in the camera point cloud, fed to a PointNet++ Diffusion Policy. On four long-horizon real tasks it reaches 0.80–0.90 whole-task success vs 0.45–0.65 vision-only; continuity matters more than resolution.
status: to-read
tier: B
tier_why: "Touch as points in the scene point cloud; know the representation"
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: forcevla
    note: Same fusion lesson with a wrist wrench instead of touch. Naive extra inputs can hurt (a separate tactile-image branch drops Hex Key 0.65 → 0.50 here; π0-fast + force drops 31 → 14.2 there)
  - id: t-rex
    note: Touch in a much bigger system. T-Rex gives a dexterous-hand VLA fingertip force and deformation via a dedicated tactile expert; 3D-ViTac is a small from-scratch Diffusion Policy with touch as points
  - id: omnivta
    note: Later visuo-tactile work that scales data (21,879 trajectories) and predicts future touch with a world model; 3D-ViTac only reacts to current touch
  - id: omnitactune
    note: Adds touch to a frozen visual policy with real-world RL rather than training a visuo-tactile policy from demos; both target insertion-style tasks
  - id: foar
    note: Also a point-cloud imitation policy plus a contact signal, but with a wrist F/T sensor and a contact-gated force branch instead of touch points in the cloud
  - id: rdp
    note: Slow-fast visuo-tactile Diffusion Policy that reads touch or force at 24 Hz; its ablation keeps only normal force (as in 3D-ViTac) and drops 0.95 → 0.48 on Peeling
  - id: mate
    note: Uses a point-cloud vision policy too, but composes a separate faster force policy instead of fusing contact into one observation
---

## Summary

**Problem.** Vision-only bimanual policies fail when objects are fragile or hidden in the hand. Tactile sensors that could help are often bulky (optical), expensive, or too sparse.

**Idea.** Build cheap, thin, dense tactile pads. Then treat each sensing unit as a **3D point** in the robot frame and merge it with the camera point cloud, so the policy sees *where* the contact is relative to objects.

**Contributions.**

| | What |
|---|---|
| Sensor | Flexible 16×16 piezoresistive pad, 3 mm² per unit, <1 mm thick, ~$20 per pad + readout board (without Arduino) |
| Gripper | Soft 3D-printed TPU fin gripper with a pad on each finger; 4 pads = 1,024 units bimanually |
| Representation | Visual points ∪ tactile points in one 3D space, with a one-hot modality flag |
| Policy | PointNet++ encoder + Diffusion Policy, trained by teleop imitation |

**Headline.** Whole-task success 0.80–0.90 on four long-horizon bimanual tasks, vs 0.45–0.65 for the best vision-only baseline (20 episodes each).

![Paper Fig. 1: tactile pads on both grippers produce 3D tactile points; the four tasks show fragile grasping, grasping under occlusion, in-hand adjustment and bimanual cooperation](figs/fig1-overview.webp)

## Method

{{viz: viz/pipeline.html height=660 caption="Pipeline stages (click), plus a rotatable toy scene showing how touch becomes points and what each tactile resolution looks like, next to the paper's Fig. 6 scores (drawn by Claude)"}}

### The sensor

- **Layers:** a Velostat piezoresistive film between two sets of orthogonal conductive threads, sealed in polyimide film with 3M 468MP adhesive (STAG-glove style).
- **Readout:** Arduino Nano + custom board (45.5 × 48.4 mm), up to ~32.2 FPS.
- **Signal:** **normal pressure** per unit. Saturation starts above ~9 N; roughly log-linear from 1 to 9 N (App. A.2).

![Paper Fig. 2: bimanual setup with on-screen tactile feedback, sensor layers and gripper integration, force–reading curves and pad consistency](figs/fig2-sensor.webp)

### The representation

| Points | How they are made | Count |
|---|---|---|
| Visual | Merge 3 RealSense views → crop to workspace → farthest point sampling → base frame | $N_{vis}$ = 512 |
| Tactile | Forward kinematics places each sensing unit; its reading is the feature | 256 × $N_{finger}$ (512 single-arm, 1,024 bimanual) |

Each point has 4 channels (xyz + reading; visual points get an empty 4th channel) and a one-hot "visual / tactile" flag.

### The policy

- PointNet++ with three set-abstraction layers, then Diffusion Policy (DDPM).
- Outputs a sequence of **robot joint states**.
- ALOHA-style leader–follower teleop; data logged at 10 Hz; 2,000 training epochs.
- Operators see live tactile heatmaps on a screen while teleoperating.

![Paper Fig. 3: visual and tactile data processed into one 3D visuo-tactile cloud, encoded by PointNet++ and decoded by Diffusion Policy](figs/fig3-policy.webp)

## Key Results

{{viz: viz/results.html height=590 caption="Main comparison per stage, camera ablation, tactile resolution and single-arm tasks (paper Tables 1–3, Fig. 6; hover, with table views)"}}

### Main comparison (Table 1, whole-task success)

| Task (demos) | Needs | Ours | PC + tactile image | PC only | RGB + tactile image | RGB only |
|---|---|---|---|---|---|---|
| Egg Steaming (30) | force | **0.85** | 0.70 | 0.55 | 0.70 | 0.50 |
| Fruit Preparation (30) | force | **0.80** | 0.65 | 0.45 | 0.70 | 0.45 |
| Hex Key Collection (30) | in-hand state | **0.90** | 0.50 | 0.65 | 0.60 | 0.45 |
| Sandwich Serving (50) | in-hand state | **0.85** | 0.65 | 0.65 | 0.75 | 0.60 |

**Where touch helps** (§5.3):

- **Force:** grasping eggs firmly enough, and grapes gently enough.
- **Occlusion:** knowing the hex key or spoon pose inside the hand.
- **Stage transitions:** retrying a grasp until contact is felt, instead of moving on empty-handed.

### Fewer cameras (Table 2, whole-task)

| Setting | Egg Steaming | Hex Key |
|---|---|---|
| 3 cameras + touch (ours) | **0.85** | **0.90** |
| 1 camera + touch | 0.80 | 0.70 |
| 3 cameras, no touch | 0.55 | 0.65 |
| 1 camera, no touch | 0.50 | 0.30 |
| Touch only | 0.10 | 0.15 |

One camera plus touch beats three cameras without it. Touch alone is not enough.

## What matters: Tactile signal type (Fig. 6)

![Paper Fig. 6: success per stage for no touch, continuous 4×4 / 8×8 / 16×16 and binary 16×16 tactile signals](figs/fig6-tactile-resolution.webp)

| Tactile signal | Egg whole task | Hex Key whole task |
|---|---|---|
| Continuous 16×16 | **0.85** | **0.90** |
| Continuous 8×8 | **0.85** | 0.85 |
| Continuous 4×4 | 0.75 | 0.75 |
| Binary 16×16 | 0.60 | 0.75 |
| No touch | 0.55 | 0.65 |

- **Continuity beats resolution.** Binary 16×16 is no better than continuous 4×4.
- 8×8 is within one episode of 16×16.

### Other results (appendix)

- **Single arm (Table 3):** peg insertion 0.85 vs 0.30 (RGB only) and 0.65 (PC only).
- **Sensor swap:** a new set of pads keeps 1.00 on light-bulb rotation and relocation; moving the pads slightly gives 0.95 / 0.90.
- **Pose from touch alone (App. A.2.2):** a particle filter tracks a known object's 6-DoF pose from tactile points, once both grippers touch it. Qualitative only.
- **Teleop with tactile feedback (Fig. 5):** 10 new users, 5 with and 5 without on-screen touch. Those with feedback finished tasks faster; the paper gives no numbers in the text.

## Limitations (per the authors)

- Collecting real multimodal data is expensive.
- There is no simulator for the sensor, so no domain randomization or data scaling in sim.

## Claude's Take

> [!claude] The idea that lasts is "touch as points in the scene"
> Forward kinematics puts each reading exactly where the contact is, in the same frame as the object points. So the policy sees directly where along the key or spoon it is being held. On in-hand tasks a separate tactile-image CNN branch did not help: it scored *below* point-cloud-only on Hex Key (0.50 vs 0.65) and tied on Sandwich (0.65).

> [!claude] Fusion design matters more than adding the sensor
> This is the same pattern as [[forcevla]] (π0-fast + naive force 31 → 14.2) and [[t-rex]] (π0.5 + tactile 17 → 6). New contact signals help only when they are put into a space the policy already understands.

> [!claude] Continuous pressure is the useful part, not 256 taxels
> 8×8 equals 16×16 on Egg Steaming and is 0.05 behind on Hex Key, which is one episode. Binary 16×16 is clearly worse. That points toward cheaper, coarser, *analog* pads.
>
> The sensor measures only normal pressure; [[rdp]]'s ablation keeps only the normal component (as in 3D-ViTac) and drops from 0.95 to 0.48 on Peeling. So shear may matter for slip-heavy tasks.

> [!claude] Read small gaps with care
> Every number is out of 20 episodes, so 0.05 is one rollout. There is one run per setting and no error bars. Robust: ours vs vision-only (+0.25 to +0.35) and one camera + touch vs no touch. Not robust: 16×16 vs 8×8, or ordering among the tactile-image baselines.

> [!question] Where are the tactile points on a soft, bending finger?
> Tactile point positions come from forward kinematics of the joint states, but the TPU fin gripper deforms around objects. Does FK use a rigid, undeformed pad model? If so, the 3D position of the contact is approximate exactly when contact happens.

> [!question] Policy rate and tactile-image baselines
> Data is logged at 10 Hz, but the paper doesn't state the policy's inference or action-execution rate. It also doesn't say how the four pads are arranged into the "tactile image" for the CNN baselines.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- FlexiTac (arXiv 2604.28156, per the project page): the sensor's successor, 2 mm grid, 32×12, ~$2.5 per sensor piece.
- VT-Refine (CoRL 2025) and Touch in the Wild (NeurIPS 2025): follow-ups linked on the project page.
- Robot Synesthesia (Yuan et al., 2023): earlier visuo-tactile point cloud with binary touch.

## TODO

- [ ] Check in the training code how tactile point positions are computed on the soft fins
- [ ] Watch the sensor fabrication tutorial (youtube.com/watch?v=8eTpFYgae64) to judge the real build cost and time
