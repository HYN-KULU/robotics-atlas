---
type: paper
title: "DexWM-Bench: Evaluating Fine-Grained Control and Interaction Fidelity for Dexterous World Models"
short: DexWM-Bench
authors: [Xinyi Chen, Bin Wang, Zhongxi Chen, Haotian Liang, Kailin Li, Zhixuan Liang, Yao Mu]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.38699
website:
code:
categories: [world-action-model, datasets-benchmarks, dexterous-manipulation]
keywords: [benchmark, world model, dexterous hand, action-conditioned video prediction, world action model, VLM-as-judge, point tracking, inverse dynamics, policy evaluation, generalization]
tldr: A benchmark on DexJoCo (bimanual Allegro hands) that scores dexterous world models on fine-grained control, interaction fidelity and downstream usefulness, using controlled clips where only one arm or one finger moves. Six models are fine-tuned on the same data. Three of them follow arm-side commands (0.98–1.00), but none exceeds 0.30 on single-finger commands. Decoded into actions with a fixed inverse-dynamics model, the best video plan completes 61.5% of sim tasks (IRASim). On a real FR3 + XHand rig, generated videos succeed 3–7/10 vs 9–10/10 for the demonstration video.
status: to-read
tier: B
tier_why: "Remember one number: action-conditioned world models follow arm commands (~0.98) but not single fingers (≤ 0.30). The rest is protocol"
idea: benchmarks
added: 2026-12-12
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: ctrl-world
    note: Evaluated here. Best hand geometry (0.808) and lowest collapse rates, but 0.10 on finger control
  - id: interactive-world-sim
    note: Uses world models as policy evaluators. DexWM-Bench asks whether a dexterous world model is faithful enough for that
  - id: dexforesight
    note: Also built on DexJoCo; predicts hand-point flow, which is the kind of finger-level grounding this benchmark finds missing
  - id: harnesseval-w
    note: Another world-model benchmark with an MLLM judge, for general interactive world models rather than dexterous control
  - id: real2sim-eval
    note: Physics-twin alternative for policy evaluation; DexWM-Bench measures why learned video twins are not there yet for hands
  - id: flomo
    note: World action model that predicts 3D flow instead of video; FastWAM and Cosmos3 are the video-WAM baselines here
---

## Summary

**Problem.** Dexterous world models are pitched as learned simulators for planning and policy evaluation. With a hand, though, a small change in one finger can decide whether a grasp works. Existing world-model benchmarks (WorldArena, RoboWM-Bench, KineBench, WorldSimProbe…) don't check that.

The authors name two failure modes those benchmarks miss:

- Coordinated finger motion in demos hides whether a model responds to individual commands.
- Objects can come back with the wrong shape after the hand occludes them, while the video still looks coherent.

**Idea.** DexWM-Bench, built on the DexJoCo MuJoCo benchmark (11 tasks, bimanual Allegro hands), tests three things:

| Dimension | Question | How it's scored |
|---|---|---|
| Fine-grained control accuracy | Does the commanded motion appear, and only in the targeted arm or finger? | Keypoint detector + Allegro pose fitter; MLLM judge on controlled clips |
| Interaction fidelity | Do object trajectories and outcomes (including failures) match the reference? | CoTracker3 point tracks; MLLM 1–5 outcome score |
| Downstream execution utility | Can a generated video, decoded into actions, finish the task? | Fixed inverse-dynamics decoder, open-loop in sim (and on a real robot) |

**Contribution.** The evaluation sets:

- 220 full-task sequences;
- 90 critical interaction clips, both successes and failures;
- 70 controlled action comparisons;
- 380 generalization sequences.

Six widely used models are evaluated under one protocol and fine-tuned on the same training data.

![DexWM-Bench overview](figs/fig1-overview.webp)
*Paper Fig. 1. A world model generates video from an observation, an instruction and an action sequence. Three groups of evaluators then score it.*

## Method

### The evaluation sets

- **Controlled action comparisons.** These are the core idea.
    - *Arm level:* 50 clips (25 left/right pairs) from five bimanual tasks. Actions are edited so that, after a shared prefix, only one arm replays its segment while the other stays frozen. The clips are re-rendered in sim, so a pair differs only in the acting arm.
    - *Finger level:* from frames where every finger is visible, one finger is fully extended while everything else stays still.
- **Critical interaction clips.** 1–14 s windows (median 3.6 s) around grasps, insertions, tool use and bimanual contact. Successes come from DexJoCo demos and failures from Cosmos 3 / Fast-WAM policy rollouts. Reproducing a *failure* counts as fidelity.
- **Full task sequences.** Per task, episodes 0–89 are for fine-tuning and 90–99 are held out. Ten train and ten held-out sequences per task are evaluated.
- **Generalization.**
    - Appearance: re-rendered texture or lighting, with the same actions and physics.
    - Objects: five replacement conditions × 20 re-simulated demos.
    - Tasks: three new tasks built from existing scenes and skills, 20 trajectories each.

### The metrics

- **Hand geometry accuracy.**
    - A YOLOv8-pose detector, fine-tuned on sim frames, finds 20 keypoints per hand.
    - A fitter then solves for the 16 Allegro joint angles and the palm pose that reproject onto those keypoints.
    - The score averages four terms: detection rate, reprojection residual, joint-limit saturation and self-collision depth.
- **Arm-side and finger control accuracy.**
    - An MLLM judge watches the video *without* being told the instruction and answers which side or which finger moved, by majority vote over samples.
    - Unperturbed clips serve as negative controls, to catch a judge that imagines motion.
- **Object trajectory score.** CoTracker3 tracks reference points in the generated video, giving a bounded per-point score. Lost tracks count as zero.
- **Outcome consistency.** The MLLM rates how far the interaction got on 1–5 against task anchors, for both the generated and the reference clip. Score = 1 − |s_gen − s_ref| / 4.
- **Execution success rate / action recovery fidelity.**
    - An inverse-dynamics model reads frames t, t+6, t+12 and outputs 12 actions. It is trained multi-task, then fine-tuned per task, and stays fixed across video models.
    - Decoded actions run open-loop from intermediate states in five single-arm tasks.
    - On reference videos the decoder reaches 93% replay success. Replaying the recorded ground-truth actions alone gives 93.6%, so about 6% of failures come from the simulator itself.

## Key Results

{{viz: viz/results.html height=760 caption="Table 2 (core metrics), Table 4 (generalization) and Table 5 (real robot) as small multiples (drawn by Claude)"}}

Core metrics (paper Table 2). N/A means the model takes no robot actions as input:

| Model | Type | Hand geom. | Arm-side | Finger | Obj. traj. | Outcome | Exec. SR | Action rec. |
|---|---|---|---|---|---|---|---|---|
| Wan2.2-TI2V | video generator | 0.253 | N/A | N/A | 0.220 | 0.638 | 0.140 | 0.087 |
| IRASim | action-cond. WM | 0.570 | 0.98 | **0.30** | 0.458 | **0.737** | **0.615** | 0.326 |
| Ctrl-World | action-cond. WM | **0.808** | 0.98 | 0.10 | 0.488 | 0.716 | 0.590 | 0.320 |
| Mask2Real-WM | dexterous WM | 0.511 | **1.00** | 0.05 | 0.461 | 0.646 | 0.575 | **0.351** |
| FastWAM | WAM | 0.802 | N/A | N/A | **0.534** | 0.716 | 0.315 | 0.109 |
| Cosmos3 | WAM | 0.806 | 0.48 | 0.10 | 0.475 | 0.674 | 0.410 | 0.131 |

The main findings:

- **Arm vs finger.** Three models follow arm-side commands (0.98–1.00). On single-finger commands, the best is 0.30 and the rest are 0.05–0.10. The generated hands tend to make coordinated whole-hand motions.
- **Cosmos3 ignores the commanded arm (0.48, i.e. chance).** It moves the right arm, which always moves first in the Hanoi training demos (Fig. 3 below). Its hand geometry is still among the best (0.806): looking right is not the same as obeying the action.
- **Trajectory ≠ outcome.** FastWAM tracks objects best (0.534), but IRASim matches outcomes best (0.737).
- **Downstream use.** Action-conditioned models do far better than video-only models: 0.575–0.615 execution success vs 0.140–0.410.
- **Generalization.** Object preservation scores 1.90–2.52 out of 5 and new-task completion 1.88–2.02. Collapse on new tasks ranges from 63.3% to 100%. Replacement objects tend to revert to the familiar training object after the hand covers them.
- **Visual metrics vs control.** FastWAM leads PSNR/SSIM/LPIPS (21.30 / 0.826 / 0.200), yet it is fifth on execution success. Cosmos3 has the best imaging quality.

![Arm-side control comparison](figs/fig3-arm-control.webp)
*Paper Fig. 3. Final frames for a left-arm command. Cosmos3 moves the right arm instead.*

**Real robot** (paper Table 5; dual-arm FR3 + XHand, open-loop, 10 trials each):

| Task | Demo video | Cosmos3 | Ctrl-World | IRASim |
|---|---|---|---|---|
| Place Fruit into Box | 10/10 | 5/10 | 4/10 | 3/10 |
| Stack Cups | 9/10 | 6/10 | 7/10 | 4/10 |

![Real-world rollouts](figs/fig6-real-rollouts.webp)
*Paper Fig. 6. In Place Fruit into Box, Cosmos3 and Ctrl-World miss the finger closure, so the decoded hand lifts before securing the mango.*

## Limitations (per the authors)

The paper has no limitations section. It names two directions as priorities:

- **Fine-grained action grounding:** group joint commands per finger and encode hand and finger identity explicitly.
- **Persistent object state through occlusion**, plus better utility of video plans for downstream execution.

It also notes that execution success mixes errors from three sources: the video model, the fixed decoder, and the simulator replay itself (6.4% failures even when replaying ground-truth actions).

## Claude's Take

> [!claude] The controlled finger test is the contribution; everything else is a standard WM benchmark
> Holding every other body part still and moving one finger is a simple, clean probe. It exposes something aggregate success metrics cannot: action-conditioned models effectively treat the hand as one unit. "Arm 0.98, finger ≤ 0.30" is the number worth carrying around. For anyone planning dexterous policies inside a learned world model, it means finger-level counterfactuals ("what if I'd lifted the index finger") are not yet trustworthy.

> [!claude] The real-robot table ranks the models in reverse of the sim table
> In sim, IRASim has the best execution success (0.615) and Cosmos3 is fourth (0.410). On the real rig, IRASim is last on both tasks (3/10, 4/10) and Cosmos3 is first or second. With 10 trials per cell that may be noise, but it should make you wary of treating the sim utility column as a ranking of real usefulness. The paper doesn't comment on the reversal.

> [!claude] Several metrics run through one MLLM judge
> Arm, finger, outcome consistency and all generalization scores come from an MLLM judge; the paper cites MLLM-as-a-judge work but never names the model. Blind prompting (the judge isn't told the instruction) and the negative-control clips are good design. Still, a 0.05 vs 0.10 finger difference is within what a judge's errors could produce, so read the finger column as "all fail" rather than as a ranking.

> [!claude] Comparing models across types is only partly fair
> Wan2.2-TI2V and FastWAM get no action input. That explains their low execution success, but it also makes "action-conditioned models are better downstream" close to true by construction. Every model is also fine-tuned at 256×256, 5 FPS and a single view, which favors none of them but likely hurts finger visibility for all. The finger result may partly measure resolution rather than conditioning.

> [!question] Number of finger-control clips
> The paper says 70 controlled comparisons, of which 50 are arm clips, so finger control rests on at most ~20 clips from two tasks (Pinch Tongs, Photograph). Exact per-model sample counts aren't given, so a 0.30 vs 0.10 gap may be only a few clips.

## Discussion Log

- **2026-12-12**: Initial write-up.

## My Notes

## Related Work to Read

- Mask2Real-WM (arXiv 2607.04546): the dexterous-specific baseline (segmentation masks as a sim-to-real bridge). Perfect arm control, 0.05 finger.
- DexJoCo (arXiv 2605.16257): the underlying MuJoCo benchmark (also used by [[dexforesight]]).
- WorldSimProbe (arXiv 2608.09298): the closest prior benchmark, with controlled interventions for arm perturbations.
- "Not all actions are equal" (DexAC-WM, arXiv 2606.27325): structured action conditioning for dexterous WMs, which addresses the finger-grounding gap directly.

## TODO

- [ ] Check whether DexAC-WM or Mask2Real-WM report finger-level control on their own data, to see whether the ≤ 0.30 result holds outside DexJoCo
