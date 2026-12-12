---
type: paper
title: "e²RUA: Evaluating and Evolving Vision-Language Robot-Use Agents"
short: e²RUA
authors: [Bohua Zhang, Weimin Ouyang, Yi Zhang, Xiaobao Wei, Jiajun Cao, Kai Tang, Jixian Wu, Jing Xie, Ziyi Wang, Zhimo Song, Tinghao Wang, Zhiyuan Qin, Yong Dai, Jingming Zhang, Shiji Zhou, Fangyuan Zhao, Xiaozhu Ju, Jian Tang, Shanghang Zhang]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2612.10501
website: https://bbbbhua1.github.io/e2RUA-page/
code: https://github.com/roboquiz/roboquiz
categories: [agentic-robotics, datasets-benchmarks]
keywords: [robot-use agent, benchmark, frontier VLM, harness, self-improvement, RoboDojo, Isaac Sim, bimanual manipulation, 3D perception, policy evaluation]
tldr: "A benchmark that asks a VLM robot agent capability questions (perception, 3D/2D grounding, understanding, planning, progress) and then has it execute the same episode, on 24 dual-arm Isaac Sim tasks under ID / visual / semantic / behavioral shifts and failure recovery (391 cases × 5 VLMs). Models understand far more than they execute: best ID progress is 34.5 (GPT-6.1 Sol) while 2D pointing is 85–92 for all. A GPT-6 Astra 'Doctor/Engineer/Tester' evaluator then rewrites the shared harness in five rounds, raising three fixed executors' progress by 13.8–18.9 points (Sol 8.2 → 27.1)."
status: to-read
tier: B
tier_why: "Benchmark confirming 'execution, not perception, is the bottleneck'"
idea: agent-benchmarks
added: 2026-12-12
reviewed: 2026-12-12
cover: figs/fig1-overview.webp
related:
  - id: robodojo
    note: "17 of the 24 tasks are inherited from RoboDojo (same ARX X5 dual-arm, Isaac Sim); Table 6 compares against the official RoboDojo-Sim leaderboard"
  - id: unexpected-robot-policy
    note: "Also puts GPT-6 Astra on RoboDojo as the whole policy; its leaderboard entry is the 35.9 / 28.8 reference line the H5 executors stay below"
  - id: x-harness
    note: "Same question from the other side: X-Harness ablates harness design by hand over 470K rollouts; e²RUA lets an agent revise the harness and measures what each round buys"
  - id: robota-rsi
    note: "Closest idea: coding agents evolve one shared robot harness and consolidate tool chains into skills like carry(); e²RUA's H5 lands on the same object-level pick/place skills"
  - id: embodied-turing-machines
    note: "Also has frontier coding agents write the robot harness offline with explicit measured state; e²RUA's H1 'measured-state card' and H5 holding/empty feedback point the same way"
  - id: democratizing-rua
    note: "uni-robot-agent: a hand-built harness for weaker/open models on RoboDojo; e²RUA shows the harness can be revised automatically for DeepSeek/MiniMax executors"
  - id: ora
    note: "Zero-shot DeepSeek-V4.1-Flash robot-use harness; e²RUA's DeepSeek row (16.1 progress with H5, 1.4 on the leaderboard) is the same model under a different harness"
  - id: hexashell
    note: "Thin task-agnostic harness for GPT-6-Astra; e²RUA's starting harness H0 is similarly low-level (reach / fine / gripper / hold plus geometry tools)"
  - id: fewer-tokens
    note: "PyRUA-Lean (PKU DAGroup, a different PKU group): batching motion into code cells; e²RUA's H3 'action batching' and H5 skills cut requests per episode from 61 to 33"
  - id: cap-x
    note: "Benchmark for code-writing agents that also finds removing high-level macros hurts; e²RUA's H5 gain comes from adding exactly such macros"
  - id: harness-vla
    note: "Structured-primitive harness over a frozen VLA; e²RUA's executors drive motion directly, with no VLA underneath"
  - id: roboagentlab
    note: "Survey/taxonomy of robot-use agents and harnesses; e²RUA is an evaluation + harness self-improvement entry"
---

## Summary

**Problem.** VLM robot agents are usually evaluated two ways that don't meet: VQA-style capability tests on static images, or end-to-end success. Neither says *why* an agent that understands the task still fails it.

**Core idea.** Ask and act **from the same reset**. Before execution, the model answers task-aligned probes about the scene; during execution, process probes branch off at checkpoints ("which stages are done?", "what's next?"). Capability and outcome are then paired per episode.

| Piece | What it is |
|---|---|
| Tasks | 24 dual-arm ARX X5 tasks in Isaac Sim: 17 from [[robodojo]] + 7 new (ordering, timed holds, state-dependent goals) |
| Conditions | ID 120, Visual 72, Semantic 72, Behavioral 63, Failure recovery (REC) 64 → **391 cases per model** |
| Probes | Basic perception, 3D geometry, 2D pointing, task understanding, planning, grasp/place region; process: stage done, next step |
| Score | Per condition $S_c = 0.7P_c + 0.3Q_c$ ($P$ = task progress, $Q$ = probe accuracy) |
| Models | GPT-6.1 Sol, GPT-6 Luna (xhigh), DeepSeek-V4.1 Flash, GLM-5.3 Flash, MiniMax-M3.1 Flash: **1,955 episodes** |

**Second half ("Evolving").** GPT-6 Astra (max effort) acts as an **agentic evaluator**: it reads profiles and episodes, rewrites the shared harness, and validates each version, without ever acting inside a scored episode. Three fixed executors are re-run after each round.

From Shanghang Zhang's lab (PKU State Key Lab of Multimedia Information Processing) with UESTC, CMU, Beihang and the Beijing Innovation Center of Humanoid Robotics. Not the PyRUA / DAGroup team.

![Paper Fig. 1: (a) probes and execution from one reset; (b) Doctor → Engineer → Tester revise the harness; (c) probe accuracy vs task progress; (d) shared harness revisions H0–H5](figs/fig1-overview.webp)

## Method

### Benchmark protocol

![Paper Fig. 2: initial-state probes run in a separate conversation; process probes branch off at checkpoints t₁, t₂ and never enter the controller's context](figs/fig2-protocol.webp)

- **Starting harness H0** (identical for all models): four motion commands (`reach`, bounded `fine`, gripper, hold), geometry tools (projection, back-projection, ray–plane, triangulation from model-picked pixels), reachability queries and pose previews.
- **Budgets**: requests, planning, wall-clock time and native control steps. Hitting any ends the episode.
- **REC**: the model watches a replayed failed trajectory, then takes over at a fixed state, with no failure label.
- **Progress** uses RoboDojo's native stage scores (partial capped at 90; success = 100).
- **Overall** = 0.7 × mean progress over 5 conditions + 0.3 × mean probe score over 4 conditions (Eq. 1).

### Agentic evaluator

![Paper Fig. 3: Doctor diagnoses from frames, sim state and executor queries; Engineer edits prompt, tools, memory, hooks; Tester runs a static guard, offline check and smoke episode](figs/fig3-evaluator.webp)

- **Refinement panel**: 10 RoboDojo tasks × 10 fixed layouts = 100 cases, no probes.
- **One shared harness per round** for GPT-6.1 Sol, DeepSeek and MiniMax. Executors, budgets and scoring stay fixed.
- **Archive**: every version is kept with its diagnosis; a regressed version is not built on.
- **Transfer panel**: 5 tasks never seen in refinement (25 cases per executor).

## Key Results

### Leaderboard (Paper Table 3)

| Model | Overall | VQA | ID P | ID SR | REC P |
|---|---|---|---|---|---|
| GPT-6.1 Sol | **45.6** | **71.4** | **34.5** | **23.3** | **31.8** |
| DeepSeek-V4.1 Flash | 34.4 | 65.9 | 19.9 | 11.7 | 20.0 |
| MiniMax-M3.1 Flash | 28.8 | 56.4 | 16.9 | 9.2 | 15.0 |
| GLM-5.3 Flash | 28.3 | 59.1 | 14.5 | 9.2 | 13.9 |
| GPT-6 Luna | 24.8 | 58.5 | 8.9 | 5.0 | 15.6 |

### Harness revisions (Paper Table 5, progress P / successes of 100)

| Version | Change | Sol | DeepSeek | MiniMax |
|---|---|---|---|---|
| H0 | benchmark harness | 8.2 / 0 | 2.3 / 0 | 1.8 / 0 |
| H1 | bounded servo, measured-state card | 18.7 / 12 | 3.3 / 0 | 3.3 / 1 |
| H2 | persistent episode memory | 22.9 / 16 | 3.4 / 1 | 5.3 / 2 |
| H3 | action batching, image zoom | 23.3 / 15 | 7.6 / 4 | 4.6 / 2 |
| H4 | finger projections, pick-and-lift | 7.5 / 6 | 3.7 / 1 | 1.6 / 0 |
| **H5** (from H3) | object-level scan/pick/place/press skills + holding/empty feedback | **27.1 / 19** | **16.1 / 11** | **15.7 / 11** |

On the 5 held-out tasks, H0 → H5 progress: Sol 34.4 → 46.4, DeepSeek 19.2 → 32.0, MiniMax 18.6 → 24.0.

{{viz: viz/results.html height=560 caption="Three views: probe accuracy vs task progress per model and probe; H0→H5 harness curves (refinement and held-out); and the Table 6 comparison with VLAs/WAMs"}}

## What the benchmark finds

**1. Correct answers, failed episodes.** 56 of 600 ID model–case pairs answered *every* basic-perception, understanding and planning probe correctly. None of the 56 succeeded: 34 made zero progress and 22 partial. GPT-6.1 Sol contributes 40 of them. Most end at a budget (35) or with the model stopping (19).

**2. Pointing ≠ grasp-usable 3D.** 2D pointing scores 85.1–91.9, but only 38.7–52.4% of 3D object-centre estimates are within 2 cm. Even when a model points *on* the object, its 3D centre is within 2 cm in only 37–52% of pairs. Over half of Sol's misses fall in 2–5 cm, where grasps rarely lift.

**3. Which probes track progress.** Within a task (removing difficulty), correlation with progress: planning ρ = 0.42, basic perception 0.32, understanding 0.17, spatial probes ≈ 0.

**4. Shifts hurt judgment, not progress.** Under visual shift, Sol loses 16.5 points in planning while its progress moves −0.8. Across all five models, progress moves at most 1.5 points. The authors' reading: progress is already bounded by execution, so weaker judgment costs little extra.

**5. The evaluator's diagnosis agrees.** Over 100 H0 Sol episodes, 82 had a root cause in the executor's own capability. The top causes were spatial grounding (49), motion planning (47) and placement (40). Task understanding was rated highest. 32% of grasps lifted nothing, while the executor acted as if holding.

### Against other policies (Paper Table 6, ten refinement tasks)

| System | P | SR |
|---|---|---|
| GPT-6 Astra (leaderboard) | 35.9 | 28.8 |
| GPT-6.1 Sol + H5 | 27.1 | 19.0 |
| OpenWAM-α | 21.6 | 15.4 |
| DeepSeek + H5 / MiniMax + H5 | 16.1 / 15.7 | 11.0 / 11.0 |
| X-VLA · π0.5 | 15.2 · 13.2 | 9.8 · 7.7 |
| GPT-6.1 Sol + H0 | 8.2 | 0 |
| π0 · GR00T N1.7 · OpenVLA-OFT | 6.3 · 1.7 · 0.2 | 3.2 · 0.3 · 0 |
| DeepSeek-V4.1 Flash (leaderboard) | 1.4 | 0 |

## Limitations (per the authors)

The paper has no limitations section; the conclusion only restates the findings. Scope limits visible in the setup:

- Simulation only (Isaac Sim, one ARX X5 dual-arm robot); no real-robot runs.
- One fixed reasoning effort per model and one episode per case.
- The evaluator is a single frontier model (GPT-6 Astra, max effort), and one of five rounds regressed (H4).

## Claude's Take

> [!claude] The benchmark's real finding is "execution is the bottleneck", and the numbers back it
> Five separate analyses point the same way: perfect-probe pairs with 0 successes, 2D-vs-3D gap, near-zero ρ for spatial probes, progress immune to shifts, and the evaluator's root-cause counts. That's stronger than one leaderboard. The pairing of probes and episodes from one reset is the design choice that makes these analyses possible.

> [!claude] H5 is "add pick and place skills", rediscovered
> The jump from H3 (23.3) to H5 (27.1 for Sol, but 7.6 → 16.1 for DeepSeek and 4.6 → 15.7 for MiniMax) comes from object-level skills that report holding/empty. That's the same move as [[robota-rsi]]'s `carry()` and the opposite of [[cap-x]]'s "no macros" stress test. The weaker executors gain most from it, which fits [[pyrua-coder]]'s "weaker models need stronger harnesses". So the "evolving" result mostly measures how much a good skill layer is worth, not general self-improvement.

> [!claude] Read Table 6 carefully
> GPT-6 Astra's 35.9 is a leaderboard entry under its own harness; the e²RUA rows are the authors' runs. Note also that the evaluator that wrote H5 *is* GPT-6 Astra, and H5 executors still don't reach Astra acting alone. The DeepSeek leaderboard row (1.4) vs DeepSeek + H5 (16.1) is the cleanest evidence in the paper that harness, not model, sets the floor.

> [!claude] The refinement panel is small, and its evaluation is in-sample
> 100 fixed cases, reused every round, chosen by the same agent that sees their failures. The held-out panel (25 cases per executor) is the only clean test, and the gains there (+5.4 to +12.8 progress) are smaller than on the panel (+13.8 to +18.9).

> [!question] Overall-score weighting
> Overall mixes 0.7 × progress over five conditions with 0.3 × probes over four. Since progress is low for everyone, the probe term carries much of the ranking spread (Sol 45.6 vs Luna 24.8). It is unclear how stable the ranking is under other weights; the paper does not report a sensitivity check.

## Discussion Log

## My Notes

## Related Work to Read

- [[robodojo]]: the task source and leaderboard.
- [[robota-rsi]]: harness self-improvement with skill consolidation.
- [[x-harness]]: hand-run ablation of harness design.

## TODO

- [ ] Look at the 7 new tasks and the REC takeover protocol in the supplement (§S2).
- [ ] Compare H5's skill interface with [[robota-rsi]]'s consolidated skills.
