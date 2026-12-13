---
type: paper
title: "Learning Adaptable Dexterous Skills via Hybrid Dexterous Mimicking"
short: AdaDex
authors: [Yuxuan Kuang, Jiashun Wang, Yixuan Sun, Yufei Ye, Sungjae Park, Umar Iqbal, Katerina Fragkiadaki, Shubham Tulsiani]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2610.28628
website: https://yuxuank.com/AdaDex/
code:
categories: [dexterous-manipulation, reinforcement-learning]
keywords: [dexterous hand, motion tracking, goal-conditioned RL, human video, hand-object reconstruction, PPO, asymmetric actor-critic, sim-to-real, in-hand rotation, tool use]
tldr: "Trains one PPO policy on two kinds of parallel environments at once: TrackEnvs that densely track a few-second human hand–object clip (the human prior), and GenEnvs that start far off the clip and reward only reaching randomly offset object goals (generalization). On 12 GRAB objects it keeps 96.74% progress on the trained clip, tracks unseen similar motions at 80.02% (tracking-only ablation 31.75%, ManipTrans 7.28%) and reaches 51.80% goal progress on SimToolReal-style random goals (SimToolReal 44.60%, but SR 27.08 vs 31.71%)."
status: to-read
tier: A
tier_why: "A cheap, borrowable trick: mix reference-tracking and goal-reaching envs under one shared actor so a single clip becomes a goal-addressable skill; bridges the object-goal and video-to-dex clusters"
idea: object-goal-dex-rl
added: 2026-12-13
reviewed:
cover: figs/fig1-teaser.webp
related:
  - id: simtoolreal
    note: "Goal-reaching baseline and the paradigm GenEnv borrows; AdaDex claims SimToolReal-style policies learn unnatural grasps on non-tool objects"
  - id: dex4d
    note: Same first author and advisors; the pure goal-reaching (any-pose-to-any-pose) predecessor; the paper suggests adopting Dex4D's point tracks next
  - id: do-as-i-do
    note: HOI reconstruction baseline; AdaDex's RGB-D pipeline gets 25.03 vs 42.11 mm MPJPE on DexYCB and runs ~78× faster per frame
  - id: galatea
    note: Video → hand–object trajectory → RL tracking, also beating ManipTrans; GALATEA tracks generated clips, AdaDex generalizes off one clip
  - id: dex-x
    note: Also reconstructs human videos and trains demo-tracking PPO teachers for a dexterous hand; pure tracking, no goal generalization
  - id: dexgo
    note: Goal-conditioned dexterous RL with no reference motion (curriculum over capabilities); the opposite end of AdaDex's trade-off
  - id: grail
    note: Cited humanoid analogue; video-derived references + tracking on SONIC; the paper's hybrid-imitation inspiration also comes from humanoids
---

## Summary

**Problem.** Dexterous RL is stuck between two paradigms that fail in opposite ways:

| Paradigm | Gets right | Gets wrong |
|---|---|---|
| **Goal reaching** ([[simtoolreal]], [[dex4d]]) | Any start, any target pose | No human prior → unnatural, non-functional grasps; rarely finds finger gaiting |
| **Motion tracking** (ManipTrans, DexMachina) | Human-like grasp, regrasp, release | Bound to the clip; needs the dense reference at test time |

**Core idea.** Both are the *same* goal-conditioned problem π(a | s, g), differing only in where g comes from and how progress is rewarded. So train **one actor** on two populations of parallel environments and let them reinforce each other:

- **TrackEnv**: start near the clip, take goals from the clip, dense tracking reward on object, wrist, fingers and contacts.
- **GenEnv**: start far from the clip, goals = clip frame + large random SE(3) offset, reward only sparse object success + wrist guidance, **no finger terms**.

Because the goal is the only channel of task information, skills learned by tracking (even throw-and-catch) become addressable by novel goals.

![Paper Fig. 1: skills learned from seconds of human motion (functional grasping, reposing, in-hand reorientation, throw-and-catch)](figs/fig1-teaser.webp)

**Contributions:** (1) Hybrid Dexterous Mimicking; (2) adaptable skills from one few-second clip each, driven by VLM-agent waypoints on five embodiments; (3) a faster, more accurate RGB-D hand–object reconstruction pipeline feeding real-to-sim, plus sim-to-sim (Isaac Gym → MuJoCo) and sim-to-real transfer.

## Method

![Paper Fig. 2: TrackEnv and GenEnv share one PPO actor-critic; right, the real2sim → training → sim2sim/sim2real pipeline](figs/fig2-method.webp)

{{viz: viz/method.html height=620 caption="Click through what TrackEnv and GenEnv share and where they differ (paper §3.2, Appendix C)"}}

**Key design choices**

- **No reference at test time.** The actor sees proprioception, wrist and object pose, a BPS shape code and a goal (wrist pose + object pose). The clip shapes only starts, goals and rewards during training.
- **The critic tells the environments apart by the missing reference.** The asymmetric critic gets privileged state plus the reference τ̂ in TrackEnv and zeros in GenEnv; no task flag.
- **Adaptive start sampling** on bins weighted by success *variance*, so the frontier gets the most samples.
- **Two stages:** Stage I = 100% TrackEnv; Stage II = 50/50 from the Stage I actor. Each stage takes ~1–2 days on one RTX 4090 (8,192 envs, ≤20k iterations).
- **Real-to-sim:** RealSense D455 RGB-D → WiLoR + Dyn-HaMR hands, SAM 3D object mesh, FoundationPose++ tracking, depth alignment of the hand root, RANSAC table plane, GeoCalib gravity. Retargeting (interaction-mesh based) is used only for initial states; rewards use raw MANO links.
- **Deployment:** closed loop at 30 Hz with FoundationPose + Fast-FoundationStereo object poses and RMA-encoded proprioceptive history, or open-loop replay of sim joint targets at 1× speed.

## Key Results

Quantitative experiments use a floating 22-DoF Arti-MANO hand with 6-DoF wrist control; one policy per object and clip; 128 rollouts per motion.

{{viz: viz/results.html height=650 caption="Tracking vs generalization for every method, all four settings, and real-to-sim reconstruction (paper Tables 1–3, Fig. 4)"}}

| Method | (i) Seen-clip progress | (ii) Unseen-clip progress | (iii) Random-goal progress | (iii) SR (all 10 goals) |
|---|---|---|---|---|
| **AdaDex** | 96.74 | **80.02** | **51.80** | 27.08 |
| w/o GenEnv (tracking only) | **97.47** | 31.75 | 14.53 | 0.52 |
| w/o TrackEnv (goals only) | 8.45 | 9.62 | 4.34 | 1.43 |
| ManipTrans | 35.20 | 7.28 | 1.72 | 0.00 |
| SimToolReal | 9.72 | 13.68 | 44.60 | **31.71** |

- **(iv) Real-to-sim:** on 9 motions reconstructed from casual RGB-D videos, 80.53% mean tracking progress vs 31.70% for ManipTrans.
- **Reconstruction (Appendix Table 3):** DexYCB MPJPE 25.03 mm (Do-As-I-Do 42.11, EgoInfinity 167.81), HO3D 27.01 mm; 0.97 s/frame vs 76.04 s and 27.06 s.
- **Downstream:** Codex with GPT-6 Astra emits wrist/object waypoints for Hammer, MugPour, Marker (spin then write "AdaDex"), Sweep and PanToss on Arti-MANO, XHand, Wuji, Sharpa and XHand + xArm. Shown qualitatively only.
- **Transfer:** zero-shot closed-loop Isaac Gym → MuJoCo; real XHand + xArm on apple, hammer, cup, sweep gait switching and AprilCube reorientation. Shown as videos, no success rates.

![Paper Fig. 5: the same recipe across five embodiments, driven by VLM-agent waypoints](figs/fig5-skills-embodiments.webp)

![Paper Fig. 6: sim-to-sim (top) and sim-to-real (bottom) at 1× speed, 30 Hz](figs/fig6-sim2sim-sim2real.webp)

## What matters: Ablations

The two ablations make the whole argument:

- **Without GenEnv** the policy is a perfect replayer (97.47% on its clip) that falls to 31.75% on a similar clip and reaches all 10 random goals 0.52% of the time.
- **Without TrackEnv** sparse goal reaching alone barely learns anything from one object (8–10% everywhere), much worse than SimToolReal, which is pretrained on many procedural tools. The human clip is doing the exploration as well as the shaping.

## Limitations (per the authors)

- One policy per object and per reference clip; a multi-object, multi-motion policy (and skill composition) is future work.
- Object state is 6-DoF pose + BPS shape code, so no articulated or deformable objects; they suggest Dex4D-style point tracks.

## Claude's Take

> [!claude] The idea is simple and transfers
> It is a sampling trick, not a new algorithm: no discriminator, phase variable or distillation stage, just two env populations and a critic that sees the reference only where it exists. Anyone already running a [[galatea]]- or [[dex-x]]-style tracking pipeline could add GenEnvs and get a goal-addressable skill instead of a replayer. That's why I'd put it at A.

> [!claude] The SimToolReal comparison isn't like-for-like
> SimToolReal runs on its own Kuka+Sharpa embodiment, fine-tuned per object, and in tracking settings gets only object goals (no wrist goal). AdaDex uses a floating Arti-MANO hand. The 9.72% seen-tracking number mostly says "it wasn't built to follow a wrist trajectory." The fair comparison is setting (iii), where SimToolReal still has the higher SR (31.71 vs 27.08).

> [!claude] Watch the variance
> AdaDex's unseen-clip progress is 80.02 ± 26.01 and goal SR 27.08 ± 17.41 across 12 objects. And "unseen" means another GRAB subject doing the same verb with the same object, so generalization is local around the clip.

> [!claude] Real-world evidence is qualitative
> Sim-to-real and the VLM-agent tasks are videos only, with no success rates, and part of the real demos are open-loop replays of simulated joint targets. The quantitative story is entirely in simulation.

## Discussion Log

- **2026-12-13**: Initial write-up.

## My Notes

## Related Work to Read

- HIL: Hybrid Imitation Learning for Dynamic Athletic Control (Wang et al., 2026) and GfR (Wang et al., 2026): the humanoid hybrid-imitation work this adapts
- ManipTrans (Li et al., CVPR 2025): the tracking baseline
- DexMachina (Mandi et al., 2025): functional retargeting for bimanual dexterous tracking

## TODO

- [ ] Check code release (listed as "coming soon")
- [ ] Look at the real-to-sim tracking clips and the closed-loop real rollouts on the project page
