---
type: paper
title: "Robota-RSI: Toward Unified Harness Pre-Training, Consolidation, and Post-Training for Robot-Use Agents"
short: Robota-RSI
authors: [Yunze Liu, Jing Wang, Jin Cao, Haonan Ge, Wenkun He, Zhuoyang Zhang, Dantong Niu, Yunong Liu, Boyi Li, Zhen Dong, Yuke Zhu, "Linxi \"Jim\" Fan", Song Han, Han Cai]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2612.13193
website: https://robota-ai.github.io/robota-rsi/
code: https://github.com/robota-ai/robota
categories: [agentic-robotics, code-as-representation]
keywords: [robot-use agent, harness, coding agent, self-improvement, skill library, tool use, token efficiency, RoboDojo, LIBERO, real-to-sim]
tldr: Opus 5.5 coding agents evolve one shared robot harness (strategy text + executable tool library) with frozen controller weights, then consolidate recurring tool chains into checked native skills such as carry(object, target). On 34 RoboDojo configurations Opus 5.5 goes 9.1% → 38.5% (pre-trained) → 49.4% (consolidated, 45.5% cheaper on jointly solved layouts), and the same harness lifts GPT-6.2 Astra 40.0% → 65.3% and PEAR 2.1% → 24.4% without backbone-specific tuning. Per-task strategy post-training on ten RoboWild tasks reaches 0.488 mean progress vs 0.293 from scratch.
status: to-read
tier: B
tier_why: "Self-improving harness with skill consolidation; headline is a training-set number"
idea: agent-as-engineer
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: pear
    note: Same lab (Song Han; Zhuoyang Zhang on both). PEAR is a transferred backbone here, 2.1% → 24.4% on the 34-config subset; the PEAR paper reports 5.50% on full RoboDojo with its own interface
  - id: fewer-tokens
    note: Opposite direction on the same axis. PyRUA-Lean moves from tool calls to Python cells to save LLM calls; Robota consolidates programs into fat native tools, with 2.8× more decisions but 3× less output
  - id: hexashell
    note: Thin shared harness plus per-task skills on RoboDojo (69.9% / 85.0% with GPT-6-Astra, own eval); Robota instead learns the shared library itself and reports 65.3% for GPT-6.2 Astra on a 34-config subset
  - id: democratizing-rua
    note: Cited as [24]. Another unified harness across backbones; GPT-6 Astra 46.67% on all 42 RoboDojo tasks
  - id: embodied-turing-machines
    note: Cited as COAP [6]. Also a coding-agent-evolved shared library on RoboDojo, but with no model at run time (70.24% on 42 tasks); Robota keeps an LLM choosing subgoals online
  - id: aspire
    note: Cited as [3]; shared NVIDIA GEAR authors. ASPIRE distills repairs into a skill library per task family; Robota adds a shared pre-training stage and consolidation into native tools
  - id: robotuse
    note: Both refine persistent text between episodes; RobotUse edits a Markdown playbook, Robota's post-training edits a per-task strategy over a frozen library
  - id: unexpected-robot-policy
    note: The official GPT-6 Astra direct-control entry (22.48% on 42 tasks) appears in Robota's Table 1 as 25.6% on its 34-config subset
  - id: cap-x
    note: Cited as [21]; shared authors (Dantong Niu, Yuke Zhu, Jim Fan). CaP-X shows human macros matter; Robota has a coding agent write and package those macros
  - id: openrua
    note: Cited as [22]; zero-shot coding agent writing its own code each episode, vs Robota's code learned offline and reused
  - id: enpire
    note: Cited as [43]; coding agents improving robot policies via training code on real hardware, vs Robota editing harness code with weights fixed
  - id: fast-rua
    note: Same cost lever (short outputs per decision), reached by post-training weights instead of editing the harness
  - id: captain
    note: Weight-training alternative for small open robot-use agents; Robota lifts an open 27B model with harness changes only
  - id: robodojo
    note: Main benchmark; Robota drops 15 of 42 tasks after a physics review and evaluates on development layouts
  - id: libero
    note: Cross-benchmark transfer target (LIBERO-Long, unseen initial states)
---

## Summary

**Problem.** Robot-use agents keep re-deriving the same procedures (locate, check reach, grasp, verify, recover) in every task. Self-improving harnesses so far learn them per task, or learn a shared library that runs without a model.

**Core idea.** Treat the *harness* like model weights and train it in three stages, all with frozen controller weights:

| Stage | What changes | Output |
|---|---|---|
| **Pre-training** | One shared strategy + executable library, revised across 27 RoboDojo tasks | $H_{pre}$ |
| **Consolidation** | Recurring tool chains packaged as checked native skills | Robota-Harness |
| **Post-training** | A per-task copy of the strategy; library frozen | One harness per target task |

A coding agent (Opus 5.5) does every revision from execution feedback. "RSI" = recursive self-improvement.

**Headline numbers** (34 RoboDojo configurations, 340 episodes per setting):

| Backbone | Without harness | Pre-trained harness | Robota-Harness |
|---|---|---|---|
| Opus 5.5 (harness learned here) | 9.1% | 38.5% | **49.4%** |
| GPT-6.2 Astra (direct transfer) | 40.0% | 48.5% | **65.3%** |
| PEAR / Qwen3.8-27B (direct transfer) | 2.1% | 16.8% | **24.4%** |
| Kimi K3.1 Pro (direct transfer) | 5.6% | — | **25.3%** |

![Robota-RSI overview](figs/fig1-overview.webp)
*Paper Fig. 1: one Robota-Harness across RoboDojo, LIBERO, RoboWild and a real YAM robot; frozen controllers call native tools; summary numbers for each stage*

## Method

{{viz: viz/pipeline.html height=560 caption="The three harness stages (click a stage) and one carry() call stepping through the layers, with optional failure injection (drawn by Claude)"}}

![Model vs harness paradigm](figs/fig2-paradigm.webp)
*Paper Fig. 2: the model-training analogy (top) and the three harness stages with their headline numbers (bottom)*

### What a harness is

A harness is $H = (P, \mathcal{L})$:

- $P$ = **strategy**: the instructions the controller reads.
- $\mathcal{L}$ = **executable library**: tools and skills.

Episode memory resets between runs; $P$ and $\mathcal{L}$ persist.

### Stage 1: Pre-training

- Starts from $H_0$ = Opus 5.5 with PEAR's original prompt and end-effector interface.
- The reviser (Opus 5.5, max reasoning effort) compares shared-harness traces with **stronger task-specific RSI runs on matched layouts** and turns score gaps into reusable lessons.
- Guards: strategy checks reject task-specific names; targeted tests; suite-wide scores and regressions pick the next version.
- The controller here still **writes a program per decision** over the library.

### Stage 2: Consolidation

![Consolidation](figs/fig4-consolidation.webp)
*Paper Fig. 4: recurring sequences become a checked skill; microbenchmarks find the failing stage; end-to-end rollouts decide what to keep*

**Objective (Eq. 1):** minimize expected execution cost $C(H)$ subject to $SR(H) \ge SR(H_{pre})$. $C$ prices uncached input, cached input and output tokens per decision.

**A skill** is a list of (primitive $g_i$, check $v_i$, recovery $\rho_i$ up to $R_i$ times). If recovery runs out, it stops and returns the failed stage and reason.

**Native tools.** Each skill is exposed through the model API with a name, description and JSON schema. `run_program` remains as a fallback.

The library has five tool families and four composition patterns:

| Tool family | Examples | | Pattern | Example |
|---|---|---|---|---|
| Perception / geometry | `locate`, heights, grid cells | | Sequential | `carry`: locate → reach → pick → place → verify |
| Planning | `reach`, `plan_to`, dry runs | | Feasibility-guided | pick the arm whose dry runs succeed at both ends |
| Manipulation | pick, place, pour, insert | | Feedback-driven | near-miss placement → bounded re-pick |
| Verification | grip, placement, depth | | Resumable | `stand_up` pauses for a wrist-view decision, then resumes a two-arm handoff |
| Local recovery | nudge, park, re-pick | | | |

### Architecture

![Robota-Harness architecture](figs/fig6-architecture.webp)
*Paper Fig. 6: frozen controller → native tools → perception Φ and motion Ψ services → per-platform adapter Ω with profile κ*

- **Perception from RGB:** SAM 3 masks, depth from Depth Anything 3 fused with RoMa triangulation across known camera poses, robot pixels removed.
- **Planning before motion:** IK + cuRobo dry runs at object and destination; no feasible arm → `refused` before any motion.
- **Contact:** motion stops when commanded vs measured position diverge beyond a threshold.
- **New platform** = new adapter (capture, state, move, grip, plan) + profile (table height, arm bases, gripper width, calibration, depth source).

### Stage 3: Post-training

- One independent copy per target task. Only the strategy $P_i$ changes; the inherited library stays fixed.
- 30 RSI updates per task, each candidate evaluated 4×; the dev-best strategy gets 4 test runs.
- Controller and reviser: Opus 5.5, high effort.

## Key Results

{{viz: viz/results.html height=700 caption="Backbone transfer, consolidation cost breakdown, category changes, RoboWild dev vs test per task, LIBERO, and RoboDojo numbers across the library with protocols (redrawn by Claude; hoverable, with table views)"}}

### Consolidation (Opus 5.5, Table 2)

| Metric | Pre-trained | Robota-Harness |
|---|---|---|
| Successes / 340 | 131 | **168** |
| Task score | 0.485 | 0.549 |
| *On 101 jointly solved layouts:* | | |
| Controller decisions | 6.35 | 17.99 |
| Output tokens | 18,046 | 5,846 |
| Total tokens | 597K | 783K |
| Native control steps | 503.25 | 374.19 |
| Estimated model cost | $1.266 | **$0.690** |
| End-to-end time | 10.12 min | **6.81 min** |

- Output per decision: ~2,840 → ~325 tokens.
- 67 failures fixed, 30 successes lost.
- Long-Horizon 24.0% → 54.0%; Generalization (random) 37.1% → 35.7%.
- Make Kong 0/10 → 10/10 (checked two-arm handoff) and Tic Tac Toe 3/10 → 10/10 give 17 of the 37 net gains. Build Tower 2/10 → 0/10.
- vs no harness, on 28 layouts both solve: 12.65 → 5.19 min, $1.372 → $0.519.

### Transfer to other backbones and LIBERO

- PEAR, on 32 layouts both learned harnesses solve: total tokens −66.9%, control steps −30.6%.
- Kimi K3.1 Pro: 19/340 → 86/340; GPT-6.2 Astra solves 81 of Kimi's 86 successes.

| LIBERO (Table 5) | Success | Cost / episode | Median calls |
|---|---|---|---|
| Opus 5.5, no harness (LIBERO-Long, 50 eps) | 28/50 (56%) | $1.19 | 33 |
| Opus 5.5 + Robota-Harness | **40/50 (80%)** | **$0.29** | 5 |
| Qwen3.8-27B base, no harness (48 eps) | 1/48 (2%) | – | 26 |
| Qwen3.8-27B + Robota-Harness | **18/48 (38%)** | – | 5.5 |

### Post-training on RoboWild (Table 3, Appendix B)

Ten Mobile ALOHA tasks, 30 updates each:

| Initialization | Best dev progress | Final test progress | Test successes |
|---|---|---|---|
| From scratch | 0.412 | 0.293 | 1/40 |
| Pre-trained harness | 0.463 | 0.392 | 2/40 |
| **Robota-Harness** | **0.682** | **0.488** | **6/40** |

- Start points are equal (0.166 vs 0.167), so the gap comes from the inherited library.
- vs scratch: better on 7 tasks, tied on 2, worse on 1 (dev progress).
- Insert Diffuser Reeds reuses the consolidated contact-aware `advance` skill: 2/4 test successes, 0 for both alternatives.

### Real robot (Section 4.4)

Post-train a copy in a real-to-sim rebuild of a dual-arm YAM cell, deploy, send real failures back to sim.

{{video: https://robota-ai.github.io/robota-rsi/assets/kong-demo.mp4 caption="Mahjong Kong on the dual-arm YAM: reorient tiles, form a kong, draw a replacement (project page)"}}

{{video: https://robota-ai.github.io/robota-rsi/assets/logo-demo.mp4 caption="Logo Assembly on the dual-arm YAM (project page)"}}

![YAM demonstrations](figs/fig12-yam.webp)
*Paper Fig. 12: Mahjong Kong and Logo Assembly after task-specific post-training in simulation*

## What matters: protocol details

| Detail | Value |
|---|---|
| RoboDojo tasks | 27 of 42 kept after a physics review (15 dropped, e.g. bottle friction 10,000, 0.3 kg eggs) + 7 randomized variants = 34 configs |
| Episodes | 10 per configuration |
| Layouts | **Seen during development** (Opus and the PEAR reference) |
| Opus budget | USD 4 model budget per episode |
| GPT-6.2 Astra + Robota-Harness | ≤ 100 model calls, 90 min, USD 50 per episode |
| LIBERO | Tool settings tuned on dev initial states; test on 5 unseen initial states per task |
| RoboWild | Dev and test in the same authored scene |

## Limitations (per the authors)

The paper has no dedicated limitations section. What the text states:

- RoboDojo is evaluated on layouts seen during development.
- RoboWild test repeats use the same authored scene; Pack Eggs strategies succeed in development but all three fail the final tests.
- Settings differ across backbones in serving route, context window, call/time/USD caps.
- Consolidation lowers success on Generalization (random) and on Build Tower.

## Claude's Take

> [!claude] The 49.4% is a training-set number
> RoboDojo layouts were "seen during development", and pre-training explicitly compared traces on matched layouts. So 9.1% → 49.4% measures how well a harness fits 340 known layouts.
>
> The genuinely held-out evidence is smaller: LIBERO unseen initial states (56% → 80%, 50 episodes) and the backbone transfers (same layouts, but a different model).

> [!claude] Backbone transfer is the strongest result
> A harness tuned only with Opus raises GPT-6.2 Astra 40.0% → 65.3%, Kimi 5.6% → 25.3% and PEAR 2.1% → 24.4%, with no backbone-specific RSI. That says the library, not Opus-specific prompting, carries most of the gain.
>
> Note that Opus is the *weakest* raw backbone here (9.1% vs Astra's 40.0%) with PEAR's end-effector interface, which inflates its harness gain.

> [!claude] "Fewer calls" vs "fewer tokens": consolidation goes the other way from PyRUA-Lean
> [[fewer-tokens]] wins by replacing tool calls with Python cells (49% fewer LLM calls). Robota replaces programs with native tool calls and *raises* decisions 6.35 → 17.99, but cuts output 18,046 → 5,846.
>
> Both are consistent if the unit that matters is the size of the tool: Robota's tools are whole checked subgoals (`carry`), PyRUA's were thin primitives. The cost win also depends on the price ratio of cached input vs output tokens.

> [!claude] RoboWild test numbers show a selection gap
> The selected strategy is the best of 31 candidates on 4 dev runs each, then re-run 4 times. Mean progress falls 0.682 → 0.488. Hang Keychain falls 1.000 → 0.000, and Pack Eggs 1.000 → 0.766 with 0/4 successes.
>
> The ranking (Robota-Harness > pre-trained > scratch) holds on test, but 6/40 vs 1/40 successes is a small sample.

> [!claude] Don't line this up against the RoboDojo leaderboard
> 34 configs from 27 tasks, development layouts, 10 episodes each. The subset is easier: GPT-6 Astra direct control is 22.48% on all 42 tasks ([[unexpected-robot-policy]]) but 25.6% on these 34. See the "vs library" tab in the results viz.

> [!question] How strong and costly were the pre-training references?
> Pre-training compares against "stronger references from earlier task-specific RSI runs on matched layouts". The paper does not report what those runs were, their success rates, or the total cost of pre-training and consolidation (only per-episode controller budgets).

> [!question] How were the official agents re-scored on the 34 configurations?
> Table 1 lists leaderboard entries (WorldScape-R2SI 39.2%, GPT-6 Astra 25.6%) "across the same 34 configurations". It is unclear how the seven randomized variants were mapped onto leaderboard results.

> [!question] Real-robot success rates
> The YAM demos (Mahjong Kong, Logo Assembly) have no trial counts or success rates, and the number of real-to-sim iterations is not reported.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **Shared harness / library learning:** RPG ("Reconstruct, Practice, Go Real", arXiv 2610.02204), COAP ([[embodied-turing-machines]]), X-Harness ("Toward Agentic Robotics: A Large-Scale Study of Harness Design", arXiv 2611.34778).
- **Harness optimization in general:** Meta-Harness (arXiv 2603.28052), AutoHarness (arXiv 2603.03329), GEPA, Darwin Gödel Machine.
- **Cross-model reuse:** EmbodiedEvo (arXiv 2610.18867).
- **In the library:** [[aspire]], [[hexashell]], [[democratizing-rua]], [[fewer-tokens]], [[pear]].

## TODO

- [ ] Check the released code (robota-ai/robota, "coming in two weeks" as of 2026-12-09) for the skill list and pre-training cost
- [ ] Read RPG (arXiv 2610.02204), the closest shared-harness baseline the paper discusses
