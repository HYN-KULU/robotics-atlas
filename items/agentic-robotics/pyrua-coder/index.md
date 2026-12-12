---
type: paper
title: "PyRUA-Coder 1.0: Towards a Real-Time Open-World Robot-Use Agent"
short: PyRUA-Coder
authors: [Ruiyang Si, Guodong Lv, Jiayu Huang, Haoqing Wang, Xiaoyi Zhang, Kewei Zhang, Feixiang Ruan, Yintianrun Zhang, Yufan Deng, Yichen Liu, Xu Huang, Ye Huang, Yihao Zhang, Hao Chen, Shukai Gong, Duomin Wang, Haiwen Feng, Xiuyu Li, Zhen Dong, Daquan Zhou]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2612.17172
website: https://dagroup-pku.github.io/PyRUA-Lean/coder/
code: https://github.com/DAGroup-PKU/PyRUA-Lean/tree/Coder
categories: [agentic-robotics, code-as-representation, reinforcement-learning]
keywords: [robot-use agent, code as policies, token efficiency, GRPO, supervised fine-tuning, sim-to-real, zero-shot transfer, cross-embodiment, real-time control, speculative decoding]
tldr: "Post-trains Qwen3.8-27B to act by writing short Python cells against a 12-function Robot API, with line-level comments (\"Residual Contextual Reasoning\") instead of a chain of thought: SFT on 2,048 GPT-6 Astra trajectories, then binary-reward GRPO in LIBERO + RoboDojo. It beats a re-run PEAR on all five sim benchmarks with 18–45× fewer tokens (LIBERO 88.5 vs 75.5, RoboTwin 2.0 zero-shot 57.1 vs 12.2), runs at ~0.9 s/turn on one RTX 4090, and transfers zero-shot to a real dual-arm Franka (7/10 and 8/10 on two repeated tasks)."
status: to-read
tier: B
tier_why: "Fast-RUA's recipe with line comments instead of CoT; useful as an open, fast checkpoint, not a new idea"
idea: open-rua
added: 2026-12-12
reviewed: 2026-12-12
cover: figs/fig1-overview.webp
related:
  - id: fewer-tokens
    note: "Same group's predecessor (PyRUA-Lean). PyRUA-Coder takes its interactive-Python harness to five platforms under one prompt and swaps the frozen cloud model (GPT-6 Astra) for a trained open 27B model"
  - id: pear
    note: "Main baseline: same base model (Qwen3.8-27B) and sim RL, but EEF as Action after ~3k tokens of prose per pose. Re-run here under one protocol on all five benchmarks; PyRUA-Coder wins everywhere with 18–45× fewer tokens"
  - id: fast-rua
    note: "Concurrent near-identical recipe from a different group (RobotEra): Qwen3.8-27B, concise GPT-6 Astra SFT, binary GRPO on LIBERO, <1 s/turn. Not cited. Same 20.0% base on RoboLab-120; 61.2% here vs 50.8% there (different harnesses)"
  - id: hexashell
    note: "Closest harness design (one Python cell per turn, SAM 3 + geometry calls, a per-setting adapter ≈ Embodiment Card) but driven by frontier GPT-6-Astra; it scores higher on LIBERO-PRO, RoboDojo and RoboTwin under its own protocols"
  - id: captain
    note: "Cited: another open code-emitting agent post-trained with SFT + RL (Qwen3.5-4B, simulator-state critic, one simulator); PyRUA-Coder trains critic-free in two simulators"
  - id: democratizing-rua
    note: "Cited as uni-robot-agent: an untrained open model in a richer harness (Qwen3.8-Flash-Next 25.0% SR on RoboDojo). PyRUA-Coder trains the model instead"
  - id: flashrobo
    note: "Its serving recipe gives the 0.15 s/turn cloud number on 2× B300; FlashRobo itself speeds up PEAR (3.8 s/turn on GB300 is the comparison)"
  - id: unexpected-robot-policy
    note: "Source of the GPT-6 Astra RoboDojo leaderboard figure (22.48%, medium effort) that the paper shows next to its 34.1% while saying the two are not comparable"
  - id: agenticroborl
    note: "Cited: post-trains planners that mainly call a frozen VLA; PyRUA-Coder has no VLA underneath"
  - id: ora
    note: "Cited: zero-shot tool-calling harness for an open-weight model, no training"
  - id: cap-x
    note: "Cited among code-writing robot agents; CaP-X shows that removing human-written macros hurts code agents badly, and PyRUA-Coder's API has no scripted skills"
  - id: aspire
    note: Cited among code-writing robot agents (frontier coding agent with a skill library)
  - id: openrua
    note: Cited as the terminal-command variant of a robot-use agent
  - id: harness-vla
    note: Cited as a structured-primitive harness over a frozen VLA
  - id: x-harness
    note: "Large ablation of harness design over frozen VLAs. Its question (how much the harness should do) is what Table 2 here answers for perception: weaker models need stronger harnesses"
  - id: insync
    note: "Also RL-trains an open VLM in a robot-agent loop, but only the planner over a frozen System 1; reports a vague-instruction RoboLab-120 variant, not comparable"
  - id: robotuse
    note: "Language-planning harness with a subagent for targets and poses on images; the opposite end from PyRUA-Coder's code-only actions"
  - id: robotwin-2
    note: "Zero-shot benchmark (unseen robot and engine): 57.1% vs 12.2% PEAR and ≤15.0% for copied VLA/WAM numbers"
  - id: robolab
    note: "Zero-shot benchmark: 20.0 → 52.5 → 61.2% across base, SFT and RL"
  - id: robodojo
    note: "Training simulator (21 of 54 tasks in RL) and in-domain benchmark: 34.1%"
  - id: libero-pro
    note: "In-domain robustness benchmark: 80.6% vs 62.4% for PEAR re-run"
---

## Summary

**Problem.** Robot-use agents that reason in prose before every end-effector pose ([[pear]]) generalize but are slow: about 3,000 tokens per pose, and roughly two-thirds of PEAR episodes on RoboDojo and RoboTwin run out of a 256k-token budget. Frontier APIs are no faster (GPT-6 Astra: 22.3 s per turn).

**Core idea.** Act in **code**, not in single poses. A Python cell already holds the geometry, ordering and checks that prose reasoning spells out, so the model only needs to write what code *doesn't* say. The authors call those line-level comments **Residual Contextual Reasoning (RCR)**.

**What they build** (DAGroup, Peking University, with NVIDIA and Magenta Labs co-authors):

| Piece | What it is |
|---|---|
| Unified harness | One prompt + 12-function Robot API for 4 simulators and a real robot; per-robot details in an **Embodiment Card** |
| Model | Qwen3.8-27B, vision encoder frozen |
| Stage 1 | **Residual Context Distillation**: SFT on 2,048 GPT-6 Astra successes (LIBERO + RoboDojo), thinking off |
| Stage 2 | **Multi-sim RL**: GRPO + Score Centering, binary reward, hidden success check |
| Serving | Distilled MTP draft head, FP8 weights, ~0.9 s/turn on one RTX 4090 48 GB |

Total training: about 12,000 H100-equivalent GPU-hours.

{{video: https://www.youtube.com/watch?v=IVgOboEb9XI caption="Project video"}}

![Paper Fig. 1: tokens and latency vs PEAR, in-domain and zero-shot success, and the seven real-robot task families](figs/fig1-overview.webp)
*Paper Fig. 1*

## Method

![Paper Fig. 2: three ways to act (EEF as Action, Code as Action, Code + RCR), the unified harness, the two training stages and the serving stack](figs/fig2-method.webp)
*Paper Fig. 2*

### Three ways to act

| | Per call | Reasoning |
|---|---|---|
| (a) EEF as Action, e.g. [[pear]] | 1 end-effector target | Chain of thought before every target |
| (b) Code as Action, e.g. PyRUA-Lean ([[fewer-tokens]]) | N actions in a cell | Still a standalone chain of thought |
| (c) **Code + RCR (this paper)** | N actions in a cell | Only line-level annotations inside the code |

A cell holding a single `robo.move_to` is exactly one EEF step, so code **subsumes** EEF as Action.

### The Robot API (12 functions, no scripted skills, no VLA)

| Group | Calls |
|---|---|
| Observe | `robo.task`, `robo.state`, `robo.image`, `robo.show`, `robo.camera_meta` |
| Perceive | `robo.locate`, `robo.segment` (SAM 3), `robo.back_project` (metric depth) |
| Act | `robo.move_to`, `robo.set_gripper`, `robo.home`, `finish("success")`, `finish("failure")` |

Actions return results the next line can test (`m.reached`, `g.holding`). Arm names, base poses, gripper bounds, cameras and step budgets live in the Embodiment Card, which is the only thing swapped per robot.

### How much code actually chunks (Table 1)

| Motion commands per cell | =0 | =1 | >1 | Mean |
|---|---|---|---|---|
| LIBERO | 19.8% | 52.6% | 27.6% | 1.14 |
| RoboDojo | 18.7% | 36.6% | 44.7% | 2.56 |
| RoboTwin 2.0 | 20.6% | 56.3% | 23.0% | 1.14 |
| **Average (5 benchmarks)** | 20.4% | 49.3% | 30.3% | **1.43** |

Half the cells are still single steps. RoboDojo's high mean comes partly from loops that repeat a command to let time pass (a conveyor, an opponent's move).

### Training

- **Residual Context Distillation.** The teacher writes cells under guidance that sits only in its own context; the student learns from the cells without that guidance, so it produces RCR on its own.
- **Multi-sim RL.** All 40 LIBERO tasks plus the 21 RoboDojo tasks with 5–85% SFT success (no signal from near-zero tasks, little from saturated ones).
- **Stopping is part of the task.** The simulator never ends an episode on success. Reward = 1 only if the policy calls `finish("success")` while the check holds; false claims, give-ups and timeouts get 0.
- 390 optimizer steps; training reward 0.53 → 0.75. Correct `finish("success")` calls rise from 66.2% (SFT) to 74.0% (RL), averaged over five benchmarks.

## Key Results

| Benchmark | Setting | PEAR (re-run) | **PyRUA-Coder** | Tokens/episode (vs PEAR) |
|---|---|---|---|---|
| LIBERO | in-domain | 75.5 | **88.5** | 1.7k vs 48k (29.2×) |
| LIBERO-PRO | in-domain | 62.4 | **80.6** | 1.8k vs 55k (30.3×) |
| RoboDojo (54 tasks) | in-domain | 2.6 | **34.1** | 8.8k vs 160k (18.1×) |
| RoboTwin 2.0 | unseen robot + engine | 12.2 | **57.1** | 3.9k vs 176k (44.9×) |
| RoboLab-120 | unseen benchmark | 33.3 | **61.2** | 7.2k vs 142k (19.7×) |

*Paper Fig. 5. PEAR's own paper reports 74.4% LIBERO, 3.9% RoboDojo and 37.3% RoboLab-120.*

{{viz: viz/results.html height=500 caption="PEAR comparison, Base → SFT → RL, RoboTwin zero-shot vs VLAs/WAMs, RCR ablation, perception ablation and latency (redrawn by Claude from the paper; hoverable, with table views)"}}

**Against GPT-6 Astra.** Driving the end effector directly at max effort (PEAR's protocol), Astra gets 77.5% on LIBERO and 73.1% on LIBERO-PRO, so the student beats its teacher's EEF numbers. But in PyRUA-Coder's own code harness at max effort, Astra reaches **79.1%** on LIBERO-PRO (1.5 points below the student) and **53.0%** on RoboDojo (18.9 points above it).

**Real robot** (dual-arm Franka FR3, Robotiq 2F-85, ZED-M + 2× D405; zero-shot, only the Embodiment Card swapped):

| Repeated task (Table 7) | Success | Mean time (successes) | Failures |
|---|---|---|---|
| Goal-image stacking | 7/10 | 99.6 s | 2 stopped by operator, 1 connection error |
| Clutter search | 8/10 | 108.8 s | 1 wrong toy (only false success claim), 1 self-collision stop |

Seven task families also run as continuous demos (Table 6 mean times: 57.0 s for Chemistry to 368.3 s for Toy Sorting).

![Paper Fig. 9: keyframes from seven real-world task families on the unseen dual-arm Franka](figs/fig9-real-world.webp)
*Paper Fig. 9*

{{video: https://dagroup-pku.github.io/PyRUA-Lean/coder/assets/teaser/clips/toy-search_20x.mp4 caption="Clutter search on the real dual-arm Franka (project page, 20× speed)"}}

## What matters: RCR and perception

**RCR matters off-distribution, not in-domain** (Table 4, SFT checkpoints only):

| | In-domain (3 benchmarks) | RoboTwin 2.0 | RoboLab-120 |
|---|---|---|---|
| Success, w/o → w/ RCR | within ±1 point | 42.0 → **48.6** | 40.4 → **52.5** |
| Repetition-loop rate | — | 12.7% → **0.4%** | 35.8% → **3.3%** |
| Correct `finish("success")` | — | 43.0% → **56.1%** | 54.6% → **69.9%** |

The price: RCR replies are 52–85% longer, so episodes use 13–66% more tokens (still far below PEAR).

**Weaker models need stronger harnesses** (Table 2, LIBERO-PRO, full → raw RGB):

| Model | Full | −SAM3 | −Depth | −Calib |
|---|---|---|---|---|
| Qwen3.8-27B base (xhigh) | 28.8 | 22.5 | 12.5 | **0.0** |
| GPT-6 Astra (high) | 69.3 | 66.0 | 67.1 | 36.9 |
| GPT-6.2 Astra (high) | 81.8 | 85.8 | 81.4 | **77.6** |

So the 27B policy keeps all three perception layers; it depends on segmentation, metric depth and calibration.

### Where it sits among the library's robot-use agents

{{viz: viz/library.html height=430 caption="Robot-use agents in the library on LIBERO-PRO, RoboDojo, RoboTwin 2.0 and RoboLab-120. Unmarked bars are from this paper under one protocol; † bars are other papers' self-reported numbers (compiled by Claude)"}}

## Limitations (per the authors)

- Compact 27B model, a modest SFT corpus, and RL in only two simulators.
- Still clearly behind frontier proprietary models on complex bimanual tasks.
- Depends on how clearly the prompt specifies the task.
- The 1:1 LIBERO/RoboDojo data mix was not studied.
- Relies heavily on perception modules (SAM 3, depth, calibration), which were not stress-tested.

## Claude's Take

> [!claude] The real contribution is the open, local, fast package, not "beats its teacher"
> Beating GPT-6 Astra holds only against Astra acting as an EEF policy under PEAR's protocol. Put Astra in this paper's own code harness at max effort and it gets 79.1% on LIBERO-PRO (vs 80.6) and **53.0% on RoboDojo (vs 34.1)**. The fair headline: a 27B open model nearly matches its teacher on single-arm tasks, at ~0.9 s/turn on one consumer GPU, and stays well behind it on bimanual RoboDojo.

> [!claude] RCR's evidence is narrow but clean
> The ablation is well controlled (same 2,048 trajectories, comments stripped or kept), and the mechanism is plausible: comments break repetition loops (35.8% → 3.3% on RoboLab) and improve stop decisions. But it rests on two unseen benchmarks and SFT checkpoints only; there is no RL run without RCR, so we don't know if RL would close the gap.

> [!claude] Training rewards stopping; evaluation doesn't
> RL only pays when the agent calls `finish("success")` on a solved scene, but the sim evaluation (PEAR's protocol) counts success if the check holds **at any step**. Correct success calls are 74.0% on average after RL, so a stricter "must stop correctly" metric, closer to a real robot, would likely be lower than the sim numbers in the table. The protocol is at least the same for PEAR and PyRUA-Coder.

> [!claude] [[fast-rua]] is the comparison the paper is missing
> Same base model, same idea (concise GPT-6 Astra SFT, then binary GRPO), same sub-second claim, posted earlier in December by RobotEra, and not cited. Both report a 20.0% base model on RoboLab-120; PyRUA-Coder ends at 61.2% vs Fast-RUA's 50.8%. The harnesses differ, and PyRUA-Coder also adds RoboDojo RL and RCR, so the 10 points can't be pinned to any one choice.

> [!claude] The RoboTwin "3.8× better than WAMs" mixes protocols
> The VLA/WAM rows are copied from Open-HumanWAM (50 episodes per task); PEAR and PyRUA-Coder use this paper's 245-episode protocol, and PEAR's protocol was ported to RoboTwin by these authors. The gap (57.1 vs ≤15.0) is too large to be a protocol artifact, but the exact ratio is soft. Frontier-model harnesses like [[hexashell]] report 82.2% on RoboTwin 2.0 without skills.

> [!claude] Real-robot evidence is thin
> Two tasks × 10 trials, plus single uncut demos for seven families. Operator stops count as failures (good), and only one false success claim appears in 20 trials. There is no real-robot baseline (PEAR, base model, or Astra).

> [!question] What did the teacher's private guidance say?
> RCR is distilled from GPT-6 Astra cells written "under guidance that appears only in its own context". The paper doesn't give that guidance in the text I read, and it determines what the comments look like. Check the repo's Coder branch.

## Discussion Log

- **2026-12-12**: Initial write-up.

## My Notes

## Related Work to Read

- PyRUA-Dex (arXiv 2611.33144): frontier cloud agents for dexterous policies, same family (not in the library)
- PyRUA-REAL (arXiv 2611.06768): real-world self-improvement with frontier agents, same family
- PyRUA-DataFarm (arXiv 2611.05320): a coding agent rebuilds a task in simulation from one calibration episode
- Open-HumanWAM: source of the RoboTwin 2.0 VLA/WAM numbers
- Score Centering (Marek & Ryabinin): the off-policy correction used in RL

## TODO

- [ ] Read the RCR teacher guidance and a few example cells in the Coder branch of the repo
- [ ] Check whether Fast-RUA and PyRUA-Coder release checkpoints that could be run in the same harness
