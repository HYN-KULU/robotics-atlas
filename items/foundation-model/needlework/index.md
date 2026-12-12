---
type: paper
title: "NEEDLEWORK: Offline Rewriting of Robot Data with Verified Local Stitches"
short: NEEDLE
authors: [Juntao Ren, Yifan Hou, Shuran Song]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2610.02339
website: https://needle-work.github.io/
code: https://github.com/needle-work/needlework
categories: [foundation-model, reinforcement-learning]
keywords: [trajectory stitching, data generation, imitation learning, diffusion policy, inverse dynamics, reachability, failure data, UMI, bimanual manipulation, offline RL]
tldr: "Rewrites an imperfect demo set offline: a goal-conditioned diffusion IDM proposes short action bridges (≤23 steps) between recorded observations, an action-conditioned verifier keeps only those predicted to reach the target, and bridges are added as extra action targets without synthesizing images. Only RGB, proprioception and episode success are used. Real bimanual success rises to 96% (sweater) and 88% (dishes) vs 72% / 70% for the best baseline; on Robomimic it adds 8.4 points over Diffusion Policy, and without the verifier the same number of bridges falls to DP level or below."
status: to-read
tier: A
tier_why: "A borrowable way to get more out of messy demos: learn short-horizon reachability from the data itself and only add verified action bridges; the verifier ablation is clean"
added: 2026-12-12
reviewed:
cover: figs/fig1-stitch-types.webp
related:
  - id: exploratory-midtraining
    note: Same goal (connect bad states back to progress) solved at collection time with adversarial teleop; NEEDLE does it offline on data you already have
  - id: code-as-dagger
    note: Also manufactures recovery supervision without humans, but by a coding agent scripting perturbations in a simulator; NEEDLE needs no simulator
  - id: pld
    note: Gets recovery data from residual RL with environment interaction; NEEDLE is strictly offline
  - id: robocasa365
    note: Its negative finding (1,615 h of MimicGen data don't help) is the "more synthetic data" route; NEEDLE argues for few, verified, targeted additions
  - id: live-imitation
    note: Other end of the spectrum, collecting corrections online with a human in the loop
  - id: cfgrl
    note: Another way to improve on the data policy offline (guidance toward optimality); NEEDLE instead adds explicit action supervision
  - id: abc
    note: Large behavior-cloning stack where suboptimal and failed teleop episodes are plentiful; the kind of corpus NEEDLE is meant to rewrite
  - id: flomo
    note: Also uses an inverse-dynamics-style head from observations to actions, but for a world action model rather than data rewriting
---

## Summary

**Problem.** Teleop datasets are full of detours, repeated grasps and failed attempts. Behavior cloning copies those habits; filtering or reweighting methods can down-weight them but cannot supply the *missing actions* that would connect a good segment of one demo to a good segment of another.

**Idea.** Don't learn a global dynamics model or a value function. Every short recorded segment already says "these two observations are connected by these actions, in this many steps". Learn that **local reachability** and use it to add short, verified **action bridges** between recorded observations.

![Paper Fig. 1. Three kinds of stitches: bypass a detour, broaden action coverage across successful demos, and reuse failed rollouts.](figs/fig1-stitch-types.webp)

| Stitch | From → to | Kept if |
|---|---|---|
| S1 within-trajectory shortcut | successful demo → later in the same demo | bridge + remaining steps < recorded remaining steps |
| S2 cross-trajectory transplant | successful demo → another successful demo | same "steps saved > 0" test |
| S3 failure funnel | failed episode → a successful demo | shortest bridge + successful suffix |

Inputs are only RGB, proprioception and a per-episode success flag. No new environment interaction, no object state, no simulator.

## Method

![Paper Fig. 2. A source–target pair, K action proposals from the IDM, a verifier that scores each prefix, and the shortest accepted prefix becomes the bridge.](figs/fig2-idm-verifier.webp)

**Where to stitch.** For a successful source $s=o^i_t$ and target $g=o^j_{t'}$, an $\ell$-step bridge saves

$$\Delta_{cont} = (T_i - t) - [\ell + (T_j - t')]$$

steps; only $\Delta_{cont}>0$ is kept. Failed sources are ranked by bridge + successful suffix. At most one bridge per source. Candidate targets are retrieved by cosine distance in the frozen DINOv3 features.

**The needle (IDM).** A goal-conditioned diffusion inverse-dynamics model $\hat a_{1:H}\sim\pi_\theta(\cdot\mid s,g)$, trained on recorded segments with goals sampled within $H=23$ steps. It samples 8 proposals per pair.

**The thimble (verifier).** A small causal transformer $f_\phi(s,g,a_{1:H})\to(r_1..r_H)$: does executing $a_{1:h}$ reach $g$ by step $h$? It is trained on one recorded chunk per anchor:

- positive for the goal it actually reaches;
- negative for a goal beyond the horizon and for a goal on another trajectory, with the same chunk.

Thresholds are calibrated per horizon on held-out data for a low false-positive rate (target 1%).

**Training on bridges.** There are no images along a bridge, so each bridge becomes several training windows: recorded actions leading into the bridge, then the bridge actions, with the loss masked after the bridge ends. The original windows (bridge sources, bypassed segments) stay in the dataset at a controlled sampling weight.

![Paper Fig. 3. Windows slide over the actions leading into the bridge (cyan) and the bridge (green); slots after the bridge get no loss; the target's continuation (blue) is a separate example.](figs/fig3-bridge-training.webp)

The policy is an ordinary Diffusion Policy on DINOv3 features; at deployment there is no search or verification.

## Key Results

{{video: https://needle-work.github.io/assets/media/inference.mp4 caption="Project page: animation of proposing and verifying a bridge"}}

{{viz: viz/results.html height=540 caption="Success across Robomimic, real robot, ablations, near-optimal data and the dynamic task (values from the paper and project page)"}}

![Paper Fig. 4. Real bimanual tasks (UMI data, ARX-5 arms), 50 paired starts per policy.](figs/fig4-real-robot.webp)

| Setting | DP | Best other | NEEDLE |
|---|---|---|---|
| Sweater folding (real, 108 succ. + 78 failed demos) | 72% | AWR 58% | **96%** |
| Dish racking (real, 179 + 59) | 68% | AWR 70% | **88%** |
| Robomimic Can / Square / Transport | 72.8 / 39.6 / 46.4 | 75.2 / 39.6 / 48.4 | **83.6 / 47.2 / 53.2** |
| DexMimicGen (near-optimal) Coffee / Assembly / Threading | 62.0 / 51.3 / 46.0 | 60.7 / 47.3 / **50.0** | **63.3 / 55.3** / 46.0 |

- **Shorter routes.** Resetting the simulator to bridge sources and comparing "bridge then DP" vs "recorded continuation then DP" shows bridges shift the remaining-steps distribution down on all three tasks (Fig. 8).
- **Recovery.** From 50 sampled failure states per task, NEEDLE recovers more often than DP and AWR (Fig. 9).
- **Less retracing on the real robot.** 9.2% of gripper travel re-enters a previously left 2 cm region vs 10.8% (DP) and 16.7% (AWR).
- **Verifier quality.** It tells the demonstrated actions apart from logged substitutes (AUROC 0.85–0.98). Accepted bridges land within 5 cm of the target 61% / 76% / 78% of the time (Can / Square / Transport).

## What matters: ablations

| Change (Robomimic) | Can | Square | Transport |
|---|---|---|---|
| NEEDLE (full) | 83.6 | 47.2 | 53.2 |
| Verifier off, same bridge count | 72.0 | 40.4 | **20.4** |
| Remove bridge-action windows, keep reweighting | 77.2 | 42.8 | 45.6 |
| Append target's actions after the bridge (treat as exact) | 78.8 | 42.0 | 45.6 |
| Remove original source actions | 74.4 | 39.2 | 47.6 |
| DP | 72.8 | 39.6 | 46.4 |

All from Figs. 10(c), 14, 15, with 5 seeds each.

## Limitations (per the authors)

- Gains shrink on near-optimal data (0–4 points on DexMimicGen); the method needs something to recompose.
- Bridges are short (≤23 actions) and open-loop. Connections needing sustained contact, large object reconfiguration or feedback during execution may exceed the formulation.
- No force or other modalities yet; variable-length IDM predictions are future work.

## Claude's Take

> [!claude] The real idea is "verify actions with a model trained only on your own segments"
> The verifier needs no simulator, reward or object state: every recorded chunk is a positive for its own endpoint and a negative for far or foreign goals. That self-supervised reachability check is the transferable piece. The ablation is the strongest evidence in the paper: the same number of unverified bridges drops Transport from 53.2% to 20.4%. Unverified synthetic data is actively harmful, which matches [[robocasa365]]'s "more MimicGen data doesn't help".

> [!claude] The real-robot gap is against weak baselines, one checkpoint each
> The headline "+21 points over the strongest baseline" compares against DP and AWR only, at 50 trials and one checkpoint per method. The simulation gains are smaller (+6.9 over the best per task) and closer to what to expect. Note too that DP is itself the strongest "baseline" on Square: none of the five tuned data-curation methods beats plain DP there.

> [!claude] It is MimicGen's opposite in spirit
> MimicGen-style generation multiplies demos by replaying segments under new object poses; it needs object frames and a simulator. NEEDLE adds a *few* action continuations at *recorded* observations and never renders a new image. It works on UMI data with no shared coordinate frame, which most generation methods cannot handle. The price is that it can only rearrange behavior already in the data.

> [!claude] Where it fits next to recovery-data papers
> [[exploratory-midtraining]] collects recovery data with an adversary at teleop time, [[code-as-dagger]] scripts it in a simulator, [[pld]] gets it from residual RL. NEEDLE's failure funnels are the free, offline version: they reuse failed episodes you already recorded. The failure-funnel gains (+6–8 points on Square and Transport, Fig. 13) are the most interesting part for anyone with a pile of failed rollouts.

> [!question] Checkpoint selection
> Simulation numbers take each seed's *best* checkpoint on the same 50 fixed evaluation starts (Chi et al. protocol), for all methods. Fair across methods, but it inflates absolute numbers. The real-robot checkpoint-selection rule is described in App. A only in general terms.

## Discussion Log

- **2026-12-12**: Initial write-up. The project page adds a RoboDyna conveyor result (94.0 vs 88.4% DP) and data-quality sweeps that are not in arXiv v1.

## My Notes

## Related Work to Read

- MBTS (Hepburn & Montana, 2024): the explicit-stitching baseline, built on low-dimensional state
- CCIL (Ke et al., 2024) and Diffusion Meets DAgger (Zhang et al., 2024): corrective augmentation from recorded trajectories
- STRAP (Memmel et al., 2025): sub-trajectory retrieval for policy learning

## TODO

- [ ] Check whether the released code runs on a LeRobot-format dataset with failed episodes
