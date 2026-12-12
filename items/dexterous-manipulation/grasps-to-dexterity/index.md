---
type: paper
title: "From Grasps to Dexterity: Large-Scale Grasp Pretraining for Dexterous Manipulation"
short: G2D
authors: [Ying Yuan, Xinyu Liu, Sriram Krishna, David Held]
year: 2026
venue: CoRL 2026
arxiv: https://arxiv.org/abs/2606.30749
website: https://yingyuan0414.github.io/grasp2dexterity/
code: https://github.com/xinyu1Liu/G2D-Policy
categories: [dexterous-manipulation]
keywords: [dexterous hand, grasp pretraining, tool use, articulated objects, hierarchical imitation learning, diffusion policy, point cloud, cross-embodiment, MimicGen, benchmark]
tldr: Turns 9.5M static Dexonomy grasps into 355k simulated approach–grasp–lift trajectories (G2D-Pretrain) and uses them to pretrain the low-level diffusion controller of a hierarchical policy whose high level predicts 16 hand keypoints as sub-goals. On the new six-task DexCraft articulated tool-use benchmark it averages 64.6% with 100 demos (hierarchy from scratch 58.0%, DP3 19.1%), and on three real tasks it reaches 40.7% full-task success vs 25.9% (scratch) and 7.4% (DP3).
status: to-read
tier: B
tier_why: "Static grasps → trajectories for hierarchical pretraining; most gain is the hierarchy"
idea: object-goal-dex-rl
added: 2026-12-09
reviewed:
cover: figs/fig1-teaser.webp
related:
  - id: play2perfect
    note: Closest recipe in the library; both pretrain a goal-conditioned low-level dexterous controller on task-agnostic data and finetune per task, but Play2Perfect uses RL play with object-pose goals, G2D uses BC on synthetic grasps with hand-keypoint goals
  - id: force-modulated-dexterity
    note: Same first author; that paper improves the quality of real contact-rich teleop demos, this one adds large-scale synthetic grasp data to cut how many demos are needed
  - id: wm-craftnet
    note: Both pretrain a reusable dexterous prior in simulation (WM-Craftnet a world model for in-hand rotation with PPO, G2D a BC controller for tool use)
---

## Summary

### The question

Large dexterous grasp datasets (DexGraspNet, Dexonomy, GraspXL, Dex1B) are mostly used for grasp generation or pick-and-place. This paper asks whether they can also help with **functional, articulated tool use**: grab a spray bottle, bring it to a pose, then squeeze the trigger.

### The recipe

1. **G2D-Pretrain.** Convert Dexonomy's static grasp annotations into 355k full trajectories (approach → grasp → squeeze → lift) on a floating Shadow hand in ManiSkill3.
2. **Hierarchical policy.** A high-level PointNet++ predicts the next sub-goal as **16 hand keypoints**; a low-level goal-conditioned DP3 variant outputs action chunks.
3. **Pretrain then finetune.** Only the low-level controller is pretrained on G2D-Pretrain, then finetuned on 20–100 task demos.

### Contributions

- **DexCraft**: six articulated tool-use tasks in ManiSkill3 (XArm6 + 16-DoF LEAP hand).
- **G2D-Pretrain**: 355,677 trajectories across 31 grasp types.
- The hierarchical pipeline with a 16-keypoint hand sub-goal.
- Real-world: +33.3 points full-task success over DP3 on three tasks.

![DexCraft and real-world tasks](figs/fig1-teaser.webp)
*Paper Fig. 1: left, DexCraft simulation tasks (green mesh = object goal pose); right, real-world syringe, spray bottle and scissors rollouts.*

{{video: https://yingyuan0414.github.io/grasp2dexterity/assets/spraybottle_success_1-BOsDrl93.mp4 caption="Project page: real-world spray bottle success (8× speed)"}}

## Method

{{viz: viz/pipeline.html height=600 caption="G2D pipeline: from static grasps to a finetuned hierarchical policy (drawn by Claude, click each stage)"}}

![Method overview](figs/fig3-method.webp)
*Paper Fig. 3: top, Dexonomy grasps augmented into trajectories to pretrain the low-level policy; (a) high-level sub-goal predictor; (b) low-level goal-conditioned diffusion policy.*

### From static grasps to trajectories (G2D-Pretrain)

Each Dexonomy sample has three key poses: pre-grasp, grasp and squeeze. The authors turn them into a full trajectory.

| Stage | How it is generated |
|---|---|
| Pre-grasp | Motion planning from a random hand pose to the pre-grasp pose, collision-checked against the object point cloud |
| Grasp | Interpolate pre-grasp → grasp → squeeze |
| Post-grasp | Interpolate to another random position (a lifted pose) |

- Source: Dexonomy, 10.7k objects, 9.5M Shadow-hand grasps, 31 GRASP-taxonomy types.
- Executed in ManiSkill3 with a floating 22-DoF Shadow hand.
- Kept only if the hand still holds the object at the last frame: **355,677** trajectories.
- Largest grasp types: Large Diameter (37,003), Sphere 3 Finger (24,354), Power Sphere (23,707). Smallest: Quadpod (423).

### Hierarchical policy

| | High level | Low level |
|---|---|---|
| Input | Scene point cloud + current 16 hand keypoints | Scene points, current hand points, goal hand points, robot state |
| Output | Next sub-goal: 16 hand keypoints (one per LEAP link) | Action chunk: delta EE pose + delta finger joints |
| Model | PointNet++ with a dense per-point GMM | Modified DP3: gripper–goal and gripper–scene cross-attention (Act3D-style), U-Net denoiser |
| Pretrained? | No | Yes, on G2D-Pretrain |

- Sub-goals are the last frames of three manually annotated stages: grasping, aligning, actuating.
- Both levels are trained independently on ground-truth sub-goals.
- At inference both run at the same rate; the high level re-predicts the sub-goal from the current observation.
- Why 16 keypoints: 4 gripper points (prior work ArticuBot, GHOST) cannot pin down a dexterous hand's configuration. A 5-keypoint variant (fingertips + palm) is worse in Appendix D.1.

### Crossing embodiments: Shadow → LEAP

Pretraining is in the 22-DoF Shadow action space; downstream tasks use a 16-DoF LEAP hand.

- A fixed, hand-written adapter maps each LEAP joint to its semantic Shadow joint (Paper Table 8).
- Unused Shadow joints are zero-padded; missing state entries are zero-padded too.
- No learned parameters in the adapter.

### Low-level policy settings (Paper Table 6)

| Setting | Value |
|---|---|
| Observation steps / prediction horizon / action steps | 2 / 16 / 4 |
| Diffusion steps train / inference | 100 / 10 (DDIM) |
| Scene points | 1024 |
| Batch size / epochs | 128 / 500 |
| Learning rate | 1e-4, cosine |

## Benchmark and setup

### DexCraft

| Task | Functional step |
|---|---|
| Spray bottle | Squeeze the trigger with the index finger |
| Lighter | Flip the lid open with the thumb |
| Dispenser | Press the pump with the index finger |
| Pliers | Close the jaws on a reference object |
| Stapler | Press the top arm |
| Pen | Click the button with the thumb |

- Success: tool at goal pose **and** the articulated joint past a threshold.
- One asset per task (PartNet-Mobility); initial and goal poses are randomized.
- Demos: 5 keyboard-teleoperated demos per task, expanded to 100 with MimicGen (about 10% generation success).
- 500 evaluation episodes per setting.
- Benchmark code: [DexCraft](https://github.com/YingYuan0414/DexCraft); policy code is in `code:` above.

![DexCraft tasks](figs/fig2-dexcraft-tasks.webp)
*Paper Fig. 2: the six DexCraft tasks, initial frame left and target frame right.*

### Real world

| Item | Setup |
|---|---|
| Robot | Franka Panda + LEAP Hand |
| Cameras | Two Azure Kinect |
| Teleop | Manus Metaglove Pro on GELLO, 30 Hz |
| Policy rate | 15 Hz |
| Data | 50 demos per task, sub-goal frames annotated by hand |
| Eval | 18 episodes per setting, stage-wise success |

## Key Results

{{viz: viz/results.html height=600 caption="Simulation and real-world results, and where the gain comes from (redrawn by Claude from Paper Tables 1–4, hoverable, with table view)"}}

### Simulation (Paper Table 1, average over six tasks)

| Method | 20 demos | 50 demos | 100 demos |
|---|---|---|---|
| DP (RGB) | 1.0 | 1.8 | 2.3 |
| DP3 | 2.4 | 8.4 | 19.1 |
| DP3-PT (DP3 + G2D-Pretrain) | 10.1 | 22.3 | 29.7 |
| GraspXL-PT (hierarchy, GraspXL pretraining) | 13.0 | 37.8 | 48.7 |
| HP-Scratch (hierarchy, no pretraining) | 38.7 | 48.9 | 58.0 |
| **Ours** | **45.4** | **60.3** | **64.6** |

Per-task results are in the viz. Ours is best in most cells but not all; e.g. HP-Scratch beats it on Pen at 20 demos (48.8 vs 43.8).

### Comparisons and ablations at 50 demos (Paper Tables 2–3)

| Variant | Avg. success |
|---|---|
| Ours (355k trajectories) | **60.3** |
| PT w/o Lift | 56.9 |
| PT-215k (smaller subset) | 55.6 |
| PT w/o Approach | 52.8 |
| Dex1B architecture (100 demos) | 2.9 |
| UniDex-VLA finetuned (100 demos) | 0.5 |

UniDex-VLA reaches contact (98.8%) and grasp (62.3%) but rarely lifts (26.1%) or gets to the goal (4.1%).

### Real world (Paper Table 4, 50 demos, 18 trials)

Average over syringe, spray bottle and scissors (stage-wise; a later stage counts only if earlier ones succeed):

| Method | Grasp | Align | Trigger (full task) |
|---|---|---|---|
| DP3 | 38.9 | 20.4 | 7.4 |
| HP-Scratch | 61.1 | 42.6 | 25.9 |
| **Ours** | **77.8** | **66.6** | **40.7** |

Per task, Ours triggers 38.9% (syringe), 38.9% (spray bottle) and 44.4% (scissors).

![Sub-goal predictions in the real world](figs/fig6-subgoal-predictions.webp)
*Paper Fig. 6: predicted goal hand points (red) vs current hand points (blue) through grasp, align and trigger.*

### Learned vs oracle sub-goals (Paper Table 10)

| | 20 | 50 | 100 |
|---|---|---|---|
| Ours (learned high level) | 45.4 | 60.3 | 64.6 |
| Oracle demo sub-goals | 36.9 | 54.1 | 57.8 |

The authors argue the oracle follows a fixed demo sequence and cannot recover when the object is displaced.

## Limitations (per the authors)

- Sub-goals are manually labeled; automatic sub-goal discovery is future work.
- Each DexCraft task uses a single object instance.
- Simulation demos come from keyboard teleop; better teleop or RL refinement could help.
- Real-world evaluation is small and has no tactile feedback or online adaptation.

Real-world failure cases on the project page: hand padding pushes the plunger before grasping, approaching too fast knocks the object over, an out-of-distribution grasp position gives an unstable grasp.

## Claude's Take

> [!claude] Most of the gain is the hierarchy, not the grasp data
> In simulation (average, 100 demos), going from DP3 to the hierarchy without pretraining adds 38.9 points (19.1 → 58.0). Adding G2D-Pretrain on top adds 6.6 (→ 64.6).
>
> The pretraining gain is largest at 50 demos (+11.4) and smallest at 100 (+6.6). In the real world it is bigger: +14.8 trigger points over HP-Scratch, vs +18.5 for hierarchy over DP3.
>
> So the title's "grasps → dexterity" is real but secondary. The 16-keypoint hand sub-goal is doing much of the work.

> [!claude] Pretraining helps the flat policy too, but not enough
> DP3-PT beats DP3 at every budget (29.7 vs 19.1 at 100 demos), so the grasp data carries transferable signal even without a hierarchy.
>
> But DP3-PT stays far below HP-Scratch (58.0). The hand-keypoint goal is what lets the low-level controller use grasp data: pretraining and finetuning share the same "reach this hand configuration" interface.

> [!claude] GraspXL vs G2D-Pretrain is not an apples-to-apples row in Table 1
> GraspXL-PT uses **encoder-only** transfer because full-checkpoint finetuning "performs poorly" (Appendix C.3). G2D uses full transfer.
>
> The matched encoder-only comparison is only in Fig. 9 without numbers in the text. So the 48.7 vs 64.6 gap mixes data source and transfer protocol. GraspXL is also Allegro-hand data, so embodiment differs too.

> [!claude] Recipe comparison with Play2Perfect
> Both pretrain a goal-conditioned low-level controller on task-agnostic data, then finetune per task. Both find more and more varied pretraining data helps. They differ in almost every other axis:
>
> | | [[play2perfect]] | G2D |
> |---|---|---|
> | Pretraining data | RL play, 1000 objects, random 6D goals | 355k BC trajectories from Dexonomy grasps |
> | Goal interface | Object keypoints (where the object should go) | 16 hand keypoints (where the hand should go) |
> | Who supplies goals downstream | CAD disassembly waypoints | A learned high-level policy |
> | Finetuning | RL, sparse reward | BC, 20–100 demos |
> | Embodiment change | – | Shadow (pretrain) → LEAP (finetune) via a joint map |
> | Scale ablation | 10 / 100 / 1000 objects: more is better | 215k → 355k: 55.6 → 60.3 |
> | Headline gain | 33× fewer finetuning hours vs scratch + dense reward | +6.6 to +11.4 points vs hierarchy from scratch |
>
> Play2Perfect's ablations say pretraining must *force in-hand finger motion*. G2D-Pretrain is mostly approach–grasp–lift with no in-hand reorientation. That may be fine for "grasp, align, press" tool use but would not cover regrasping or in-hand adjustment.

> [!claude] Simulation demos are thin
> Each DexCraft task has 5 human demos expanded by MimicGen, and one object instance. Several per-task curves are non-monotonic (HP-Scratch Pen: 48.8 → 31.0 → 47.6), and no training-seed variance is reported. Gaps of a few points between ablations (e.g. PT w/o Lift 56.9 vs 60.3) are within that wobble.

> [!question] Table 2's "Ours" row looks like the 50-demo numbers
> Table 2's caption says both methods use 100 demos. But its "Full Success (Ours)" row (61.4, 46.4, 72.8, 58.0, 66.6, 56.4; avg 60.3) matches Table 1's **50-demo** column, not the 100-demo one (avg 64.6). Either the caption or the row is off; the conclusion (UniDex-VLA at 0.5%) does not change.

> [!question] What does "trigger" mean for scissors?
> The real scissors task is described as "precisely grasp the toy scissors and move it to the cable", yet Table 4 reports a Trigger stage for it, and Ours has identical Align and Trigger (44.4%). The paper does not say what triggering means there.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

| Group | Papers |
|---|---|
| Grasp datasets | Dexonomy; DexGraspNet / 2.0; GraspXL; Dex1B |
| Hierarchical sub-goal policies | ArticuBot; GHOST |
| Dexterous controllers / VLAs | DexterityGen; UniDex |
| Policy backbones | DP3; Diffusion Policy; Act3D |
| Data generation | MimicGen |

## TODO

- [ ] Look up Fig. 9 (encoder-only G2D vs GraspXL) in the PDF to see the matched-protocol gap
- [ ] Check the G2D-Policy repo for how sub-goal stages are annotated and whether seeds are reported
