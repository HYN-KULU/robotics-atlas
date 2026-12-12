---
type: paper
title: "L1: Controlling How Long A Reasoning Model Thinks With Reinforcement Learning"
short: L1 (LCPO)
authors: [Pranjal Aggarwal, Sean Welleck]
year: 2025
venue: COLM
arxiv: https://arxiv.org/abs/2503.04697
website: https://cmu-l3.github.io/l1
code: https://github.com/cmu-l3/l1
categories: [reinforcement-learning]
keywords: [reasoning model, length control, reinforcement learning, GRPO, reward shaping, concise reasoning, test-time compute, chain of thought, RLVR, math reasoning]
tldr: LCPO puts a target length ("Think for N tokens.") in the prompt and trains with GRPO on correctness minus a length term, turning 1.5B DeepScaleR into L1 (~3% mean length error on math). At 512–1024 tokens it beats S1 budget forcing by 20–25 points; at ~820 tokens L1-Max averages 47.8% on four math sets vs GPT-4o's 45.6%.
status: to-read
tier: B
tier_why: "Length control by a target in the prompt; background for robot latency budgets"
idea: llm-rl-recipes
added: 2026-12-09
reviewed:
cover: figs/fig1-teaser.webp
related:
  - id: fast-rua
    note: Cites L1 as reasoning-length control; its ablation uses a CoT length penalty (over 400 tokens) that reaches 164 tokens but converges slower than concise SFT
  - id: pear
    note: Trained only at xhigh effort; its success collapses at low effort (74.4% → 21.9%), the failure L1's budget-conditioned training is designed to avoid
  - id: o1-pruner
    note: Same goal (shorter reasoning via RL), but with a reference-relative length reward and no user-set budget
  - id: kimi-k1-5
    note: Contemporary length penalty inside a large RL recipe (group-relative length reward) plus long2short methods
  - id: sft-grpo-primer
    note: Background on GRPO, the RL algorithm LCPO plugs its reward into
  - id: fast-rua-zhihu
    note: Documents that Fast-RUA's length penalty is used only in the no-SFT ablation
---

## Summary

### Problem

Reasoning models get better by thinking longer, but **their length is not controllable**. Users cannot buy a fixed accuracy at a fixed token cost.

The existing fix, **S1 budget forcing**, truncates the chain of thought or appends "Wait" at test time. The paper shows this badly hurts accuracy (Fig. 1).

### Core idea

Put the budget in the prompt and **train the model to respect it with RL**.

- Each training prompt gets the suffix "Think for $n_{gold}$ tokens.", with $n_{gold}$ drawn uniformly from 100–4000.
- The reward combines correctness and distance from $n_{gold}$.
- The method is called **LCPO** (Length Controlled Policy Optimization); the resulting models are **L1-Exact** and **L1-Max**.

### Main claims

| Claim | Number | Source |
|---|---|---|
| Beats S1 at low budgets | +20–25 points absolute, 100–150% relative, at 512 and 1024 tokens | Sec. 5, Fig. 2 |
| Length precision on math | ~3% mean error | Fig. 11 |
| Short-CoT strength | L1-Max 47.8% vs GPT-4o 45.6% at ~820–860 tokens | Table 1 |
| Cost vs unconstrained model | L1-Exact ~1% below DeepScaleR-4K | Sec. 5 |

![L1 teaser](figs/fig1-teaser.webp)
*Paper Fig. 1: pass rate vs tokens used. L1 curves sit above S1 budget forcing at every budget.*

## Method

{{viz: viz/reward.html height=640 caption="LCPO's reward shapes (Eq. 1, Eq. 2 and the App. A.7 ablations) as a function of output length; drag the target and α (drawn by Claude, illustrative)"}}

### L1-Exact (Eq. 1)

$$r(y, y_{gold}, n_{gold}) = \mathbb{I}(y = y_{gold}) - \alpha \cdot |n_{gold} - n_y|$$

- Penalises **both** overshoot and undershoot.
- $\alpha = 0.0003$, so missing the target by 1,000 tokens costs 0.3 reward.
- Trained for 700 GRPO steps.

### L1-Max (Eq. 2)

$$r = \mathbb{I}(y = y_{gold}) \cdot \mathrm{clip}\big(\alpha (n_{gold} - n_y) + \delta,\ 0,\ 1\big),\quad \delta = 0.5$$

- Multiplicative: a wrong answer always gets 0.
- A correct answer exactly at budget gets 0.5; shorter correct answers get more.
- Soft ramp rather than a hard cutoff, which the authors say GRPO needs for gradient signal.
- Fine-tuned from L1-Exact for 120 steps, with both objectives: Eq. 1 when the prompt asks for an exact length, Eq. 2 otherwise.

### Training setup

| Setting | Value |
|---|---|
| Base model | DeepScaleR-1.5B-Preview (RL'd from DeepSeek-R1-Distill-Qwen-1.5B) |
| Data | DeepScaleR-Preview-Dataset, 40K math QA (AIME, AMC, Omni-Math, STILL) |
| Algorithm | GRPO (method is algorithm-agnostic) |
| Learning rate / batch | 1e-6 / 128 |
| Context | 4K tokens in training, 8K in evaluation |
| $n_{gold}$ range | Uniform in [100, 4000] |
| Evaluation | Targets 512 / 1024 / 2048 / 3600; 16 seeds; temperature 0.6 |
| Framework | VeRL |

> [!question] What is α in Eq. 2?
> The paper gives $\alpha = 0.0003$ for Eq. 1 only. The viz reuses it for Eq. 2 as an assumption.

## Key Results

{{viz: viz/results.html height=600 caption="Length following (L1 vs prompting vs SFT), short-CoT accuracy vs GPT-4o, and budget-violation rates (redrawn by Claude from the paper; hover, with table views)"}}

![Performance vs token budget](figs/fig2-budget-curves.webp)
*Paper Fig. 2: pass rate vs tokens used on four math benchmarks and their average*

### Accuracy vs budget

- L1 beats S1 at every budget; the gap is largest at 512 and 1024 tokens.
- Both follow a log-linear curve, with slope 0.24 for L1 vs 0.37 for S1. The flatter slope means L1 loses less when the budget is cut.
- L1-Max uses up to 2× fewer tokens than L1-Exact for the same accuracy, because it can stop early on easy problems.

### Length precision

![Length control precision](figs/fig4-length-precision.webp)
*Paper Fig. 4: distribution of L1-Exact output lengths per requested length on four math sets*

| Metric | Math | OOD (GPQA, LSAT) | OOD (MMLU) |
|---|---|---|---|
| Mean length error, L1-Exact | ~3% | ~21% | ~41% |
| Mean length error, +500 more RL steps | 3.15% | 10.89% | 23.57% |
| RMSE, L1-Exact → +500 steps | 18.44 → 10.04% | 31.37 → 16.77% | 42.61 → 33.48% |

*Paper Fig. 11, Table 2*

### Short-CoT comparison (Table 1, average of four math sets)

| Model | Avg tokens | Avg accuracy |
|---|---|---|
| Qwen-1.5 (non-reasoning) | 752 | 41.0 |
| L1-Max (matched) | 720 | 46.2 |
| Llama-3.3-70B | 824 | 41.2 |
| L1-Max (matched) | 866 | 48.5 |
| GPT-4o | 840 | 45.6 |
| L1-Exact (matched) | 859 | 42.2 |
| L1-Max (matched) | 816 | 47.8 |

## What matters: ablations

### SFT does not learn length control

They sampled responses, relabelled each with its actual length, and fine-tuned on these pairs (lr and batch size swept).

| Requested | 512 | 1024 | 2048 | 4096 |
|---|---|---|---|---|
| SFT model output | 21,388 | 22,749 | 21,426 | 20,903 |
| DeepScaleR-24K prompted (requests 512–3600) | 5,491 | 6,072 | 5,846 | 6,421 |

*Tables 5–6. Their hypothesis: each question has a narrow length distribution, and there is no online length-sensitive reward.*

### Reward-shape ablations (App. A.7, 120 steps each from L1-Exact)

| Variant | Result |
|---|---|
| Max, single objective (Eq. 2 only) | Similar to L1-Max |
| Max, sigmoid penalty | Similar to L1-Max |
| Max, **additive** (correctness minus length) | 0% violations, but collapses to extremely short CoTs and much lower accuracy |

### Training dynamics

- For the first ~300 RL steps the model mainly improves solve rate.
- Around step 300 there is a sudden transition: reward and length adherence rise quickly and the minimum length drops to ~100 tokens (App. A.3).

### Other findings

- Robust to temperature 0.0–1.0: mean deviation 5.6–6.3%, solve rate 46.4–46.6% (Table 4).
- Sequential scaling (longer CoT) beats parallel majority voting at equal total tokens (App. A.8).
- Same trends on DeepSeek-R1-Distill-7B (App. A.9; no table of numbers).
- Reasoning style shifts with budget: self-verification words roughly double at 4096 vs 512 tokens (Fig. 6).

> [!question] The additive variant's formula
> App. A.7 prints the additive objective with exactly the same formula as Eq. 1, $\mathbb{I}(y=y_{gold}) - \alpha|n_{gold}-n_y|$. A two-sided penalty should not reward collapsing to very short outputs, so the implemented variant was probably one-sided. The paper does not say.

## Limitations (per the authors)

- May not generalise to budgets longer than those seen in training.
- Training is capped at 4K context, so L1 cannot match DeepScaleR-24K's long-budget accuracy yet.
- The length reward is on the full output; controlling only thinking tokens is left open.

## Claude's Take

> [!claude] "1.5B beats GPT-4o" is L1-Max only, on four math sets
> In Table 1, L1-Exact at ~860 tokens scores 42.2 vs GPT-4o's 45.6. Only L1-Max (47.8) is ahead. GPT-4o is a non-reasoning chat model at its natural length, not a model asked to reason within a budget, so this is not a like-for-like test of reasoning at equal compute.

> [!claude] L1-Max is the variant a robot agent would want
> Exact mode charges the model for being *too short* too, which wastes tokens on easy steps. Max mode pays more for shorter correct answers and caps the worst case.
>
> Its hard-violation rate is the number to watch for latency: 13.5% at a 512 budget and 16.3% at 1K overshoot the budget (Fig. 12). A hard real-time loop would still need a truncation backstop.

> [!claude] Compared with Fast-RUA's length penalty
> [[fast-rua]]'s no-SFT ablation penalises responses over 400 tokens. It reaches 164 tokens and ≈1 s per turn.
>
> But it converges at 80 vs 30 updates and costs ≈1,700 vs ≈650 GPU-hours relative to concise SFT. L1 shows a similar "slow start": adherence only kicks in after ~300 RL steps. Fast-RUA's penalty is a fixed threshold with no budget in the prompt, so it buys one short style rather than L1's adjustable dial.

> [!claude] L1's "SFT fails" is not evidence against Fast-RUA's concise SFT
> L1's SFT tried to teach *conditional* control (follow any requested length) from relabelled self-samples, and got ~21k tokens regardless.
>
> Fast-RUA's SFT imitates a teacher that is always short (GPT-6 Astra traces, ~106 tokens per response after SFT+RL). Imitating one short style is easy; learning a length dial apparently needs an online reward.

> [!claude] PEAR's low-effort collapse is the uncontrolled case L1 targets
> [[pear]] was RL'd only at xhigh effort. At low effort it thinks 0.86k instead of 3.23k tokens per round and LIBERO success falls from 74.4% to 21.9%.
>
> That looks like L1's S1/prompting baselines: a model never trained to think short. Training PEAR's RL across sampled budgets, LCPO-style, is the obvious test. Whether L1's gentle degradation carries over to multi-turn control, where the budget would apply per round, is untested.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- S1: simple test-time scaling (Muennighoff et al., 2025), the budget-forcing baseline
- "Training language models to reason efficiently" (Arora & Zanette, 2025)
- DeepScaleR (Luo et al., 2025), the base model and dataset
- [[o1-pruner]] and [[kimi-k1-5]] for other RL length penalties

## TODO

- [ ] Check the L1 repo for the α used in Eq. 2 and the exact additive-ablation formula
