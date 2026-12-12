---
type: paper
title: "Kimi k1.5: Scaling Reinforcement Learning with LLMs"
short: Kimi k1.5
authors: [Kimi Team]
year: 2025
venue: arXiv
arxiv: https://arxiv.org/abs/2501.12599
website: https://github.com/MoonshotAI/Kimi-k1.5
code:
categories: [reinforcement-learning]
keywords: [reasoning model, reinforcement learning, RLVR, length control, concise reasoning, chain of thought, policy gradient, curriculum learning, test-time compute, VLM]
tldr: Moonshot's report on RL for a multimodal LLM with up to 128k-token CoT, using a mirror-descent policy gradient (mean baseline, no critic) and partial rollouts. The long-CoT model reaches 77.5 on AIME 2024; long2short methods (group-relative length reward, shorter rollout caps) give a short-CoT model with 60.8 at 3,272 tokens.
status: to-read
tier: B
tier_why: "Long-to-short CoT and a mean-baseline policy gradient; background"
idea: llm-rl-recipes
added: 2026-12-09
reviewed:
cover: figs/fig7-long2short.webp
related:
  - id: fast-rua
    note: Cites Kimi k1.5 as reasoning-length control; Fast-RUA's length-penalty ablation converged slower than concise SFT, matching Kimi's note that the penalty slows early training
  - id: pear
    note: Both use REINFORCE-style updates with a group-mean baseline, no value network, and curriculum sampling; PEAR has no length penalty
  - id: l1
    note: L1 conditions on a user-set budget; Kimi's length reward only ranks responses within a group and has no target length
  - id: o1-pruner
    note: Both shorten relative to the model's own samples; O1-Pruner uses a frozen reference offline, Kimi the current group online
  - id: dapo
    note: Contemporary open recipe for long-CoT RL; DAPO adds overlong-response reward shaping, Kimi a group-relative length reward
  - id: sft-grpo-primer
    note: Background on group baselines, KL/l2 regularisation and SFT-then-RL used to read this report
---

## Summary

### What it is

A technical report on how Moonshot trained **Kimi k1.5**, a multimodal (text + vision) LLM, with large-scale RL. It is in this library for the **RL recipe** and the **long2short / length-penalty methods**.

Model size, RL hyperparameters and token counts for most results are not disclosed.

### Key ingredients

| Ingredient | What they do |
|---|---|
| Long-context RL | RL context up to 128k tokens; longer context keeps improving hard benchmarks |
| Partial rollouts | Cap tokens per iteration; unfinished trajectories continue next iteration from the replay buffer |
| Policy optimisation | Online mirror descent: mean-reward baseline plus an l2 penalty on the log-ratio to the last iterate; no value network |
| Length penalty | Group-relative length reward, warmed up after an initial phase without it |
| Sampling | Curriculum (easy → hard) and prioritised sampling ∝ 1 − success rate |
| Long2short | Model merging, shortest rejection sampling, DPO, and long2short RL to make a short-CoT model |

### Headline numbers

| Model | AIME 2024 | MATH-500 | Codeforces pct. | MathVista |
|---|---|---|---|---|
| k1.5 long-CoT | 77.5 | 96.2 | 94 | 74.9 |
| OpenAI o1 (as reported) | 74.4 | 94.8 | 94 | 71.0 |
| k1.5 short-CoT | 60.8 | 94.6 | — | 70.1 |
| GPT-4o 0513 | 9.3 | 74.6 | — | 63.8 |

*Tables 2–3. The short-CoT model's "+550%" claim is AIME 60.8 vs GPT-4o's 9.3.*

## Method: the RL recipe

{{viz: viz/reward.html height=640 caption="Kimi k1.5's length reward for correct and wrong responses across one sampled group; drag the group's shortest/longest lengths and the weight (drawn by Claude, illustrative)"}}

### Stages before RL

1. Pretraining in three stages (vision-language, cooldown, long-context activation to 131,072 tokens).
2. Vanilla SFT: ~1M text and ~1M text-vision examples, one epoch at 32k then one at 128k.
3. **Long-CoT warm-up SFT**: a small, verified set of long reasoning traces built by prompt engineering, to prime planning, evaluation, reflection and exploration.

### Prompt curation

- Difficulty estimated as the SFT model's pass rate over 10 high-temperature samples.
- Multiple-choice, true/false and proof questions are dropped, since a guessed answer can pass verification.
- A prompt is dropped as "easy to hack" if a model guesses the answer without CoT within N = 8 tries.

### Rewards

| Domain | Reward |
|---|---|
| Code | Pass auto-generated test cases (323 problems kept from 1,000 sampled contest problems) |
| Math | Chain-of-thought reward model (98.5% spot-check accuracy vs 84.4% for a classic value-head RM) |
| Vision | Real-world, synthetic and text-rendered visual reasoning data |

### Policy optimisation (Eqs. 2–3)

At iteration $i$ the current model $\pi_{\theta_i}$ is the reference, and the objective is reward minus $\tau\,\mathrm{KL}(\pi_\theta \| \pi_{\theta_i})$. The practical gradient, for $k$ samples from $\pi_{\theta_i}$:

$$\frac{1}{k}\sum_{j=1}^{k}\Big(\nabla_\theta \log \pi_\theta(y_j, z_j|x)\,(r_j - \bar r) - \frac{\tau}{2}\nabla_\theta \Big(\log \frac{\pi_\theta(y_j, z_j|x)}{\pi_{\theta_i}(y_j, z_j|x)}\Big)^2\Big)$$

- This is REINFORCE with a **mean-reward baseline** (no std normalisation, unlike GRPO), plus an l2 penalty that keeps the update near the last iterate.
- The optimiser is reset each iteration.
- **No value network.** Their argument: a critic would penalise an error step that the model later recovers from, but those recoveries are what long CoT needs to learn.
- Ablation: ReST (fit only the best sample, no negative gradients) learns markedly slower (Fig. 10).

### The length penalty (Sec. 2.3.3)

For the $k$ responses to one problem, with lengths between `min_len` and `max_len`:

$$\lambda_i = 0.5 - \frac{\mathrm{len}(i) - \mathrm{min\_len}}{\mathrm{max\_len} - \mathrm{min\_len}},\qquad \mathrm{len\_reward}(i) = \begin{cases}\lambda_i & \text{correct}\\ \min(0, \lambda_i) & \text{wrong}\end{cases}$$

- Correct answers: the shortest in the group gets +0.5, the longest −0.5.
- Wrong answers: never rewarded for being short; the longer half is penalised.
- If all lengths are equal, the length reward is 0.
- It is added to the task reward with a weighting parameter (value not given).
- **Warm-up**: it slowed early training, so RL starts without it and then switches to a constant penalty.

> [!question] Unreported knobs
> The report does not give τ, k (samples per problem), the length-reward weight, when the penalty switches on, or the model size. The viz treats the weight as a free slider.

### Long2short methods (Sec. 2.4)

| Method | How |
|---|---|
| Model merging | Average weights of the long-CoT and a short-CoT model; no training |
| Shortest rejection sampling | Sample 8 times, SFT on the shortest correct response |
| DPO | Chosen: shortest correct; rejected: wrong longer ones and correct ones ≥ 1.5× longer |
| **Long2short RL** | From the best performance/efficiency RL checkpoint: length penalty on, and a much lower maximum rollout length |

### Infrastructure

![RL training system](figs/fig3-rl-system.webp)
*Paper Fig. 3: (a) iterative synchronous RL system; (b) partial rollouts across iterations*

- Training (Megatron) and inference (vLLM) share GPUs in one Kubernetes pod; switching takes under a minute one way and about ten seconds the other.
- Partial rollouts also detect repeated text, stop it early and can penalise it.

## Key Results

{{viz: viz/results.html height=560 caption="Long-CoT vs short-CoT k1.5, and the short-CoT model vs non-reasoning baselines (Tables 2–3, redrawn by Claude; hoverable, with table views)"}}

### Long2short comparison (Fig. 7)

![Long2short performance](figs/fig7-long2short.webp)
*Paper Fig. 7: accuracy vs mean token length on MATH500 and AIME2024; orange = k1.5 variants, blue = other models*

- Long2short RL gives the best token efficiency of the four methods.
- k1.5-short w/ RL: **60.8 on AIME 2024** (8-run average) at **3,272 tokens** on average.
- k1.5-shortest: **88.2 on MATH500** at about the length of other short models.
- The other points are only plotted, not tabulated.

### Length grows with RL

![Accuracy and length during RL](figs/fig5-length-growth.webp)
*Paper Fig. 5: training accuracy and response length over RL iterations for a smaller internal model*

- Accuracy and response length rise together; harder benchmarks show steeper length growth.
- A smaller model can match a larger one's accuracy with longer CoT, but the larger model is more token-efficient (Fig. 8).
- Curriculum sampling (uniform, then hard only from iteration 24) beats uniform sampling (Fig. 9).

## Limitations (per the authors)

- Making long-context RL training more efficient and scalable remains open.
- Better verification models are needed; easy-to-hack prompts are filtered out rather than solved.

## Claude's Take

> [!claude] "Short-CoT" here means ~3k tokens, not a robot-scale budget
> The k1.5 short-CoT model spends 3,272 tokens per AIME answer. In Fig. 7 it sits several times to the right of GPT-4o and Claude 3.5. The "+550% over GPT-4o" is therefore partly a test-time-compute gap.
>
> For comparison, [[fast-rua]] averages 106 tokens per response and its penalty ablation 164; [[pear]] uses 3.23k per round at xhigh. Kimi's "short" is PEAR's "long".

> [!claude] A group-relative penalty has no notion of a budget
> Kimi's length reward only ranks responses inside one group. It keeps pushing toward the group's shortest correct answer whatever the absolute length, and it cannot be told "stay under 400 tokens" or "≈1 s per turn".
>
> Fast-RUA's ablation is the opposite: a fixed threshold. [[l1]]'s budget-in-prompt is the only one of the three that gives a controllable dial. Kimi's version needs no target, which suits a model whose right length varies by problem.

> [!claude] Both Kimi and Fast-RUA saw the penalty slow training
> Kimi warms the penalty up because it "may slow down training during the initial phases". Fast-RUA's no-SFT run with a >400-token penalty converged at 80 vs 30 updates (≈1,700 vs ≈650 GPU-hours) compared with concise SFT.
>
> Both point the same way: penalise length only after the policy has learned to succeed, or get brevity from data first.

> [!claude] The RL core is close to PEAR's, minus clipping and std normalisation
> Mean-reward baseline, no value network, REINFORCE-style update and difficulty-aware sampling: the same family as [[pear]] (GRPO advantage, no KL, no clipping) and the DAPO-style filter in [[fast-rua]]. Kimi's extra pieces are the l2 log-ratio penalty and the per-iteration optimiser reset. See [[sft-grpo-primer]] for how these knobs compare.

> [!claude] Read the benchmark table with care
> Codeforces uses majority voting over k1.5's own code with self-generated tests (App. C.2). LiveCodeBench uses release v5 for the long model and v4 for the short one, so the 62.5 vs 47.3 gap is not like-for-like. The IF-Eval score comes from an intermediate model (App. C.1).

## Discussion Log

- **2026-12-09**: Initial write-up, focused on the RL recipe and long2short.

## My Notes

## Related Work to Read

- DeepSeek-R1 (released the same week), the other large-scale RLVR report
- [[dapo]] for an open long-CoT RL recipe with overlong-response shaping
- "Do not think that much for 2+3=?" (X. Chen et al., 2024), the long2short framing Kimi cites
- [[l1]] and [[o1-pruner]] for other length rewards

## TODO

- [ ] Check whether the later Kimi K1.5/K2 reports disclose the length-reward weight and warm-up schedule
