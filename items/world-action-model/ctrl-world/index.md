---
type: paper
title: "Ctrl-World: A Controllable Generative World Model for Robot Manipulation"
short: Ctrl-World
authors: [Yanjiang Guo, Lucy Xiaoyang Shi, Jianyu Chen, Chelsea Finn]
year: 2026
venue: ICLR 2026
arxiv: https://arxiv.org/abs/2510.10125
website: https://ctrl-world.github.io/
code: https://github.com/Robert-gyj/Ctrl-World
categories: [world-action-model]
keywords: [world model, action-conditioned video prediction, policy evaluation, synthetic data, video diffusion, Stable Video Diffusion, multi-view prediction, DROID, VLA, pi0.5]
tldr: Fine-tunes Stable Video Diffusion on DROID into an action-conditioned world model that jointly predicts two third-person views and the wrist view, with pose-conditioned memory and frame-level action conditioning, so off-the-shelf π0 / π0-FAST / π0.5 policies can roll out in imagination. Imagined instruction-following rates track real ones (fit y = 0.87x − 0.04 over 3 policies × 7 tasks) but success is underestimated; fine-tuning π0.5 on human-selected imagined successes raises success on new instructions and objects from 38.7% to 83.4%.
status: to-read
tier: A
tier_why: "Representative: a world model that speaks the VLA's input format, so you can evaluate and improve policies in imagination"
idea: wm-evaluation
added: 2026-12-07
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: vpp
    note: Same first author and the same Stable Video Diffusion backbone; VPP uses the video model's predictive features inside the policy, Ctrl-World uses it as a simulator for an external policy
  - id: vpp2
    note: Same first author; follow-up on video-prediction policies, the policy-side counterpart to this world model
  - id: code-as-world
    note: Opposite route to a "world" for robots, an executable simulator recovered by an agent instead of a learned video model; trades visual realism for exact, checkable labels
---

## Summary

Generalist VLA policies are expensive to **evaluate** (many real rollouts per task and policy) and to **improve** (new expert demonstrations for each failure mode). A world model that the policy can act inside would make both cheap. The authors argue earlier action-conditioned video models (IRASim, WPE) can't play this role for modern VLAs: they predict a single third-person view (VLAs also need the wrist camera), follow actions loosely, and drift over long rollouts.

**Ctrl-World** fine-tunes the 1.5B **Stable Video Diffusion** model on all ~95k **DROID** trajectories into a world model built for **policy-in-the-loop** rollouts:

1. **Multi-view joint prediction**: two third-person views plus the wrist view are denoised together, which the authors credit with fewer contact hallucinations.
2. **Pose-conditioned memory retrieval**: 7 sparse history frames, each tagged with its arm pose, so the model can re-anchor on past frames taken from a similar pose.
3. **Frame-level action conditioning**: each future frame cross-attends to its own target end-effector pose.

An unmodified π0 / π0-FAST / π0.5 (DROID checkpoints) then alternates with the model: 1 s action chunk in, 1 s of three predicted views out, for 20+ s. The paper uses this for (1) **evaluation**: imagined instruction-following rates track real ones on a new lab setup with new camera placements, and (2) **improvement**: fine-tuning π0.5 on imagined successes lifts success on new instructions/objects from **38.7% to 83.4%**.

![Ctrl-World overview](figs/fig1-overview.webp)
*Paper Fig. 1*

## Method

{{viz: viz/pipeline.html height=640 caption="Policy-in-the-loop rollout and the two downstream uses (drawn by Claude, clickable)"}}

- **Backbone and training.** SVD 1.5B with spatial/temporal transformers; the only new weights are a 3-layer MLP mapping 7-D Cartesian actions to 1024-D. Each frame holds three 192×320 views (latent 24×40), so a sample is B × (7 history + 5 future) × (3×24×40) tokens. Trained with an $x_0$-prediction diffusion loss, lr 1e-5, 100k steps, batch 64, on 2×8 H100 for 2–3 days. DROID includes ~19k failed trajectories, which the authors consider important for simulating failures.
- **Memory.** $k=7$ history frames at 1–2 s spacing, each noised independently during training. History poses and future action poses are concatenated and injected by **frame-wise cross-attention** in the spatial transformer (Fig. 2). Fig. 4 shows the prediction for t = 4 s attending most to an earlier frame with the same pose.
- **Action interface.** The π policies output joint velocities; the world model wants end-effector poses. A 2-layer MLP adapter (trained on DROID) predicts future joint configurations, forward kinematics turns them into Cartesian poses, and the 15-step (1 s) chunk is downsampled to 5 conditioning steps. Short chunks are padded with dummy actions.
- **Judging rollouts.** Every imagined trajectory is labeled by **humans** against per-task criteria for "instruction following" and "success" (Appendix B). VLM judges are left to future work.
- **Improvement loop** (Algorithm 1). The policy is nearly deterministic for a fixed scene, so diversity comes from paraphrasing the instruction with an LLM or resetting the arm to a random start pose via a linear-interpolation planner. 400 rollouts per task → 25–50 human-selected successes → fine-tune π0.5-DROID for 2k steps (4 H100) with plain action regression.

![Architecture](figs/fig2-architecture.webp)
*Paper Fig. 2: sparse history + noised future frames; frame-level cross-attention to history poses and action-chunk poses*

![Controllability and ablations](figs/fig4-controllability.webp)
*Paper Fig. 4: different action chunks from the same start give centimeter-level different rollouts; without memory the prediction blurs (blue), without frame-level pose conditioning the gripper ends in the wrong place (purple)*

## Key Results

{{viz: viz/results.html height=600 caption="Real vs imagined evaluation, video quality and policy improvement (redrawn by Claude from Paper Tables 1–7 and Fig. 7/9, hoverable, with table views)"}}

**World-model quality** (Table 1, 10 s rollouts of 10 × 1 s chunks, 256 DROID validation clips, third-person camera):

| Model | PSNR ↑ | SSIM ↑ | LPIPS ↓ | FID ↓ | FVD ↓ |
|---|---|---|---|---|---|
| WPE-Single-View | 20.33 | 0.772 | 0.131 | 25.50 | 156.4 |
| IRASim-Single-View | 21.36 | 0.774 | 0.117 | 26.46 | 138.1 |
| Ctrl-World-Single-View | 21.27 | 0.793 | 0.110 | **23.47** | 127.5 |
| **Ctrl-World** | **23.56** | **0.828** | **0.091** | 25.00 | **97.4** |

- **Ablations** (Table 2): removing frame-level conditioning hurts most (third-view FVD 97.4 → 122.7; wrist 127.1 → 179.1), then joint multi-view prediction (wrist FVD → 158.1), then memory (third 105.5, wrist 133.1).
- **Policy evaluation** (Fig. 7, Table 3; 3 policies × 7 tasks on the authors' own DROID setup, zero-shot for the world model): imagined vs real fits are **y = 0.87x − 0.04** for instruction following and **y = 0.81x − 0.11** for success. Averaged over the 7 tasks (my computation from Table 3), the ordering π0 < π0-FAST < π0.5 holds in both, but imagined success is lower in **all 21** cells: e.g. π0.5 Close-laptop 70% real vs 5% imagined, Drawer 80% vs 30%.
- **Policy improvement** (Fig. 9, Tables 4–7): spatial instructions 28.75% → 87.5%, shape 43.7% → 91.3%, towel-fold direction 57.5% → 80%, novel objects (glove, stapler) 25% → 75%; average **38.7% → 83.4%**. The paper's "+44.7%" is this absolute difference in points.

![Real vs imagined π0.5 rollouts](figs/fig6-real-vs-imagined.webp)
*Paper Fig. 6: same initial observation, π0.5 in the real world (yellow) and in Ctrl-World (green), 20 interactions each*

{{video: https://ctrl-world.github.io/media/videos/comparison/figure8_0_gt.mp4 caption="Project page: π0.5 'pick blue block and place on white plate', real-world execution"}}

{{video: https://ctrl-world.github.io/media/videos/comparison/figure8_0_pred.mp4 caption="Project page: the same task rolled out inside Ctrl-World"}}

> [!question] How many trials per cell?
> Table 3 and Tables 4–7 report rates in steps of 0.05, which suggests 20 trials per policy-task cell and per sub-task, but the paper never states the trial counts for either the real or the imagined rollouts. Also unclear: whether WPE and IRASim were retrained on the same DROID split (the text only says Ctrl-World gets a single-view variant "for a fair comparison"). Refitting Table 3 gives 0.873x − 0.044 (matches) and 0.820x − 0.108 for success (the paper prints 0.81x − 0.11).

## Limitations (per the authors)

- Fails on tasks needing precise interactions or long-horizon reasoning, and is sensitive to the initial observation.
- Low-level execution is modeled poorly: collisions, objects sliding away, rotations (the laptop lid in Fig. 6), and policies' retry behavior after a failure, which is mostly outside DROID's distribution.
- The improvement experiments target **instruction following** only; the authors expect the model is not accurate enough to raise low-level success on instructions the policy already follows.
- Rollouts are judged by humans; automatic reward models are future work.

## Claude's Take

> [!claude] The evaluation result is about intent, not success
> The headline "accurately rank policy performance" rests on three policies whose ordering is large and already known (π0.5 averages 82% instruction following in the real world vs 52% and 37%), and the paper reports only regression fits, no rank or correlation statistic and no trial counts. Imagined success is below real success in every one of the 21 cells, and collapses on contact-heavy tasks (Close-laptop: 15/50/70% real → 0/0/5% imagined). So Ctrl-World is a useful **instruction-following** probe ("does the policy reach for the right thing?"), which the authors say themselves, but it is not yet a substitute for real success-rate evaluation, nor tested on the harder case of telling apart two close policies or two checkpoints of the same one.

> [!claude] The +44.7 is real but uncontrolled
> 38.7% → 83.4% from zero real data is the most striking number in the paper, but read what it measures: absolute points on new phrasings and objects, with the synthetic data generated from initial observations of the downstream tasks themselves (the paper doesn't describe a held-out scene), after humans picked 25–50 successes out of 400 imagined rollouts per task. There is no baseline at matched data budget (e.g. 25–50 real teleop demos, or the same rollouts without filtering), no ablation of rephrasing vs arm resets, and no check that unrelated skills don't regress. "Policy improvement in imagination" here is really *test-scene adaptation with a human-in-the-loop filter*, where the world model's job is to produce correct-looking frames for behavior the policy could almost already do.

> [!claude] What is genuinely new: a world model that speaks the VLA's input format
> The pieces each have precedents (SVD fine-tuning, frame-level action conditioning from IRASim, history frames), but getting an **unmodified** π0.5 to run closed-loop for 20 interactions requires all of them at once: the wrist view, the joint-velocity → Cartesian adapter, and pose-anchored memory. The ablations back the design (frame-level conditioning is the largest effect, the wrist view next). Note that the single-view Ctrl-World already beats IRASim and WPE on FVD (127.5 vs 138.1 / 156.4), so part of the gap to baselines is training recipe, not multi-view. FID is mixed: the single-view variant scores best there.

> [!claude] Learned video world vs executable world
> Compared with [[code-as-world]], Ctrl-World gets photorealism and zero-shot transfer to a new lab and camera placement from one large dataset, but no state, no physics constraints and no way to compute whether a rollout succeeded, hence a human labels every trajectory, and contact outcomes (laptop lids, drawers) are where it is least reliable. Code-as-World has the opposite profile: exact labels for free, limited to what a rigid-body simulator can express. For using a world model as a *data and reward source*, the automatic success check is the bottleneck this paper leaves open.

## Discussion Log

<!-- After each discussion with Claude, append conclusions here with the date -->

- **2026-12-07**: Initial write-up.

## My Notes

## Related Work to Read

- **Action-conditioned robot world models (baselines)**: IRASim (Zhu et al., 2024); WPE, "Evaluating robot policies in a world model" (Quevedo et al., 2025); WorldEval (Li et al., 2025); 1X World Model
- **Video models for robot data/policies**: DreamGen; Gen2Act; UniSim ("Learning interactive real-world simulators"); Video Prediction Policy ([[vpp]]); Unified Video Action model
- **Policy evaluation**: SIMPLER (evaluating real-world policies in simulation); RoboArena
- **Backbones and data**: Stable Video Diffusion; DROID; π0.5; Genie 3; Cosmos

## TODO

- [ ] Check the code release for the per-cell trial counts behind Table 3 and Tables 4–7
- [ ] Read WorldEval and WPE to see whether either reports rank correlation on closer policy pairs
