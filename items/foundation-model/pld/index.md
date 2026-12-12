---
type: paper
title: "Probe, Learn, Distill: Self-Improving Vision-Language-Action Models with Data Generation via Residual RL"
short: PLD
authors: [Wenli Xiao, Haotian Lin, Andy Peng, Haoru Xue, Tairan He, Yuqi Xie, Fengyuan Hu, Jimmy Wu, Zhengyi Luo, "Linxi \"Jim\" Fan", Guanya Shi, Yuke Zhu]
year: 2026
venue: ICLR
arxiv: https://arxiv.org/abs/2511.00091
website: https://wenlixiao.com/self-improve-VLA-PLD
code:
categories: [foundation-model, reinforcement-learning]
keywords: [VLA, VLA post-training, residual RL, self-improvement, off-policy RL, RLPD, data generation, LIBERO, SimplerEnv, real-world RL]
tldr: Freezes a VLA, trains a small per-task residual policy on top of it with sample-efficient off-policy RL, collects successful trajectories that start with the VLA acting alone and end with the residual taking over, and distills them back into the VLA with plain SFT. On LIBERO (Spatial/Object/Goal) this lifts π0 from 93.4 to 97.2 and OpenVLA from 91.8 to 99.2; in LIBERO-90 coverage experiments it beats human data on seen tasks while roughly tying it on unseen ones.
status: to-read
tier: A
tier_why: "Representative: residual RL on a frozen VLA, then distill successes back; the most practical recipe here"
idea: steer-frozen-vla
added: 2026-12-07
reviewed:
cover: figs/fig3-overview.webp
related:
  - id: enpire
    note: Follow-up by the same first author and group; its real-world RL path reuses the PLD-RL pipeline (SERL-style async, RLPD-style demo/online mixing) and claims to beat PLD as a "human-in-the-loop" baseline
  - id: aspire
    note: Same NVIDIA GEAR group; self-improvement through a coding agent and skill library instead of RL-generated data
  - id: pear
    note: Also RL post-training of a robot foundation model evaluated on LIBERO, but RL directly on a VLM with binary reward rather than residual RL plus SFT distillation
---

## Summary

The standard way to adapt a VLA to a task is SFT on teleoperated demonstrations. The paper argues that these demonstrations are expensive and, more importantly, **decoupled from the policy being trained**: humans don't visit the states the VLA actually drifts into, so the fine-tuned model lacks recovery behavior there. The question it poses is whether a VLA can improve from data it generates itself with RL, and whether that data can match or beat human data both in and out of distribution.

**PLD** (Probe, Learn, Distill) is a three-stage, architecture-agnostic recipe:

1. **Specialist acquisition.** Freeze the VLA $\pi_b$ and train a lightweight Gaussian **residual** policy $\pi_\delta$ per task with off-policy RL (sparse 0/1 reward). Executed action: $\bar a = a_b + a_\delta$.
2. **Data collection with base-policy probing.** Let the VLA act alone for a random number of steps, then let the residual take over. The resulting successes contain recovery behavior from states the VLA itself reaches.
3. **Distillation.** Standard multi-task SFT of the VLA on these trajectories (flow-matching π0, OpenVLA(-OFT), Octo).

Headline claims: ~99% on LIBERO, "over 50% gains" on SimplerEnv, 100% on real Franka tasks, and a bimanual YAM GPU insert/unplug loop that runs for an hour without resets. The project page and arXiv v1 PDF are the same 26-page document (main text plus appendices A–D); notes are from that.

![PLD overview](figs/fig3-overview.webp)
*Paper Fig. 3*

{{video: https://wenlixiao.com/self-improve-VLA-PLD/assets/videos/pld-teaser.mp4 caption="Project page teaser"}}

## Method

{{viz: viz/pipeline.html height=610 caption="PLD stages (click for details) and an illustration of base-policy probing (drawn by Claude)"}}

- **Residual RL warm-started by the VLA** (Sec. 3.1, Alg. 1). RLPD-style hybrid replay: the offline buffer holds 50 successful base-policy rollouts per task, and each minibatch draws equally from offline and online buffers. The critic is pre-trained with Cal-QL on that buffer, and the first 100 episodes are collected with $\pi_b$ alone. The residual is bounded to $[-\xi,\xi]$ ($\xi=0.5$ on LIBERO, 0.1 suggested for SimplerEnv). **There is no BC/behavior-constraint term in the actor loss**; staying near the VLA comes only from the residual parameterization and the action scale.
- **Base-policy probing** (Sec. 3.2). Takeover time $T_\text{base}\sim U[0,\alpha T]$. Saved trajectory: VLA actions before $T_\text{base}$, VLA+residual actions after. The residual is also *trained* from these probed initial states (probing steps are not stored in the replay buffer). The motivation: pure RL-expert data is optimal but narrow and far from the VLA's own behavior (Fig. 10); probed data stays near the VLA's distribution and contains recoveries.
- **Distillation** (App. C.2). LoRA rank 32 on 8× L40, default π0 / OpenVLA-OFT hyperparameters. Comparisons across data sources use identical data volume and training budget.
- **Implementation.** SERL framework; SAC, 3-layer MLP actor, two LayerNorm Q-functions, ResNet-10 encoder (Table 5). Real robot: Franka at 20 Hz with wrist + side cameras, a ResNet-10 success classifier per task, auto-reset for cube pick-up.

## Key Results

{{viz: viz/results.html height=540 caption="Benchmarks, LIBERO-90 task-coverage study and real-robot results (redrawn by Claude from Tables 1–3, 6 and Sec. 4.4; hoverable, with table views)"}}

| LIBERO (SR %) | Spatial | Object | Goal | Avg |
|---|---|---|---|---|
| π0 (SFT) | 95.2 | 97.6 | 87.4 | 93.4 |
| π0 w/ PLD | 97.7 | 98.5 | 95.3 | **97.2** |
| OpenVLA (SFT/OFT) | 92.9 | 99.1 | 83.25 | 91.8 |
| OpenVLA w/ PLD | 99.5 | 99.1 | 98.9 | **99.2** |

*Paper Table 1. 50 episodes per task. LIBERO-10 (Long) is not part of this table.*

- **SimplerEnv** (Table 2, Octo base, custom 4-task suite): 71.8 → 96.6 average (+24.9). The largest per-task gain is +50.6 on WidowX Pick Carrot (43.3 → 93.9).
- **RL efficiency** (Fig. 5, 8 LIBERO-90 tasks, 250k steps, 3 seeds): π0-PLD starts from the VLA's success rate and ends highest on most tasks; RLPD and the variant without the base model start at 0 and take ~100k+ steps to get off the floor, and WSRL stays near 0 on 7 of 8. There is a visible early **dip** for PLD as the residual starts exploring. Asymptotically >95% on every task they fine-tuned (over 120).
- **Task coverage** (Table 3 / Fig. 2, π0 on LIBERO-90): seen-task SR with PLD data is 0.86–0.97 vs 0.80–0.83 for human data; unseen-task SR is 0.244–0.283 vs 0.214–0.286, i.e. about the same. Base-policy rollouts ("0-1 REINFORCE") reach only 0.015–0.062 on unseen tasks.
- **Long-horizon** (Fig. 6): fine-tuning on LIBERO-90 and one-shot evaluating on LIBERO-10, PLD data beats self-bootstrapped rollouts but **falls short of human demonstrations** (bar chart only, no numbers).
- **Few-shot transfer** (Fig. 7): scaling PLD data on LIBERO-Goal from 50 to 500 trajectories monotonically improves few-shot SFT on semantically related LIBERO-90 tasks.
- **Real Franka** (Sec. 4.4): after 200 teleop demos for initial SFT, both π0-PLD and π0-RLPD reach 100% within 2 h of RL. Re-fine-tuned π0: peg insertion 30/30 for all three data sources; cube pick-up 30/30 (PLD) vs 16/30 (RLPD) vs 10/30 (human). Unseen cluttered scenes (Table 6): blue cube 28/30 vs 12/30, red cube 20/30 vs 10/30 (PLD vs human).
- **YAM GPU insertion**: four stages, ≤8 h of RL per stage, distilled into one BC policy that cycles insert/unplug for at least 1 h without human help; per-stage one-shot success is "not 100%" (no number).

![LIBERO-90 coverage heatmaps](figs/fig2-coverage-heatmap.webp)
*Paper Fig. 2: per-task success (rows) vs fraction of tasks seen in training (columns); the stair line separates seen (below) from unseen (above) tasks.*

![Real-world failure and recovery](figs/fig8-failure-recovery.webp)
*Paper Fig. 8: policies fine-tuned on RL or human data push the cube into a corner and get stuck; the PLD-trained policy repositions it first. Left: state coverage of the three datasets.*

## What matters: Ablations

- **Probing horizon α** (Fig. 11, LIBERO-90 tasks 0–9): SFT performance peaks at α = 0.6 and drops at 0.8; longer probing gives longer, more diverse successful episodes. The whole plot spans a 95–100% success axis, with labels +0.8 / +0.5 / +4.3 / +3.0%.
- **Action scale ξ** (Fig. 13): too large → early collapse; too small → lower asymptote.
- **Critic pre-training** (Fig. 14): Cal-QL best and robust to its α; CQL worst, with forgetting.
- **Reward bias, update frequency, on-the-fly action sampling** (Figs. 12, 15, 16): small or no effect on asymptote; large reward bias hurts; OTF with >20 samples speeds learning.
- **JSRL** (Fig. 17): data-efficient but fails to converge on some tasks.

![RL benchmark curves](figs/fig5-rl-curves.webp)
*Paper Fig. 5*

## Limitations (per the authors)

The paper has no dedicated limitations section. What it states:

- On LIBERO-10 long-horizon transfer, PLD data still underperforms human demonstrations (Fig. 6).
- The probing benefit saturates and reverses past α = 0.6 (Fig. 11).
- The residual action scale needs per-domain tuning (Sec. B.2).
- Real-world RL needs a trained success classifier per task, and peg insertion needs a human to move the hole between episodes for diversity (App. D.1).
- Future work listed: multi-embodiment transfer, continual on-robot learning, safety-constrained data collection.

## Claude's Take

> [!claude] "~99% on LIBERO" covers three of four suites, and the one left out is where PLD loses
> The 99.2 average is OpenVLA on Spatial/Object/Goal only. LIBERO-10 (Long) appears only in Fig. 6, as a different protocol (train on LIBERO-90, one-shot on LIBERO-10), and there **human data beats PLD data**. Likewise, "over 50% gains in SimplerEnv" is the single best task (+50.6 on Carrot); the suite average gain is +24.9 points, on a custom 4-task suite with Octo rather than π0. The in-distribution claims are solid; the framing rounds up.

> [!claude] The generalization result is "matches human data", not "beats it"
> Table 3 is the most careful experiment in the paper (fixed data volume, 4 random subsets per ratio). It shows PLD data clearly wins on **seen** tasks (e.g. 0.941 vs 0.796 at 10% coverage), but on **unseen** tasks PLD and human data are within ~0.03 at every ratio and human wins at 0.6. Unseen SR stays at ~0.25 regardless of how many tasks are covered, for both sources. So the honest conclusion is: self-generated data reaches human-level transfer without humans, and improves in-distribution success. That is still useful, but it is not evidence that probing improves generalization. The real-world Table 6 (93.3% vs 40.0%) is more striking but rests on 30 trials and two scenes.

> [!claude] The RL comparison mostly measures a head start; the missing baselines are VLA-RL methods
> In Fig. 5, π0-PLD starts at the VLA's own success rate (often 0.5–0.9), while RLPD and "PLD (no base model)" start from 0 with only 50 offline successes, and WSRL sits at zero on 7 of 8 tasks, which looks more like a broken adaptation than a fair baseline. That residual-on-a-prior beats from-scratch RL is expected. The relevant comparisons, such as RL fine-tuning the VLA directly (PA-RL, ConRFT, VLA-RL), ResiP-style PPO residuals, or EXPO, are discussed in related work but not run. Similarly, the real-world peg insertion is 30/30 for all three data sources, so it can't discriminate.

> [!claude] What is genuinely new is the data-collection rule, not the RL
> Residual RL on a frozen prior (ResiP, EXPO), RLPD replay, Cal-QL warm-start and SERL infrastructure are all existing pieces, and the "Probe, Learn, Distill" naming isn't mapped onto them explicitly in the text. The new idea is *where the expert starts*: rolling in with the generalist and letting the specialist take over, which is the DAgger/JSRL intuition applied to generating SFT data, plus the systematic comparison of four data sources at matched volume. The cube-in-the-corner example (Fig. 8) is the clearest illustration of why it helps. The same RL machinery reappears in [[enpire]], where coding agents rather than people drive it.

> [!question] Which OpenVLA, and what is "+D_Human" on the real robot?
> Sec. 4.2 describes the second base model as OpenVLA with autoregressive action tokens, but Table 1's baseline is labelled "SFT/OFT" and App. C.2 says OpenVLA-OFT (continuous L1 regression head). For the real Franka, the base π0 was SFT'd on 200 teleop demos, then each of D_PLD and D_RLPD has 200 successes; the size and origin of D_Human for the "+D_Human" policy is not stated. Also, Fig. 10's caption says 20 trajectories for "pick up the black bowl…", while the text describing the same figure says 50 trajectories for "open middle drawer…".

## Discussion Log

- **2026-12-07**: Initial write-up.

## My Notes

## Related Work to Read

- **Residual / prior-guided RL**: ResiP (Ankile et al., 2025); EXPO (Dong et al., 2025b); JSRL (Uchendu et al., 2023); Policy-Agnostic RL (Mark et al., 2024)
- **Sample-efficient real-world RL**: RLPD (Ball et al., 2023); SERL / HIL-SERL (Luo et al., 2024; 2025); WSRL (Zhou et al., 2024b); Cal-QL
- **VLA RL post-training**: ConRFT; VLA-RL; Refined Policy Distillation (Jülg et al., 2025); RL's Razor (Shenfeld et al., 2025) for the forgetting argument
- **Same group**: [[enpire]], [[aspire]]

## TODO

- [ ] Check the project page's interactive dataset visualizer (Self-Bootstrapping vs RL vs PLD over 10 tasks) to see how different the state coverage really is
- [ ] Compare ENPIRE's insertion learning curves against PLD's 2 h Franka numbers
