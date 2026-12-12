---
type: paper
title: "Live Imitation: Robot Learning in Minutes"
short: Live Imitation
authors: [Aneesh Muppidi, Lars Ankile, John Hua Yao, Ajay Sridhar, Ji Woong Kim, Chelsea Finn]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2612.16126
website: https://aneeshers.github.io/live-imitation/
code: https://github.com/Aneeshers/live-imitation
categories: [reinforcement-learning]
keywords: [interactive imitation learning, human-in-the-loop, HG-DAgger, real-world RL, residual RL, diffusion policy, asynchronous training, wall-clock efficiency, bimanual manipulation, kinesthetic teaching]
tldr: "Trains a diffusion policy from random weights while the operator intervenes by hand, with no offline demos: gradient steps run concurrently with collection and the newest weights serve every policy query (median policy lag 115 ms, custom CUDA kernels). On nine real bimanual tasks it reaches 88–100% on seven in 17–40 min from power-on (63–69% on the two hardest within an hour), and on 3 of 4 comparison tasks it is done before HG-DAgger / EXPO-FT / HIL-SERL even start online learning; at equal online minutes it beats the best of them by 12–25 points. When human corrections are too fine (threading a needle), residual RL on the buffer it already collected lifts success 6% → 63% in 30 min."
status: to-read
tier: B
tier_why: "Train a diffusion policy live from interventions; systems + protocol"
added: 2026-12-11
reviewed: 2026-12-11
cover: figs/fig1-overview.webp
related:
  - id: omnitactune
    note: Also a frozen base policy + small residual trained with real-world off-policy RL; Live Imitation builds the base policy from scratch in the same session instead of from prior data
  - id: pld
    note: Residual off-policy RL on a frozen policy with an RLPD-style offline buffer; Live Imitation's ablation finds 50 extra offline demos at a 1:1 ratio don't help (50% vs 63%)
  - id: enpire
    note: Another attack on the human/wall-clock cost of real-world robot RL (agents automate resets and rewards); Live Imitation keeps the human but removes every offline stage
  - id: robottt
    note: Also updates weights during deployment and evaluates with DAgger-style corrections, but adapts a pretrained VLA with fast weights; Live Imitation starts from random weights with no pretraining
---

## Summary

**Problem.** Learning a reliable policy for a new manipulation task still takes hours. Prior work optimizes *sample* efficiency and stacks machinery for it: offline demos, pretraining, reward classifiers, offline-to-online buffer ratios. Counted in *wall-clock* time, that machinery may cost more than it saves.

**Idea.** Push each human intervention into the policy as fast as possible:

- **No offline stage.** Start from a randomly initialized policy. Early episodes are almost all human; they become mostly autonomous as the policy learns.
- **Train while collecting.** A learner takes gradient steps continuously on everything collected so far.
- **Deploy the newest weights at every policy query**, even mid-episode, so the next correction lands on a policy that already learned from the last one.

**Contribution.** Two controlled findings (Q1, Q2) that motivate the recipe, a systems stack that makes it real-time on two A40s, and nine real bimanual tasks (cutting paper, striking a match, pouring wine, cracking an egg, sealing with wax, threading a needle…). Optional residual RL is added for tasks where precise human corrections are hard.

{{video: https://aneeshers.github.io/live-imitation/assets/video/hero_power.mp4 caption="Project page: from robot power-on to a learned policy"}}

![Paper Fig. 1: nine bimanual tasks; on pouring wine live imitation hits 100% 22 min after power-on, while the baselines are still collecting demos and training offline](figs/fig1-overview.webp)

## Method

**Two findings come first.**

| Question | Test | Result |
|---|---|---|
| **Q1** Is offline pretraining worth its time? | Cutting paper: 30 demos (15 min) + 45 min offline training, then interventions; vs interventions from random weights | Random init overtakes the pretrained policy **by minute 10** of online learning, and skips the 60-min offline stage |
| **Q2** Does it matter how soon an intervention reaches the policy? | Offline vs batch-online (4 min collect / 4 min retrain) vs fully online, at matched samples | Fully online 100% on both tasks vs 69% / 75% batch-online, in **half the wall-clock** |

The paper's explanation for Q1 is *data dilution*: after offline training, 30 demos dominate the buffer and new interventions are only 4.6% of each batch, vs 22% from random weights. Re-weighting new data to 22% lets the pretrained policy catch up (Appendix D).

![Paper Fig. 2: (a) removing idle time and then the offline stage; (b) deploying weights continually means each correction hits a newer policy](figs/fig2-wallclock.webp)

**The recipe (Algorithm 1).**

- **Robot + operator loop.** The operator holds a 3-button pedal: take over / hand back, mark success, mark failure. Takeover is *kinesthetic*: both arms switch to gravity compensation and the operator moves them by hand.
- **Learner loop.** Imitate only operator-controlled steps of *successful* episodes (diffusion policy, DDPM loss with 10 noise levels). Failed episodes and the policy's own steps stay in the buffer for optional RL.
- **Policy.** ResNet-34 (GroupNorm, from scratch) on three 128×128 cameras + a 3-block MLP denoiser; chunks of H = 5, execute E = 4, a query every 200 ms at 20 Hz.

**Systems are half the paper.** Custom CUDA kernels (CUTLASS fp16 encoder, a single persistent inference kernel on a high-priority stream) let the *same* two GPUs train and serve:

| | Stock JAX | Custom |
|---|---|---|
| Imitation throughput, 2 GPUs (examples/s) | ≈ 2,960 | 7,600–8,200 (≈ 2.7×) |
| Request round trip while training (median) | 18.4 ms | 11.8 ms |
| Median policy lag | — | **115 ms** |

**Optional RL, trained only on the live buffer.** Sparse reward = the operator's success label, so no reward classifier.

- **Selection (IDQL):** keep imitating; a 10-critic ensemble picks the best of K = 16 sampled chunks.
- **Residual:** once success plateaus, freeze the policy and learn a bounded per-joint correction (≤ 0.05 rad, grippers untouched) with a zero-initialized actor, TD3/REDQ-style.

{{viz: viz/timeline.html height=450 caption="Where the wall-clock goes: stages per method and task, from Table 4 (demo minutes derived for three tasks)"}}

## Key Results

| Task | Live imitation (best variant) | Best baseline | Baseline total time |
|---|---|---|---|
| Cut paper | **100%** at 20 min | 88% (HG-DAgger) | 80 min |
| Pour wine | **100%** at 22 min | 75% (HG-DAgger) | 92 min |
| Take a photo | **69%** at 50 min (+ IDQL) | 50% (HG-DAgger) | 143 min |
| Strike a match | **88%** at 17 min (+ residual RL) | 75% (HG-DAgger / EXPO-FT) | 83 / 103 min |

- **Speed.** It reaches the best baseline's final success 2.9× (photo) to 6.5× (match) faster in wall-clock.
- **Samples.** It needs no more online steps than any baseline on 7 of 9 task-level cells, and alone reaches 100% on cut paper and pour wine (Table 2).
- **HIL-SERL** never gets above 13% in these budgets.
- **Offline data doesn't substitute.** With 2× the samples of a 40-min live-imitation buffer, offline imitation reaches 56–81% on four more tasks; live imitation reaches 88–100% (Fig. 7).

![Paper Fig. 6: top, from power-on (live imitation finishes before baselines start online learning); bottom, at matched online minutes](figs/fig6-baselines.webp)

{{viz: viz/results.html height=630 caption="Matched-data comparisons (Fig. 4, 7), all variants (Table 4), steps to reach (Table 2), threading-a-needle RL (Fig. 8, 11)"}}

## What matters: RL on top of imitation

Threading a needle needs corrections finer than a human can give by hand. At minute 30, imitation sits at ≈6%.

| From the minute-30 fork, at minute 60 | Success |
|---|---|
| Keep imitating | 13% |
| + IDQL (choose among own samples) | 19% |
| **Freeze + residual RL on the live buffer** | **63%** |
| Residual RL, empty buffer | 19% |
| Residual RL + 50 offline demos (1:1) | 50% |
| Residual RL while imitation keeps training | 19% |
| EXPO-FT (demos + pretraining + reward classifier), same online time | 6% |

- **The live buffer is the value-learning dataset.** Throwing it away costs 44 points.
- **Freezing matters for compute, not algorithm.** Against critic *updates*, the two residual variants trace the same curve; frozen, the critic GPU gets ≈45 updates/s instead of ≈19.

{{video: https://aneeshers.github.io/live-imitation/assets/video/needle_threading.mp4 caption="Project page: threading a needle"}}

## Limitations (per the authors)

The paper has no limitations section. From the setup itself:

- **A skilled operator in the loop the whole time**, hand-guiding two arms kinesthetically; the protocol and its human cost aren't quantified beyond online steps.
- **Single-task policies from scratch** on one bimanual robot; no language conditioning, no reuse across tasks.
- **Consumables and resets** (eggs, matches, paper) are done by the operator between trials.
- **Every number is one run, 16 evaluation trials**; no seeds or confidence intervals.

## Claude's Take

> [!claude] The real result is the systems + protocol, not a new algorithm
> The learning rule is plain HG-DAgger-style imitation with a diffusion policy. What changes is *latency*: interventions reach the weights in ~100 ms instead of at the next round. The Q2 experiment (fully online 100% vs batch-online 69–75% at matched samples) is the cleanest evidence that this alone buys sample efficiency, not just wall-clock.

> [!claude] "Before baselines begin online learning" is mostly the offline stage, by design
> The baselines spend 15–48 min on demos, 45 min training, and EXPO-FT/HIL-SERL another 20 min on a reward classifier. That's the paper's point, but it means the headline 2.9–6.5× is dominated by stages live imitation removes, not by faster learning. The fairer number is the matched-online-time gap: **+12 to +25 points**, from single runs.

> [!claude] Q1 has a mundane explanation the paper itself tests
> Pretrained policies lose because 30 demos swamp the replay buffer (new data 4.6% vs 22% of each batch). Re-weighting new data closes the gap. So "skip pretraining" is partly "don't sample old demos uniformly" — a fix existing pipelines could adopt without giving up a starting policy.

> [!claude] Residual RL works because the base was learned live, not because of the critic
> The 63% depends on reusing the live buffer (empty buffer: 19%) and on GPU allocation (same residual while imitating: 19%). This makes the RL block a cheap extension of the imitation session — but its evidence is a single task, one run per variant.

> [!question] How much operator effort per task?
> Table 2 counts online steps including operator-controlled ones, but the share of human-driven steps over time (and operator fatigue across a 50-min session) isn't reported. That's the real cost a lab would compare against teleoperated demos.

## Discussion Log

- **2026-12-11**: Initial write-up.

## My Notes

## Related Work to Read

- HG-DAgger (Kelly et al., ICRA 2019): the intervention-learning baseline live imitation makes asynchronous.
- EXPO-FT (Dong et al., 2026) and HIL-SERL (Luo et al.): the human-in-the-loop RL baselines.
- Mulligan (Ankile et al., arXiv 2610.05882): same group's performance-guided data collection.
- Residual off-policy RL for finetuning BC policies (Ankile et al., ICRA 2026): the residual-RL recipe used here.

## TODO

- [ ] Check the released code for how much of the speedup survives on other GPUs (`docs/KERNELS.md`).
- [ ] Watch the project-page episode reels to see how much of each early episode is operator-driven.
