---
type: paper
title: "Self-Adaptive VLA for Robust Robot Deployment"
short: Self-Adaptive VLA
authors: [Hongxin Zhang, Chunru Lin, Tsun-Hsuan Wang, Zhenjia Xu, Chuang Gan]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2609.30092
website: https://icefoxzhx.github.io/self-adaptive-vla/
code:
categories: [foundation-model]
keywords: [VLA, test-time adaptation, hardware shift, system identification, robot memory, flow matching, AdaLN, bimanual manipulation, dexterous hand, robustness evaluation]
tldr: "A post-training recipe that lets a memoryless flow-matching VLA compensate for miscalibrated hardware (actuation bias, mis-zeroed joint encoders). Rollouts under injected joint offsets are paired with expert demos whose actions are pre-compensated for the same offset; a small context encoder turns a whole failed trial into one token added to the DiT's AdaLN timestep conditioning, and tokens from several failed trials are simply summed. On four real tasks the shifted base policy falls to 5–8% average success; one trial of context brings it to 45–46%, summed context over up to 6 trials to 72.5–75%, vs 30–41% for Gated Memory Policy."
status: to-read
tier: B
tier_why: "Data recipe for hardware miscalibration; narrow"
added: 2026-12-11
reviewed:
cover: figs/fig1-teaser.webp
related:
  - id: robottt
    note: Cited as prior context-scaling work. RoboTTT keeps thousands of timesteps in test-time-trained fast weights within an episode; Self-Adaptive VLA compresses each whole failed trial into one token and carries it across trials
  - id: t2-z
    note: The same system-identification idea on a world model. T2-z fits one environment latent from 1–2 trajectories at test time; here an encoder predicts the latent from a failed rollout, no optimization at test time
  - id: tempo
    note: Both add history to a memoryless VLA. TEMPO summarizes the last seconds of the current episode (motion + proprioception); Self-Adaptive VLA summarizes previous failed trials
  - id: ode-policy
    note: Both use the policy's own commands as an input signal. Here the gap between commanded and sensed joints is what reveals actuation bias
---

## Summary

**Problem.** A VLA trained on one calibrated robot breaks when the hardware drifts. A joint that executes a few degrees off, or an encoder that reads off-zero, sends near-100% policies to near 0% (Table I). The policy sees only the current frame, so it repeats the same failure every trial.

**Idea.** Treat a failed trial as evidence about the hardware. Encode the whole failed rollout into a single **context token**, feed that token into the action head, and let the policy pre-compensate on the next trial. Tokens from several failed trials are **summed**, so each new failure narrows down the shift further.

**Main contribution.** A recipe that needs no new human demos:

- the training targets come from **synthetically shifted expert data**;
- the encoder plugs into any DiT-based VLA through **AdaLN**;
- the token is computed **once per trial**, so control-loop cost is unchanged.

![Paper Fig. 1: hardware shifts break a VLA (a); conditioning on its own failed trials fixes the grasp, then the insertion (b)](figs/fig1-teaser.webp)

{{video: https://icefoxzhx.github.io/self-adaptive-vla/static/videos/teaser.mp4 caption="Project page teaser video"}}

## Method

![Paper Fig. 2: (a) contextualized data from shifted rollouts + pre-compensated expert actions, (b) context encoder → token → AdaLN, (c) summing tokens across trials](figs/fig2-method.webp)

**Shift model.** Each shift is a constant per-joint offset δ, drawn once per episode and fixed across trials:

| Shift | What the robot does | What the policy senses |
|---|---|---|
| Actuation bias | $\hat q_{t+1} \approx a_t + \delta$ | true joints ($q_t = \hat q_t$), so the command–state gap shows δ |
| Joint encoder offset | $\hat q_{t+1} \approx a_t + \delta$ | shifted joints ($q_t = \hat q_t - \delta$), identical to training; δ is **only visible in the images** |

**Data recipe (no new teleoperation).**

1. Sample random δ and roll out the frozen base policy under it. These failed rollouts are the *context*.
2. Take a human demo from the original dataset and subtract δ from its actions (and shift its proprioception for encoder offsets). This is the *target*.
3. Train on (context rollout, compensated expert demo) pairs. The target always comes from human data, never from the failed rollout.

**Context encoder.**

- Input: a 15 s window of 3 camera streams, proprioception and actions.
- One DINOv3 CLS token per frame, plus a shared MLP token per interval for proprioception and actions.
- Two self-attention blocks with temporal RoPE, then a learned-query attention pool, giving **one token** $c \in \mathbb{R}^d$.
- $c$ is **added to the diffusion timestep embedding** before every AdaLN layer.
- Trained with the base policy's flow-matching loss; the VLM backbone is frozen.

**Iterative adaptation.** After trial $m$ fails, compute $c_m$ and run the next trial with $c_1 + \dots + c_m$. This works because the token space is close to linear in the shift (see below).

**Base policy.** Qwen-3.5-0.8B VLM encoder plus an 8-layer, 340M-parameter DiT flow-matching action expert. Every method is post-trained from this same base.

## Key Results

**Setup.** Four real tasks, 10–15 s each, all needing precise grasping and insertion:

- Transport Corn, Insert Tube and Cap Marker on 6-DoF Piper / Piper-X arms with grippers;
- Assemble Ring on two 7-DoF Marvin arms with a 20-DoF Wuji hand.

Each method gets 20 episodes per task, each with its own unseen shift. An episode succeeds if **any of up to 6 trials** succeeds, with a full reset between trials.

{{viz: viz/results.html height=640 caption="Success by task and shift type (Table I), success vs number of context trials (Fig. 6), new workstations and encoder ablation (Figs. 8–9)"}}

**Average success over 4 tasks (Table I):**

| Method | Actuation bias | Joint encoder offset |
|---|---|---|
| Base, calibrated hardware | 88.8 | 88.8 |
| Base, shifted | 7.5 | 5.0 |
| Base + Shift Data (fine-tuned on rollouts, no encoder) | 10.0 | 15.0 |
| Gated Memory Policy (same contextualized data) | 30.0 | 41.3 |
| **Self-Adaptive VLA, 1 trial of context** | **45.0** | **46.3** |
| **+ summed tokens (up to 6 trials)** | **72.5** | **75.0** |

In recovery-ratio terms, that is 46–49% of the lost performance back after one trial and **80–84%** with summed tokens.

**New workstations (Fig. 9, Assemble Ring, no calibration):** base 95 / 70 / 10% on the training / new #1 / new #2 stations. Self-Adaptive VLA with up to 2 trials of context gets 95 / 90 / 50%.

**Token space (Fig. 7, Insert Tube):**

- Mean tokens for $+\delta$ and $-\delta$ on the same joint have cosine −0.987 to −0.991; across different joints the cosine is ≈0.
- Six principal components (one per shift axis) carry 99.8% of the variance and the seventh 0.05%.
- Within-type spread is 0.27 against a mean distance of 10.27 between type centroids.

![Paper Fig. 7: (a) cosine between per-axis mean tokens: ± of the same joint are opposite, different joints orthogonal; (b) PCA of tokens](figs/fig7-token-space.webp)

## What matters: Ablations

Context-encoder ablation on Cap Marker (Fig. 8, success %):

| Variant | Actuation bias | Encoder offset |
|---|---|---|
| Ours (CLS token per frame + proprio/actions) | 70 | 60 |
| − Proprios (video only) | **45** | 55 |
| All Patch Tokens (full DINOv3 grid) | 70 | 65 |

- **Proprioception matters most for actuation bias**: there the command-vs-state gap directly exposes δ.
- **Under encoder offset, proprioception adds little**: it looks the same as in training, so the shift has to be read from video.
- **Denser visual tokens don't help**: one CLS token per frame is enough to encode the failure.

**More context trials.** On Cap Marker, success climbs to 70% (actuation bias) and 60% (encoder offset) as context accumulates. GMP plateaus at 20% after 1–2 trials (Fig. 6). The authors blame GMP's fixed attention window, which overwrites older context.

![Paper Fig. 5: qualitative self-correction on Cap Marker and Insert Tube: each trial fixes the failure the previous one exposed](figs/fig5-qualitative.webp)

## Limitations (per the authors)

- **Only shifts in joint space.** Actuation bias and encoder offsets are covered; camera calibration and other environment changes are not.
- **No adaptation within a trial.** The token is fixed for the whole trial, so the robot must fail at least once.
- **Failures must be safe.** That assumption breaks where a failed attempt can damage hardware.

## Claude's Take

> [!claude] The real trick is the data recipe, not the encoder
> The method gets supervised targets for free because δ is known when it is injected: subtract it from expert actions and you have the "correct" compensated demo. This is Rapid Motor Adaptation-style system identification (cited [16], [25]) moved onto a VLA with real-robot rollouts instead of simulation. It also explains why the "Base + Shift Data" baseline barely moves (7.5 → 10%): without context, the same observation maps to many different correct actions.

> [!claude] The shift model is narrow, and the only unmodeled test is small
> Every trained and tested shift is a *constant additive joint offset*. Real wear also brings backlash, gain changes, friction and tendon slack, none of which were tested. The one out-of-model check is the workstation transfer:
> - one task, Assemble Ring;
> - at most 2 trials of context;
> - the episode count is not stated.
>
> There, new station #2 recovers to 50%, not ~90%.

> [!claude] Summing tokens works because the encoder learned something close to a linear δ readout
> With ± on the same joint at cosine −0.99, different joints orthogonal, and exactly 6 dominant components for 6 shift axes, the token behaves like an embedding of δ. A failure on trial 2 then reports the *residual* shift, so adding tokens adds up compensation.
>
> One subtlety: the encoder was trained only on rollouts of the **base** policy. Later-trial context comes from the *already-adapted* policy. That it still works is good evidence the token measures the hardware rather than a particular failure pattern.

> [!claude] Read the headline numbers as "any of 6 trials"
> 72.5–75% means the task succeeded in at least one of up to six attempts, with full resets in between. That is the right metric for one-time calibration on a new station. The token can then be reused, as the paper says for workstations. It is not the per-attempt reliability of the adapted policy. The single-trial numbers (45–46%) are closer to that, and they are a fairer head-to-head with GMP (30–41%).

> [!question] How was the "1 trial" row run, and what does Base get with 6 trials?
> The Table I header says every run is allowed up to 6 trials. Yet the "Self-Adaptive VLA (Ours)" values equal the 1-trial point of Fig. 6 on Cap Marker, and the intro calls them "after a single trial". It is unclear whether Base, Base + Shift Data and the nominal base (e.g. Insert Tube 75%) were also scored as any-of-6, or with one attempt.

> [!question] Workstation numbers differ between the paper and the project page
> The paper reports new station #2 at 10% → 50% (Fig. 9). The project page shows a separate 5-episode demo of the same station: base 0/5, then 2/5 after one failed trial and 5/5 after two. These are probably curated demos rather than the evaluation set.

## Discussion Log

- **2026-12-11**: Initial write-up.

## My Notes

## Related Work to Read

- **Gated Memory Policy** (Gao, Liu, Li, Song, arXiv 2604.18933): the main baseline, cross-attention memory across trials.
- **RMA: Rapid Motor Adaptation** (Kumar et al., 2021) and **in-hand rotation via RMA** (Qi et al., CoRL 2022): the sim-based ancestors of the "infer the environment from history" idea.
- **Implicit Kinematic Policies** (Ganapathi et al., ICRA 2022): how joint-encoder offsets in training data hurt policies.

## TODO

- [ ] Check whether the code / contextualized-data pipeline gets released
- [ ] Compare with [[t2-z]]: amortized (encoder) vs optimized (per-environment latent) system identification
