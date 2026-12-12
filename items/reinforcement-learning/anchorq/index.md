---
type: paper
title: "Sample-Efficient Reinforcement Learning for Policy Improvement via Flow-Reversed Action Anchors"
short: AnchorQ
authors: [Carl Qi, Weijun Dong, Xiaojie Wang, Peiyi Chen, Rahul Sajnani, Mingyuan Zhang, Amy Zhang, Jose Barreiros, Manikantan Nambi, Lillian J. Ratliff, Dylan Randle]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2610.22852
website: https://anchorq-rl.com/
code:
categories: [reinforcement-learning, foundation-model]
keywords: [reinforcement learning, flow reversal, noise-space steering, flow matching, frozen VLA, VLA post-training, off-policy RL, pi0.5, LIBERO, real-world RL]
tldr: Keeps π0.5 frozen and does RL only on the noise that starts its flow decoder. At each step, six Cartesian reference motions (plus "defer") are flow-reversed into noise anchors; each anchor is refined by critic-weighted Gaussian particles, and a learned critic picks the best refined latent. On a held-out LIBERO-90 split it reaches 95.5% vs 48.3% for DSRL at 500k steps, and on a real Franka it gets 52/60 vs 38/60 for DSRL with 100 episodes per task.
status: to-read
tier: B
tier_why: "RL over the initial noise of a frozen π0.5"
idea: steer-frozen-vla
added: 2026-12-10
reviewed: 2026-12-10
cover: figs/fig1-overview.webp
related:
  - id: frs
    note: Supplies the flow-reversal primitive, the six-direction anchor library and the LIBERO-90 splits; FRS uses reversal for zero-shot steering and to prefill DSRL, AnchorQ keeps the anchors as the RL action space itself
  - id: pld
    note: Same "freeze the VLA, learn something small with off-policy RL" setting, but PLD learns an action-space residual and distills it back; AnchorQ's Residual RL baseline follows PLD's residual stage
  - id: cfgrl
    note: Another way to get policy improvement out of a flow/diffusion policy without a separate actor (guidance at sampling time vs. critic-weighted noise selection)
  - id: fp2
    note: Also keeps a robot foundation model frozen and adds a small learned layer, but on the control side (force parameters) rather than the noise input
  - id: omnitactune
    note: Frozen base policy + small residual learned with real-world SAC; the action-space residual alternative AnchorQ argues explores poorly
  - id: libero
    note: Simulation benchmark (two held-out LIBERO-90 splits)
  - id: robotwin-2
    note: Bimanual benchmark used for the 6-task suite (37 anchors = 6 directions per arm squared + defer)
---

## Summary

**Problem.** You have a strong generalist flow-matching VLA (π0.5) that is mediocre on your specific task, and you want to improve it with online RL **without fine-tuning it**. A known trick (DSRL) is to treat the input noise $z$ of the frozen flow decoder as the RL action: $a = \pi_{flow}(s, z)$ is deterministic, so choosing $z$ chooses the behavior. The paper's claim: raw noise space is **behaviorally unstructured**, so an RL agent searching it explores badly and often learns nothing on hard tasks.

**Core idea: coarse-to-fine search in noise space.**

- **Coarse.** Take a handful of meaningful reference motions (six Cartesian directions + "defer" to the VLA's own sample), and **flow-reverse** them into noise at the current state. These state-dependent *noise anchors* are the menu of options.
- **Fine.** Around each anchor, sample Gaussian particles, weight them by $\exp(\beta Q)$, and average: a refined latent per anchor that can express motions the six directions can't.
- **Select.** A critic $Q(s, z)$, trained with TD, picks the best refined latent. There is **no noise-space actor**: critic + sampling is the policy.

**Main results.**

| Setting | AnchorQ | DSRL | π0.5 zero-shot |
|---|---|---|---|
| LIBERO-90 15-task, 500k steps | **95.5** | 48.3 | 8.5 |
| LIBERO-90 Hard-10, 500k steps | **62.1** | 25.2 (with FRS prefill) | 1.6 |
| RoboTwin 6-task, 500k steps | **70.5** | 47.2 | 47.7 |
| Real Franka, 3 tasks, 100 eps/task | **52/60** | 38/60 | 33/60 |

Plus some theory: anchors reduce how many options must be ruled out; particles trade back bias for complexity; tilting provably favors truly good particles when the critic error is small.

![AnchorQ overview](figs/fig1-overview.webp)
*Paper Fig. 1*

{{video: https://anchorq-rl.com/media/main_figure_gif.mp4 caption="Method animation (project page)"}}

## Method

{{viz: viz/pipeline.html height=640 caption="One AnchorQ decision, step by step (click a step), plus an illustrative toy of how σ and β shape one anchor's refinement (drawn by Claude)"}}

### Coarse: flow-reversed noise anchors

A fixed library $\mathcal{C}$ of reference behaviors is turned into an action chunk at each state, $a^{ref}_c(s) = \varphi(s, c)$, then mapped back through the frozen flow ODE:

$$z_c(s) = \mathrm{RevFlow}(s, a^{ref}_c(s))$$

- Library (from [[frs]]): ±x, ±y, ±z end-effector motions + a **defer** candidate drawn from the VLA's own noise prior → **7** candidates. RoboTwin bimanual: 6 × 6 + defer = **37**.
- Anchors are recomputed every decision (they depend on $s$) and cached with replay, so critic updates never re-run reversal.

### Fine: particles + value tilt (the "refine each anchor with a learned critic" step)

For each anchor $c$, keep $z_c$ and add $M$ perturbations $z_{c,k} = z_c + \sigma\xi_{c,k}$. Then:

$$w_{c,k} \propto \exp\big(\beta\, Q(s, z_{c,k})\big), \qquad \tilde z_c = \sum_k w_{c,k}\, z_{c,k}$$

- The weights are the exact solution of "maximize expected Q minus $\frac{1}{\beta}$KL to uniform" over the cloud.
- $\tilde z_c$ is a **weighted average**, not the argmax particle, so it always stays inside that anchor's neighborhood.
- σ → 0 recovers anchor-only; β → 0 gives the plain mean (≈ the anchor); β → ∞ approaches the best particle.
- **Adaptive β:** $\beta(s) = 1/\max(\text{median ensemble std}, u_{min})$, so the tilt is soft where the 10-head critic disagrees and sharp where it agrees.
- **Adaptive σ:** chosen in [0.05, 0.3] from disagreement on a separate probe cloud; more uncertainty → wider search.

### Selection and learning

| Piece | Choice |
|---|---|
| Action selection | ε-greedy over the $C$ refined latents (ε: 1.0 → 0.05); greedy at eval |
| Critic | 10 heads with randomized priors; REDQ-style min over 2 sampled target heads; prioritized replay |
| Critic input | frozen DINOv2-S features (2 cameras) + proprio, and the full flattened noise latent (10 × 32 on LIBERO) |
| Target | refine cached anchors at $s'$ with fresh particles, pick with online critic, evaluate with target critic |
| Warmups | particles off for the first 10k decisions (LIBERO): early training is anchor-only |
| Real robot | 3-step TD, human-given episode-end reward, async training |

## Key Results

{{viz: viz/results.html height=530 caption="Simulation suites, ablations, precision tasks and the real robot (redrawn by Claude from Tables 1, 2, 4, Fig. 5 and the project page; hoverable, with table views)"}}

**Simulation.** Same frozen π0.5 for every method, 4 seeds, held-out configurations.

- On the 15-task split, AnchorQ is at least 2× DSRL at every matched budget (250 to 2,200 trajectories). At 250k steps it is already 86.0 vs 37.2.
- On Hard-10 the base policy is ~0 (1.6%). AnchorQ still learns to 62.1; DSRL even with FRS-prefilled buffer reaches 25.2.
- On RoboTwin, neither baseline beats the base policy (DSRL 47.2 vs π0.5 47.7; Residual RL 0.0). AnchorQ reaches 70.5.
- Throughput across all sim tasks: **294 vs 149** completions/hr (AnchorQ vs DSRL), the "97% higher" claim.

![Simulation learning curves](figs/fig2-sim-curves.webp)
*Paper Fig. 2*

**Real robot.** Franka + Robotiq in a DROID setup, steering frozen DROID π0.5, 100 online episodes per task, 20 held-out configurations each.

| Task | π0.5 | DSRL | AnchorQ |
|---|---|---|---|
| Stack cups | 13/20 | 15/20 | **18/20** |
| Toast bread | 11/20 | 14/20 | **19/20** |
| Hang towel | 9/20 | 9/20 | **15/20** |
| Average | 55.0% | 63.3% | **86.7%** |

The abstract's "37% improvement" is relative (86.7 / 63.3). AnchorQ is the only method that improves towel hanging.

![Real-world results](figs/fig5-real-world.webp)
*Paper Fig. 5*

{{video: https://anchorq-rl.com/media/real-world-teaser.mp4 caption="Real-world rollouts (project page)"}}

## What matters: Ablations

LIBERO-90 15-task, 500k steps (Table 2):

| Variant | 500k | What it tells you |
|---|---|---|
| AnchorQ (adaptive β and σ) | **95.5** | full method |
| Adaptive β, fixed σ = 0.3 | 94.2 | adaptive σ adds only ~1.3 |
| Fixed β = 0.1, σ = 0.3 | 85.6 | tilting with a fixed β gains only 4.0 over no tilt |
| No tilting, anchors only | 81.6 | **anchors alone already beat DSRL (48.3) by 33 points** |
| Rainbow over discrete anchors | 79.4 | continuous Q over anchors ≈ discrete Q; worse early |
| + half-scale / + rotation anchors | 79.5 / 75.7 | a bigger anchor menu doesn't help |

- **Most of the gain comes from the anchors.** The jump from DSRL to anchor-only is far larger than the jump from anchor-only to the full method.
- **Particles matter on precision tasks.** On four book/pan placement tasks (Table 4), anchor-only is 19–71% and task-dependent; adaptive tilting is 83–91% on all four. DSRL scores 0 on three of them.

![Anchor and tilting analysis](figs/fig4-anchor-analysis.webp)
*Paper Fig. 4: on task 81, tilting produces off-axis end-effector motion beyond the six anchor directions (a); DSRL's executed noise collapses near zero, the π0.5 prior sits at large norm, and anchors occupy a band in between (b)*

## Theory (informal)

| Result | Statement | What it means |
|---|---|---|
| Thm 1 | If a near-optimal action is among the $C$ anchors, restricted search needs $O(\frac{C}{\varepsilon^2}\log\frac{C}{\alpha})$ episodes; a learner over all $N$ modes needs $\Omega(\frac{N-C}{\varepsilon^2}\log\frac{1}{\alpha})$ samples outside the anchors | Prefilling a continuous learner with FRS data does **not** remove this cost; only keeping the restriction does |
| Thm 2 | Larger local radius ρ never increases support bias; value loss ≤ (bias + representation error + selection error)/(1−γ) | Particles buy back expressiveness at the price of a bigger class to learn |
| Thm 3 | If true value gap of good particles > 2 × critic error, tilting raises their odds by $\exp(\beta(\delta - 2\epsilon_Q))$ | Why β should shrink when the critic is uncertain (the adaptive-β rule) |

The analysis is a stylized model (a one-decision problem with $N$ discrete "behavior modes"; an idealized radius ρ instead of Gaussian particles), so it explains the design rather than predicts the numbers.

## Limitations (per the authors)

- Scoring particles at every decision costs extra memory and compute at inference; distilling the adapted behavior into a policy is future work.
- Reference anchors are simple Cartesian motions; extending them to more complex embodiments is open.
- Training is task-specific; multitask post-training is future work.

## Claude's Take

> [!claude] The real contribution is "keep the restriction", not "use flow reversal"
> Flow reversal and the six-direction library come from [[frs]]. What AnchorQ adds is the decision to make those anchors **the RL action space** rather than seed data for a continuous actor. The ablation backs this: anchors-only Q-learning (81.6) is already 33 points above DSRL (48.3), and Thm 1 is precisely the argument that prefilling can't substitute for restriction. Particles and adaptive tilting are the second-order refinement (+14 on average, much more on precision tasks).

> [!claude] The coarse menu quietly encodes task knowledge
> "Six Cartesian directions" works because LIBERO/DROID tasks are tabletop pick-and-place where end-effector translation is most of what matters; the RoboTwin version already needs 37 anchors, and adding rotations *hurt*. The method's sample efficiency rests on that menu being close to right. For in-hand or contact-rich tasks where the useful corrections aren't translations, it's unclear what the anchor library should be.

> [!claude] DSRL looks weak here partly because of a collapse
> Fig. 4b shows DSRL's executed noise collapsing near $\|z\| \approx 0$ and reproducing the base policy's failure. That's a real finding about DSRL's regularization toward the prior, but it also means "AnchorQ vs DSRL" partly measures one failure mode of one baseline. The bimanual RoboTwin result (DSRL 47.2 vs base 47.7) looks like the same thing. A DSRL variant initialized or constrained within the anchor band would be the sharper comparison.

> [!claude] Small real-world sample sizes
> 20 trials per task and 60 per method overall. The pooled difference vs DSRL is significant (p = 0.0067), but per-task gaps like 15 vs 18 on stacking cups are within noise. The towel result (9 → 15 while DSRL stays at 9) is the cleanest single-task evidence.

> [!question] Is particle tilting even on in the real-robot runs?
> Table 3 lists particle scale σ<sub>p</sub> = 0.0 for the real robot (with a particle warmup of 2,000 decisions and an adaptive range of 0.05–0.3). With only 100 episodes per task it's unclear whether particles ever activated, i.e. whether the real results are effectively anchor-only AnchorQ.

> [!question] π0 or π0.5 on the real robot?
> Sec. 4.1 says the real robot uses "DROID-trained π0"; Sec. 4.4, Fig. 5 and the project page say DROID π0.5. Most likely π0.5 and the first is a typo.

## Discussion Log

- **2026-12-10**: Initial write-up.

## My Notes

## Related Work to Read

- **DSRL** (Wagenmaker et al., 2025), "Steering Your Diffusion Policy with Latent Space RL": the continuous noise-space RL baseline; not in the library yet.
- **UniSteer** (Lu et al., 2026): also combines flow inversion with noise-space RL, but with online human corrections and a continuous latent actor.
- **V-GPS** (Nakamoto et al., 2024): value-guided reranking of sampled actions from a frozen generalist.
- **CQN** (Seo and Abbeel, 2024): coarse-to-fine Q-learning in action coordinates, the classical analogue.

## TODO

- [ ] Read [[frs]] alongside this to see exactly what FRS's own RL variant (DSRL + reversed-demo prefill + BC) gets on the same splits
- [ ] Add DSRL (arXiv 2506.15799) to the library as the shared baseline for both
