---
type: paper
title: "Do as I Do: Dexterous Manipulation Data from Everyday Human Videos"
short: Do as I Do
authors: [Bhawna Paliwal, Haritheja Etukuru, William Liang, Pieter Abbeel, Nur Muhammad "Mahi" Shafiullah, Jitendra Malik]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2606.19333
website: https://do-as-i-do.com
code: https://github.com/malik-group/do-as-i-do
categories: [dexterous-manipulation]
keywords: [dexterous hand, human video, egocentric video, hand-object reconstruction, object pose tracking, motion retargeting, model predictive control, MuJoCo, data generation, bimanual manipulation]
tldr: Turns monocular RGB clips (internet, egocentric, generated) into 22-DoF Sharpa Wave hand trajectories. SAM 3D's flow-matching sampler is guided into a video object tracker, and SPIDER-style sampling in MuJoCo Warp, with warmup, force perturbation and a transition reward, retargets the result. Retargeting success on reconstructed references rises from 0.25 to 0.71, and raters prefer its in-the-wild tracking over FoundationPose 67% vs 18%. A 100DOH audit finds only 83 of 2,000 clips (4%) usable.
status: to-read
tier: B
tier_why: "Monocular clips → hand trajectories via guided reconstruction; no policy trained"
idea: video-to-dex
added: 2026-12-10
reviewed: 2026-12-10
cover: figs/fig1-overview.webp
related:
  - id: galatea
    note: Uses Do as I Do as a reconstruction and tracking baseline and quotes its 100DOH audit (2,000 → 187 → 83) to motivate generating videos instead. GALATEA trains an RL tracker; Do as I Do optimizes each reference separately
  - id: dex-x
    note: Same input (monocular human video → reconstructed hand–object motion → 22-DoF Sharpa Wave hand), but DEX-X trains a PPO tracker with simulated touch and distills a closed-loop student; Do as I Do stops at open-loop trajectories
  - id: simtoolreal
    note: Also follows object motion from one human video on a Sharpa hand, but via a general goal-conditioned RL policy and an RGB-D video, not per-video optimization from RGB
  - id: string
    note: Also "rehearse a human demo in simulation, then follow the rehearsed trajectory on the robot", with a coding agent and its own simulator instead of a sampling-based retargeter
  - id: grasps-to-dexterity
    note: Another route to dexterous training data at scale, from static grasp datasets in sim rather than from human video
  - id: sala
    note: Uses human video for a dexterous VLA without reconstructing it into robot actions (latent actions instead); the opposite trade-off to Do as I Do's explicit retargeting
  - id: shape
    note: Pretrains a dexterous VLA on 2.8k h of egocentric human data directly; Do as I Do converts far fewer clips into explicit robot trajectories
---

## Summary

**Problem.** Monocular RGB human video is abundant, but two things block using it as dexterous robot data: estimating the 3-D hand–object interaction from one camera, and turning a human hand motion into something a robot hand can physically do.

**Core idea.** Rely on foundation models for everything except object tracking. Then retarget with sampling-based optimization in simulation, made robust to noisy references.

| Stage | What's new |
|---|---|
| Object tracking | Guide SAM 3D's flow-matching sampler toward a fixed shape and the previous frame's pose, so an image-to-3D model tracks through a video |
| Hand–object alignment | Scale the object to the HaWoR hand with a per-frame depth ratio + 1-D least squares |
| Retargeting | SPIDER's annealed sampling + **warmup**, **random force perturbation**, **transition reward** |
| Playbook | Count how many internet clips survive, and why the rest fail |

**Headline numbers.**

| Result | Value |
|---|---|
| Retargeting success, reconstructed references (SPIDER → full) | 0.25 → **0.71** |
| Retargeting success, OakInk2 MoCap | 0.72 → **0.81** |
| In-the-wild tracking preference vs FoundationPose (150 videos) | **67%** vs 18% (15% ties) |
| DexYCB F-10 (vs FoundationPose in the same pipeline) | **0.93** vs 0.89 |
| Human-verified trajectories produced | 500 (internet 53%, egocentric 31%, generated 16%) |
| 100DOH clips usable for reconstruction | 83 / 2,000 (**4%**) |

![Do as I Do overview](figs/fig1-overview.webp)
*Paper Fig. 1. In-the-wild videos (top) and the dexterous robot trajectories generated from them (bottom), on dual UR3e arms with Sharpa Wave hands.*

{{video: https://do-as-i-do.com/assets/trailer.mp4 caption="Trailer (project page)"}}

## Method

{{viz: viz/pipeline.html height=600 caption="Do as I Do pipeline: click a stage for details (drawn by Claude)"}}

![Method overview](figs/fig2-method.webp)
*Paper Fig. 2. Segmentation, depth and point tracks feed reconstruction; retargeting runs in simulation before real deployment.*

### Reconstruction: SAM 3D as a tracker

SAM 3D generates a mesh and pose from **one** image. Run per frame, each frame would get a different mesh and an unrelated pose.

The fix works inside the sampler. At each Euler step (Eq. 1):

- the **shape** block is blended toward the anchor-frame shape (α<sub>s</sub> ∈ [0.9, 1]);
- the **pose** block is blended toward the previous frame's pose, with strength α<sub>p</sub>(k) = max(0.1, 0.7 − 0.09·|Δθ<sub>k</sub>|). Here Δθ<sub>k</sub> is the in-plane rotation from 20 BootsTAPIR point tracks, so fast rotation weakens the pull.

Per frame it draws **N = 25** pose samples and picks one by clustering (weighted SE(3) distance, small clusters dropped, best mask IoU). Proper likelihood ranking would cost ≈ 8.7k forward+backward passes per frame.

Then the object is placed at the hand's scale: k = z<sup>H</sup><sub>hand</sub> / z<sup>M</sup><sub>hand</sub> (HaWoR hand depth over MoGe hand depth) rescales the hand-to-object offset. A 1-D least squares slides the object along its viewing ray, and GeoCalib fixes gravity.

{{video: https://do-as-i-do.com/assets/method/reconstruction.mp4 caption="Reconstruction stage (project page)"}}

### Retargeting: sampling with three fixes

The base is SPIDER (Pan et al.): MPPI-style sampling with a kernel annealed over iterations and horizon.

| Setting | Value |
|---|---|
| Simulator | MuJoCo Warp, 200 Hz |
| Replanning | every 0.5 s, 3 s horizon |
| Per plan step | 1024 samples × 32 iterations |
| Reference | mink fingertip retarget, several random restarts |
| Objects | CoACD convex decomposition, dilated 2 mm, optional base "plate" |

The three additions target noisy references:

| Component | Failure it targets | Mechanism |
|---|---|---|
| **Warmup steps** | Noisy first frame starts in an unrecoverable state (e.g. object not grasped) | Prepend H steps with the object welded in place; the hand settles, then the weld drops |
| **Random force perturbation** | Grasps that only balance on fingertips | Random forces in sampled rollouts (prob 0.05, scale 0.5, 4 perturbed samples) |
| **Transition reward** | Missed pick-ups and put-downs | Constant penalty 0.5 if the object isn't on the floor in "rest" steps or in the hand in "in-hand" steps |

![Retargeting fixes](figs/fig4-retargeting.webp)
*Paper Fig. 4. Top: before/after for each fix. Bottom: retargeting succeeds despite noisy references (e.g. wrong depth).*

{{video: https://do-as-i-do.com/assets/method/retargeting.mp4 caption="Retargeting stage (project page)"}}

### Deployment

Retargeted hand trajectories are mapped to dual UR3e arms with mink IK and checked in a MuJoCo + Viser digital twin. They are then replayed at roughly half speed, at 50 Hz.

The initial pose (x, y, z, yaw) is aligned with the workspace **manually**, because reconstructions stay in the video's camera frame.

## Key Results

{{viz: viz/results.html height=480 caption="Reconstruction, in-the-wild preference, retargeting and tracking ablations, four tabs (drawn by Claude)"}}

### Reconstruction (Paper Table 2)

F-5 / F-10 higher is better, Chamfer distance (CD) lower is better.

| Method | DexYCB F-10 | DexYCB CD | HOI4D F-10 | HOI4D CD |
|---|---|---|---|---|
| MCC-HO | 0.60 | 3.74 | 0.78 | 1.36 |
| G-HOP | 0.49 | 8.11 | 0.91 | 0.63 |
| FoundationPose* | 0.89 | 0.89 | 0.91 | 0.49 |
| Any6D* | 0.88 | 0.97 | 0.91 | 0.50 |
| **Ours** | **0.93** | **0.66** | **0.91** | **0.49** |

\*Slotted into the paper's own pipeline in place of the object tracker; everything else held fixed.

**In the wild** (150 videos, no ground truth): raters chose Ours 67%, FoundationPose 18%, tie 15%. That is a 79% win rate excluding ties; κ = 0.65.

{{video: https://do-as-i-do.com/assets/method/reconstruction/video_hammer_fp.mp4 caption="FoundationPose tracking, hammer clip (project page comparison)"}}

{{video: https://do-as-i-do.com/assets/method/reconstruction/video_hammer_ours.mp4 caption="Do as I Do tracking, same clip (project page comparison)"}}

### Retargeting (Paper Table 3)

Success = mean position error < 0.1 m and mean rotation error < 0.5 rad.

| Method | Recon. refs (655) | OakInk2 (1,352) |
|---|---|---|
| Annealed Sampling (SPIDER) | 0.25 | 0.72 |
| + Warmup | 0.66 | 0.77 |
| + Perturbation | 0.67 | 0.79 |
| + Transition Reward | **0.71** | **0.81** |

On OakInk2, perturbation also more than halves the rotation error (0.25 → 0.14 rad).

{{video: https://do-as-i-do.com/assets/method/retargeting/knife_before.mp4 caption="Retargeting before the fixes, knife clip (project page)"}}

{{video: https://do-as-i-do.com/assets/method/retargeting/knife_after.mp4 caption="After the fixes, same clip (project page)"}}

### Real world

![Real-world deployment](figs/fig6-real-world.webp)
*Paper Fig. 6. 10 tasks: whisking, pouring, dusting, squeezing, tamping, erasing, stirring, hammering, spreading, picking.*

The 10 motions span writing-tripod, power, ventral and parallel-extension grasps. The paper shows them qualitatively and reports **no success rate**.

## Human Data Filtering Playbook

{{viz: viz/funnel.html height=560 caption="100DOH audit: where 2,000 internet clips are lost (drawn by Claude)"}}

The authors sampled 2,000 ten-second clips from 100DOH, a dataset already filtered for hand–object interaction:

- Only **187 (9%)** show meaningful hand–object interaction.
- Of those, 41 have the hand or object off-frame and 29 have no activity or cross a shot cut. A further 14 fail on camera motion, 10 on SAM 3D and 10 for other reasons.
- **83 (4%)** survive. Fixing the camera-motion and SAM 3D failures would give a best case of 107 (~5%): the paper's "20× penalty" for not pre-filtering internet video.

## What matters: Tracker ablation (Paper Table 5)

| Guidance + selection | DexYCB CD | HOI4D F-5 | HOI4D CD |
|---|---|---|---|
| Fixed + Clustering | 0.74 | 0.69 | 0.50 |
| Adaptive + Random | 0.74 | 0.62 | 0.66 |
| Adaptive + Log-likelihood | **0.65** | **0.72** | **0.49** |
| **Adaptive + Clustering (used)** | 0.66 | **0.72** | **0.49** |

- Adaptive guidance helps on DexYCB CD (0.74 → 0.66) and HOI4D F-5 (0.69 → 0.72).
- Random sample choice hurts on HOI4D (F-5 0.62), so selection matters.
- Clustering matches log-likelihood ranking at almost no extra cost ("up to 30× faster").

## Limitations (per the authors)

- Rigid objects only.
- Needs semi-accurate metric depth from monocular RGB; fails when it isn't.
- Monocular ambiguity: real contact vs. visual occlusion is hard to tell apart.
- Only the hand and one object are reconstructed, not the scene, so no obstacles or articulation.
- The simulator is approximate, which caps real-world performance.

## Claude's Take

> [!claude] Warmup is most of the retargeting contribution
> On reconstructed references, warmup alone moves success 0.25 → 0.66, while perturbation and the transition reward add 0.05 together. It fits the diagnosis: noisy first frames start the object outside the hand. On clean OakInk2 MoCap the whole stack adds only 9 points (0.72 → 0.81), so these are fixes for *bad references*, not a better optimizer.

> [!claude] Lab-benchmark gains are small; the in-the-wild case rests on one preference study
> Against FoundationPose in the same pipeline, DexYCB F-10 moves 0.89 → 0.93 and HOI4D is tied (CD 0.49 vs 0.49). The large gap shows up only in the 150-video preference study: 5 raters, one baseline, no ground truth. [[galatea]] reran Do as I Do on H2O and HO-Cap: best MRRPE on both (71.83 / 46.53 mm), but worst object ADD-S on HO-Cap (14.50 cm), and about 112–115 min per clip vs 7–12 min for GALATEA's pipeline.

> [!claude] "Manipulation data" here means open-loop trajectories, and no policy is trained on them
> The 500 trajectories are never used to train anything, and real execution is open-loop replay at half speed with a manually aligned start pose. There is no real success rate. So "data" is the claim the paper does not test yet; the closed-loop route is what [[dex-x]] and [[galatea]] add (RL trackers distilled into students).

> [!claude] The playbook's main lesson is the first cut, not the reconstruction failures
> Of the 1,917 clips lost, 1,813 drop out at "is there meaningful interaction at all?". Better models could recover at most 24 more clips (camera motion + SAM 3D). This is the number [[galatea]] uses to argue for generated video. Note that the audit is a separate analysis: the paper does not say how many raw clips produced the 500 trajectories.

> [!question] Units of Δθ in the adaptive guidance formula
> α<sub>p</sub>(k) = max(0.1, 0.7 − 0.09·|Δθ<sub>k</sub>|) has no unit for Δθ. In radians, α<sub>p</sub> would only reach the 0.1 floor at |Δθ| ≈ 6.7 rad per frame, so degrees seem likely, but the paper doesn't say.

> [!question] How do the 655 references, the 150-video benchmark and the 500 trajectories relate?
> Table 3 uses 655 "reconstructed in-the-wild" references; the reconstruction study uses 150 videos; the final set is 500 "human-verified" trajectories. The paper doesn't say whether these overlap, or whether the 500 are the successful subset of the 655 retargets (71% of 655 ≈ 465, not 500).

## Discussion Log

- **2026-12-10**: Initial write-up.

## My Notes

## Related Work to Read

- **SPIDER** (Pan et al., arXiv 2511.09484; [[chaoyi-pan]], with Malik): the annealed sampling retargeter Do as I Do builds on.
- **DexImit** (arXiv 2602.10105): SAM 3D + FoundationPose++ reconstruction with motion-planning retargeting (Table 1).
- **Human2Sim2Robot** (Lum et al., [[tyler-lum]]): LiDAR + FoundationPose reconstruction with RL retargeting, self-recorded video only (Table 1).
- **VideoManip**: another reconstruction baseline, also compared in [[galatea]].

## TODO

- [ ] Check whether the code release includes the 500 trajectories or only the pipeline
- [ ] Read SPIDER to see how much of the retargeting stack is inherited vs new
