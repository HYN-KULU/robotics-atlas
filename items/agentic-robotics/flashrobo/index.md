---
type: paper
title: "FlashRobo: Your VLM is a Robot Policy via Real-Time Reasoning"
short: FlashRobo
authors: [Xiyuan Yang, Lingjie Chen, Pinxin Liu, Shentao Yang, Tianxin Wei, Chenyue Li, Xuying Ning, Yuejia Li, Jing Lyu, Jianshu Zhang, Bingxuan Li, Rui Pan, Hanghang Tong, Jingrui He, Zhenyu Liao]
year: 2026
venue: Preprint
arxiv:
website: https://xiyuanyang45.github.io/FlashRobo/
code: https://github.com/xiyuanyang45/FlashRobo
categories: [agentic-robotics, reinforcement-learning, foundation-model]
keywords: [robot-use agent, reasoning model, concise reasoning, length control, GRPO, reward shaping, speculative decoding, real-time control, LIBERO-Pro, RoboLab]
tldr: Takes PEAR-27B (Qwen3.8-27B RL-trained to output end-effector poses after a chain of thought) and makes it decide faster with three pieces. They are GRPO with a length reward that only applies once over half of a scene's rollouts succeed, a DFlash2 drafter fine-tuned on the policy's own rollouts, and PEAR's decode megakernel extended to two GPUs with NVFP4 weights. Thinking per LIBERO decision falls from 18.2 s (plain decoding) or 4.3 s (PEAR as published) to 1.3 s, and the median decision takes 0.73 s. At a 128k budget success is 74.3% LIBERO, 63.6% LIBERO-Pro and 33.3% RoboLab-120, +4.4 points over PEAR-27B on average across 8 benchmark × budget pairs, with a gap that closes at 256k.
status: to-read
tier: B
tier_why: "Makes PEAR faster with a length reward; gains vanish at PEAR's own budget"
idea: open-rua
added: 2026-12-09
reviewed: 2026-12-09
cover: figs/fig1-time-per-decision.webp
related:
  - id: pear
    note: The base policy. FlashRobo post-trains PEAR-27B, reuses its harness, drafter idea and megakernel, and attacks the latency PEAR left open
  - id: fast-rua
    note: Same base model, opposite fix for latency. Fast-RUA drops long chains of thought for short tool calls in a harness (~106 tokens, <1 s, 50.8% RoboLab-120); FlashRobo keeps harness-free CoT and makes it shorter and faster
  - id: fast-rua-zhihu
    note: Walkthrough of Fast-RUA's code, which also builds on PEAR's RL recipe
  - id: kimi-k1-5
    note: Kimi's group-relative length reward is the closest LLM precedent for FlashRobo's within-group length term; FlashRobo adds the success gate
  - id: l1
    note: Length control by RL in LLM reasoning (target length in prompt); FlashRobo instead rewards being shorter than the group's shortest success
  - id: o1-pruner
    note: Another length-reward recipe (shortness relative to a reference mean plus accuracy); FlashRobo's gate is its distinguishing choice
  - id: astranomy
    note: GPT-6 Astra on RoboLab-120 takes 11–22 s per decision; FlashRobo's demos put it 6–10× faster than Astra at reasoning
  - id: robolab
    note: Zero-shot benchmark (unseen arm and tasks); FlashRobo 33.3% at 128k vs π0.5 28.0% from the leaderboard
  - id: libero-pro
    note: Unseen-task benchmark where FlashRobo (63.6%) beats π0.5 (53.3%) despite trailing it by 22.6 points on LIBERO
  - id: robodojo
    note: One of the two post-training environments (256 of 328 layouts); the only benchmark where FlashRobo trails PEAR at 128k
  - id: unexpected-robot-policy
    note: Frontier VLM (GPT-6 Astra) as the whole policy; FlashRobo's demo baselines are this kind of policy
---

## Summary

**Problem.** Open VLMs trained as robot policies ([[pear]]: camera frames + arm state in, chain of thought, one JSON end-effector pose out) generalize well, but they think too long. PEAR-27B writes **3.23k reasoning tokens per decision**. Even its published GB300 deployment (747 tok/s) takes **~4.3 s per move**.

**Core idea.** Thinking time factors into three terms, and FlashRobo attacks each one:

$$t_\text{think} = N_\text{tok} \times \frac{t_\text{step}}{a}$$

| Factor | Component | Change |
|---|---|---|
| $N_\text{tok}$ tokens per decision | ① RL with a success-gated length reward | 3.23k → 1.36k (2.4×) |
| $a$ tokens accepted per draft step | ② DFlash2 drafter fine-tuned on the policy's own rollouts | 3.2 → 4.06 (3.5× over plain decoding) |
| $t_\text{step}$ ms per decode step | ③ NVFP4 weights + PEAR megakernel extended to 2 GPUs | 8.2 → 4.6 ms (1.7× over SGLang) |

**Result.** On LIBERO, thinking per decision drops from 18.2 s to **1.3 s** (14×; 3.4× against PEAR as published). The median decision takes 0.73 s (1.37 Hz). Success rises by 4.4 points on average. Everything is released: code, the BF16 and NVFP4 policy, and the drafter.

![Paper Fig. 1](figs/fig1-time-per-decision.webp)
*Paper Fig. 1: seconds per LIBERO decision round (thinking + 0.69 s execution).*

{{video: https://xiyuanyang45.github.io/FlashRobo/assets/eps/moka_cam0_s.mp4 caption="FlashRobo on the LIBERO-10 task: turn on the stove and put the moka pot on it (project page demo, desk view)"}}

## Method

{{viz: viz/reward.html height=680 caption="Illustrative · not paper data: the success-gated length reward on one GRPO group (click rollouts to flip success; formula and presets from the paper)"}}

**① Efficient-reasoning post-training (Section 3.1).**

- PEAR's binary reward pays a 3k-token success the same as a 30k one. FlashRobo gives each success $r_i = 1 - \lambda(p)\,(1 - \max(f, L_\text{min}/L_i))$. The shortest success in the group of 8 earns 1, and longer ones earn proportionally less, down to a floor $f$.
- **The gate $\lambda(p)$** is 0 while ≤ half of the 8 rollouts succeed and rises linearly to 1 at 8/8. Length is never traded against a rare success.
- **Per-decision cost $c$**: $L_i$ = generated tokens + $c$ × decisions, so the policy cannot split its reasoning over more rounds. $c$ = 900 (LIBERO) / 2,500 (RoboDojo); $f$ = 0.60 / 0.75.
- GRPO, LoRA rank 64 on attention + Gated DeltaNet projections, 12 scenes × 8 rollouts per step, **76 steps**, lr 2e-5, ~28 h on 8 H100. A RoboDojo failure that breaks the scene earns −0.25.
- Training data: 1,024 of the 2,000 LIBERO episodes and 256 of the 328 RoboDojo layouts.

**② Multi-token prediction (Section 3.2).**

- DFlash2 block drafter: 5 layers (1.665B trained params) that read the 27B policy's hidden states and propose a block (block size 8). Verification is by rejection sampling, so the output distribution is unchanged.
- Fine-tuned on the policy's own robot rollouts, failures included, with the policy's next-token distribution as the label. Stage 1: 60k steps on 6,490 PEAR-27B LIBERO episodes (376M tokens). Stage 2: 3k steps on 296 FlashRobo-27B episodes, which changes offline acceptance by only 0.2%.

**③ Deployment (Section 3.3).**

- At batch size 1, SGLang launches ~1,300 kernels per step (83% under 10 µs). 3.6 ms of its 8.2 ms step is launch and synchronization overhead.
- One persistent kernel per step (policy + sampler + drafter), extended from PEAR's single-GPU megakernel to tensor parallelism over 2 GPUs: 128 NVLink exchanges per step at ~1.9 µs each, with the drafter replicated on both GPUs.
- NVFP4 weights via NVIDIA's recipe, calibrated on 640 of the policy's own robot trajectories.

![Paper Fig. 4](figs/fig4-megakernel.webp)
*Paper Fig. 4: (a) time per decode step, SGLang vs MegaKernel-TP2; (b) decoding speed for prompts up to 16k tokens.*

## Key Results

{{viz: viz/results.html height=720 caption="Success vs tokens at three budgets, where the time goes, vs other policies, and the project-page demo speed-ups (redrawn by Claude; hoverable, with table views)"}}

**Success (%), PEAR-27B → FlashRobo-27B (both evaluated by the FlashRobo authors; Table 4)**

| Benchmark | 64k | 128k | 256k |
|---|---|---|---|
| LIBERO (trained) | 68.3 → **73.1** | 71.6 → **74.3** | 72.5 → **74.5** |
| RoboDojo (trained) | 52.1 → **66.2** | **71.3** → 69.5 | **72.6** → 69.5 |
| LIBERO-Pro (unseen tasks) | 57.9 → **62.8** | 62.6 → **63.6** | 63.4 → **63.7** |
| RoboLab-120 (unseen arm + tasks) | 20.0 → **27.9** | 31.7 → **33.3** | **36.7** → 35.4 |

**Tokens per episode** at 128k: 0.55–0.58× of PEAR on the first three benchmarks and 0.74× on RoboLab-120. At 256k: 0.47–0.63×.

**Speed (LIBERO, Fig. 6).**

| Step | Thinking s / decision |
|---|---|
| PEAR-27B, plain decoding (177 tok/s) | 18.23 |
| PEAR-27B as published (DFlash2 + megakernel, 747 tok/s) | 4.32 |
| + ① post-training | 1.82 |
| + ② own-rollout drafter | 1.43 |
| + ③ MegaKernel-TP2 (1,054 tok/s at 15k context) | **1.29** |

The median decision rate goes from 0.53 → **1.37 Hz** on LIBERO and from 0.34 → **0.78 Hz** on RoboDojo. Over whole episodes, MegaKernel-TP2 decodes 803–880 tok/s against 423–534 for SGLang with the same drafter.

![Paper Fig. 6a](figs/fig6a-speedup-breakdown.webp)
*Paper Fig. 6a: where the speed-up comes from.*

**Against action models (Table 3, 128k):** π0.5 96.9 / 53.3 / 28.0 on LIBERO / LIBERO-Pro / RoboLab-120, against FlashRobo's 74.3 / 63.6 / 33.3. DreamZero (WAM) scores 75.1 / 13.5† / 25.7. The π0.5 and DreamZero numbers are published numbers, not re-runs.

## What matters: the drafter and the context

- **Off-the-shelf drafters underperform on robot reasoning.** The DFlash2 used in the PEAR paper accepts 3.2 tokens per step. The one the PEAR team later retrained accepts 4.04, and FlashRobo's accepts 4.06. Most of the drafter gain is therefore "train on in-domain text", and PEAR's own retrain already got there.
- **Long contexts hurt both speed factors.** Acceptance falls from 4.63 (<16k context) to 3.68 (>64k). The drafter's speed-up falls from 3.72× to 2.72×. Step time grows by ~0.0052 ms per 1k tokens on top of 3.75 ms.
- **The budget is the hidden variable.** Going from 64k to 256k adds 7.5 points on RoboLab-120 for FlashRobo, and 0.9–3.3 elsewhere.

## Limitations (per the authors)

- **One pose per decision.** Reasoning rate and control rate are coupled. Faster reasoning doesn't yet mean smoother motion; they suggest multi-pose commits or a low-level controller between poses.
- **Long-tail decisions.** The median decision is 454 tokens but the mean is 1.36k. The reward shortens episodes, not individual decisions, so a per-decision budget or adaptive effort is future work.
- **Growing context.** History is never truncated, which degrades acceptance and step time and exhausts the budget. Context compaction is the natural next step.
- **Simulation only, one 27B model, two GPUs per robot.** Real-arm deployment, smaller policies (e.g. Neso's 4B model) and TP4 (designed, not measured) are future work.
- **Precision on trained tasks.** π0.5 reaches 96.9% vs 74.3% on LIBERO. Closing this without losing transfer is "the main open problem of the route".

## Claude's Take

> [!claude] The success gains are mostly a budget effect, and vanish at PEAR's own budget
> The +4.4-point average is over 64k and 128k. At 64k, PEAR simply runs out of tokens more often (RoboDojo +14.1, RoboLab +7.9). At 256k, the budget the PEAR paper used, FlashRobo is **behind** on RoboDojo (69.5 vs 72.6; paired difference −3.0, 95% CI −9.1 to +3.0) and RoboLab-120 (35.4 vs 36.7), and level elsewhere. Read the result as "same success with about half the tokens". "Shorter reasoning makes the policy better" is not shown. The RoboLab-120 numbers carry about ±8 points of noise, so none of the RoboLab differences are resolvable.

> [!claude] The two policies don't see the same prompt
> On LIBERO, LIBERO-Pro and RoboDojo, FlashRobo-27B uses its training prompt, which **adds a small picture card for each scene object**; PEAR-27B uses its own prompt. Some of the token savings and success changes on those three benchmarks could come from the cards rather than the reward. RoboLab-120 has no cards, so both policies see the same prompt there. That benchmark shows the smallest token saving (0.74×) and an insignificant success gain. There is no ablation of the cards.

> [!claude] The 14× headline stacks factors measured on different setups
> The 14× is 2.4 × 3.5 × 1.7, and the three factors are measured separately. The token ratio uses PEAR's *paper* number (3.23k) against FlashRobo's own runs. The drafter speed-up is measured in SGLang on 2× H100. The megakernel speed-up is measured on 2× B300 with NVFP4. The baseline "plain PEAR at 177 tok/s" is back-computed (1,054 ÷ (3.5 × 1.7)), not measured. The more honest comparison is **4.3 s → 1.3 s (3.4×)** against PEAR as deployed. FlashRobo also uses two B300s per robot where PEAR's published number is on one GB300.

> [!claude] The harness route is still faster: Fast-RUA is ~10× shorter per decision
> [[fast-rua]] post-trains the same Qwen3.8-27B to write ~106-token tool calls (<1 s per decision) and reports 50.8% on RoboLab-120. FlashRobo keeps PEAR's harness-free interface and still spends 1.36k tokens per decision on average for 33.3%. The two aren't directly comparable (different harness, different budgets), but it shows that FlashRobo's systems stack (drafter + megakernel) is complementary to any token-cutting method. The reward is the only part specific to harness-free CoT.

> [!question] Acceptance length 4.06 (paper) vs 3.88 (README)
> The paper reports 4.06 accepted tokens per step (over 44,623 decisions, Fig. 3a). The README's speed table lists "Accepted tokens per verification step: 3.88" for the deployed NVFP4 + megakernel setup. Possibly NVFP4 quantization lowers acceptance, but neither source says so.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **VLM-as-policy, concurrent**: Neso (RL curriculum + context annealing, distilled to 4B; arXiv 2612.02557), RoMA (5,000 generated environments; arXiv 2611.41797), MotorMind (harness, no training; arXiv 2609.38078), SenseNova-RoboRSI-27B
- **Efficient reasoning**: Sui et al., "Stop overthinking" survey (arXiv 2503.16419); [[kimi-k1-5]], [[l1]], [[o1-pruner]] for length rewards
- **Serving**: DFlash / DFlash2 block drafters; Hazy Research's "No bubbles" megakernel; speculative decoding (Leviathan et al.)
- **WAM baselines**: DreamZero ("World action models are zero-shot policies"), Cycle WAM

## TODO

- [ ] Check whether the per-object picture cards are in PEAR's prompt or new to FlashRobo (evaluation/ prompts in the repo)
- [ ] Compare FlashRobo's success-gated reward with Fast-RUA's length-penalty ablation (164 tokens/response) to see whether the gate is what protects success
