---
type: paper
title: "AgenticRoboRL: Bringing Coding-Agent Post-Training to Agentic Robotics"
short: AgenticRoboRL
authors: [Xinxin Liu, Bingxin Xu, Wenrui Bao, Ming Li, Wentao Bao, Chen Chen, Yuzhang Shang]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2610.28589
website: https://xinxinliu-ai.github.io/AgenticRoboRL/
code: https://github.com/xinxinliu-ai/AgenticRoboRL
categories: [agentic-robotics]
keywords: [robot-use agent, robot harness, VLA, supervised fine-tuning, reinforcement learning, RLOO, teacher-student distillation, external memory, LIBERO-Pro]
tldr: A harness-agnostic recipe for post-training only the planner of an agentic robot system. A proxy records every model call, small adapters attach episode outcomes, then SFT on a 27B teacher's successful trajectories is followed by multi-turn RLOO with a 0/1 task reward. In the Harness VLA "RPent" harness (frozen RL-tuned π0.5 as the skill), Qwen3.5-9B goes 18.1% → 65.1% (SFT) → 71.0% (RL) on LIBERO-PRO without memory, vs 72.1% for Codex GPT-5.5 with memory, and 19.2% → 72.2% on untrained LIBERO-Plus. In the code-writing CaP-X harness it goes 2.7% → 28.5%.
status: to-read
tier: B
tier_why: "Harness-agnostic plumbing for planner post-training; infrastructure, not an idea"
idea: open-rua
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: captain
    note: Concurrent open-model RUA post-training, evaluated on the same LIBERO-PRO Pos+Task episodes (71.0 vs 68.6 on 4 suites). AgenticRoboRL trains on those perturbed tasks and executes through a LIBERO-trained VLA; CaPtain does neither and gets a much larger RL gain (+19.4 vs +5.9)
  - id: fast-rua
    note: Same SFT-then-RL recipe for a robot agent, but Fast-RUA trains a 27B agent that does its own geometry through tools rather than a planner over a VLA; cites AgenticRoboRL as concurrent work
  - id: pear
    note: RL-only open-model RUA; both report LIBERO-Plus (72.2 overall vs PEAR's per-category numbers) under different protocols
  - id: fewer-tokens
    note: Builds on the same RPent harness and primitives; PyRUA-Lean changes the interface to Python cells instead of training the planner, and its 4B coder is trained with plain GRPO
  - id: aspire
    note: Frontier coding agent with a skill/memory library on LIBERO-Pro; AgenticRoboRL's thesis is that memory-style task knowledge can be moved into a small planner's weights instead
---

## Summary

### The question

"Agentic robotics" systems pair a **planner** (usually Codex or Claude Code) with a **robot harness** that executes its calls through VLA skills or generated code.

- Recent gains come from better harnesses and external memory.
- The planner itself is never improved.
- Coding agents improved mostly through post-training: SFT on teacher trajectories, then multi-turn RL on verifiable outcomes.

AgenticRoboRL (UCF, USC, MSU) asks whether that recipe works for robot planners.

### The framework

It is mainly infrastructure, with three parts:

1. A **model-call proxy** records each planner request (context, token IDs, log-probs) as the model actually saw it.
2. A five-field **harness adapter** attaches episode outcomes and flags infrastructure failures.
3. **SFT** on a larger *open* teacher's successes, then **multi-turn RL** with a 0/1 task reward.

Only the planner is trained. The VLA, perception and motion modules stay frozen. The same pipeline runs in a VLA-skill harness (RPent) and a code-generation harness (CaP-X).

### Headline numbers

| Setting | Qwen3.5-9B planner | Reference |
|---|---|---|
| LIBERO-PRO, RPent, no memory | 18.1 → 65.1 (SFT) → **71.0** (RL) | Codex GPT-5.5 + memory 72.1 |
| LIBERO-Plus, never trained on | 19.2 → 66.7 → **72.2** | best untrained VLA 69.6 |
| LIBERO-PRO, CaP-X (code) harness | 2.7 → 18.7 → **28.5** | 27B teacher 20.3 |

![AgenticRoboRL overview](figs/fig1-overview.webp)
*Paper Fig. 1: (a) planner + harness, (b) SFT then RL, (c) LIBERO-PRO success by planner size*

## Method

{{viz: viz/pipeline.html height=720 caption="The runtime loop with proxy and adapter, the SFT and RL stages, and the data split (drawn by Claude, clickable)"}}

### Recording what the model actually saw

- The RL unit is a recorded planner request, not a simulator step.
- The proxy keeps exact contexts, so pruned images or rewritten history don't corrupt training.
- The trainer re-renders each prompt; mismatched samples get zero weight.

### Connecting calls to outcomes

| Adapter field | Meaning |
|---|---|
| task | Task identifier |
| init | Initial state; with task, defines the RL group |
| attempt | Repeat index within the group |
| reward | Simulator success check, not the planner's own finish call |
| valid | False for infrastructure failures, which are excluded |

![Training pipeline](figs/fig2-pipeline.webp)
*Paper Fig. 2: (a) successful trajectories become SFT examples, (b) a proxy records model calls, (c) calls are matched to episode outcomes for RL*

### Teacher with memory, student without

In RPent the 27B teacher reads Harness VLA's memory files; the student never does.

- Memory-access calls and their results are stripped from each recorded turn.
- Responses that depend on memory are rewritten by a model.
- A judge keeps only accepted rewrites; tool-call arguments are never changed.
- This gives 40,047 target turns.

### SFT and RL settings

| Stage | Setting |
|---|---|
| SFT | AdamW, lr 1e-5, batch 64 turns, 1 epoch = 626 steps; step 563 selected on validation states |
| RL advantage | Leave-one-out (RLOO) over 6 attempts; no critic, no std normalisation |
| RL loss | Dual-clip PPO (ε 0.2/0.28, d = 3), truncated importance weights, no KL or entropy |
| RL batch | 64 groups × 6 = 384 episodes per round; ≤ 16 responses per episode |
| RL length | Round 6 of 9: 2,304 episodes, 206 optimizer steps |
| Episode limit | 100 planner turns or 7,200 s (RPent) |

### Data split

| LIBERO initial states | Used for |
|---|---|
| 1–10 | Evaluation |
| 11–44 | Teacher demos and RL rollouts, **on the same LIBERO-PRO tasks** |
| 45–49 | Validation (checkpoint and task selection) |

Background on GRPO-style RL: [[sft-grpo-primer]].

## Key Results

{{viz: viz/results.html height=560 caption="LIBERO-PRO per suite, LIBERO-Plus by perturbation, the CaP-X harness, the SFT-recipe ablation, and comparability with CaPtain / Fast-RUA / PEAR (redrawn by Claude from the paper; hoverable, with table views)"}}

### LIBERO-PRO in RPent (Table 1, 800 episodes)

| Planner | Memory | Overall |
|---|---|---|
| Claude Code (Opus 4.7) | yes | 82.4 |
| 27B teacher | yes | 74.0 |
| Codex (GPT-5.5) | yes | 72.1 |
| **9B, SFT + RL** | no | **71.0** |
| 9B, SFT | no | 65.1 |
| 27B | no | 57.9 |
| π_RLinf VLA alone | – | 50.0 |
| 9B base | no | 18.1 |

- RL vs SFT on the same 800 episodes: +121 / −74, exact sign test p = 0.001.
- RL gains land on Spatial, Object and Long; Goal does not move.

### LIBERO-Plus (Table 2, 10,030 instances)

| Model | Total | Robot initial state |
|---|---|---|
| **9B, SFT + RL** | **72.2** | **75.2** |
| OpenVLA-OFT (best VLA not trained on it) | 69.6 | 31.9 |
| OpenVLA-OFT+ (trained on LIBERO-Plus) | 79.6 | 30.3 |
| 9B base | 19.2 | 20.5 |

### CaP-X harness (Table 3)

| Planner | Object Pos / Task | Goal Pos / Task | Spatial Pos / Task | Avg |
|---|---|---|---|---|
| 27B teacher | 41 / 53 | 12 / 10 | 6 / 0 | 20.3 |
| 9B SFT | 49 / 39 | 10 / 4 | 10 / 0 | 18.7 |
| **9B SFT + RL** | **67 / 72** | 10 / 16 | 6 / 0 | **28.5** |

### SFT recipe ablation (Table 4)

| Recipe | Targets | Steps | LIBERO-PRO |
|---|---|---|---|
| No SFT | – | – | 18.1 |
| Mask-only | 27,110 | 424 | 55.2 |
| Rewrite + filter | 40,047 | 438 | 60.2 |
| Rewrite + filter | 40,047 | 626 | 64.6 |

*Frontier-planner and VLA rows are copied from Harness VLA and the LIBERO-Plus leaderboard.*

## What matters

### SFT does almost all of the work

- 47.0 of the 52.9 points come from SFT.
- RL's +5.9 is statistically real (p = 0.001).
- On LIBERO-Plus, RL solves 1,547 instances SFT failed but loses 999 that SFT solved.
- That churn suggests substantial sampling noise at temperature 1.0.

### The planner rides on a strong frozen VLA

- Manipulation is executed by π_RLinf, an RL-tuned π0.5 trained on LIBERO.
- On its own it already scores 50.0% on LIBERO-PRO.
- The planner chooses, sequences and retries skill calls.
- That likely explains the flat LIBERO-Plus profile (66–76% in every category), where single VLAs collapse on robot initial state.

### The code harness works, but narrowly

- The CaP-X gain is almost all on Object (39–49% → 67–72%).
- Goal and Spatial stay at 0–16% because the teacher rarely succeeded there.
- Teacher data covers 26 of 60 tasks; RL ran on 35 of the 60 evaluation tasks (other initial states).
- The harness used privileged state (the CaP-RL setting).

### Benchmarks in common with library items

| Benchmark | AgenticRoboRL | Library item | Comparable? |
|---|---|---|---|
| LIBERO-PRO Pos+Task, states 1–10, 4 suites | 71.0 | [[captain]] 68.6 | Same 800 episodes, but trained on these tasks with a VLA vs zero-shot without |
| Same, 3 suites | 81.3 (recomputed by CaPtain) | [[captain]] 78.5 | Same caveat |
| LIBERO-Plus | 72.2 (all instances) | [[captain]] 66.1 (700-case sample); [[pear]] 37.9 worst category | Different subsets and reporting |
| Turn budget | ≤ 100 turns | [[captain]] ≤ 60 requests | Different |

[[fast-rua]] reports neither LIBERO-PRO nor LIBERO-Plus. [[fewer-tokens]] runs GPT-6 Astra on the same RPent primitives (94.0% on its own LIBERO-PRO selection).

> [!question] How were memory-dependent turns rewritten?
> Section 3.3.1 says they are "rewritten and checked by a judge", but names neither model and gives no acceptance rate.
>
> - The rewritten set is 48% larger than mask-only (40,047 vs 27,110 targets).
> - It is worth +5 to +9 points, so this matters for reproducing the 65.1% SFT number.

## Limitations (per the authors)

- Comparisons with memory-using planners are system-level: the student learns task knowledge from a teacher that had memory.
- The SFT-recipe ablation changes both content and coverage, so it doesn't isolate rewriting.
- CaP-X results are low in absolute terms, attributed to the harness's difficulty and sparse teacher data on Goal/Spatial.

## Claude's Take

> [!claude] "Without memory" means memory distilled into weights, for the evaluated tasks
> The student is trained on initial states 11–44 of **the same LIBERO-PRO perturbed tasks** it is evaluated on, from a teacher that used task-specific memory.
>
> - So 71.0% is not a planner that generalises without memory; it absorbed that memory during SFT (65.1% before any RL).
> - That is still useful: no retrieval at test time, 9B instead of a frontier API. The authors say as much in Section 4.2.
> - The headline comparison with "Codex (GPT-5.5) with memory" invites the wrong reading.
> - Cleaner evidence is LIBERO-Plus (72.2%), whose perturbations were never trained on, though it uses the same LIBERO tasks and a VLA trained on them.

> [!claude] The RL result is small, and that contrasts with CaPtain
> A 0/1 reward with RLOO and no critic gives +5.9 on LIBERO-PRO, with heavy instance-level churn.
>
> - [[captain]] gets +19.4 on the same 800-episode split with a privileged physics critic, and reports critic-free GRPO stalling.
> - Not a clean comparison: here the planner only sequences calls to a strong VLA, so there may be less left for RL to fix.
> - RL ran 6 rounds (of 9, selected on validation states).
> - Across the three library papers that do SFT first, terminal-reward GRPO/RLOO adds single digits at most (+5.9 here; +8.7 on RoboLab for [[fast-rua]]; negative for CaPtain's critic-free run).

> [!claude] The plumbing is the contribution, and it is open end to end
> The proxy + adapter design is a sensible way to RL-train a planner inside someone else's harness.
>
> - It is the only open-model RUA paper in the library with an **open teacher** (Qwen3.8-27B); [[fast-rua]] and [[captain]] distil from GPT-6 Astra.
> - Missing: per-call latency or cost (a 100-turn, 7,200 s budget suggests slow episodes).
> - Missing: real-robot results and seed variance.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **Harnesses it trains in**: Harness VLA / RPent (Zhang et al.); CaP-X / CaP-RL (Fu et al.); [[fewer-tokens]] (PyRUA-Lean, same RPent primitives)
- **Distilling agents into 9B students**: Robo-Harness K1; World Action Agent (WAA); REAL
- **Concurrent open-model RUA post-training**: [[captain]]; [[fast-rua]]; [[pear]]
- **Agent-RL infrastructure**: Agent Lightning; LEGO-RL; RLOO; dual-clip PPO
- **Benchmarks**: LIBERO-PRO, LIBERO-Plus

## TODO

- [ ] Check the released checkpoint (ciciciciliu/AgenticRoboRL-Qwen3.5-9B) and repo for the rewrite/judge model and per-call latency
- [ ] Read Harness VLA to see how its memory is built and what RPent's skill set looks like
