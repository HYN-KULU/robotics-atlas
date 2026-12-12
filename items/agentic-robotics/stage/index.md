---
type: paper
title: "Stage by Stage: Coordinating Vision-Language-Action Policy and Code-as-Policy for Long-Horizon Manipulation"
short: STAGE
authors: [Yuchen Sun, Haoyu Wang, Hang Zhang, Qihang Yan, Qi Jia, Guangtao Zhai]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.35981
website: https://illimit3.github.io/stage-robotics/
code: https://github.com/illimit3/stage-robotics
categories: [agentic-robotics, code-as-representation]
keywords: [policy orchestration, frozen VLA, code as policies, harness, frontier VLM, long-horizon manipulation, recovery behavior, LIBERO-Pro, RoboCasa365]
tldr: An inference-time harness in which a frozen GPT-6 Astra planner keeps a persistent "stage" (fixed VLA instruction + completion criterion) and, every ≤ 40 actions, decides to continue, advance or recover, while freely swapping a frozen VLA and Code-as-Policy primitives inside the stage and keeping the VLA's context across those swaps. With no fine-tuning and no cross-episode memory it gets 80.0% on LIBERO-PRO Long (memory-using HarnessVLA 78.5%) and 65.0% on RoboCasa365 Composite with XR-1, vs 21.88% for the same harness's RPent-Hybrid reproduction.
status: to-read
tier: A
tier_why: "Best matched comparison of a frontier planner supervising a frozen VLA (continue / advance / recover); the representative of this design"
idea: planner-over-vla
added: 2026-12-10
reviewed:
cover: figs/fig5-coupled-goals.webp
related:
  - id: harness-vla
    note: The main foil. RPent-Hybrid, STAGE's matched baseline, is the authors' reproduction of the open-source HarnessVLA/RPent harness, and STAGE reuses its primitive library; HarnessVLA with recursive self-improvement (78.5% LIBERO-PRO Long, 43.13% RoboCasa365) is the memory-using reference STAGE matches without memory
  - id: openrua
    note: Code-only baseline in both tables (75.0% LIBERO-PRO Long with Fable 5.1; 27.2% RoboCasa365 with Claude Opus 5); beats STAGE on Long Swap (80 vs 70)
  - id: agenticroborl
    note: LIBERO-PRO baseline (40.0%), a post-trained Qwen3.5-9B planner driving the same πRLinf + CaP RPent executors
  - id: libero-pro
    note: Benchmark; STAGE runs the two long-horizon suites (Long Task = altered goals, Long Swap = swapped initial positions), 10 tasks × 5 seeds each
  - id: robocasa365
    note: Benchmark; Composite Seen / Unseen (16 tasks × 5 seeds each in the authors' runs), the setting where the XR-1 vs RLDX-1 choice matters most
  - id: fewer-tokens
    note: PyRUA-Lean (VLA calls composed inside Python cells with local checks) is cited as the closest "code wraps the VLA" alternative; STAGE instead lets VLA and code take turns under one stage instruction
  - id: aspire
    note: Cited as the program-refinement + skill-library line of Code-as-Policy; STAGE explicitly avoids any cross-episode library or memory
  - id: galbot-astra-policies
    note: Cited as a hybrid that combines explicit motion with learned manipulation under GPT-6 Astra (Galbot's Astra-steers-π0.5 "Hybrid" mode)
  - id: code-as-policies
    note: The Code-as-Policy executor in STAGE descends from this; here code handles only the geometric parts of a stage (align, transport, release) while the VLA handles contact
  - id: voxposer
    note: Cited as the value-map branch of programmatic control that STAGE's code executor complements
  - id: roboagentlab
    note: Not cited. By RoboAgentLab's taxonomy STAGE would be an Actor that calls tools (VLA + primitives) with supplied perception, with no Evolver component by design (Claude's placement)
---

## Summary

**Problem.** Hybrid robot agents (a VLM planner over a frozen VLA *and* analytic code primitives) usually swap executors only when a subtask ends, and each new VLA call gets a newly written instruction and fresh history. The authors argue this loses two things: the chance to swap mid-subtask (e.g., code aligns the gripper, then the VLA grasps), and the VLA's temporal context.

**Idea.** Separate *what the robot is trying to do* from *who is doing it*:

| Clock | Unit | Decided by |
|---|---|---|
| Global | a **stage** = fixed VLA instruction ℓ + observable completion criterion c | planner review: CONTINUE / ADVANCE / RECOVER |
| Local | a window of ≤ W = 40 physical actions, shared by both executors | planner dispatches VLA calls and code primitives toward c |

**Contribution.** An inference-time harness (no training, no memory) that, on the same planner, VLA and primitives as the RPent-Hybrid baseline, moves LIBERO-PRO Long from 54.0% to 80.0% and RoboCasa365 Composite from 21.88% to 65.00%.

![STAGE overview](figs/fig1-overview.webp)
*Paper Fig. 1: one stage ("put the white mug in microwave") spans VLA and code segments; ADVANCE starts the next stage with a fresh context.*

## Method

{{viz: viz/pipeline.html height=560 caption="STAGE's two loops, what carries over at each kind of handoff, and the Fig. 1 episode step by step (drawn by Claude from Sec. 3 and Appendix C/E; click boxes and buttons)"}}

**Stage contract.** g = (ℓ, c). CONTINUE keeps ℓ and c verbatim; ADVANCE and RECOVER write a new contract (a recovery stage records its parent).

**Shared action window.** One counter covers VLA chunks and analytic primitives. After W = 40 actions (or earlier if a call returns) execution pauses for a review. A review is an observation boundary, not a stage boundary.

**Selective context retention.** What carries over depends on the VLA's own inference interface:

| Backend | Within a stage, across a code segment | At a stage transition |
|---|---|---|
| XR-1 / RLDX-1 (observation buffer) | buffer keeps going, including frames recorded during code motion | cleared, rebuilt from current frame |
| πRLinf (RTC action tail) | tail reused VLA→VLA; discarded after code moves the robot | cleared |

**Planner context.** Stage-start image + up to four recent review images; at a stage change old images become text placeholders while text and tool history persist.

**Setup.**

| | |
|---|---|
| Planner | GPT-6 Astra, low reasoning effort, frozen |
| VLA | πRLinf (RLinf π0.5, SFT on LIBERO-130) for LIBERO-PRO; XR-1 or RLDX-1 for RoboCasa365 |
| Code | RPent's Code-as-Policy codebase and primitive library (move, rotate, gripper, navigate, perception queries) |
| Budget | LIBERO-PRO 2,000 actions; RoboCasa365 per-task budget × 1.6 |
| Episodes | 5 seeds per task; 100 (LIBERO-PRO) and 160 (RoboCasa365) task-seed pairs |

## Key Results

{{viz: viz/results.html height=560 caption="Table 1 for both benchmarks, the matched STAGE vs RPent-Hybrid comparison, and planner / VLA swaps (redrawn by Claude; hover for configs, table views below each chart)"}}

| Benchmark | STAGE | Best no-memory baseline | Memory-using (RSI) |
|---|---|---|---|
| LIBERO-PRO Long, Avg | **80.00** (90 Task / 70 Swap) | OpenRUA 75.00 | HarnessVLA 78.50 |
| RoboCasa365 Composite, Avg (XR-1) | **65.00** (76.25 / 53.75) | Long-WAM 36.90 | HarnessVLA 43.13 |
| RoboCasa365 Composite, Avg (RLDX-1) | 35.63 (36.25 / 35.00) | | HarnessVLA 43.13 |

Matched head-to-head (same planner, VLA, primitives, scenes): STAGE wins 76 vs 7 discordant task-seed pairs on RoboCasa365 and 30 vs 4 on LIBERO-PRO.

## What matters: ablations and analysis

{{viz: viz/analysis.html height=520 caption="Ablations, executor shares, the review-interval cost trade-off and where switches happen (redrawn by Claude from Tables 2, 3, 6, Fig. 2, Fig. 7 and Appendix B)"}}

All on RoboCasa365 Composite Unseen with XR-1, 80 episodes per row:

| Variant | Task SR | Change |
|---|---|---|
| STAGE | 53.75 | |
| Fixed executor per subtask | 36.25 | −17.50 |
| No context continuity (fresh instruction + history per VLA call) | 35.00 | −18.75 |
| VLA only | 45.00 | −8.75 |
| Code only | 16.25 | −37.50 |

- **Executor mix follows VLA quality.** Code makes 19–30% of progress-making segments with XR-1 but 39–52% with the much weaker RLDX-1.
- **Review interval.** W = 80 keeps 51.25% Task SR (vs 53.75%) and cuts time per task from 30.3 to 15.3 min.
- **Planner swap.** With GPT-5.6 Sol instead of GPT-6 Astra, STAGE's margin over RPent-Hybrid shrinks from +23.75 to +5.00 pp.

![Coupled goals](figs/fig5-coupled-goals.webp)
*Paper Fig. 5: a coupled-goal case where the bowl both blocks vegetable placement and is needed for reheating; RPent-Hybrid loses the bowl during transport, so reheating never completes.*

{{video: https://illimit3.github.io/stage-robotics/videos/board_waffle_stage.mp4 caption="Project page: STAGE on the coupled board + waffle case (both goals met)"}}

{{video: https://illimit3.github.io/stage-robotics/videos/board_waffle_rpent.mp4 caption="Project page: RPent-Hybrid on the same case (bowl lost in transport, reheating never completed)"}}

## Limitations (per the authors)

- Remaining failures are low-level: sliding/stirring contact, thin objects, articulated fixtures, and visually similar distractors. Recovery stages (5.8–9.6 per episode on the hard RoboCasa tasks) do not fix them.
- Planner review is expensive; a fixed interval trades success for cost, so they propose progress-adaptive intervals.
- Recovery often pays off only in the *next* stage, which per-stage evaluation misses.
- Gains depend on component capability (small with GPT-5.6 Sol); they suggest joint training to align planner intent with executor limits.
- Full rollout trajectories are promised "upon publication" (the repo already lists 680 + 4 public trajectories).

## Claude's Take

> [!claude] The matched comparison is the real result, and it is strong
> Against RPent-Hybrid on the same planner, VLA, primitives, seeds and budgets, STAGE wins 106 discordant task-seed pairs and loses 11. Both ablations land on the same number (~36%) and the VLA-only variant (45%) already beats the RPent-Hybrid row (30%). That says the coordination interface, not the extra executor, carries most of the gain.

> [!claude] "Competitive with RSI" holds on LIBERO-PRO only
> 80.0 vs 78.5 on LIBERO-PRO is like-for-like (same planner, VLA, primitives). On RoboCasa365 the like-for-like row is STAGE + RLDX-1 at 35.63 vs HarnessVLA's 43.13. The headline 65.00 swaps in XR-1, a VLA that alone scores 44.60, above every agentic baseline in the table. The XR-1 row mostly shows what a strong VLA plus good coordination can do, not that STAGE replaces memory.

> [!claude] The RPent-Hybrid baseline looks under-tuned on RoboCasa Seen
> It scores 13.75% on Seen but 30.00% on Unseen, and 64/69 of its failed Seen episodes end with the planner declaring itself stuck after ~8.8 subgoal calls (STAGE makes ~47.6). Some of the 62.5 pp Seen gap may be the baseline's stopping behaviour, not executor coordination. Also note the authors enabled subgoal-conditioned VLA instructions in their reproduction; the original HarnessVLA numbers on RoboCasa are much higher with memory.

> [!claude] Cross-paper rows are not on one protocol
> Table 1 mixes the authors' 5-seed runs with published numbers on different episode counts (OpenRUA 100 per suite, RoboDuo 500 trials per suite, AdaRSI 50 scenes per task) and different VLMs (Fable 5.1, Opus 5, GPT-5.6 Sol). Treat the non-matched rows as rough reference points.

> [!claude] Cheap to adopt, but not cheap to run
> At the default W = 40, STAGE averages 72.7 planner requests and 30.3 minutes per RoboCasa task. W = 80 halves the time for −2.5 pp, so the default looks tuned for the leaderboard rather than for use.

> [!question] Where does πRLinf's LIBERO-PRO 31.5% come from?
> The standalone πRLinf row (49 / 14) is copied from the RPent leaderboard, while the library's Harness VLA note records πRLinf at 50.0% over 8 LIBERO-PRO cells. The suites differ (Long only vs 8 cells), but it is unclear whether the two use the same perturbation settings.

## Discussion Log

- **2026-12-10**: Initial write-up.

## My Notes

## Related Work to Read

- HarnessVLA / RPent (arXiv 2607.08448), already in the library as [[harness-vla]]
- VoLo: physical orchestrator for long-horizon manipulation (arXiv 2606.07723)
- Hi-VLA systematic study of planner–controller interfaces (arXiv 2606.10267)
- RoboDuo: code selects between full-task and atomic VLA policies (arXiv 2610.34108)

## TODO

- [ ] Check RPent-Hybrid's Seen vs Unseen anomaly against the HarnessVLA paper's own RoboCasa365 numbers
- [ ] Watch 2–3 of the released rollouts where a VLA→code→VLA handoff happens mid-stage
