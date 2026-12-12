---
type: paper
title: "FloMo: 3D Scene Flow as a World Action Model Intermediate for Learning from Human Video"
short: FloMo
authors: [Jeremy A. Collins, Namra Patel, Ayush Agarwal, Shitij Govil, Animesh Garg]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.05062
website: https://flomo-wam.github.io/
code: https://github.com/pairlab/flomo
categories: [world-action-model, foundation-model]
keywords: [world action model, scene flow, human video, egocentric video, video diffusion model, flow matching, bimanual manipulation, RoboTwin, inverse dynamics, point tracking]
tldr: "A world action model that predicts 3D scene flow instead of future video: cumulative point displacements are rendered as RGB, encoded by the frozen Wan 2.2 VAE, and flow-matched jointly with actions by a LoRA-tuned Wan 2.2 5B DiT co-trained on ~81 h of egocentric human video plus bimanual YAM teleop. Same backbone and data: motion+action averages 91% in-distribution vs 51% (video+motion+action) and 40% (video+action); out of distribution 18/30 vs 6/30 for DreamZero and AMPLIFY; RoboTwin average 63.6% vs 44.8% for π0.5."
status: to-read
tier: A
tier_why: "Representative: predict 3D scene flow, not video, as the bridge from video pretraining to action; the matched ablation is clean"
idea: world-action-models
added: 2026-12-11
reviewed: 2026-12-11
cover: figs/fig1-overview.webp
related:
  - id: jerthesquare-flomo
    note: First author's announcement thread on X
  - id: vpp
    note: Uses video-diffusion features for actions; FloMo argues the prediction target should be motion, not video
  - id: vpp2
    note: Video-prediction WAM line; FloMo's VA/VMA ablations are the "predict video" side of this argument
  - id: dexforesight
    note: Also argues against explicit pixel prediction, distilling spatial (depth/hand-point) foresight into the policy instead
  - id: dream-what-i-can
    note: Another alternative to dense future video, planning with sparse visual subgoals
  - id: wam-ttt
    note: WAM that also leans on egocentric human video
  - id: dex4d
    note: Uses 3D object point tracks from a generated video as the policy interface, at test time rather than as a training target
  - id: robotwin-2
    note: Simulation benchmark used for the single-task comparison (Easy setting)
---

## Summary

World action models (WAMs) usually predict **future video** alongside actions. FloMo argues that this wastes capacity on texture, lighting and background, which never change the action.

Its proposal: keep the pretrained video backbone, but change the **prediction target** to **3D scene flow**, the 3D displacement of every tracked point since the first frame.

The trick that makes this cheap: render the flow as an RGB video and encode it with the **frozen Wan 2.2 VAE**. Flow tokens then live in the same latent space as video, so no new tokenizer is needed and only LoRA adapters (~161M params) are trained.

Headline findings, all on the same architecture and data:

| Comparison | Motion + action (FloMo) | Video + motion + action | Video + action |
|---|---|---|---|
| In-distribution avg (3 tasks × 15) | **91%** | 51% | 40% |
| Out-of-distribution (30 rollouts) | **18/30** | 2/30 | 2/30 |

Adding video **on top of** motion hurts. Human video is what drives the out-of-distribution wins.

## Method

![FloMo architecture and flow tokenization](figs/fig1-overview.webp)
*Paper Fig. 1: text, image and noised action/flow tokens go through the Wan 2.2 5B DiT; scene flow is rendered as RGB and encoded with the frozen video VAE.*

**Scene flow extraction (offline).**

- SpatialTrackerV2 tracks a 64×64 grid (4,096 points) through each 16-frame window.
- Tracks are expressed in the **first frame's camera**, so camera ego-motion drops out.
- The target is **cumulative** displacement $F_i = p_i - p_0$, smoother than per-frame velocity.
- Cost: ≈2.4 s per window on an L40S, ≈72 GPU-hours per hour of 30 fps video.

**Tokenization.** Each displacement axis is clipped to the dataset's 1st/99th percentile, scaled to [0, 1] and treated as an RGB channel, then encoded by the frozen Wan VAE.

{{viz: viz/flow-as-rgb.html height=420 caption="Illustrative · not paper data: change the scene's appearance and only the RGB frame changes; change the motion and only the flow colour changes"}}

**Model.**

- Backbone: Wan 2.2 5B text-image-to-video DiT, LoRA r=64 on all 30 blocks; VAE and umT5-XXL text encoder frozen.
- Actions: 20-D bimanual end-effector (per arm: position, 6D rotation, gripper), linear in/out projections.
- One flow-matching loss over flow, action (and video, in ablations), with a shared noise level.
- Robot input: front + two wrist cameras; flow and video are predicted for the **front view only**.

**Training.**

| Stage | Data | Loss | Steps |
|---|---|---|---|
| Mid-training | EgoVerse 0.65, MolmoAct2-YAM 0.125, in-house YAM 0.125, human 0.05, play 0.05 | flow on all; action on robot (λa = 0.1) | ≈14k, batch 512 |
| Fine-tuning | in-house YAM 0.75, play 0.25 | flow + action (λa = 1) | ≈1.5k, batch 256 |

**Data scale.** ~81 h EgoVerse (from a 1,362 h corpus), 10 h MolmoAct2-BimanualYAM, 3.7 h in-house YAM demos, 0.4 h play, 0.7 h in-house human video.

**Inference.** 10 UniPC steps, no CFG, execute all 16 actions, re-plan; asynchronous execution.

## Key Results

{{viz: viz/results.html height=480 caption="In-distribution (Fig. 2), out-of-distribution (Table I), RoboTwin (Fig. 3a) and the inverse-dynamics probe (Fig. 3b)"}}

**In-distribution (real bimanual YAM, 15 rollouts per task).**

| Task | FloMo | VMA | VA |
|---|---|---|---|
| Oven | 93 | 60 | 33 |
| Toolbox | 87 | 13 | 13 |
| Corn | 93 | 80 | 73 |

**Out-of-distribution (10 rollouts per task).**

| Shift | FloMo | DreamZero | AMPLIFY | No human video (n=5) |
|---|---|---|---|---|
| Unseen primitive: Close Cabinet | 6/10 | 5/10 | 6/10 | 0/5 |
| Unseen task: Pull String | **7/10** | 1/10 | 0/10 | 1/5 |
| Unseen object: Highlighter | **5/10** | 0/10 | 0/10 | 0/5 |

**RoboTwin (Easy, 50 demos, 100 episodes per task).** Average 63.6% vs π0.5 44.8%, FAST-WAM 41.0%, BC 19.2%; FloMo is best on all five tasks.

![RoboTwin and inverse-dynamics probe](figs/fig3-robotwin-idprobe.webp)
*Paper Fig. 3: (a) RoboTwin single-task success; (b) inverse-dynamics probe, action loss vs action-data scale.*

## What matters: Ablations

**Human video carries the generalization.** Same model without the ~81 h EgoVerse subset and 0.7 h in-house human video: OOD success drops 60% → 7%.

- It starts each task but fails the novel motion: touches the cabinet 2/5, never closes it; grasps the string 4/5, pulls it once.
- The authors text-searched the robot data: no cabinets, strings or markers. EgoVerse has all three motion classes ("close cabinet door under sink", "pull string from spool").

**Motion is easier to decode, mostly at low data.** Probe with **ground-truth** futures:

- 1% of action data: action loss 0.058 (flow) vs 0.074 (video), ≈22% lower.
- 10% and 100%: the gap "collapses to roughly 1–2%".

**Actions attend to motion.** In the VMA variant, action queries put ~55% of attention on motion tokens at late-middle layers; video falls to ~10% at the deepest layers; ≈3× more on motion overall.

![Action attention share per layer](figs/fig4-attention.webp)
*Paper Fig. 4: share of action-query attention to image, video and motion tokens per DiT layer (VMA variant).*

## Limitations (per the authors)

- Scene-flow extraction is an extra offline step for every clip.
- Motion and action are predicted jointly but not constrained to agree; distinct actions can produce the same scene motion.
- Flow is predicted for the front camera only, so occlusion in that view degrades it.
- Instruction grounding is weaker for unfamiliar objects or with similar distractors.
- The off-the-shelf tracker is noisy on occlusion-heavy clips, and those noisy tracks become training targets.

## Claude's Take

> [!claude] The clean result is the matched VA / VMA / MA ablation, not the baseline table
> Same Wan backbone, same LoRA, same data, only the target changes. Motion+action wins every in-distribution task (91 vs 51 vs 40) and every OOD task. That isolates the prediction target far better than the DreamZero / AMPLIFY comparison, where models differ in many ways.

> [!claude] "Adding video hurts" is surprising and only lightly tested
> VMA should, in principle, contain everything MA has. A 40-point drop from *adding* a target suggests capacity or loss-weighting interference (λv = 1 vs λf = 1, λa = 0.1 in mid-training) rather than video being intrinsically harmful. The paper doesn't sweep λv, so "video wastes capacity" is one plausible reading, not a demonstrated mechanism.

> [!claude] The probe says motion is a better *input* only when data is tiny
> At 10–100% of the action data, flow and video give nearly the same inverse-dynamics error (1–2% gap). So the big policy gains are more likely about what the model is asked to *predict* (forward dynamics, invariance to appearance) than about flow being a fundamentally more informative conditioning signal.

> [!claude] Read the OOD numbers as small-sample evidence
> 10 rollouts per condition (5 for the no-human-video ablation), single checkpoint, no confidence intervals. "18/30 vs 6/30" is a real gap; per-task differences like 6/10 vs 5/10 on Close Cabinet are not. The Pull String win (7/10 vs ≤1/10), traced to string-pulling in EgoVerse, is the most convincing human-video transfer example.

> [!claude] Scene flow is not free supervision
> ≈72 GPU-hours per hour of video for SpatialTrackerV2 is a real cost at internet scale, and tracker noise becomes training noise. Mid-training used ~81 h of the 1,362 h EgoVerse corpus; whether the recipe holds at 10–100× more human video is open.

> [!question] Inference time and hardware differ between sections
> §III-G says one planning cycle takes ≈0.7 s on an H100; Appendix I-C says ≈0.9 s on a B200. Both describe 10 denoising steps through the 5B trunk. Possibly different configurations (e.g., three-view robot input vs single view), but the paper doesn't say.

## Discussion Log

- **2026-12-11**: Initial write-up.

## My Notes

## Related Work to Read

- AMPLIFY (Collins et al., arXiv 2506.14198): same first author; 2D point tracks as the video–action intermediate, a baseline here
- DreamZero (arXiv 2602.15922): "World action models are zero-shot policies", the video-predicting WAM baseline
- FAST-WAM (arXiv 2603.16666): do WAMs need test-time future imagination? RoboTwin baseline
- TraceGen (arXiv 2511.21690) and 3PoinTr (arXiv 2603.08485): 3D trace / point-track world modeling, closest representation choices
- EgoVerse (arXiv 2604.07607): the egocentric human-video source

## TODO

- [ ] Check whether the code release includes the scene-flow extraction pipeline and mid-training data mixture
- [ ] Compare with AMPLIFY's numbers on its own benchmarks to see how much of the gain is 2D→3D vs tracks→dense flow
