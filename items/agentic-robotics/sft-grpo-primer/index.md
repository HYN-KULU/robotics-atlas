---
type: primer
title: "Primer: SFT and GRPO, the two halves of LLM post-training"
short: SFT & GRPO primer
keywords: [supervised fine-tuning, reinforcement learning, GRPO, PPO, RLVR, post-training, teacher-student distillation, robot-use agent]
tldr: A from-scratch explainer of supervised fine-tuning (next-token loss on masked, curated targets) and GRPO (policy gradient with a group-mean baseline instead of a critic), written to read the Qwen3.8-27B post-training in Fast-RUA (SFT → GRPO) and PEAR (GRPO-style RL only). Includes the common GRPO variants and a knob-by-knob comparison of the two recipes.
categories: [agentic-robotics, reinforcement-learning]
status: read
tier: B
tier_why: "Background primer; consult when a recipe detail is unclear"
idea: llm-rl-recipes
added: 2026-12-09
reviewed:
related:
  - id: fast-rua
    note: "The SFT → GRPO recipe this primer is built to read (Sections 3.2–3.3, Eqs. 2–3)"
  - id: pear
    note: "The RL-only recipe on the same base model: REINFORCE with GRPO advantages, no clipping or KL"
  - id: pld
    note: Robot-side analogue of RL-then-SFT, where residual-RL data is distilled back into a VLA
  - id: code-as-world
    note: Also trains a 27B Qwen reasoning model with GRPO on simulator-verified rewards
  - id: fast-rua-zhihu
    note: Documents Fast-RUA's actual SFT and RL configs from the released code
  - id: agentic-robotics-behind-schedule
    note: Frames RL environments (RLVR) as a missing ingredient for robot-use agents
---

## Why this note

Two papers in the library post-train the same open model, **Qwen3.8-27B**, into a robot-use agent:

- [[fast-rua]]: **SFT** on GPT-6 Astra traces, then **GRPO** in LIBERO.
- [[pear]]: **RL only**, using GRPO's advantage with a plain REINFORCE loss.

Both assume you know what SFT and GRPO are. This note builds them from scratch, then maps every equation in the two papers back to the concepts. Read it top to bottom once; afterwards the "Reading Fast-RUA and PEAR" section works as a cheat sheet.

## 1. Where post-training sits

| Stage | Data | Objective | What it gives the model |
|---|---|---|---|
| Pretraining | Trillions of tokens of web text, code, images | Next-token prediction on **everything** | Knowledge, language, world priors |
| Mid-training | Curated, higher-quality or domain data (long context, code, math, sometimes robot data) | Same next-token loss | Shifts the base model toward target domains |
| **SFT** | Thousands to millions of **(prompt, response)** examples | Next-token loss on the **response only** | Format, behaviours, how to use tools, how to think |
| **RL** (RLHF / RLVR) | **Prompts or environments + a reward**, with no answers | Maximise expected reward of the model's **own** samples | Better-than-demonstration behaviour, robustness, generalisation |

"Post-training" means SFT plus RL (plus preference methods like DPO, not covered here). A released "instruct" or "thinking" model like Qwen3.8-27B has already gone through a full post-training pipeline by its makers. Fast-RUA and PEAR add *another* round of post-training on top, for robot use.

For reference, the Qwen3 technical report (arXiv 2505.09388) describes the four-stage pipeline its flagship models went through: (1) long-CoT cold start (SFT), (2) reasoning RL, (3) thinking-mode fusion (SFT on mixed thinking and non-thinking data), (4) general RL. The smaller models were instead distilled from the flagship, which the report says took about 1/10 of the GPU hours of the four-stage pipeline. This is why Qwen models have the **thinking / non-thinking** switch that Fast-RUA uses.

## 2. SFT: supervised fine-tuning

### 2.1 The objective

The model is a distribution over the next token, $\pi_\theta(y_t \mid \text{context})$. Given a prompt $x$ and a target response $y = (y_1, \dots, y_T)$, SFT minimises the negative log-likelihood of the response:

$$\mathcal{L}_{\text{SFT}}(\theta) = -\frac{1}{T}\sum_{t=1}^{T} \log \pi_\theta(y_t \mid x, y_{<t})$$

That is exactly the pretraining loss. Two things make it "SFT": **what data** you use and **which tokens are targets**.

Training uses **teacher forcing**: at step $t$ the model sees the *true* prefix $y_{<t}$, not its own earlier prediction. Training is parallel and stable, but the model never practises recovering from its own mistakes (see 2.5).

### 2.2 Loss masking: which tokens count

A training example is a full conversation rendered through the model's **chat template**: system prompt, user turn, images, assistant turns, tool outputs. Only tokens the model should learn to *produce* are targets. The rest are context:

- system prompt, user message, images → **context** (the model must never learn to generate them)
- tool outputs / environment observations → **context** (produced by the harness, not the model)
- assistant reply → **target**

In multi-turn agent data there is one more choice: train on all assistant turns at once, or turn each turn $k$ into its own pair (history $H_k$, reply $a_k$). Fast-RUA does the latter: "Each turn of a retained trajectory gives one training pair $(H_k, a_k)$".

{{viz: viz/sft-loss.html height=600 caption="Illustrative: which tokens are in the SFT loss under three masking schemes, and how Fast-RUA's Eq. 2 balances two data sources (interactive)"}}

### 2.3 Where SFT data comes from

1. **Human-written** answers (classic instruction tuning; expensive).
2. **Distillation from a stronger teacher**: run the teacher, train the student on its outputs. Most strong mid-sized open models get much of their ability this way.
3. **Rejection sampling**: generate many candidates (from a teacher or the model itself), keep only the ones a verifier accepts. Fast-RUA's data is 2 + 3: GPT-6 Astra drives the same harness in simulation, and only trajectories the simulator marks successful are kept (2,793 trajectories, 306 task settings, 33,932 decision steps).

"Cold start" means a small SFT stage whose job is only to put the model in the right *format* (e.g. long reasoning, or a tool-call style) so that RL starts from a sensible place. Fast-RUA's SFT plays this role, but it also carries a lot of task skill.

### 2.4 Thinking mode and data mixing

Qwen-style models emit `<think> … </think>` before answering. "Non-thinking mode" means the template inserts an **empty** thinking block and the model answers directly. Fast-RUA's teacher traces are concise ("a short plan + Python"), very unlike Qwen's own long thinking traces, so it trains in non-thinking mode and puts the loss **only on tokens after the empty thinking block**.

Mixing sources is a weighting problem. If you average the loss over all tokens in a batch, long responses dominate the gradient. Fast-RUA samples equal numbers of robot-use and VQA examples and normalises each source separately (its Eq. 2):

$$\mathcal{L}_{\text{SFT}}(\theta) = -\frac{1}{2}\sum_{s \in \{\text{robot},\,\text{VQA}\}} \frac{1}{|T_s|}\sum_{t \in T_s} \log p_\theta(y_t \mid h_t)$$

so the two tasks carry equal weight "even when VQA responses are longer than robot-use responses". The VQA targets are the *base model's own* thinking-mode answers, which anchors general skills (see 2.5).

### 2.5 What SFT cannot do

- **Imitation ceiling.** SFT learns to reproduce the data distribution. It does not, by itself, become better than its demonstrations.
- **Exposure bias / compounding errors.** Trained only on perfect prefixes, the model at test time conditions on its *own* outputs. One off-distribution step can derail the rest. This is the same problem as behaviour cloning in robotics (and the reason DAgger exists).
- **Forgetting.** Fine-tuning on a narrow distribution can erase general skills. Common guards: mix in general data, keep learning rates small, or use RL, which samples from the model itself and so moves it less. PEAR cites this as a reason to skip SFT altogether.
- **Off-model data.** Traces from a different model (Astra) may be in a "style" the student finds hard to produce. That is part of why Fast-RUA switched to non-thinking mode.

> [!claude] One-line intuition
> SFT tells the model **what a good answer looks like**. RL tells it **which of its own answers were good**. SFT is cheap and fast at installing behaviour; RL is what lets the model improve beyond, and recover outside, the demonstrations.

## 3. RL for language models

### 3.1 The setup

Recast generation as RL:

- **State**: the context so far (prompt, earlier tokens, tool outputs, images).
- **Action**: the next token (or, at a coarser level, the whole reply of a turn).
- **Policy**: the LLM $\pi_\theta$.
- **Episode / trajectory** $\tau$: one full response, or for an agent, all turns until the task ends.
- **Reward** $R(\tau)$: usually only at the end. In Fast-RUA and PEAR it is **1 if the simulator says the task succeeded, else 0**.

When the reward comes from a program that checks the answer (unit tests, math answer match, simulator success) instead of a learned reward model, it is called **RLVR**, RL with verifiable rewards. Verifiable rewards are hard to game. The cost is that they are sparse: no partial credit.

### 3.2 Policy gradient (REINFORCE)

We want to maximise $J(\theta) = \mathbb{E}_{\tau \sim \pi_\theta}[R(\tau)]$. The policy-gradient theorem gives:

$$\nabla_\theta J = \mathbb{E}_{\tau}\Big[\sum_t \nabla_\theta \log \pi_\theta(y_t \mid \text{ctx}_t)\cdot A_t\Big]$$

Read it as **"weighted SFT on your own samples"**: $\nabla \log \pi$ is the same gradient SFT uses, but now applied to tokens the model itself sampled, and weighted by an **advantage** $A_t$:

- $A_t > 0$: make these tokens more likely.
- $A_t < 0$: make them less likely (something SFT never does).

With $A_t = R(\tau)$ this is vanilla REINFORCE: unbiased but very noisy. The standard fix is a **baseline** $b$: use $A = R - b$. Any $b$ that does not depend on the action keeps the gradient unbiased while cutting variance. The whole family of algorithms below differs mainly in **how they choose $b$** and **how they keep updates small**.

### 3.3 PPO: the classic recipe

PPO (Schulman et al., 2017), used in InstructGPT-style RLHF, adds two things:

1. **A learned value model (critic)** $V_\phi(\text{state})$ that predicts expected future reward; the advantage is estimated from it (usually with GAE). For LLMs the critic is another network as large as the policy, trained alongside it.
2. **A clipped importance ratio.** Rollouts come from $\pi_{\text{old}}$; you take several gradient steps on them. The ratio $\rho_t = \pi_\theta(y_t)/\pi_{\text{old}}(y_t)$ corrects for that, and clipping stops the update once $\rho$ leaves $[1-\epsilon, 1+\epsilon]$:

$$\mathcal{J}_{\text{PPO}} = \mathbb{E}_t\Big[\min\big(\rho_t A_t,\ \text{clip}(\rho_t, 1-\epsilon, 1+\epsilon)\,A_t\big)\Big]$$

plus, for RLHF, a **KL penalty** to a frozen reference model so the policy doesn't drift into reward hacking or gibberish.

The pain point is the critic: double the memory, hard to train, and for a sparse 0/1 reward at the end of a 5,000-token reasoning trace (or a 30-turn robot episode), per-token value estimates are poor anyway.

## 4. GRPO: Group Relative Policy Optimization

GRPO was introduced in **DeepSeekMath** (Shao et al., arXiv 2402.03300) and popularised by **DeepSeek-R1**. The idea: **replace the critic with a Monte Carlo baseline from a group of samples of the same prompt.**

### 4.1 The algorithm

For each prompt (for a robot: each task **and** initial state):

1. Sample a **group** of $G$ complete rollouts $\tau_1, \dots, \tau_G$ from the current policy.
2. Score each: $R_1, \dots, R_G$.
3. **Group-normalised advantage**, shared by every token of rollout $i$:
$$\hat A_i = \frac{R_i - \operatorname{mean}(R_1,\dots,R_G)}{\operatorname{std}(R_1,\dots,R_G) + \epsilon}$$
4. Update with the PPO clipped objective using $\hat A_i$ for every token, plus a KL term to a reference model. In the original form:
$$\mathcal{J}_{\text{GRPO}} = \frac{1}{G}\sum_{i=1}^{G}\frac{1}{|\tau_i|}\sum_{t}\Big[\min\big(\rho_{i,t}\hat A_i,\ \text{clip}(\rho_{i,t},1\pm\epsilon)\hat A_i\big) - \beta\,D_{\text{KL}}(\pi_\theta\,\|\,\pi_{\text{ref}})\Big]$$

Why it works: the group mean is an estimate of "how well the model usually does on *this exact* prompt", which is what a critic would have told you. Rollouts better than the group's average go up, worse ones go down.

### 4.2 Consequences worth internalising

- **Uniform groups give zero gradient.** If all $G$ rollouts succeed or all fail, every $\hat A_i = 0$. With binary rewards, only tasks the model *sometimes* solves teach it anything. Hence:
  - PEAR's **curriculum**: start on LIBERO suites where the base model succeeds ~2% of the time, add harder ones later.
  - The **DAPO filter**: drop uniform groups and resample, so batches stay full of signal (used by both papers).
  - Fast-RUA **samples 8/8-solved initial states less often**.
- **Rare outcomes get big updates.** With 1 success in 8, that success gets $\hat A \approx +2.5$ and each failure $\approx -0.35$ (try it below). Std normalisation turns any non-uniform group into unit-scale updates.
- **Credit assignment is crude.** Every token of a successful episode, the good and the useless alike, gets the same push. Over many samples the noise averages out, but it costs rollouts. In an agent, observations and tool outputs are masked out, exactly as in SFT.
- **Compute is dominated by generation**, not by the backward pass: G full rollouts per prompt, each possibly many turns and many thousands of tokens. That is why response length (106 vs 4,670 tokens in [[fast-rua]]) directly sets RL cost.

{{viz: viz/grpo-playground.html height=660 caption="Illustrative: GRPO advantages for a group you can edit, which tasks produce signal, and what PPO clipping does (interactive)"}}

### 4.3 The variants you will see named

"GRPO" in a 2026 paper usually means "group-normalised advantages", with the rest of the loss varying. When reading, check each knob.

| Name | What it changes | Why |
|---|---|---|
| **DAPO** (Yu et al., NeurIPS 2025) | Clip-higher (a larger upper clip $\epsilon_{\text{high}}$); dynamic sampling (drop uniform groups); token-level loss averaging over the batch; overlong-response reward shaping; no KL | Stops entropy collapse, keeps every batch informative, removes per-response length bias |
| **Dr. GRPO** (Liu et al., arXiv 2503.20783) | Removes the $1/|\tau_i|$ length normalisation and the division by std | The paper argues GRPO's normalisation biases training toward long *incorrect* responses and over-weights very easy or very hard prompts |
| **GSPO** (Qwen team, arXiv 2507.18071) | Importance ratio and clipping at the **sequence** level instead of per token | Per-token ratios are noisy and destabilise large (especially MoE) models. The Qwen team credits it for improvements in later Qwen3 models |
| **REINFORCE + group baseline** (PEAR) | Keeps GRPO's advantage, drops ratio/clipping/KL/entropy entirely; token-mean loss | Simplest unbiased estimator. PEAR handles the off-policy lag from asynchronous rollouts with score centering instead of importance ratios |
| **Length penalty** (Fast-RUA ablation) | Reward reduced linearly for responses over 400 tokens | Fights over-thinking. In Fast-RUA it shortens responses but converges more slowly than SFT → RL |

> [!claude] The KL term is optional, and often dropped
> In RLHF with a learned reward model, the KL penalty to a reference model protects against reward hacking. With verifiable rewards there is less to hack, and many reasoning-RL recipes (DAPO, PEAR) remove KL entirely. Whether a paper keeps it tells you how worried the authors were about drift.

## 5. SFT vs RL: who does what

- **SFT installs, RL refines.** SFT is the fast way to get a new format or skill (Fast-RUA's RoboLab-120 success: 20.0% → 42.1% from SFT alone). RL then improves on the model's own distribution (→ 50.8%).
- **RL needs a starting success rate above zero.** A model that never succeeds gets no signal (section 4.2). SFT is the usual way to get it above zero. PEAR shows a curriculum can substitute, at much higher compute cost.
- **SFT memorises, RL generalises**, roughly. Both papers cite work arguing that SFT on narrow data risks memorisation and forgetting, while online RL generalises better out of distribution and forgets less (Chu et al., 2025; Shenfeld et al., "RL's Razor", ICLR 2026). Intuition: RL only reweights behaviours the model already produces, so it stays close to the original distribution. SFT can pull it anywhere the data points.
- **Distillation is the cheap middle path.** A strong model's outputs used as SFT data. The catch for Fast-RUA: the "open, local" agent inherits its skill from GPT-6 Astra traces.

## 6. Reading Fast-RUA and PEAR with this lens

{{viz: viz/recipes.html height=1080 caption="What SFT and RL each buy on held-out RoboLab-120, response length and RL cost, plus the two recipes knob by knob (Fast-RUA and PEAR data; click rows)"}}

Equation map:

| In the paper | Concept |
|---|---|
| Fast-RUA Eq. 1: $a_k \sim p_\theta(\cdot \mid H_k)$, harness executes, $H_{k+1} = \text{Update}(H_k, a_k, o_{k+1})$ | The multi-turn MDP: state = history, action = one reply, observation = tool output (§3.1) |
| Fast-RUA §3.2: one pair $(H_k, a_k)$ per turn, thinking disabled, loss after the empty thinking block | SFT with turn-level loss masking (§2.2, §2.4) |
| Fast-RUA Eq. 2: $-\tfrac12 \sum_s \tfrac{1}{\lvert T_s\rvert}\sum_{t\in T_s}\log p_\theta$ | Per-source loss normalisation (§2.4) |
| Fast-RUA Eq. 3: $A_{i,t} = m_{i,t}\,(R_i - \bar R_g)/(\sigma_g + \epsilon)$ | GRPO advantage with a policy-token mask (§4.1) |
| PEAR Eq. 1: $\hat A_i = (R(\tau_i) - \text{mean})/(\text{std} + \epsilon)$ | Same GRPO advantage |
| PEAR Eq. 2: $\tfrac1N \sum_i \hat A_i \sum_{t,k}[\nabla \log\pi_\theta - \mathbb{E}_{v\sim\mu}\nabla\log\pi_\theta(v)]$ | REINFORCE (§3.2), token-mean, plus a score-centering correction for asynchronous (slightly off-policy) rollouts; no ratio, no clip |
| "Retain groups containing both successes and failures (Yu et al., 2025)" | DAPO dynamic-sampling filter (§4.2) |

> [!note] Fast-RUA's RL loss, from the released code
> The paper gives only the advantage (Eq. 3). The repo's configs (documented in [[fast-rua-zhihu]], checked against github.com/roboterax/Fast-RUA) show it is **PEAR's recipe**: bypass-mode REINFORCE with GRPO advantages and score centering on the sampler's top-32 log-probs, no PPO clipping, no KL or reference model, entropy coefficient 0, token-mean loss, lr 1e-6, temperature 1.0 and top_p 1.0, 128 groups × 8 per step, DAPO group filter, rollouts up to 4 policy versions stale. The Fast-RUA-specific addition is skipping initial states already solved 8/8 with probability 0.8. SFT: lr 1e-5 cosine, 2 epochs, frozen vision encoder, and every turn whose code raised an error is dropped from the data.

> [!claude] What to keep in mind when comparing the two
> The two papers make opposite bets on the same model. Fast-RUA buys a good RL starting point with teacher data and short outputs; PEAR pays ~50k GPU-hours to get there with no demonstrations. The cleanest evidence that SFT matters is Fast-RUA's own ablation: direct RL with the harness reaches 45.0% on RoboLab-120 vs 50.8% for SFT → RL. That is a real but modest gap; most of SFT's value shows up as **cost and latency**, not final success. See the [[fast-rua]] note for caveats on its headline LIBERO numbers.

## Glossary

- **Policy** $\pi_\theta$: the model, viewed as a distribution over next tokens.
- **Rollout / trajectory / episode**: one sampled response or one full agent run.
- **Advantage**: how much better an action was than expected; the weight on $\nabla\log\pi$.
- **Baseline**: the "expected" value subtracted from the reward (critic in PPO, group mean in GRPO).
- **Importance ratio** $\rho$: $\pi_\theta/\pi_{\text{old}}$ for a token; corrects for using slightly stale samples.
- **Clipping**: zeroing the gradient once $\rho$ moves more than $\epsilon$ in the advantage's direction.
- **Reference model / KL penalty**: a frozen copy of the starting model; the KL term keeps the policy near it.
- **On-policy / off-policy**: training on samples from the current policy vs from an older/other one. Asynchronous RL (PEAR) is slightly off-policy.
- **Entropy collapse**: the policy becomes near-deterministic and stops exploring; clip-higher and entropy bonuses fight it.
- **RLVR**: RL with verifiable (programmatic) rewards.
- **Cold start**: a small SFT stage before RL to fix the output format.

## Further reading

- DeepSeekMath (Shao et al., arXiv 2402.03300), Section 4: the original GRPO description.
- DeepSeek-R1 (Guo et al., Nature 2025): RLVR at scale; "R1-Zero" is RL with no SFT.
- DAPO (Yu et al., NeurIPS 2025); Dr. GRPO, "Understanding R1-Zero-Like Training" (Liu et al., arXiv 2503.20783); GSPO (Zheng et al., arXiv 2507.18071).
- Qwen3 Technical Report (arXiv 2505.09388): the four-stage post-training pipeline and thinking-mode fusion.
- PPO (Schulman et al., 2017); InstructGPT (Ouyang et al., arXiv 2203.02155) for the classic SFT → reward model → PPO pipeline.
- "SFT memorizes, RL generalizes" (Chu et al., 2025); "RL's Razor: why online RL forgets less" (Shenfeld et al., ICLR 2026).
- Nathan Lambert's *RLHF Book* (rlhfbook.com) for a textbook treatment; the Hugging Face TRL `SFTTrainer` / `GRPOTrainer` source for the exact loss code.

## My Notes

## TODO

- [x] Check the Fast-RUA repo for its RL loss details (clipping, KL, aggregation, lr) and update the question above
- [ ] Read the GRPO section of DeepSeekMath and the Dr. GRPO paper side by side
