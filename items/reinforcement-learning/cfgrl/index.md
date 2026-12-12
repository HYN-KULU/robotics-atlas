---
type: paper
title: "Diffusion Guidance Is a Controllable Policy Improvement Operator"
short: CFGRL
authors: [Kevin Frans, Seohong Park, Pieter Abbeel, Sergey Levine]
year: 2026
venue: NeurIPS
arxiv: https://arxiv.org/abs/2505.23458
website:
code: https://github.com/kvfrans/cfgrl
categories: [reinforcement-learning]
keywords: [reinforcement learning, offline RL, classifier-free guidance, diffusion policy, flow matching, behavior cloning, goal-conditioned RL, policy extraction, hierarchical imitation learning, OGBench]
tldr: Classifier-free guidance on an optimality-conditioned diffusion/flow policy samples π̂(a|s)·p(o|s,a)^w, which provably improves on the data policy, with w as a test-time knob. Added to goal-conditioned BC without any value function (w = 3), it beats flow GCBC on 13 of 17 state-based OGBench tasks.
status: to-read
tier: B
tier_why: "Classifier-free guidance as policy improvement; the win is in goal-conditioned BC"
idea: steer-frozen-vla
added: 2026-12-09
reviewed:
cover: figs/fig1-guided-policy.webp
related:
  - id: pld
    note: Another way past the demos for a flow/diffusion VLA (residual off-policy RL, then SFT distillation); CFGRL instead stays supervised and improves the policy at sampling time
  - id: enpire
    note: Its real-world RL uses a BC-regularization weight fixed at training time; CFGRL's pitch is turning exactly that trade-off knob into a test-time guidance weight
  - id: sft-grpo-primer
    note: Background for the KL-to-reference penalty; the paper's Remark 2 is the closed-form optimum of that same KL-regularized objective, π ∝ π_ref·exp(A/β)
  - id: grasps-to-dexterity
    note: A hierarchical diffusion-policy imitation learner; HCFGRL shows guidance can be applied to both levels of such a hierarchy
---

## Summary

**Problem.** BC with diffusion/flow policies is stable and scales, but is only as good as the data. Offline RL can beat the data, but needs a regularization weight that must be swept with many training runs.

**Core idea.** Write the improved policy as a product, $\pi(a|s) \propto \hat\pi(a|s)\, f(A(s,a))$.

- If $f$ is non-negative and non-decreasing in advantage, this product provably improves on $\hat\pi$ (Theorem 1).
- Diffusion scores add for products, and CFG gives the second factor for free: $\nabla \log \hat\pi(a|s) + w\,(\nabla \log \hat\pi(a|s,o) - \nabla \log \hat\pi(a|s))$.
- That samples $\hat\pi(a|s)\,p(o|s,a)^w$. The guidance weight $w$ sets how far to move from the data, at test time.

**Contributions.**

1. A formal link between diffusion guidance and policy improvement (Sec. 4, App. A).
2. A drop-in **policy extractor** for offline RL with an IQL critic (Sec. 5).
3. A **value-free upgrade to goal-conditioned BC**: GCBC is CFGRL at $w=1$; use $w>1$ (Sec. 6).

**Announcement.** @svlevine on X: "Turns out that CFG is... RL?? Come check out @kvfrans & @seohong_park's work about how conditional imitation with diffusion + CFG implements a principled RL method." @seohong_park's quoted post: "It's about doing RL only with BC policies (via CFG)." It was presented at the NeurIPS poster session on 2026-12-09.

![Unconditional, optimality-conditioned and optimality-guided policy](figs/fig1-guided-policy.webp)
*Paper Fig. 1: conditioning on optimality moves mass toward good actions; guidance with $w>1$ moves it further.*

## Method

{{viz: viz/guidance-toy.html height=610 caption="How w reshapes a 1D action distribution for three choices of f (Illustrative · not paper data; drawn by Claude)"}}

### The chain of reasoning

| Step | Statement | Where |
|---|---|---|
| 1 | $\pi \propto \hat\pi \cdot f(A)$ with $f \ge 0$, non-decreasing ⇒ $J(\pi) \ge J(\hat\pi)$ | Remark 1, Theorem 1 |
| 2 | Any $f^w$, $w \ge 0$, also qualifies, so $w$ is a free improvement knob | Eq. 6 |
| 3 | The KL-regularized RL optimum is $\hat\pi \cdot \exp(A)^{1/\beta}$, a product policy | Remark 2 |
| 4 | Define $p(o|s,a) = f(A)/Z(s)$; then $\pi \propto \hat\pi \cdot p(o|s,a)$ | Eqs. 8–9 |
| 5 | Bayes: replace the classifier score by conditional minus unconditional score | Eq. 11 |
| 6 | Scale that difference by $w$ ⇒ samples $\hat\pi \cdot p(o|s,a)^w$ | Eqs. 12–13 |

The proof (App. A) is short: Chebyshev's sum inequality gives $\mathbb{E}_{\pi}[Q^{\hat\pi}] \ge V^{\hat\pi}$ per state, then the stochastic policy improvement theorem.

### Why not train a classifier $p(o|s,a)$?

- It must be a normalized distribution, and $Z(s)$ is awkward.
- Backpropagating through a learned predictor invites adversarial actions, especially out of distribution.
- It would have to stay accurate on partially-noised actions.

CFG sidesteps all three: one network, conditioned on $o \in \{\varnothing, 0, 1\}$.

### Training and sampling

![Algorithms 1–2 and AWR temperature vs CFG weight sweeps](figs/fig2-algorithm-and-awr-vs-cfg.webp)
*Paper Algs. 1–2 and Fig. 2: AWR's $1/\beta$ needs one training run per value; CFGRL's $w$ is swept on one network (ExORL walker-run, cheetah-run).*

- **Training** is a plain flow-matching loss. Label each $(s,a)$ with $o$, and drop the label to $\varnothing$ with probability 0.1.
- **Sampling** mixes velocities: $v = (1-w)\,v_\theta(a,t,s,\varnothing) + w\,v_\theta(a,t,s,o{=}1)$, 16 flow steps.
- **Shared network.** One network with a learned optimality embedding beat separate networks per $o$ (Fig. 7).

### Two instantiations

| | Offline RL (Sec. 5) | Goal-conditioned BC (Sec. 6) |
|---|---|---|
| Optimality $o$ | $1[A(s,a) \ge 0]$ from an IQL critic | "reaches goal $g$": $o$ is the goal itself |
| Implied $f$ | indicator of $A \ge 0$ | $Q^{\hat\pi}(s,a,g)$, via hindsight goal sampling |
| Value function | yes (IQL, expectile 0.9) | **none** |
| $w$ | swept per task over {1, 1.25, 1.5, 2, 3} | fixed $w = 3$ |
| Baselines | AWR, Diffusion AWR, FQL, DDPG | BC, flow BC, GCBC, flow GCBC (+ hierarchical) |

**No importance weights.** AWR's per-sample weights spread loss magnitudes over orders of magnitude, so "most samples are ignored". CFGRL's conditional loss weights samples evenly.

![AWR vs CFGRL per-sample loss magnitudes](figs/fig3-loss-weights.webp)
*Paper Fig. 3*

## Key Results

{{viz: viz/results.html height=620 caption="Table 2 as guided-vs-unguided dumbbells and Table 1 as a per-task dot plot (redrawn by Claude; hover for values and stds)"}}

### Goal-conditioned BC, no value function (Table 2)

Counts and means below are computed by Claude from Table 2.

| Setting | Comparison | Better / tied / worse | Task-mean success |
|---|---|---|---|
| Flat, 17 state tasks | CFGRL vs flow GCBC | 13 / 2 / 2 | 19.4% → 24.4% |
| Flat, 7 visual tasks | CFGRL vs flow GCBC | 4 / 2 / 1 | 10.0% → 16.9% |
| Hierarchical, 17 state tasks | HCFGRL vs flow HGCBC | 15 / 1 / 1 | 27.9% → 40.6% |

Largest gains, per the table:

| Task | Unguided counterpart | CFGRL (guided) |
|---|---|---|
| pointmaze-giant | 4 (flow GCBC) | **30** |
| visual-cube-single | 13 (flow GCBC) | **37** |
| visual-scene | 25 (flow GCBC) | **40** |
| humanoidmaze-medium (hier.) | 23 (flow HGCBC) | **64** |

Losses: pointmaze-teleport (46 → 41), cube-double (3 → 2), visual-cube-double (10 → 7), and hierarchical pointmaze-large (75 → 57).

### The $w$ sweep

![Success rate vs CFG weight on four OGBench tasks](figs/fig4-guidance-sweep.webp)
*Paper Fig. 4: $w = 1$ (dashed line) is GCBC; success mostly rises with $w$, with a dip at $w = 3$ on pointmaze-large.*

The full 17-task sweep (Fig. 6) shows the same trend. The authors note performance "sometimes declines beyond a certain point".

### Offline RL policy extraction (Table 1)

- CFGRL is within 95% of the best on **13 of 17** tasks (9 OGBench, 8 Robomimic).
- It is clearly best on several Robomimic tasks, e.g. square-ph **50.0** vs 15.6 (Diffusion AWR).
- It falls short on pointmaze-large (75.0 vs 98.3), antmaze-teleport (19.2 vs 37.5, FQL), cube-single (45.8 vs 56.7, FQL) and puzzle-3x3 (2.5 vs 5.8).
- All methods share the same IQL critic, so the comparison isolates the extraction step.

## Limitations (per the authors)

- Theory assumes **ground-truth advantages and exact sampling** from the product policy.
- **Simulation only**; nothing on real robots.
- Not a full RL algorithm: it assumes a value function (or the GCBC shortcut) and says nothing about training it.
- "By itself, CFGRL does not represent a state-of-the-art RL algorithm"; it replaces extraction methods like AWR, DDPG and FQL.

## Claude's Take

> [!claude] The real win is in goal-conditioned BC, not offline RL
> Table 1 is "competitive": 13/17 within 95% of best, with large stds on OGBench. Table 2 is the strong result: a fixed $w = 3$, no critic, and gains on most tasks. For anyone already training a goal-conditioned flow policy with goal dropout, this is close to a free inference-time change.

> [!claude] In Sec. 5 the theory does not explain why w helps
> With $f = 1[A \ge 0]$, $f^w = f$ for all $w>0$, so the ideal guided policy is the same for $w = 1$ and $w = 3$. The paper says this openly. Gains from $w > 1$ there come from somewhere else, plausibly CFG's known extrapolation behaviour and imperfect learned scores. Toggle f in the toy above to see the ideal policy freeze.

> [!claude] "Tuned at test time" still means tuned on evaluation returns
> CFGRL removes the training-time sweep, which is real savings. But Table 1 still reports the best $w$ per task out of five values, chosen by rollouts, the same protocol as AWR's $1/\beta$ sweep. In a real offline setting you still need some way to pick $w$.

> [!claude] One step of improvement, relative to the data policy
> The guarantee is $J(\pi_w) \ge J(\hat\pi)$ for the *behaviour* policy, not optimality, and not monotone in $w$. Fig. 4's dip on pointmaze-large and the hierarchical pointmaze-large drop (75 → 57) show that large $w$ can overshoot. Iterating the operator would need fresh data or a new $\hat\pi$.

> [!claude] Why this matters for VLAs
> Flow-matching VLAs like π0 are already trained with this loss. The recipe needs only an optimality or goal label plus label dropout, so improvement past the demos could be a sampling-time knob rather than an RL loop like [[pld]]. The paper does not test this; its policies are 4×512 MLPs.

> [!question] Is "flow GCBC" the w = 1 branch of the same network?
> Sec. 6.1 says flow GCBC "corresponds to" $w = 1$ in the framework. It is not stated whether Table 2's flow GCBC numbers come from CFGRL's own conditional branch (pure guidance gain) or from a separately trained flow GCBC without goal dropout.

> [!question] What exactly is o in the goal-conditioned case?
> Sec. 6 guides on the goal $g$ itself ($\pi(a|s,g)$ vs $\hat\pi(a|s)$), with $p(o|g,s,a) \propto p^\gamma(g|s,a)$ (footnote 3). Algorithm 1's "label with $o \in \{0,1\}$" step reads as goal dropout here, but the paper does not spell out the unconditional token's training rate for Sec. 6.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- Classifier-free diffusion guidance (Ho & Salimans, 2022): the CFG mechanism itself.
- Advantage-weighted regression (Peng et al., 2019): the train-time-temperature baseline CFGRL replaces.
- Flow Q-learning (Park, Li, Levine, ICML 2025): the strongest baseline on several Table 1 tasks.
- Advantage-conditioned diffusion (Kuba, Abbeel, Levine, 2023): the closest prior work, limited to $A \ge 0$ plus rejection sampling.
- OGBench (Park et al., ICLR 2025): the benchmark used throughout.

## TODO

- [ ] Check the cfgrl repo for how GCBC goal dropout and the unconditional branch are trained (resolves both questions above)
- [ ] Read Flow Q-learning to compare against CFGRL's Table 1 losses on antmaze-teleport and cube-single
