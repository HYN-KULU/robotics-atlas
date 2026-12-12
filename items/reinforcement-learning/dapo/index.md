---
type: paper
title: "DAPO: An Open-Source LLM Reinforcement Learning System at Scale"
short: DAPO
authors: [Qiying Yu, Zheng Zhang, Ruofei Zhu, Yufeng Yuan, Xiaochen Zuo, Yu Yue, Weinan Dai, Tiantian Fan, Gaohong Liu, Juncai Liu, Lingjun Liu, Xin Liu, Haibin Lin, Zhiqi Lin, Bole Ma, Guangming Sheng, Yuxuan Tong, Chi Zhang, Mofan Zhang, Ru Zhang, Wang Zhang, Hang Zhu, Jinhua Zhu, Jiaze Chen, Jiangjie Chen, Chengyi Wang, Hongli Yu, Yuxuan Song, Xiangpeng Wei, Hao Zhou, Jingjing Liu, Wei-Ying Ma, Ya-Qin Zhang, Lin Yan, Mu Qiao, Yonghui Wu, Mingxuan Wang]
year: 2025
venue: NeurIPS
arxiv: https://arxiv.org/abs/2503.14476
website: https://dapo-sia.github.io/
code: https://github.com/BytedTsinghua-SIA/DAPO
categories: [reinforcement-learning]
keywords: [reinforcement learning, GRPO, PPO, RLVR, post-training, entropy collapse, dynamic sampling, long chain-of-thought, reward shaping, math reasoning]
tldr: ByteDance Seed and Tsinghua AIR release a full LLM RL recipe (algorithm, verl code, 17K-problem math set) that takes Qwen2.5-32B base from naive GRPO's 30 to 50 on AIME 2024, above DeepSeek-R1-Zero-Qwen-32B (47). Four fixes do it, Clip-Higher, Dynamic Sampling, token-level loss and overlong reward shaping, plus dropping the KL term. Dynamic Sampling (drop all-correct/all-wrong groups) is the largest single step, +8.
status: to-read
tier: A
tier_why: "The GRPO fixes (dynamic sampling, clip-higher, overlong filtering) that robot-agent RL now copies"
idea: llm-rl-recipes
added: 2026-12-09
reviewed:
cover: figs/fig1-aime-curve.webp
related:
  - id: sft-grpo-primer
    note: Background on PPO/GRPO; its variants table and clipping tab summarise DAPO's techniques, this note gives the details and ablation numbers
  - id: pear
    note: Adopts DAPO's group filter, token-mean loss and no-KL; drops clipping entirely (plain REINFORCE)
  - id: fast-rua
    note: Cites DAPO for keeping only mixed success/failure groups; its RL is PEAR's DAPO-filtered recipe
  - id: fast-rua-zhihu
    note: Documents from Fast-RUA's repo which DAPO pieces its RL config uses (group filter with refill, token-mean, no KL)
  - id: fewer-tokens
    note: Its 4B coder's GRPO uses DAPO's exact clip pair (0.2 / 0.28) and no KL
  - id: agenticroborl
    note: Dual-clip PPO with the same asymmetric ε 0.2 / 0.28 and no KL, on RLOO advantages
  - id: captain
    note: Counter-example; keeps a KL term to the SFT model and uses a learned critic instead of DAPO-style tricks
  - id: zap
    note: Uses Dr. GRPO-style normalisation instead of DAPO's token-level loss; no DAPO pieces named
  - id: cap-x
    note: CaP-RL uses GRPO with an environment reward; the note gives no loss details to compare
  - id: kimi-k1-5
    note: Cited by DAPO among reasoning-model reports whose RL details it says are not fully disclosed
  - id: l1
    note: Length control for reasoning RL; compare with DAPO's Soft Overlong Punishment
  - id: o1-pruner
    note: Length-aware RL to shorten reasoning; another take on the length term DAPO adds to the reward
---

## Summary

### The problem

DeepSeek-R1 and OpenAI o1 showed that large-scale RL makes LLMs reason. Neither report gives enough detail to reproduce it.

The authors' first naive GRPO run on Qwen2.5-32B base reached **30** on AIME 2024. DeepSeek's RL on the same base model reached **47**.

They trace the gap to three failure modes:

- **Entropy collapse**: the model stops exploring; sampled answers in a group become near-identical.
- **Reward noise**: long but sound answers are punished when they hit the length cap.
- **Training instability**: entropy and response length blow up late in training.

### The contribution

**DAPO** (Decoupled Clip and Dynamic sAmpling Policy Optimization) is GRPO with four fixes and no KL term.

| # | Technique | Fixes |
|---|---|---|
| 1 | Clip-Higher | Entropy collapse |
| 2 | Dynamic Sampling | Batches full of zero-gradient groups |
| 3 | Token-Level Policy Gradient Loss | Long responses under-weighted per token |
| 4 | Overlong Reward Shaping | Noise from punishing truncated answers |
| – | Remove KL penalty | An unnecessary leash in long-CoT RL |

Everything is released: training code on verl, the **DAPO-Math-17K** dataset and the DAPO-Qwen-32B checkpoint.

The result: **50** on AIME 2024 avg@32, with "50% training steps" of DeepSeek-R1-Zero-Qwen-32B (Fig. 1).

![AIME 2024 accuracy over training](figs/fig1-aime-curve.webp)
*Paper Fig. 1: AIME 2024 avg@32, pass@32 and cons@32 over gradient steps; the dashed line is DeepSeek-R1-Zero-Qwen-32B (47)*

## Method

New to RL? Read [[sft-grpo-primer]] sections 3–4 first. This section assumes you know what an advantage, the importance ratio $r$ and clipping are.

### Starting point: GRPO

For each question, sample a group of $G$ answers, score each with a rule, and normalise within the group:

$$\hat A_{i,t} = \frac{R_i - \operatorname{mean}(\{R_j\})}{\operatorname{std}(\{R_j\})}$$

Every token of answer $i$ shares this advantage. GRPO then applies the PPO clipped objective, averaged **per answer first, then over answers**, minus a KL penalty (paper Eq. 5).

**Reward** (Section 2.4): $+1$ if the final answer is equivalent to the ground truth, $-1$ otherwise. No learned reward model.

### The DAPO objective

$$\mathcal{J}_{\text{DAPO}} = \mathbb{E}\Bigg[\frac{1}{\sum_{i=1}^{G}|o_i|}\sum_{i=1}^{G}\sum_{t=1}^{|o_i|}\min\Big(r_{i,t}\hat A_{i,t},\ \text{clip}\big(r_{i,t},\,1-\varepsilon_{\text{low}},\,1+\varepsilon_{\text{high}}\big)\hat A_{i,t}\Big)\Bigg]$$

subject to $0 < |\{o_i \text{ correct}\}| < G$ (paper Eq. 8).

Compared with GRPO, four things are visible in the equation:

- Two clip bounds instead of one $\varepsilon$ → **Clip-Higher**.
- One normaliser $\sum_i |o_i|$ over all tokens → **token-level loss**.
- The constraint on correct answers → **Dynamic Sampling**.
- No $\beta D_{\text{KL}}$ term → **KL removed**.

Overlong shaping lives in the reward, not the loss.

{{viz: viz/ablation-ladder.html height=530 caption="AIME 2024 avg@32 as each technique is added, from paper Table 1 (click a bar for what it changes; table view inside)"}}

### Removing the KL term (Section 2.3)

**What KL does.** In RLHF, a KL penalty keeps the policy close to a frozen reference model. That stops it drifting into reward-hacking text.

**Why DAPO drops it.** A long-CoT reasoning model is *supposed* to move far from its starting point. With a rule-based reward there is little to hack, so the leash only slows learning.

**Evidence.** None in the paper: there is no ablation row for KL.

### 1. Clip-Higher (Section 3.1)

**Plain-language version.** PPO clipping caps how much one update can raise a token's probability, as a *ratio* of its old probability. A ratio cap hurts rare tokens most.

The paper's example, with $\varepsilon = 0.2$:

| Old probability | Max after one update | Room to grow |
|---|---|---|
| 0.01 ("exploration" token) | 0.012 | +0.002 |
| 0.9 ("exploitation" token) | 1.08 (i.e. no real cap) | Unbounded in practice |

So likely tokens become certain fast, while good-but-rare tokens can barely move. The policy's entropy collapses.

**Evidence that the cap binds on rare tokens.** The mean probability of up-clipped tokens stays below 0.2 (Fig. 3a).

**The fix.** Split $\varepsilon$ into two:

| Bound | Value | Applies to | Changed? |
|---|---|---|---|
| $\varepsilon_{\text{low}}$ | 0.2 | Tokens being pushed **down** ($\hat A < 0$) | No |
| $\varepsilon_{\text{high}}$ | 0.28 | Tokens being pushed **up** ($\hat A > 0$) | Raised |

Why not raise $\varepsilon_{\text{low}}$ too? It would let updates push rare tokens' probability toward 0 and collapse the sampling space.

**Effect.** Entropy stays around 0.4–0.5 instead of falling to near 0, and AIME keeps rising instead of plateauing (Fig. 2). In Table 1 it adds **+2** (36 → 38).

The primer's clipping tab ([[sft-grpo-primer]], "PPO clipping") lets you drag $\varepsilon_{\text{low}}$ and $\varepsilon_{\text{high}}$ and see the flat regions move.

![Clip-Higher keeps entropy up](figs/fig2-clip-higher.webp)
*Paper Fig. 2: AIME avg@32 (left) and generation entropy (right) with and without Clip-Higher*

### 2. Dynamic Sampling (Section 3.2)

**Plain-language version.** If all $G$ answers to a question are right (or all wrong), every advantage is 0. That question contributes **no gradient**, yet still takes a slot in the batch.

As training succeeds, more questions become all-correct (Fig. 3b), so the effective batch keeps shrinking and the gradient gets noisier.

**The fix.**

1. Over-sample questions.
2. Drop every group whose accuracy is exactly 0 or 1.
3. Keep sampling until the batch is full of mixed groups (Algorithm 1, lines 6–8).

**Cost.** More generation per step. The authors argue it is small in wall-clock terms, because a synchronous step already waits on its longest samples. Fig. 6 shows the same accuracy reached in fewer steps.

**Effect.** The largest single gain in Table 1: **+8** (42 → 50).

This is the piece the robot-agent papers in this library call "DAPO's group filter".

### 3. Token-Level Policy Gradient Loss (Section 3.3)

**Plain-language version.** GRPO averages the loss within each answer, then across answers. Every answer gets equal total weight, whatever its length.

So each token of a 10,000-token answer gets 1/10 the weight of a token in a 1,000-token answer. Two problems follow:

- Good long reasoning is under-learned.
- Long gibberish and repetition are under-punished, so entropy and length grow unhealthily (Fig. 4).

**The fix.** Divide by the total token count of the whole group, $\sum_i |o_i|$. Every token now counts equally, so a pattern is promoted or suppressed the same amount wherever it appears.

**Effect.** Only **+1** in Table 1 (41 → 42). The paper's case rests on stability: without it, entropy and mean length spike (Fig. 4).

{{viz: viz/length-explainer.html height=730 caption="Illustrative · not paper data: per-token loss weight under sample-level vs token-level averaging (editable group), and the overlong reward of Eq. 13 under the three truncation rules"}}

![Token-level loss keeps entropy and length in check](figs/fig4-token-level-loss.webp)
*Paper Fig. 4: generation entropy (left) and mean response length (right) with and without token-level loss*

### 4. Overlong Reward Shaping (Section 3.4)

**Plain-language version.** Generation stops at a hard token limit. By default a truncated answer is scored as wrong. A correct line of reasoning that simply ran long is then punished like nonsense, which the paper calls reward noise.

DAPO handles this in two steps, both in Table 1:

| Step | Rule for truncated answers | Table 1 |
|---|---|---|
| Overlong Filtering | Mask them out of the loss entirely | 30 → 36 |
| Soft Overlong Punishment | Add a length penalty that ramps in before the cap | 38 → 41 |

**The soft penalty** (paper Eq. 13), added to the ±1 correctness reward:

$$R_{\text{length}}(y) = \begin{cases} 0, & |y| \le L_{\max} - L_{\text{cache}} \\ \dfrac{(L_{\max} - L_{\text{cache}}) - |y|}{L_{\text{cache}}}, & L_{\max} - L_{\text{cache}} < |y| \le L_{\max} \\ -1, & L_{\max} < |y| \end{cases}$$

| Setting | Value (Section 4.1) |
|---|---|
| Expected max length $L_{\max} - L_{\text{cache}}$ | 16,384 tokens |
| Soft punishment cache $L_{\text{cache}}$ | 4,096 tokens |
| Generation cap $L_{\max}$ | 20,480 tokens |

So nothing changes below 16,384 tokens, and the penalty ramps linearly to −1 at the cap.

![Overlong filtering](figs/fig5-overlong-filtering.webp)
*Paper Fig. 5: AIME avg@32 (left) and entropy (right) with and without overlong filtering*

### Dataset: DAPO-Math-17K (Section 3.5)

- Problems scraped from the web and official competition sites, plus manual annotation.
- Answers in mixed formats (expressions, formulas) are hard to check by rule.
- An LLM rewrites each problem so the answer is an **integer**, e.g. "answer is $k - m\sqrt{n}$, give $k+m+n$" (Appendix A).
- Result: 17K prompts, each with an integer answer.

### Training settings (Section 4.1)

| Setting | Value |
|---|---|
| Base model | Qwen2.5-32B (base, no SFT) |
| Framework | verl |
| Optimizer | AdamW, constant lr $1\times10^{-6}$, linear warm-up over 20 rollout steps |
| Rollout | 512 prompts × 16 responses |
| Updates | Mini-batch 512 → 16 gradient updates per rollout step |
| Clip | $\varepsilon_{\text{low}} = 0.2$, $\varepsilon_{\text{high}} = 0.28$ |
| Length | 16,384 + 4,096 soft cache = 20,480 max |
| Evaluation | AIME 2024 ×32, avg@32, temperature 1.0, top-p 0.7 |
| Hardware | 128 H20 GPUs (project page; not in the paper) |

## Key Results

### Main result

| Model | AIME 2024 avg@32 |
|---|---|
| DeepSeek-R1-Zero-Qwen-32B | 47 |
| Naive GRPO (Qwen2.5-32B) | 30 |
| **DAPO (Qwen2.5-32B)** | **50** |

### The ablation ladder (Table 1)

Each row adds one technique on top of all rows above it.

| Row | AIME24 avg@32 | Step gain |
|---|---|---|
| Naive GRPO | 30 | – |
| + Overlong Filtering | 36 | +6 |
| + Clip-Higher | 38 | +2 |
| + Soft Overlong Punishment | 41 | +3 |
| + Token-level Loss | 42 | +1 |
| + Dynamic Sampling (= DAPO) | 50 | +8 |

Grouped by problem:

| Group | Techniques | Combined gain |
|---|---|---|
| Length handling | Overlong Filtering + Soft Punishment | +9 |
| Exploration | Clip-Higher | +2 |
| Loss weighting | Token-level loss | +1 |
| Batch signal | Dynamic Sampling | +8 |

### Training dynamics (Section 4.3)

The paper gives monitoring advice rather than numbers:

- **Length** should mostly grow, but can stall or dip for long periods.
- **Training reward** rises steadily and correlates poorly with validation accuracy, a sign of overfitting the training set.
- **Entropy** should stay in a band. Too low means no exploration; too high means gibberish. A slow upward trend was best for them (Fig. 7).

### Emergent reflection (Section 4.4)

Early in training the model almost never checks its earlier steps. Later it shows reflection and backtracking, e.g. "However, wait a moment, let's rethink about the dihedral angle…" (Table 2).

## Who in this library uses DAPO

Only [[pear]] and [[fast-rua]] name DAPO. Two others use DAPO's exact clip values without (per their notes) naming it.

| Item | Clip-Higher | Dynamic Sampling | Token-level loss | Overlong shaping | No KL |
|---|---|---|---|---|---|
| [[pear]] | **Dropped**: no clipping at all | **Yes** ("DAPO filter") | **Yes** (token-mean) | Not used | **Yes** |
| [[fast-rua]] (via [[fast-rua-zhihu]]) | **Dropped**: no clipping | **Yes**, with refill | **Yes** (token-mean) | Not used | **Yes** |
| [[fewer-tokens]] (Coder-4B) | **Yes**: 0.2 / 0.28 | Not stated | Not stated | Not stated | **Yes** |
| [[agenticroborl]] | **Yes**: dual-clip PPO, 0.2 / 0.28 | Not stated | Not stated | Not stated | **Yes** |
| [[captain]] | No (ratio mask 0.2–4) | Not stated | Not stated | No | **No**: KL to SFT, β = 0.002 |
| [[zap]] | Not stated | Not stated | No: Dr. GRPO style | Own length penalty on success | Not stated |
| [[cap-x]] (CaP-RL) | Not stated | Not stated | Not stated | Not stated | Not stated |

### PEAR and Fast-RUA: the DAPO subset that matters for robots

**Taken:** the group filter, token-mean loss and no KL. Fast-RUA's paper cites it as "Retain groups containing both successes and failures (Yu et al., 2025)".

**Dropped:** Clip-Higher, because they drop clipping and importance ratios entirely. Both use plain REINFORCE with score centering for off-policy lag.

**Not applicable:** overlong shaping. Robot episodes end on a turn or step budget, not a token cap. Fast-RUA's only length penalty (400 tokens, no-SFT ablation) is its own design.

**Added on top:** Fast-RUA also skips start states already solved 8/8 with probability 0.8, a cheaper pre-filter for the same zero-gradient problem.

### Why the filter matters even more for robots

PEAR's base model succeeds on about 2% of LIBERO Goal/Spatial/Object episodes (PEAR Section 3.3). With groups of 8, the chance a group is mixed is $1 - 0.98^8 - 0.02^8 \approx 15\%$ (my arithmetic, not from either paper).

So without the filter, roughly 85% of a batch would carry zero gradient.

## Limitations (per the authors)

The paper has no limitations section. What it states about scope:

- Experiments are on math only, with the claim that the method "can be readily transferred to other tasks".
- Results depend on interacting subsystems, so small changes in data or hyperparameters can shift outcomes a lot (Section 4.3).
- Training reward correlates poorly with validation accuracy, i.e. some overfitting to the training set.
- The emergence of reflection is observed but left unexplained.

## Claude's Take

> [!claude] Read Table 1 as one path, not five independent effects
> The ladder is cumulative, in one fixed order, with one run per row.
>
> - A technique's gain depends on what is already on. Token-level loss's +1 is measured *after* both overlong fixes, which already tame long responses.
> - No row removes a technique from the full system, so we can't tell what DAPO loses without each piece.
> - Run-to-run noise looks comparable to the small steps. The repo's early run without token-level loss and Dynamic Sampling reports 44, while the matching Table 1 row says 41.

> [!claude] The real contribution is Dynamic Sampling plus length hygiene
> Nine of the 20 points come from how truncated answers are treated, and eight from Dynamic Sampling. Clip-Higher (+2) and token-level loss (+1) are small in AIME terms. They are justified mainly by entropy and length curves (Figs. 2, 4). That matches what the robot papers kept: the filter, not the clip.

> [!claude] "50% of the training steps" needs care
> - DAPO's x-axis counts gradient updates, 16 per rollout step.
> - Dynamic Sampling generates more samples per step, so steps are not equal in compute.
> - The DeepSeek-R1-Zero-Qwen-32B point is drawn at 10,000 steps in Fig. 1, but the paper doesn't say where that number comes from.
>
> The headline is better read as "matches R1-Zero-Qwen-32B with a fully open recipe", which is the more durable contribution.

> [!claude] Overlong Filtering's own curve is less tidy than its +6
> In Fig. 5a the filtered run peaks near 0.35 around step 3,000, falls to about 0.23 by step ~3,600, then partly recovers (values read off the plot). What clearly improves is entropy: the unfiltered run's entropy explodes after step ~3,600 (Fig. 5b). "Stabilizes training" is the better-supported claim than the accuracy gain.

> [!claude] Removing KL is asserted, not tested
> Section 2.3 argues KL is unnecessary for long-CoT RL, but no experiment compares with and without it. The library's robot papers split on this: [[pear]], [[fast-rua]], [[fewer-tokens]] and [[agenticroborl]] drop KL; [[captain]] keeps a small one to its SFT model.

> [!question] Does Table 1's naive GRPO baseline include a KL term and which ε?
> Eq. 5 defines GRPO with a KL term, and Section 2.3 says DAPO excludes it. Table 1 has no "remove KL" row, so either the baseline already lacks KL or its removal is folded into some step. The paper does not say.

> [!question] Repo's 44 vs Table 1's 41
> The GitHub README reports 44 for an early DAPO run "w/o Token-level PG Loss & Dynamic Sampling". The Table 1 row with the same techniques (through Soft Overlong Punishment) shows 41. Different runs or settings? Neither source explains it.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- Dr. GRPO, "Understanding R1-Zero-Like Training" (Liu et al., arXiv 2503.20783): argues for removing GRPO's length and std normalisation; a different answer to DAPO's token-level loss.
- "What's behind PPO's collapse in long-CoT? Value optimization holds the secret" (Yuan et al., arXiv 2503.01491; several DAPO authors): the value-based, PPO-with-critic route.
- [[kimi-k1-5]]: a reasoning-RL report from the same period, cited by DAPO.
- [[l1]] and [[o1-pruner]]: length control as an explicit RL objective, vs DAPO's soft cap.
- GSPO (arXiv 2507.18071): sequence-level ratios and clipping; see the variants table in [[sft-grpo-primer]].

## TODO

- [ ] Check the NeurIPS camera-ready for an ablation that removes the KL term or one technique at a time
- [ ] Compare the wandb curves of the early (44) and full (50) runs in the repo
