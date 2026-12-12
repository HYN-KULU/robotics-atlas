---
type: paper
title: "Harness VLA: Steering Frozen VLAs into Reliable Manipulation Primitives via Memory-Guided Agents"
short: Harness VLA
authors: [Yixian Zhang, Huanming Zhang, Feng Gao, Xiao Li, Zhihao Liu, Yi Nie, Chunyang Zhu, Jiaxing Qiu, Yuchen Yan, Jiyuan Liu, Wenhao Tang, Jiaji Rao, Zhengru Fang, Changxu Wei, Yu Wang, Wenbo Ding, Chao Yu]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2607.08448
website: https://harnessvla.github.io/
code: https://github.com/RLinf/RPent
categories: [agentic-robotics, foundation-model]
keywords: [VLA, frozen VLA, coding agent, harness, primitive library, agent memory, robot-use agent, LIBERO-Pro, RoboCasa365, RoboTwin]
tldr: A coding agent (Claude Code or Codex) controls the robot only through a fixed JSON primitive library. Six analytic motions handle staging and transport, and a single VLA_ACT call runs a frozen VLA for short contact-rich bursts. Per-task memory comes from one exploration seed. The same frozen π0.5 goes from 50.0% to 82.4% on LIBERO-Pro with Opus 4.7 (92.6% with a GPT-6 Astra planner), and RLDX-1 goes from 30.0% to 57.2% on RoboCasa365. Gains on unseen composite tasks are small except with Astra (13.8–15.0% → 42.5%).
status: to-read
tier: B
tier_why: "VLA as one tool call in a coding agent's primitive set; same idea as STAGE, less clean"
idea: planner-over-vla
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: openrua
    note: Follow-up that uses Harness VLA as its main "agent + policy" baseline and argues the VLA ceiling hurts unseen tasks. It quotes the GPT-5.5/Opus 4.7 rows but not this paper's GPT-6 Astra rows (92.6% LIBERO-Pro, 42.5% unseen composites), which beat OpenRUA
  - id: aspire
    note: Cited as complementary. ASPIRE grows a skill library over analytic primitives, while Harness VLA keeps the vocabulary fixed and adds a learned contact primitive. Both use a per-task debug/exploration phase before evaluation
  - id: cap-x
    note: CaP-X is a reported LIBERO-Pro baseline (18.2%) and the zero-shot comparison in Table 5; same "agent over primitives" family but without a learned policy
  - id: pld
    note: Opposite way to rescue a frozen VLA. PLD trains a residual RL policy and distils back into the VLA; Harness VLA never trains, it re-stages and retries the VLA from an LLM planner
  - id: fast-rua
    note: Fast-RUA lists Harness VLA among RUA harnesses; both expose fixed tools, but Fast-RUA trains the planner model and has no learned contact primitive
  - id: cleo
    note: Both keep a fast learned policy at the bottom. Cléo has an agent build and distil a new VLA; Harness VLA keeps an existing VLA frozen and has the agent call it at run time
---

## Summary

### The problem

- **VLAs** are good at local contact (irregular grasps, fixtures) but break under instruction redirection and layout changes.
- **Coding agents over analytic APIs** are good at language and composition but bad at delicate contact.

### The idea

**Harness VLA** (Tsinghua / RLinf team) splits the work between a planner LLM and a frozen VLA.

- The planner is Claude Code with Opus 4.7, or Codex with GPT-5.5 or GPT-6 Astra.
- Each turn it issues one JSON primitive from a **small fixed library**: six analytic motions plus **`VLA_ACT`**.
- `VLA_ACT` runs a **frozen VLA** in short chunked bursts, with a planner-chosen prompt and stop predicate.

A typical turn sequence:

1. Ground targets from RGB-D world maps.
2. Stage the arm into a pose where the VLA's training distribution applies.
3. Call the VLA.
4. Check the outcome; re-stage and retry if needed.

### Memory

- Per task, the agent first **explores one reference seed** (with resets).
- The successful command trace is saved as **Task Specific Memory**.
- Cross-task rules are distilled into **Global Memory**.
- Evaluation then runs on held-out seeds without resets.

### Headline numbers (v5, Sept 2026)

| Benchmark | Frozen VLA alone | Harness VLA |
|---|---|---|
| LIBERO-Pro | π0.5 50.0% | **82.4%** (Opus 4.7) · 72.1% (GPT-5.5) · **92.6%** (GPT-6 Astra, appendix) |
| RoboCasa365 | RLDX-1 30.0% | **57.2%** (GPT-5.5) · 59.2% (Astra) |
| RoboTwin C2R | LingBot-VLA 50.4% | **58.4%** |
| Standard LIBERO | – | preserved at 96.0% |

Real dual-Franka demos (online planning and "Flash Mode" replay) are qualitative only.

![Harness VLA overview](figs/fig1-overview.webp)
*Paper Fig. 1: planner, primitive library with VLA_ACT, two memories, and the real dual-Franka behaviors*

## Method

{{viz: viz/pipeline.html height=600 caption="Per-task lifecycle, one REPL turn, and how often each primitive is actually called (drawn by Claude, clickable)"}}

### File-mediated REPL (Appendix A)

- A simulator worker writes `state_NN.json` (task language, proprio and the **benchmark success signal**), plus RGB-D and world-map files.
- The planner writes `command.json` and waits for `done_NN.flag`.
- There are no ground-truth object poses. Objects are localized by picking RGB pixels and indexing the world map.

### Primitive library (Table 1)

| Group | Primitives |
|---|---|
| Analytic arm | MOVE_TO, MOVE_POSE, ROTATE_WRIST, ROTATE_PITCH, SET_GRIPPER, RELEASE |
| Learned | VLA_ACT |
| RoboCasa365 only | NAVIGATE_TO, MOVE_BASE |
| RoboTwin only | arm binding |

The agent never writes code. Share of calls that are VLA_ACT (Table 19):

- LIBERO: 15.8%
- RoboCasa365: 35.3%
- RoboTwin: 47.4%

### Frozen VLAs

| Benchmark | Frozen policy |
|---|---|
| LIBERO / LIBERO-Pro | RLinf π0.5-SFT checkpoint trained on **LIBERO-130** |
| RoboCasa365 | Official RLDX-1 |
| RoboTwin C2R | The authors' own RoboTwin-post-trained LingBot-VLA |

### Protocol (Appendix C)

Seed s0 of each task is used for exploration only.

| Benchmark | Evaluation |
|---|---|
| LIBERO-Pro | 8 cells × 10 tasks × seeds 1–10 = 800 rollouts |
| RoboCasa365 target-50 | 5 held-out seeds per task, 250 rollouts |
| RoboTwin C2R | Trace from one clean-setting seed; 5 randomized seeds per task |

## Key Results

{{viz: viz/results.html height=590 caption="LIBERO-Pro per cell, RoboCasa365 by split, success vs VLA-call budget, memory ablation and Flash Mode (redrawn by Claude from the paper; OpenRUA rows added from its own paper; hoverable, with table views)"}}

| Benchmark | Frozen VLA alone | Harness VLA (GPT-5.5 / Opus 4.7 / GPT-6 Astra) | Other |
|---|---|---|---|
| LIBERO (4 suites) | πRLinf 95.3 | – / **96.0** / – | AtomVLA 97.0 |
| LIBERO-Pro (8 cells) | πRLinf 50.0 | 72.1 / **82.4** / **92.63** | RATS 43.8, CaP-X 18.2 (6 cells only) |
| RoboCasa365 overall | RLDX-1 30.0 | **57.2** / 48.8 / **59.20** | π0.5 16.9 |
| RoboCasa365 Comp.-Unseen | RLDX-1 5.0 | 13.8 / 15.0 / **42.50** | – |
| RoboTwin C2R | LingBot-VLA 50.4 | 58.0 / **58.4** / – | π0.5 47.9 |
| LIBERO-Pro Goal, zero-shot (no memory), S / T | πRLinf 42 / 45 | – / 31.0 and 79.0 / – | CaP-X 25.6 / 16.8 |

*Paper Tables 2–6, Appendix H Tables 21–22. GPT-6 Astra runs use low reasoning effort.*

![Success vs number of VLA calls](figs/fig4-vla-invocations.webp)
*Paper Fig. 4: cumulative success when the episode is capped at k VLA_ACT calls; blue dashed = frozen VLA alone, gray = full harness*

## What matters: the mechanism analyses

### Re-grounding (Key Finding 1)

- On task-redirected LIBERO-Pro, the bare πRLinf just repeats the training-time behavior (Fig. 3).
- The planner reads the new instruction and stages the right object.
- This accounts for most of the T-cell gain.

### Staged retries (Key Finding 2, Fig. 4)

| Max VLA calls | LIBERO-Pro | RoboCasa365 |
|---|---|---|
| 1 | 52% (bare VLA 50%) | 2% (bare VLA 30%) |
| 2 | 68% | 11% |
| 6 | 80% | 31% |
| 10 | – | 39% |

RoboCasa365 first passes its bare-VLA line at 6 calls and is still rising at 10.

### Who finishes the task (Fig. 6)

- LIBERO-family suites: 72–84% of successful rollouts end on an analytic primitive (transport/release after the VLA grasp).
- RoboCasa365 atomic tasks: 86% end inside VLA_ACT.
- RoboCasa365 unseen composites: 83% end inside VLA_ACT. The hard part there is the contact itself.

### Memory (Table 5)

Without the seed-0 trace:

- Goal-T stays high: 79% vs 87%.
- Goal-S collapses: 31% vs 87%, below the bare VLA (42%).

So the spatial gains come largely from per-task exploration.

### Flash Mode (Table 7)

- Compiled "task cards" are replayed with VLM re-anchoring and no planner.
- They reach 72.63% on LIBERO-Pro vs 78.50% for online Codex-high, in a separate batch.
- The card is chosen as the best of all candidates **on the same seeds** it is scored on. The paper flags this as retrospective and optimistic.

![Real-world demos](figs/fig8-real-world.webp)
*Paper Fig. 8: frozen π0.5 desk-clearing routine (top) vs Harness VLA redirecting bowls, ordering plates, sorting by a marker and recovering a missed grasp; qualitative, human-judged*

## Limitations (per the authors)

- Open feedback loop between planner and VLA: the VLA runs open-loop within a call.
- No joint fine-tuning from environment rewards or preferences (they suggest RL such as GRPO).
- No fine-grained image captioning, which limits reasoning in cluttered long-horizon scenes.
- Flash Mode only fits tasks with a fixed subgoal order and directly localizable objects.
- Real-world results are demonstrations, not success-rate estimates, with human resets and success judgments.

## Claude's Take

> [!claude] The planner LLM matters as much as the harness, and the paper's own appendix shows it
> On LIBERO-Pro, over frozen π0.5:
>
> - the harness adds +22 points with GPT-5.5 and +32 with Opus 4.7;
> - **swapping in GPT-6 Astra (low effort) adds another +20** over GPT-5.5, to 92.63%.
>
> On RoboCasa365 unseen composites the main-text planners stay at 13.8–15.0%. The paper concludes that agent-level planning "does not remove" the VLA's seen/unseen gap, and [[openrua]] repeats it.
>
> But **Astra gets 42.5%** with the same frozen RLDX-1 and the same primitives. So "the VLA's training distribution caps generalization" is at least half a statement about the planner.
>
> This also undercuts OpenRUA's comparison. It quotes the GPT-5.5/Opus 4.7 rows, while the v5 appendix (posted a week before OpenRUA) beats OpenRUA on LIBERO-Pro (92.6 vs 87.0) and unseen composites (42.5 vs 28.1).

> [!claude] "Frozen VLA, no fine-tuning" still means per-task exploration plus a success oracle
> Each reported task gets an exploration episode on seed 0, with resets and a "generous" budget, and its trace becomes memory. That is one-shot task adaptation, the same category as [[aspire]]'s debug seeds or [[rax]]'s exploration budget.
>
> During evaluation the planner can see the benchmark's success signal:
>
> - the state file carries it;
> - the prompt says "Optimize {SUCCESS_SIGNAL}, not a visual guess";
> - Global Memory says "Check the benchmark success signal" before terminating.
>
> A predicate the planner can poll removes the hardest part of real deployment: knowing when you're done. Contrast OpenRUA's failure study, where 58% of failures are criterion mismatches the agent couldn't see.
>
> Both are fine design choices for a benchmark. But the headline comparisons with zero-shot VLAs (OpenVLA, π0: 0%) mix very different information regimes.

> [!claude] The headline deltas mix averages and versions
> | Claim | How it is computed | Issue |
> |---|---|---|
> | "+38.6 pts on LIBERO-Pro" | 82.4 (8-cell) − RATS 43.8 (6-cell) | RATS never ran the LIBERO-10 cells |
> | "+27.1 on RoboCasa365" | 57.1 − 30.0 | Table 4 in the same v5 says 57.2 |
> | Website | 55.4% (+25.4) | A third value |
> | OpenRUA's quote | 57.1 / 48.6, 10 seeds for atomic tasks | v5 Appendix C says 5 seeds for every split |
>
> So the RoboCasa numbers clearly changed across arXiv versions.
>
> The cleanest effect sizes are within-paper, on the same frozen VLA: LIBERO-Pro 50.0 → 82.4 and RoboCasa 30.0 → 57.2. Neither has confidence intervals, and both use 5–10 seeds per task.

> [!claude] The real contribution: the VLA as a retryable, stageable primitive
> Fig. 4 is the most useful result. One or two planner-staged calls already beat the bare VLA, and the curve keeps rising with retries.
>
> It's a cheap, general recipe for any frozen policy:
>
> 1. move to a familiar pre-contact pose;
> 2. call it with a short prompt and stop predicate;
> 3. check;
> 4. re-stage and retry.
>
> That is complementary to [[pld]]-style training. The design is deliberately not code-writing (JSON primitives only). That makes it a clean contrast with [[openrua]] (raw ROS 2, everything self-written) and [[cap-x]] / [[aspire]] (code over perception/motion APIs).
>
> The open question for real robots is latency: Codex-high averages 529 s of planner time per LIBERO-Pro episode (Table 7).

> [!question] Is the success signal visible to the planner in the strict evaluation phase?
> Section 2.1 says the completion predicate is "exposed solely as a sparse success signal at episode termination".
>
> But Appendix A lists the "benchmark success signal" in every `state_NN.json`, and the prompt (E.6) tells the agent to optimize it and continue until success. The latter reading (oracle available every turn) is what OpenRUA assumes.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **Agent + learned-policy orchestration**: Pigey ("Addressing the orchestration gap in generalist robots via physical agency"); RoboHarness; Maestro; RoboClaw
- **Agents over analytic primitives**: [[cap-x]]; RATS ("Playful agentic robot learning"); [[aspire]]; [[openrua]]
- **Frozen policies used**: RLinf π0.5-SFT (LIBERO-130); RLDX-1; LingBot-VLA
- **Harness ideas from SWE agents**: CodeAct; SWE-agent; OpenHands; "Code as agent harness"; Voyager
- **Benchmarks**: LIBERO, LIBERO-Pro, RoboCasa365, RoboTwin 2.0 (C2R)

## TODO

- [ ] Diff arXiv v1–v5 RoboCasa365 tables (57.1 vs 57.2, 5 vs 10 seeds) and check when the GPT-6 Astra appendix was added
- [ ] Check in the RPent repo whether `state_NN.json` exposes the success flag during strict evaluation
