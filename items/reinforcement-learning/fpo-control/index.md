---
type: paper
title: "Flow Policy Gradients for Robot Control"
short: FPO++
authors: [Brent Yi, Hongsuk Choi, Himanshu Gaurav Singh, Xiaoyu Huang, Takara E. Truong, Carmelo Sferrazza, Yi Ma, Rocky Duan, Pieter Abbeel, Guanya Shi, Karen Liu, Angjoo Kanazawa]
year: 2026
venue: CoRL 2026 (Oral)
arxiv: https://arxiv.org/abs/2602.02481
website: https://hongsukchoi.github.io/fpo-control/
code: https://github.com/amazon-far/fpo-control
categories: [reinforcement-learning]
keywords: [reinforcement learning, flow matching, PPO, policy gradient, sim-to-real, humanoid, whole-body control, entropy collapse, behavior cloning, post-training]
tldr: "FPO++ trains flow-matching policies with PPO-style RL without ever computing action likelihoods: the ratio is exp(old CFM loss − new CFM loss), now clipped per (τ, ε) sample and with an asymmetric trust region (PPO clip for good actions, SPO's pull-back penalty for bad ones). It is stable where vanilla FPO collapses on IsaacLab locomotion (Go2, Spot, H1, G1), gives the first humanoid sim-to-real with a flow policy trained only by RL (Booster T1 walking, Unitree G1 motion tracking), and finetunes BC flow policies faster than DPPO-style baselines — but it is slower than Gaussian PPO (23 vs 19 min) and its ASPO trust region hurts in manipulation (Lift sparse 0.07 vs 0.73)."
status: to-read
tier: A
tier_why: "PPO for flow policies without likelihoods, made reliable; a technique to borrow when you RL a flow head"
idea: steer-frozen-vla
added: 2026-12-11
reviewed: 2026-12-11
cover: figs/fig1-overview.webp
related:
  - id: abc
    note: Same Amazon FAR / Berkeley group (Choi, Singh, Abbeel, Kanazawa); ABC trains flow BC policies, FPO++ is a way to RL-finetune that kind of policy
  - id: pld
    note: Alternative way to RL-improve a pretrained policy — a residual Gaussian policy with off-policy RL instead of updating the flow policy itself
  - id: anchorq
    note: Also RL on a flow policy, but keeps the policy frozen and steers only its starting noise
  - id: frs
    note: Noise-space steering of a frozen flow policy; the "don't touch the weights" counterpart to FPO++
  - id: cfgrl
    note: Another likelihood-free route to improving diffusion/flow policies (guidance instead of policy gradients)
  - id: ode-policy
    note: Different flow-style action representation that is also used as an RL actor
  - id: dapo
    note: FPO++ cites DAPO's entropy-preservation argument to motivate its asymmetric trust region
---

## Summary

**Problem.** PPO needs the likelihood of each sampled action. That is trivial for a diagonal Gaussian and expensive for a flow or diffusion policy. Prior flow-RL methods (DPPO, ReinFlow, NCDPO, GenPO) all add machinery to get a likelihood back.

**Core idea.** Skip likelihoods entirely. FPO (McAllister et al. 2025) uses the change in the conditional flow-matching (CFM) loss as a stand-in for the log-likelihood ratio. This paper's **FPO++** makes that work on real robot tasks with two changes:

| Change | What it does |
|---|---|
| **Per-sample ratio** | Each (τ, ε) Monte Carlo draw gets its own ratio and is clipped on its own, instead of one ratio per action |
| **ASPO trust region** | PPO clipping for positive-advantage actions; SPO's quadratic penalty for negative ones, which pulls overshooting ratios back |

**What it shows.**

- Stable training where vanilla FPO collapses, on four IsaacLab locomotion robots.
- Humanoid sim-to-real: Booster T1 locomotion and Unitree G1 whole-body motion tracking (6 LAFAN motions).
- Finetuning image-based flow BC policies on 5 RoboMimic / DexMimicGen tasks, beating two DPPO variants.

{{video: https://hongsukchoi.github.io/fpo-control/asset/motion_tracking/website_dance1_subject2_v5_part2_cropped.mp4 caption="Unitree G1 tracking a LAFAN dance with an FPO++ flow policy (project page)"}}

## Method

{{viz: viz/objective.html height=620 caption="Illustrative · not paper data — the FPO++ objective computed from the paper's equations: trust-region shapes and per-sample vs per-action clipping"}}

**The ratio.** For an action $a_t$, draw $N_{mc}$ pairs of noise $\epsilon_i$ and flow time $\tau_i$. Each pair gives a CFM loss $\ell^{(i)}$. FPO++ uses

$$\hat\rho^{(i)} = \exp\big(\ell^{(i)}_{\theta_{old}} - \ell^{(i)}_{\theta}\big)$$

If the new policy fits this action *better* than before, the ratio goes above 1, which is what "more likely" means for PPO. The advantage then decides whether to push the loss down (good action) or up (bad action).

**Why per-sample.** Vanilla FPO averages the losses first, so either every draw is clipped or none is. On the first gradient step both versions are identical (all ratios are 1). They differ only over the later epochs of each update.

**Why asymmetric.** For bad actions, PPO's clip simply stops the gradient once a ratio leaves the trust region. SPO instead adds $-\frac{|A|}{2\epsilon}(\rho-1)^2$, so a ratio pushed too far gets pulled back. The paper reads this as limiting how fast action likelihoods can drop, which preserves entropy.

**Practical details** that matter:

- 64 Euler steps for training rollouts in locomotion, 50 for tracking; fewer steps destabilized training without saving much time.
- CFM losses are clamped before subtraction, and the difference is clamped again before `exp` (App. B.2.3).
- **Zero-sampling** at test time: start the flow from $\epsilon = 0$ instead of random noise. Deployment uses 5 flow steps.
- ASPO is **turned off** for manipulation finetuning.

## Key Results

{{viz: viz/results.html height=540 caption="Every result the paper states as a number (App. B–D, Sec. 4.4–4.5); most other results are curves"}}

**Locomotion stability (Fig. 2).** Vanilla FPO was swept over 27 hyperparameter combinations per robot and still collapses or stalls. FPO++ averaged over 5 seeds rises and stays high on Go2, Spot, H1 and G1.

![Paper Fig. 2: FPO (gray, many hyperparameters) vs FPO++ (blue, 5-seed mean) on IsaacLab locomotion](figs/fig2-fpo-vs-fpopp.webp)

**Sim-to-real.** Policies are deployed directly with fewer flow steps. The authors call it the first humanoid sim-to-real with (i) a flow policy trained without expert distillation or (ii) a policy gradient without explicit likelihoods.

{{video: https://hongsukchoi.github.io/fpo-control/asset/t1_cropped_videos/t1_part1_cropped.mp4 caption="Booster T1 velocity-conditioned locomotion (project page)"}}

**Manipulation finetuning (Fig. 5).** All methods start from the same image-based flow BC policy.

| Task | What happens (read from curves) |
|---|---|
| Can | DPPO variants *lose* success with ε = 0; FPO / FPO++ go up |
| Square | All noisy; FPO++ ends highest |
| Box Cleanup | Everyone saturates near 1.0 |
| Tray Lift, Threading | DPPO variants drop or stall; FPO++ clearly ahead |

![Paper Fig. 5: finetuning success with zero sampling (top) and random sampling (bottom)](figs/fig5-finetuning.webp)

**Against the original DPPO / ReinFlow code (App. C.4).** FPO++ starts from an equal or *weaker* base (Square 28.6% vs 37.6% / 36.5%) and still ends highest on Can and Square, per the paper (curves only).

**vs Gaussian PPO (App. C.1, C.3).**

- **Locomotion:** FPO++ usually ends with higher returns and less seed variance, especially at small batch sizes.
- **Motion tracking:** a tuned Gaussian PPO with entropy bonus and adaptive learning rate gets *higher* returns.

## What matters: Ablations

| Ablation | Result |
|---|---|
| Per-action ratio instead of per-sample | Lower, more scattered returns on all 4 locomotion robots (Fig. 4a); also worse on Square / Threading |
| PPO or SPO instead of ASPO (locomotion) | Lower, more variable returns (Fig. 4b); PPO-clipped policies show entropy collapse in flow-field plots |
| ASPO in manipulation finetuning | **Hurts** — per-sample PPO is best on Square and Threading (Fig. A.10) |
| ASPO from scratch on Lift | Sparse 0.07 vs PPO 0.73; dense 0.28 vs 0.81 (grasp-and-hover reward hacking) |
| Gradient similarity | Both changes raise cosine similarity of per-sample gradients, i.e. lower variance (Fig. A.12) |

**Expressiveness.** Same Spot rewards: FPO++ learns a trot, Gaussian PPO a pronk. An H1 policy develops structured correlations between joints, e.g. a negative correlation between the left and right hips. A diagonal Gaussian cannot represent that.

![Paper Fig. 6: action-dimension correlations of an H1 policy before and during FPO++ training](figs/fig6-correlations.webp)

## Limitations (per the authors)

- **Not turnkey.** Whether ASPO helps depends on the reward: recommended for dense, task-aligned rewards (locomotion, tracking), PPO for sparse rewards, and caution when shaping can be exploited.
- **Lower tracking returns.** Tuned Gaussian PPO gets higher motion-tracking returns.
- **Slower.** G1 locomotion takes 23 min vs 19 min to reach eval return 25, and motion tracking up to 2× longer than Gaussian PPO.
- **Future work:** few-step distillation to cut cost, and tasks where Gaussians do not apply.

## Claude's Take

> [!claude] The contribution is making a likelihood-free method boring enough to use
> Neither change is deep: per-sample clipping is a finer trust region, ASPO is SPO applied to one sign. The value is the evidence that **flow policies can be trained with plain on-policy PPO machinery**, on hardware, with no density estimation, no denoising MDP and no special architecture. That removes the main argument for DPPO/ReinFlow-style likelihood engineering.

> [!claude] ASPO is a locomotion trick, not part of the general recipe
> The paper's own appendix shows ASPO losing badly whenever rewards are sparse or exploitable, and it is disabled for every manipulation result. Read "FPO++" as **per-sample ratio + a trust region you pick per reward regime**. For manipulation finetuning, the useful configuration is per-sample ratio + ordinary PPO clipping.

> [!claude] Zero-sampling is doing a lot of quiet work
> Many reported numbers are evaluated with ε = 0, effectively a deterministic mode of the flow:
> - Can base policy: 71% with ε = 0, 10% with random noise.
> - G1: train return under 20, eval return above 32.
>
> The comparison with Gaussian PPO uses each method's own evaluation mode, which is fair. But "RL made the policy good" and "the mean of the flow was already good" are hard to separate in the manipulation curves. In the random-sampling row of Fig. 5, vanilla FPO actually ends above FPO++ on Can.

> [!claude] Baseline fairness is better than usual, with one asymmetry
> **Fairer than usual:**
> - Vanilla FPO is shown across 27 hyperparameter settings.
> - The DPPO / ReinFlow comparison is rerun with the authors' original code, in addition to the shared-codebase versions.
>
> **The asymmetry:** the main-text DPPO variants are reimplementations, initialized from a base policy with very low random-sampling success. That is exactly the regime App. C.5 says breaks DPPO. With a better base, DPPO works.

> [!question] How many seeds are behind the manipulation curves?
> Fig. 5 does not say how many seeds or evaluation episodes it uses. Fig. A.10 says 3 seeds × 200 episodes and Fig. A.8 says 200 episodes per checkpoint. Real-robot results are qualitative only (videos, robustness pushes), with no success rates or tracking errors on hardware.

## Discussion Log

- **2026-12-11**: Initial write-up.

## My Notes

## Related Work to Read

- FPO: Flow Matching Policy Gradients (McAllister, Ge, Yi, … Kanazawa, arXiv 2507.21053), the method this paper fixes
- DPPO (arXiv 2409.00588) and ReinFlow (arXiv 2505.22094), the likelihood-based baselines
- SPO: Simple Policy Optimization (arXiv 2401.16025), the source of the negative-advantage penalty
- BeyondMimic (Science Robotics 2026), the motion-tracking pipeline used for the G1
- [[abc]] — the behavior-cloning stack from the same group

## TODO

- [ ] Check the released code for which trust region and flow-step settings the public configs default to
- [ ] Compare against [[pld]] / [[anchorq]] on what it costs to RL-finetune a frozen vs unfrozen flow policy
