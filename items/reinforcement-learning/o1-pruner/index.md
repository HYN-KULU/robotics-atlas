---
type: paper
title: "O1-Pruner: Length-Harmonizing Fine-Tuning for O1-Like Reasoning Pruning"
short: O1-Pruner
authors: [Haotian Luo, Li Shen, Haiying He, Yibo Wang, Shiwei Liu, Wei Li, Naiqiang Tan, Xiaochun Cao, Dacheng Tao]
year: 2025
venue: arXiv
arxiv: https://arxiv.org/abs/2501.12570
website:
code: https://github.com/StarDewXXX/O1-Pruner
categories: [reinforcement-learning]
keywords: [reasoning model, length control, concise reasoning, reinforcement learning, PPO, off-policy RL, reward shaping, chain of thought, math reasoning, test-time compute]
tldr: Fine-tunes long-thought models off-policy (PPO-style loss on pre-sampled reference solutions), rewarding shortness relative to the reference mean plus λ times the accuracy gain. On MATH/GSM8K/GaoKao, Marco-o1-7B gets 40.5% shorter (932 → 554 tokens) while accuracy rises 73.4 → 76.8%; QwQ-32B-Preview gets 34.7% shorter at 88.2 → 89.3%.
status: to-read
tier: B
tier_why: "Off-policy length shortening; background"
idea: llm-rl-recipes
added: 2026-12-09
reviewed:
cover: figs/fig2-method.webp
related:
  - id: fast-rua
    note: Cites O1-Pruner as reasoning-length control; Fast-RUA's own shortening comes from concise teacher SFT, with a fixed 400-token penalty only as an ablation
  - id: pear
    note: PEAR's low-effort mode is a prompting-only shortening; O1-Pruner's fast-solving-prompt baseline shows the same pattern of losing accuracy
  - id: l1
    note: Same goal; L1 conditions on a user-set budget and trains on-policy with GRPO, O1-Pruner shortens relative to the reference model offline
  - id: kimi-k1-5
    note: Cited as concurrent long2short work; Kimi's length reward is also relative (to the group's min/max length) rather than a fixed threshold
  - id: sft-grpo-primer
    note: Background on PPO clipping, group baselines and SFT vs RL used to read this paper
---

## Summary

### Problem

Long-thought models (O1-style: Marco-o1, QwQ) produce **long, redundant reasoning**. The authors call the mismatch between length and need **"length disharmony"**.

- For each of 64 MATH problems they draw 512 samples and split them into 4 length intervals.
- For Marco-o1, the shortest interval is the most accurate (81.1% vs 75.3% for the longest).
- So many long answers spend tokens without buying accuracy.

### Core idea

Train the model to be **shorter than its own reference version, without losing accuracy**.

- Sample K solutions per problem from the frozen reference model (the starting checkpoint).
- Reward each solution by a **length ratio** to the reference mean plus a **λ-weighted accuracy gain** over the reference mean.
- Optimise with a **PPO-style clipped loss, fully off-policy** on these pre-collected samples.

### Main claims (Table 2, average of MATH, GSM8K, GaoKao)

| Model | Baseline acc / length | O1-Pruner acc / length | Length cut |
|---|---|---|---|
| Marco-o1-7B | 73.4% / 932 | **76.8% / 554** | 40.5% |
| QwQ-32B-Preview | 88.2% / 1,717 | **89.3% / 1,121** | 34.7% |

Inference time on MATH roughly halves for Marco-o1 (~2 min → slightly over 1 min) and drops from ~6 to ~4 min for QwQ (Fig. 3).

![Length disharmony at instance level](figs/fig1-length-disharmony.webp)
*Paper Fig. 1: accuracy per length interval for six problems; the best interval varies by problem*

## Method

![O1-Pruner training and inference](figs/fig2-method.webp)
*Paper Fig. 2: (a) sample from π_ref, compute rewards, update π_θ; (b) shorter, more accurate inference*

{{viz: viz/reward.html height=640 caption="The Length-Harmonizing Reward as a function of solution length for correct and wrong solutions; drag the reference length/accuracy and switch λ (drawn by Claude, illustrative)"}}

### Objective

Maximise the length ratio to the reference, subject to accuracy not dropping (Eqs. 3–5). The constraint becomes a penalty with weight λ (Eq. 6). Expectations over the reference are estimated with K samples (Eqs. 8–9):

$$R_{LH}(x, y) = \frac{\bar L_{ref}(x)}{L(y)} - 1 + \lambda\big(A(x, y) - \bar A_{ref}(x)\big)$$

### How the reward behaves

- **Length term**: 0 at the reference mean length, positive when shorter, negative when longer.
- It is a ratio, so halving length gives +1 but doubling only costs −0.5.
- **Accuracy term**: on easy problems ($\bar A_{ref}$ high) a correct answer earns little, so shortening dominates.
- On hard problems a correct answer earns a lot, so the model is pushed to solve first and shorten second.

### Loss (Eq. 11)

$$\mathcal{L}_{LH} = -\mathbb{E}_{y\sim\pi_{ref}}\Big[\min\big(r(\theta) R_{LH},\ \mathrm{clip}(r(\theta), 1-\epsilon, 1+\epsilon) R_{LH}\big)\Big],\quad r(\theta) = \frac{\pi_\theta(y|x)}{\pi_{ref}(y|x)}$$

- $R_{LH}$ is used directly as an approximate advantage (no critic, no normalisation).
- Samples come only from $\pi_{ref}$, collected once before training (Algorithm 1). The authors chose this to simplify training.

### Setup

| Setting | Marco-o1-7B | QwQ-32B-Preview |
|---|---|---|
| Fine-tuning | Full | Freeze fine-tune, last 48 layers (beat LoRA) |
| Training problems | 5,000 from MATH train | Same |
| Reference samples per problem (K) | 16 | 12 |
| λ | 2 | Not stated separately |
| Evaluation | MATH, GSM8K, GaoKao (math) test sets | Same |

### Baselines

| Baseline | What it does |
|---|---|
| Fast-solving prompt | Instruct the model to solve as fast as possible |
| SFT | Train on the 2 shortest correct own solutions per problem |
| DPO | Chosen: 2 shortest correct; rejected: the longest solution |

> [!question] Missing training details
> The paper does not give the learning rate, clipping ε, number of epochs, or m (solutions used per problem in Algorithm 1). The code repo was "coming soon" at v2.

## Key Results

{{viz: viz/results.html height=560 caption="Accuracy vs length for every method and dataset (Table 2), the λ ablation (Table 3) and the length-disharmony motivation (Table 1); redrawn by Claude, hoverable with table views"}}

### Main table (averages; per-dataset values in the viz)

| Method | Marco acc | Marco length | Marco AES | QwQ acc | QwQ length | QwQ AES |
|---|---|---|---|---|---|---|
| Baseline | 73.4 | 932 | 0 | 88.2 | 1,717 | 0 |
| Fast-solving prompt | 69.9 | 874 | 0.20 | 88.1 | 1,411 | 0.22 |
| SFT | 73.3 | 880 | 0.08 | 88.5 | 1,620 | 0.08 |
| DPO | 72.3 | 650 | 0.33 | 88.9 | 1,575 | 0.11 |
| **O1-Pruner** | **76.8** | **554** | **0.55** | **89.3** | **1,121** | **0.38** |

*AES (Accuracy-Efficiency Score, the authors' metric) = ΔLength + 3·ΔAcc when accuracy rises, ΔLength − 5·|ΔAcc| when it falls; Δs are relative to Baseline.*

### Inference time (MATH, vLLM on A800s, Fig. 3)

| Model | Baseline | O1-Pruner |
|---|---|---|
| Marco-o1-7B (1 GPU) | ~2 min | slightly over 1 min |
| QwQ-32B-Preview (4 GPUs) | ~6 min | ~4 min |

> [!question] What does "inference time" measure?
> Fig. 3 gives minutes per method, presumably for the whole MATH test set. The text does not say whether it is total wall-clock, batch size, or per-problem.

## What matters: ablations

### Accuracy weight λ (Marco-o1-7B, Table 3)

| λ | Acc | Length | AES |
|---|---|---|---|
| 0 | 74.8 | 527 | 0.49 |
| 1 | 76.0 | 532 | 0.54 |
| **2** | **76.8** | **554** | **0.55** |
| 5 | 76.3 | 656 | 0.45 |

- Even λ = 0 (length reward only) is more accurate than the 73.4% baseline.
- Larger λ costs length; λ = 5 gives back much of the shortening.

### Training-set difficulty (Marco-o1, Fig. 4)

![Training-set difficulty](figs/fig4-difficulty.webp)
*Paper Fig. 4: MATH-test length (bars) and accuracy (line) when training on the hardest, middle or easiest subsets*

- Harder training problems give longer outputs but higher accuracy.
- The easiest subset gives the shortest outputs with no accuracy gain.

## Limitations (per the authors)

- Results depend strongly on the difficulty of the training data (Fig. 4).
- QwQ-32B could only be partially fine-tuned (last 48 layers) for compute reasons.

## Claude's Take

> [!claude] It is closer to reward-weighted self-distillation than to online RL
> Every training sample comes from the frozen reference model, and the ratio is taken against that same model. The method can only re-weight solutions the starting model already writes. It cannot discover shorter reasoning the reference never samples.
>
> The shortest of the 16 (Marco) or 12 (QwQ) samples per problem is roughly the floor. A genuinely on-policy version (like [[l1]] or [[kimi-k1-5]]) would keep moving the reference. The paper does not test this.

> [!claude] The SFT baseline is the informative contrast with Fast-RUA
> SFT on the two shortest correct *own* samples barely shortens Marco-o1 (932 → 880 tokens). [[fast-rua]]'s SFT on a *different, concise teacher* (GPT-6 Astra, non-thinking mode) trains on targets of ~100–300 tokens, and the final model averages 106 tokens per response.
>
> Picking the shortest of a model's own long samples keeps its style. Changing the target style is what moves length by an order of magnitude.

> [!claude] Relative vs fixed thresholds
> O1-Pruner's length target is per problem: the reference model's own mean. Fast-RUA's ablation uses a single fixed threshold (responses over 400 tokens penalised), which reaches 164 tokens but converges at 80 vs 30 updates compared with concise SFT.
>
> For a robot agent, a per-state reference would need K reference rollouts per state and turn, which is costly in multi-turn episodes. A fixed per-turn cap is cruder but cheap.

> [!claude] "Ask it to be fast" loses accuracy, as in PEAR
> The fast-solving prompt drops Marco-o1 from 73.4% to 69.9% while shortening only 6% (932 → 874). That mirrors [[pear]] at low effort (74.4% → 21.9% on LIBERO with 0.86k vs 3.23k tokens per round). A model trained only to think long does not think short well on request; it needs training at the target length.

> [!claude] Treat AES and "higher accuracy" with care
> AES weights are the authors' choice (α = 1, β = 3, γ = 5) and reward accuracy gains 3× and losses 5× their relative size. The raw table is easier to read. The accuracy gains are single runs with no variance reported; QwQ's +1.1 points on the average may be within noise.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- "Do not think that much for 2+3=?" (Chen et al., 2024), the overthinking paper cited as concurrent work
- Token-budget-aware LLM reasoning (Han et al., 2024)
- [[l1]] and [[kimi-k1-5]] for on-policy length rewards

## TODO

- [ ] Check whether the O1-Pruner repo was released and lists lr, ε, epochs and m
