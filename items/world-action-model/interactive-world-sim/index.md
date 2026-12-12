---
type: paper
title: "Interactive World Simulator for Robot Policy Training and Evaluation"
short: Interactive World Simulator
authors: [Yixuan Wang, Rhythm Syed, Fangyu Wu, Mengchao Zhang, Aykut Onol, Jose Barreiros, Hooshang Nayyeri, Tony Dear, Huan Zhang, Yunzhu Li]
year: 2026
venue: RSS
arxiv: https://arxiv.org/abs/2603.08546
website: https://www.yixuanwang.me/interactive_world_sim/
code: https://github.com/WangYixuan12/interactive_world_sim
categories: [world-action-model]
keywords: [world model, interactive world model, action-conditioned video prediction, consistency model, policy evaluation, synthetic data, play data, imitation learning, bimanual manipulation]
tldr: "A small action-conditioned video model (CNN encoder, consistency-model decoder and dynamics in a 2D latent) trained per task on ~600 play episodes. It runs at 15 FPS on one RTX 4090, stays stable for 10+ minutes, and beats Cosmos, UVA, Dreamer4 and DINO-WM on every metric (FVD 243 vs 799 for Cosmos). Policies trained on 100 simulated demos score close to 100 real demos (DP 87.9% vs 90.3%), and sim-vs-real policy scores correlate at r = 0.85–0.99."
status: to-read
tier: B
tier_why: "Small per-task video model as an evaluator; physics twins reach similar correlations"
idea: wm-evaluation
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: 3d-world-simulator
    note: The 3D follow-up from the same lab; replaces the 2D image latent with a voxel latent so views stay consistent and touch can be added. Uses IWS as a baseline
  - id: ctrl-world
    note: Same two uses (policy evaluation, synthetic training data) but with a large pretrained video diffusion model on DROID; IWS cites it as too heavy for interactive use
  - id: real2sim-eval
    note: Same lab, same evaluation question (does sim score predict real score?) answered with Gaussian splats + spring-mass physics; r = 0.901 on rope routing and 0.915 on push-T vs 0.8455 and 0.8553 here
  - id: worldlabs-r2s2r
    note: Industry version of "train and evaluate policies in a world built from real data", via reconstruction rather than a learned video model
  - id: agentic-real2sim2real
    note: Kaifeng Zhang / Yunzhu Li; also generates policy training data off-robot, but in an agent-built MuJoCo scene instead of a learned simulator
  - id: t2-z
    note: Also an action-conditioned video world model judged by downstream use; T2-z adds a latent for hidden physics, IWS trains one small model per task
  - id: vpp2
    note: The other end of the scale; a 14B video model used as a policy backbone, versus a 176 MB per-task simulator
  - id: wam-ttt
    note: Video world models in a policy loop; IWS keeps world model and policy separate and only simulates
---

## Summary

### Problem

Action-conditioned video models could replace a physics simulator for robot learning. In practice they are either:

- **too slow** (big diffusion models, many sampling steps, GPU clusters), or
- **unstable** over long rollouts, because errors pile up.

So they are rarely used for the two jobs that need long, interactive rollouts: **collecting demos** and **evaluating policies**.

### Idea

Build a small, fast, task-specific world model from a few hours of real play data.

- Encode each frame into a **compact 2D latent**.
- Use **consistency models** for both the image decoder (3 steps) and the latent dynamics (1 step).
- Train with **noisy context** so the model tolerates its own past predictions.

### Contributions

1. **Interactive World Simulator**: 15 FPS on a single RTX 4090, stable for more than 10 minutes, across rigid, deformable, articulated and pile tasks.
2. **Data generation**: people teleoperate inside the model; policies trained on that data match policies trained on the same amount of real data.
3. **Policy evaluation**: scores in the model correlate strongly with real-world scores.

Accepted at RSS 2026. Your brief says it won Best Student Paper at the RSS 2026 Workshop on Robot World Models (see question below).

![](figs/fig1-overview.webp)
*Paper Fig. 1: play data on six ALOHA tasks (left) → interactive action-conditioned model (middle) → data generation and policy evaluation (right).*

{{video: https://youtu.be/H6Um4zZYm5Y caption="Project video (YouTube link from the project page)"}}

## Method

{{viz: viz/pipeline.html height=620 caption="IWS stages, inference window and cost facts (click a block; the window toy is illustrative; drawn by Claude)"}}

![](figs/fig2-method.webp)
*Paper Fig. 2: Stage 1 autoencoder (CNN encoder, consistency decoder), Stage 2 action-conditioned consistency dynamics, rolled out autoregressively.*

### Stage 1: autoencoder

- **Encoder**: a CNN maps a 128 × 128 RGB frame to a 2D latent; each latent vector is L2-normalized.
- **Decoder**: a consistency model, trained CTM-style. It maps a noisier image to a less noisy one, conditioned on the latent.
- 3 denoising steps at inference.

### Stage 2: dynamics (autoencoder frozen)

- Latents of a clip are stacked into a C × T × H′ × W′ tensor.
- **Only the last frame is fully noised**; the model denoises it given history latents and actions.
- Architecture: Conv3D blocks with FiLM on action and noise-level embeddings, then spatial and temporal attention.
- **1 step** at inference.

The key trick for long horizons: **add small noise to the context during training**. At rollout time the context is the model's own (imperfect) output.

### Inference

1. Encode the first real frame.
2. Append a noisy latent; denoise it with the action → next latent.
3. Slide the window: drop the oldest latent once the context is full, so cost per frame stays flat.
4. Decode each latent to an image.

### Data and cost

| | Value |
|---|---|
| Real data per task | ~600 play episodes × 200 steps, ~6 h by one person |
| Sim data (MuJoCo T Pushing) | 10,000 scripted random episodes |
| Model size (Mug Grasping) | 176.02 MB |
| Training | ~6 h (stage 1) + ~12 h (stage 2) on one H200 |
| Inference | 15 FPS on one RTX 4090 |

**The data recipe matters as much as the model** (supplement). Play data deliberately covers contact modes, e.g. 8 pushing modes for T Pushing, and failures, e.g. failed grasps for Mug Grasping, so the model can predict failure too.

### Action spaces are kept small

| Task | Action |
|---|---|
| Mug Grasping, Rope Collecting | 4-D: one arm's xyz + gripper |
| T Pushing, Pile Sweeping | 4-D: planar xy for two arms, grippers closed |
| Rope Routing | 8-D: xyz + gripper × 2 arms |
| Box Packing | 14-D joint targets |

## Key Results

{{viz: viz/results.html height=560 caption="Video prediction (Table I + per-task supplement), data-mixture end points, sim–real correlation vs 3D World Simulator, and how IWS scores as a baseline there"}}

### Video prediction

Over 192-step (19.2 s) action-conditioned rollouts on 6 real tasks + 1 sim task:

| Metric | IWS | Dreamer4 | Cosmos | UVA | DINO-WM |
|---|---|---|---|---|---|
| PSNR ↑ | **25.82** | 20.81 | 18.91 | 17.87 | 17.79 |
| LPIPS ↓ | **0.051** | 0.163 | 0.224 | 0.272 | 0.270 |
| FVD ↓ | **243.20** | 1747.26 | 799.34 | 2213.29 | 1752.57 |

- Best on all 7 metrics, on every task in the supplementary per-task table.
- All baselines were trained or fine-tuned by the authors on the same data.

### Data generation for policy training

![](figs/fig5-data-mixture.webp)
*Paper Fig. 5: task-score posteriors for DP, ACT, π0 and π0.5 as the 100-episode training set moves from 100% simulator to 100% real data.*

Average task score at the two ends of the sweep (from the text):

| Policy | 100% simulator data | 100% real data |
|---|---|---|
| DP | 87.9% | 90.3% |
| ACT | 76.2% | 73.6% |
| π0.5 | 73.1% | 88.8% |

- Real-world points use 10 trials each; MuJoCo points 100.
- **Scaling** (Fig. 6, MuJoCo T Pushing): ACT and DP trained on 5–100 demos from the world model follow the same curve as demos from MuJoCo itself.

### Policy evaluation

![](figs/fig7-correlation.webp)
*Paper Fig. 7: task score in the world model vs the real world, one point per checkpoint of DP, ACT, π0 and π0.5, 20 initial configurations each.*

| Task | Pearson r |
|---|---|
| T Pushing | 0.8553 |
| Rope Routing | 0.8455 |
| Mug Grasping | 0.8869 |
| Pile Sweeping | 0.9908 |

Except on T Pushing, the fitted lines sit slightly above the diagonal: **policies score a bit higher in the model than in reality**.

## Limitations (per the authors)

From the supplement:

- **Short context window** (compute and data limits), so heavy occlusion and moving cameras are hard.
- **No explicit multi-view consistency**, which can cause inconsistencies in long rollouts. [[3d-world-simulator]] is the follow-up that addresses this.
- Future work: scaling with more data and compute.

## Claude's Take

> [!claude] A small per-task model is the point, not a limitation to hide
> IWS is the opposite bet to [[ctrl-world]] or [[vpp2]]: no web-scale pretraining, one ~176 MB model per task, ~6 h of play data.
> - That buys speed (15 FPS on a gaming GPU) and long stability.
> - It also means a new task needs new play data and a new model, and the action spaces are cut down to 4–14 D.
> - It is a cheap, learned "digital twin" of one setup, not a general simulator.

> [!claude] Coverage of the play data is doing a lot of work
> The supplement spells out scripted contact modes and deliberate failure modes per task.
> - A policy evaluated in the model can only be judged fairly on behaviour the play data covered.
> - A policy that fails in a new way may get an optimistic score. The upward bias on three of four tasks fits that.
> - So "evaluate in the world model" works best for ranking checkpoints of similar policies, which is exactly what Fig. 7 tests.

> [!claude] "Comparable to real data" is true for DP and ACT, not π0.5
> - DP: 87.9% vs 90.3%. ACT: 76.2% vs 73.6%. These are close.
> - π0.5: 73.1% vs 88.8%, a 15.7-point gap that the text softens to "robust performance".
> - With 10 real trials per point, a few points either way is noise; 15.7 probably is not.

> [!claude] A learned model and a physics twin reach similar correlations
> [[real2sim-eval]] (same lab) evaluates policies in Gaussian splats + spring-mass twins and reports r = 0.901 on rope routing and 0.915 on push-T.
> - IWS gets 0.8455 and 0.8553 on similarly named tasks, with no physics engine and no scanning.
> - Setups and policies differ, so this is a rough comparison. But a learned per-task video model is not far behind a hand-built twin.

> [!claude] The successor paper tells a different story about IWS
> In [[3d-world-simulator]] (same lab), IWS is retrained to predict depth and several views, and scores PSNR 12.59, worst of all video baselines, versus 25.82 here.
> - Different tasks, outputs and cameras, so not a contradiction.
> - But it shows IWS's strength is single-view prediction on the setup it was built for.

> [!question] Is the RSS workshop award documented anywhere?
> Your brief says Best Student Paper at the RSS 2026 Workshop on Robot World Models. The project page, arXiv and RSS proceedings pages do not mention it, and a web search did not find it. Worth a link if you have one.

> [!question] Which error bars are in Fig. 7?
> The main text says Clopper-Pearson intervals. The supplement (Sec. VI) says normal-approximation 95% intervals, 1.96·σ/√n. The scores are continuous (IoU, counts), which fits the supplement's version.

> [!question] What does the data-mixture "average" cover?
> The DP / ACT / π0.5 numbers are called "average task scores". Fig. 5 has an "Average [Real]" panel, so they may average only the four real tasks, not the MuJoCo one. The text does not say.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- Consistency Trajectory Models (Kim et al., 2023): the training recipe behind the decoder.
- Dreamer4: training agents inside scalable world models (Hafner et al., 2025): the strongest pixel-metric baseline here.
- Evaluating Gemini Robotics policies in a Veo world simulator (Gemini Robotics Team, 2025): the large-model version of policy evaluation.
- A careful examination of large behavior models (Barreiros et al., 2025): source of the Bayesian violin-plot protocol.

## TODO

- [ ] Try the interactive demo on the project page (T pushing, rope routing, mug grasping, pile sweeping)
- [ ] Check the code for the context-window length
