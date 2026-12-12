---
type: paper
title: "FlashREINFORCE: Critic-Free Single-Rollout Asynchronous RL for Agentic Language Models"
short: FlashREINFORCE
authors: [Jian Hu, Yifan Zhang, Hao Zhang, Binfeng Xu, Shaokun Zhang, Hongqing Peng, Zhiding Yu, Pavlo Molchanov, Jan Kautz, Yi Dong]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.18627
website:
code: https://github.com/NVIDIA-NeMo/labs-molt
categories: [reinforcement-learning]
keywords: [reinforcement learning, policy gradient, GRPO, RLVR, off-policy RL, importance sampling, trust region, asynchronous RL, tool use, length control]
tldr: An NVIDIA RL recipe that samples one rollout per prompt (no groups, no critic) and trains asynchronously. Three simple choices make it stable. Rewards are centered on the batch mean, each fresh batch gets one update, whole trajectories are dropped when their mean KL drift exceeds δ, and the loss averages within each trajectory. It stays stable for 6,000 updates at lag 4 (AIME24/25 21.7 → 33.7) and on a 30B MoE at lag 8. It matches a Dr. GRPO-style group baseline within 0.5 points and keeps tool use alive where GRPO stops calling tools.
status: to-read
tier: A
tier_why: "The recipe to borrow when rollouts are expensive or can't be repeated per start state (real robots, long agent episodes): one rollout per prompt, batch-mean baseline, sample-mean loss, sequence-level drift gate"
idea: llm-rl-recipes
added: 2026-12-12
reviewed:
cover: figs/fig1-design-choices.webp
related:
  - id: dapo
    note: The group-based recipe this replaces; DAPO's token-level loss is exactly the reduction FlashREINFORCE shows collapses under a batch-mean baseline
  - id: sft-grpo-primer
    note: Background on GRPO's group-mean baseline, which FlashREINFORCE swaps for a batch mean over one rollout per prompt
  - id: kimi-k1-5
    note: Another critic-free policy gradient with a mean baseline, but per prompt group and synchronous
  - id: pear
    note: Robot-use RL with group sampling and token-mean loss; FlashREINFORCE is the single-rollout async alternative for its long multi-round episodes
  - id: fast-rua
    note: Uses PEAR's group-filtered REINFORCE; its slow multi-simulator rollouts are the setting single-rollout async RL targets
  - id: agenticroborl
    note: RLOO advantages + dual-clip PPO for a robot planner; FlashREINFORCE drops groups and clipping and adds a sequence gate
  - id: captain
    note: Keeps a learned critic and KL term; FlashREINFORCE argues neither is needed
  - id: flashrobo
    note: GRPO with a length reward on PEAR; the token-mean length bias analysed here is the same failure mode from the loss side
  - id: l1
    note: Length control via reward; here length blow-up is traced to the loss reduction instead
---

## Summary

**Problem.** In agent RL, rollouts take irregular time (tool calls, environment steps, long reasoning). Asynchronous workers should submit each trajectory as soon as it finishes. But GRPO-style methods need **several rollouts of the same prompt** to form a baseline, which:

- wastes the budget on fewer distinct prompts,
- forces a wait for the whole group,
- doesn't fit environments that give only one trajectory per start state.

**Idea.** Use **one rollout per prompt** and make that stable under asynchrony with no critic. It rests on three easy choices that only work together:

| Component | What it does | Why |
|---|---|---|
| **One-Batch REINFORCE** | $A_i = R_i - \bar R$ over the next $B$ finished trajectories; one update per fresh batch, then discard | Failures get a negative signal without sibling rollouts; no minibatch reuse adds drift |
| **Sequence Trust Region** | Drop a whole trajectory if the mean sampled-action KL proxy $\bar D_i > \delta$ | Off-policy error grows with drift summed over the whole trajectory; masking single tokens leaves stale contexts in place |
| **Sample-Mean Optimization** | Average the loss within each trajectory, then across trajectories | With a batch mean, token-mean weights sum to $\mathrm{Cov}(R,T)/\bar T$, so long failures dominate |

There is one hyperparameter, $\delta$. There is no PPO clipping, no critic, no reference model and no group size.

**Main claims.**

- Stable through 6,000 updates at lag ≈ 4 (DeepSeek-R1-Distill-Qwen-1.5B) and 1,450 updates on Qwen3-30B-A3B at lag 8.
- Within 0.5 points of a strengthened group baseline under identical settings.
- Highest five-benchmark mean on Qwen2.5-Math-1.5B against published synchronous baselines, using half the rollouts.
- 98.3% / 96.5% on ALFWorld seen / unseen.

## Method

![Paper Fig. 2: the three components](figs/fig2-recipe.webp)
*Paper Fig. 2. One fresh-batch update, admission of whole trajectories, sample-mean loss.*

**Batch centering.** $\bar R = \frac1B\sum_j R_j$, $A_i = R_i - \bar R$. This is REINFORCE++'s batch normalization, mean only. The advantages sum to zero, so positive and negative samples carry equal total weight at any success rate. Each batch of $B$ completions (possibly from several policy snapshots) gets **one** optimizer step.

**Token IS + sequence gate.** The behavior probability $\mu_i(a_{i,t}\mid h_{i,t})$ is **stored at generation time**, not recomputed, because inference-engine and learner probabilities can differ.

- The token ratio $\rho_{i,t} = \pi_\theta/\mu_i$ corrects actions at stored histories, but the histories still come from $\mu$.
- Prop. B.2 bounds the remaining surrogate error by $A_{\max} T^2 \bar\kappa$, so it grows with drift over the whole trajectory.
- The gate is a Bernoulli KL between $p=\mu(a_t)$ and $q=\pi_\theta(a_t)$, which lower-bounds the full KL. It is averaged over the trajectory: $m_i = \mathbb 1[\bar D_i \le \delta]$.
- Earlier statistics scale with length: Seq-MIS uses the log-product of ratios, Trust Region Masking the max token KL. With geometric-mean ratio bounds of 0.999 / 1.001, up to 99% of data was rejected and training collapsed.

**Loss.**
$$\mathcal L(\theta) = -\frac1B\sum_{i=1}^B \frac{m_i A_i}{T_i}\sum_{t=1}^{T_i}\mathrm{stopgrad}(\rho_{i,t})\log\pi_\theta(a_{i,t}\mid h_{i,t})$$

**Why sample mean is forced.** Token mean weights trajectory $i$ by $T_i/\sum_j T_j$, and its weights sum to $\mathrm{Cov}(R,T)/\bar T$. When failures are longer, the net update is negative and responses lengthen. A group mean largely cancels this within each prompt (similar lengths), which is why GRPO gets away with token mean and a batch mean doesn't.

{{viz: viz/length-bias.html height=540 caption="Why a batch-mean baseline needs sample-mean loss (Illustrative · not paper data; the formula is the paper's Eq. 16)"}}

**δ in practice.** The recommended default is 0.05, adopted in preliminary OSWorld runs with Nemotron 3 Nano Omni. The experiments use tighter values, 1e-3 to 1e-2. At δ = 3e-3 the gate rejects only 0.13% of trajectories.

## Key Results

| Setting | FlashREINFORCE | Comparison |
|---|---|---|
| R1-Distill-1.5B, lag ≈ 4, AIME24/25 mean | 21.7 → **33.7** at ~5,900 updates | 30.6 without the gate |
| Controlled: 128×1 batch mean vs 32×4 group mean (same loss, lag, data) | +0.43 over 30 paired evals | Group mean +0.22 after step 3,000; both within the ~0.8 checkpoint-to-checkpoint noise |
| Qwen2.5-7B tool use, step 600, 3-bench mean | **37.0**, 3.25 calls | GRPO 30.3, **0.00 calls** |
| Qwen3-30B-A3B tool use, step 800 (lag 8 vs GRPO lag 1) | **67.1** | GRPO 60.3 |
| Qwen2.5-Math-1.5B, 5-bench mean (256k async rollouts) | **38.0** | GRPO 36.3, C-RF + NTF 35.3 (512k, synchronous, published) |
| ALFWorld seen / unseen (Qwen2.5-7B) | **98.3 / 96.5** | C-RF + NTF 90.5 / 86.3, GRPO 78.6 / 76.8 (published) |

{{viz: viz/results.html height=690 caption="Ablations, tool use vs GRPO, published baselines and the long-run gate comparison (Paper Fig. 1, Tables 2, 4–7, 10)"}}

![Paper Fig. 4: Qwen3-30B-A3B tool-use accuracy](figs/fig4-moe-lag8.webp)
*Paper Fig. 4. Three FlashREINFORCE configurations at lag 8 against GRPO at lag 1 on the 30B MoE; GRPO has two sharp drops near updates 500 and 700.*

## What matters: Ablations

![Paper Fig. 1: one switch at a time](figs/fig1-design-choices.webp)
*Paper Fig. 1. Each choice (green) against its common alternative (gray), with everything else held fixed.*

- **Positive-only** (no negative signal): 9.8 vs 36.2 mean and **no tool calls**.
- **Token mean**: from the same step-900 checkpoint, length goes 2,573 → 3,947 tokens and truncation 18.8% → 45.3% within ~150 updates, while reward barely moves (0.430 → 0.403). Reward alone wouldn't flag it.
- **Token-level masking** (same proxy, same δ): AMC23 51.9 → 26.3, reward 0.18 → 0.01, entropy 0.37 → 5.6 by step 1,237. Sequence-level admission stays stable through 2,160 steps.
- **No gate**: identical to gated for ~4,000 updates, then plateaus (30.6 vs 33.7). On ALFWorld, removing IS and the gate together drops step-40 success from 81.0 / 77.6 to 35.0 / 27.6.
- **Four sequential minibatches** of a 512 batch vs fresh 128 batches, at equal data and steps: 26.80 vs 28.45.
- **Optional negative-token filtering** (App. C): keep only the top 90% highest-entropy tokens of failed trajectories. This gives a small gain (tool use 37.0 → 39.4; math peak 37.91 vs 37.09). Aggressive filtering (q = 0.2) kills tool use, and full filtering is the positive-only failure again.

## Limitations (per the authors)

- One trajectory-level advantage for every token, so there is no per-turn credit assignment. A learned value model (SAO) can do better on multi-turn tasks.
- Designed as a compute-efficient recipe, with no claim of best accuracy for every model, task or budget.
- The drift proxy only sees sampled actions; statistics that track unobserved actions, and long-horizon environments such as OSWorld, are left to future work.

## Claude's Take

> [!claude] The contribution is the interlock, and the clean evidence is the controlled 128×1 vs 32×4 run
> No single piece is new: batch-mean centering comes from REINFORCE++, the Bernoulli KL proxy from DPPO, sample-mean loss from pre-DAPO practice. The useful result is that **a batch-mean baseline only works with sample-mean loss**, because $\mathrm{Cov}(R,T)/\bar T$ is the exact token-mean imbalance. Of all the comparisons, only Sec. 4.3 changes one thing (how rollouts are allocated): the arms are within 0.5 points, which is below checkpoint noise. That is the result to remember: **you lose nothing by giving up groups**.

> [!claude] The headline wins over GRPO are against GRPO's loss, not its sampling
> In Table 2, GRPO runs with PPO clipping and its own loss, and on Qwen2.5-7B it **stops calling tools**. That is a loss-design failure the paper's own ablations reproduce with token mean or positive-only signal, not an inherent cost of groups. Similarly, the 38.0 vs 36.3 math mean is a copied, synchronous veRL baseline in a different stack. That lead is mostly OlympiadBench (+9.6), while FlashREINFORCE trails on MATH-500 and AMC23. Read the published-baseline tables as "at least as good, with half the rollouts", not as a clear win.

> [!claude] Why this matters for robot agents more than for math
> On a real robot, or in a slow multi-simulator harness like [[fast-rua]] or [[pear]], you usually **cannot re-roll the same start state G times**, and episode times vary wildly. One rollout per start state, consumed asynchronously as it finishes, is the natural regime there. The other robot-agent RL notes all use group baselines: [[pear]] and [[fast-rua]] use group-filtered REINFORCE, [[agenticroborl]] RLOO, [[flashrobo]] GRPO. This paper is the first evidence in the library that dropping groups costs nothing. Two caveats:
>
> - Binary terminal rewards with one advantage per trajectory are exactly where robot credit assignment is weakest, which [[insync]] and [[captain]] attack from the other side.
> - Nothing here is tested on an embodied environment beyond ALFWorld (text).

> [!claude] Token-mean collapse is invisible in reward, so watch length and truncation
> Table 6b is a practical diagnostic: reward moves 0.430 → 0.403 while truncation more than doubles. Any agent RL run with a batch-level baseline should log the truncation rate and the reward–length covariance, not only reward.

> [!question] How sensitive is the gate in practice?
> The paper recommends δ = 0.05 but runs 1e-3 to 1e-2, and at 3e-3 it rejects only 0.13% of trajectories. With so little rejected, it's unclear how much of the post-4,000-step gap (33.7 vs 30.6, single runs) is the gate filtering outliers and how much is run-to-run variance. No seeds are reported.

## Discussion Log

- **2026-12-12**: Initial write-up.

## My Notes

## Related Work to Read

- **SAO** (Hou et al., 2026, arXiv 2607.07508): single-rollout async RL with a learned value baseline; the critic-based alternative.
- **C-RF + NTF**, "Rethinking groups in critic-free RLVR" (Wu et al., 2026, arXiv 2606.17250): the synchronous single-rollout baseline.
- **DPPO** (Qi et al., 2026, arXiv 2602.04879): divergence-based trust regions; the source of the Bernoulli KL proxy.
- **REINFORCE++** (Hu et al., 2025, arXiv 2501.03262): batch-level advantage normalization.

## TODO

- [ ] Check in the labs-molt code how the behavior log-probs are stored with async rollouts, and how hard dropping in a robot-agent environment (one trajectory per scene) would be
- [ ] See if SAO reports per-turn credit gains on multi-turn tasks large enough to justify a critic
