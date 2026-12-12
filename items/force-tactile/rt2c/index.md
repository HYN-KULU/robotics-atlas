---
type: paper
title: "RT²C: Closing the Tactile Feedback Loop in Real-Time Chunking for Dexterous Manipulation"
short: RT²C
authors: [Xingyu Ji, Tutian Tang, Wanli Xing, Wensi Huang, Cewu Lu, Kaifeng Zhang, Qiaojun Yu]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.38170
website: https://jxyjxyw.github.io/RT2C
code:
categories: [force-tactile, dexterous-manipulation]
keywords: [tactile sensing, real-time control, action chunking, asynchronous inference, slow-fast policy, frozen VLA, flow matching, dexterous hand, bimanual manipulation, contact-rich manipulation]
tldr: "A frozen π0 backbone with real-time chunking (RTC) plans 50-action chunks; a separate 160M Reflexive Tactile Module re-noises each plan lightly and, at every 30 Hz tick, denoises a 24-action window with the latest fingertip force and arm torque. Feedback Replay feeds touch logged during the next plan's computation into that plan before it takes over. On 10 real bimanual Sharpa tasks it averages 76.5% vs 71.5% for π0, tied with the same group's MoDE-VLA (76.5%)."
status: to-read
tier: B
tier_why: "Per-tick touch refinement of a frozen VLA's chunk; same slow-fast idea as RDP, with Feedback Replay as the new piece for asynchronous chunking"
idea: fast-touch-loop
added: 2026-12-12
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: t-rex
    note: "Closest neighbor: same Sharpa hands and 10 fingertip sensors, but T-Rex refreshes touch every 4 actions inside a jointly trained VLA; RT²C refreshes every action around a frozen backbone and reports T-Rex at 37.0% on its tasks"
  - id: rdp
    note: Origin of the slow planner + fast tactile decoder split; RT²C adds asynchronous real-time chunking and replay at chunk switches
  - id: omnivta
    note: Another slow-fast tactile policy with a reflex; touch prediction as a feature rather than per-tick denoising
  - id: mate
    note: Also fuses a fast force signal into a slow policy at the denoising level, but by composing two separately trained diffusion policies
  - id: forcevla
    note: Same SJTU group (Cewu Lu, Qiaojun Yu); ForceVLA reads force once per chunk, which is exactly what RT²C argues is too slow
  - id: omnitactune
    note: Tactile residual on a frozen vision policy, learned with real-world RL instead of imitation
  - id: dexforesight
    note: Same Sharpa North robot with two 22-DoF Sharpa hands
---

## Summary

**Problem.** Chunked VLAs execute 1–2 s of actions per inference, so the hand cannot react when contact changes mid-chunk. Real-time chunking (RTC) keeps chunk switches smooth by conditioning the next plan on a fixed prefix of actions. But if a fast tactile loop edits actions during the planning delay, that prefix is stale: the new plan doesn't know about the corrections, and the switch either jumps or throws the corrections away.

**Idea.** Keep the VLA frozen and add a small **Reflexive Tactile Module (RTM)**.

- **Within a chunk:** the RTM re-noises the backbone's clean plan in a staircase (near actions slightly, far actions more). At every 30 Hz tick it takes one denoising step on the next three actions using the latest touch, torque and joint state. Every command is therefore refined three times with fresh feedback before it is sent.
- **Across chunks:** **Feedback Replay**. When the new plan arrives, the RTM first runs over the feedback logged while that plan was computed (4 ticks). Only then does the new plan take over.

**Contribution.** A plug-in tactile loop for any action-chunking flow backbone, plus the replay trick that makes it compatible with asynchronous RTC. It is tested on 10 real bimanual tasks with π0 (main), π0.5 and DM0.5.

{{video: https://jxyjxyw.github.io/RT2C/shared/project-video.mp4 caption="Project video (project page)"}}

![Paper Fig. 1: RTM inside each chunk, Feedback Replay across chunks; the four task groups](figs/fig1-overview.webp)

## Method

![Paper Fig. 2: backbone with RTC and KV cache, staircase re-noising, tactile-conditioned DiT, Feedback Replay](figs/fig2-method.webp)

| Piece | What it does | Setting |
|---|---|---|
| Backbone | π0 fine-tuned with training-time RTC; plans H = 50 actions | 10 denoising steps, 84.4 ms on an RTX 4090 |
| Schedule | request the next plan 4 ticks before the switch, run 20 actions per plan | d = 4, N = 20, 30 Hz |
| RTM | 9-layer DiT (~160M), randomly initialized; each layer attends to the matching VLM layer's cached KV | 2.8 ms per update |
| RTM inputs | noisy action + clean-plan action per slot; 4 frames of joint state (63-D), arm torques (14), fingertip 6-axis F/T (60) | 77 tokens |
| Staircase | τ = 0.1, 0.2, 0.3, 0.3, … over a 24-action window; first K = 3 get one Euler step per tick | δ = 0.1, cap 0.3 |
| Training | backbone frozen; plan generated online with an empty prefix; flow-matching loss on the first 3 window slots toward the demonstrated action | 50K steps, < 24 h total |
| Replay | 4 extra RTM passes on logged feedback before takeover; outputs discarded, future actions kept | 93.3 ms total, within the 133 ms budget |

The re-noising is SDEdit-style: the clean plan with at most 30% noise stays near the demo manifold. Three Euler steps can then pull it toward feedback-consistent actions without regenerating it.

{{viz: viz/replay.html height=800 caption="How many feedback updates each command gets, with and without Feedback Replay (drawn by Claude)"}}

## Key Results

Setup:

- Robot: Sharpa North with two 7-DoF arms and two 22-DoF Sharpa W01 hands with fingertip visuotactile F/T sensors.
- Data: ~250 glove-teleop demos per task.
- Evaluation: 20 trials per task.
- Baselines: all trained on the same data.

| Method | Avg success (10 tasks) |
|---|---|
| **RT²C** | **76.5** |
| MoDE-VLA (same group, tactile MoE VLA) | 76.5 |
| π0 (RT²C's backbone) | 71.5 |
| π0.5 | 58.0 |
| REACT (rolling denoising, vision only) | 49.5 |
| OpenWAM | 46.5 |
| DM0.5 | 40.5 |
| T-Rex | 37.0 |

Averages are computed from paper Tables 1 and 7; the paper states 76.5, 37.0 and 46.5 itself.

Where it wins and loses:

- **Wins over π0:** Blueberry 80 → 95, Bread 75 → 95, Card 55 → 75, Bulb 85 → 90.
- **Losses:** Bottle cap 45 → 30, with Slime flat at 30. The authors suspect per-step corrections hurt on a tolerant task like Slime.

{{viz: viz/results.html height=900 caption="Per-task success vs each baseline, RTM input ablation, and backbone ablation (paper Tables 1, 2, 4, 7, 8)"}}

## What matters: ablations

**RTM inputs** (Blueberry / Card / Bulb, average):

| Variant | Avg |
|---|---|
| Full RTM | 86.7 |
| Frozen tactile (request-time frame only) | 66.7 |
| w/o VLM KV cache | 50.0 |
| w/o tactile & torque | 46.7 |
| w/o explicit clean-plan conditioning | 6.7 |

**Smoothness at chunk switches** (5 successful rollouts per task):

- Replay lowers the jump ratio by 10.9% (Blueberry) and 5.4% (Card) relative to the RTM without replay.
- It lowers transition jerk by 6.8% and 20.3%.

**Other backbones** (gain of +RTM over +RTC):

| Backbone | Blueberry | Bulb |
|---|---|---|
| π0 | +20 | +10 |
| π0.5 | +10 | 0 |
| DM0.5 | +5 | +30 |

## Limitations (per the authors)

- **The gain is task-dependent, not uniform.** On Slime, per-step corrections seem counterproductive. Future work: apply touch on demand.
- **Fingertip-only sensing.** On Container, the latch is pressed with the middle phalanx, so touch never sees it.
- **Slips still happen** on Trash, Card and Bottle cap despite continuous feedback.

## Claude's Take

> [!claude] The headline is a tie with the authors' own tactile VLA
> Against π0 the gain is +5 points on average. Against MoDE-VLA, the same group's touch-reading VLA trained on the same demos, both average exactly **76.5%**. The paper says this ("task-dependent gains instead of a uniform advantage"), but the abstract's "notable gains" doesn't. RT²C's real selling point is a module you can bolt onto a frozen backbone, not a higher success rate.

> [!claude] Feedback Replay is the genuinely new idea
> Fast tactile loops already exist ([[rdp]], [[t-rex]], [[omnivta]]). What's new is noticing that a fast loop **breaks RTC's prefix assumption**, and fixing it by replaying logged feedback into the new plan before takeover. It's cheap: 4 extra passes at 2.8 ms each. It applies to any asynchronous chunking policy with a fast corrector.
>
> The smoothness evidence is modest, though:
> - It covers 5 successful rollouts per task.
> - RTM + replay is still slightly *less* smooth than plain RTC async (jump ratio 1.111 vs 1.090 on Blueberry; jerk 0.542 vs 0.493 on Card).
>
> So replay recovers most, not all, of the smoothness the tactile loop costs.

> [!claude] "w/o tactile" scoring below plain π0 is a warning sign
> Removing touch and torque from the RTM drops Card to **0%**, while π0 with no RTM at all gets 55%. So a retrained RTM without its main input actively hurts. That ablation measures "a module conditioned on missing information", not "the value of touch".
>
> The cleaner evidence for touch is "frozen request tactile": the same inputs but stale, with Blueberry and Card −30 each and Bulb unchanged. The collapse without explicit plan conditioning (6.7%) points the same way: the RTM is a narrow corrector around the plan, not a policy.

> [!claude] Baselines from other labs are probably under-tuned
> T-Rex is designed for exactly these Sharpa hands and sensors, yet it scores 10% on Blueberry and 37.0% on average, below vision-only π0. That probably reflects reimplementation on ~250 demos per task without T-Rex's human-video pretraining and tactile mid-training, not the merit of sub-chunk refresh. The same likely holds for OpenWAM.
>
> The fair comparisons are the ones built on the same π0: plain π0, π0 + RTC, and MoDE-VLA.

> [!question] Why does RTC alone hurt?
> Adding training-time RTC lowers π0 on Blueberry (80 → 75) and Bulb (85 → 80), and DM0.5 on Blueberry (45 → 35). The paper doesn't discuss this, and with 20 trials per cell these 5–10 point moves may be noise.

## Discussion Log

- **2026-12-12**: Initial write-up.

## My Notes

## Related Work to Read

- Real-time chunking (Black et al. 2025) and training-time RTC: the prefix-conditioning mechanism RT²C extends.
- REACT and πR² (rolling denoising policies): the closest action-streaming alternatives.
- MoDE-VLA (Tang et al. 2026): the tied baseline from the same group.

## TODO

- [ ] Check whether MoDE-VLA + RTM would beat both (the paper never combines touch in the backbone with the RTM)
