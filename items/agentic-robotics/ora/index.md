---
type: blog
title: "ORA: Open Robot-Use Agents"
short: ORA
authors: [Yuanbo Yang, Siyi Chen, Jun Gao, Hao Zhang]
source: Hao AI Lab blog (UCSD)
url: https://haoailab.com/blogs/ora/
date: 2026-10-15
categories: [agentic-robotics]
keywords: [robot-use agent, harness, open-weight models, ReAct, context management, tool use, LIBERO-Pro, RoboTwin, RoboDojo, prompt caching]
tldr: A ReAct-style robot-use harness (seven-layer prompt bundle, 20 perception/measurement/motion tools, four-layer context management) that runs the open-weight DeepSeek-V4.1-Flash zero-shot, with no VLA, robot training or task memory. It reaches 69.2% on RoboTwin C2R (above RPent with GPT-5.5 / Opus-4.7) and 81.4% on LIBERO-Pro (RPent + GPT-6 Astra 92.6%) at about $0.30–0.35 API-equivalent per solved case. It is slow (median 14–25 min per episode) and solves only 18/126 rounds in a first RoboDojo scan.
status: to-read
tier: B
tier_why: "Another ReAct harness, notable only for running an open DeepSeek model zero-shot"
idea: harness-design
added: 2026-12-09
reviewed:
cover: figs/cover.webp
related:
  - id: democratizing-rua
    note: Concurrent open-model RUA harness that cites ORA. Both run DeepSeek-V4.1-Flash; uni-robot-agent reports RoboDojo (Score 27.11 / SR 21.39% for DeepSeek), while ORA only has a first scan there (18/126 rounds)
  - id: hexashell
    note: Same family (harness + frontier or open VLM, no VLA) and overlapping benchmarks. On the same six LIBERO-Pro suites, ORA (DeepSeek, no task knowledge) reports 89.2% vs HexaShell's 83.3% without skills and 98.0% with skills (GPT-6-Astra)
  - id: fast-rua
    note: Fast-RUA cites ORA among RUA harnesses. ORA's stated next step, distilling verified episodes into a smaller on-robot model, is what Fast-RUA does (with GPT-6 Astra traces)
  - id: aspire
    note: ORA compares against ASPIRE (Opus 4.6) on six LIBERO-Pro suites, 89.2% vs 71.7%, and credits it as inspiration for its tools; ASPIRE writes programs, ORA acts turn by turn
  - id: robotuse
    note: Both put a lot of design into context management; RobotUse splits it with subagents, ORA folds completed rounds into checkpoints and keeps exact references
  - id: pear
    note: Both drive robots with an open-weight model turn by turn; PEAR trains the model with RL and no tools, ORA keeps the model frozen and adds tools
---

## Summary

### The argument

The Hao AI Lab at UCSD argues that robot-use agents need **open-weight** models.

- Research needs a self-served model to collect large amounts of reproducible data.
- Deployed robots need something small enough to run locally.

### The harness

**ORA** borrows the structure of coding agents (Claude Code, Pi).

- Each turn the model reads its input, thinks and makes **one tool call**.
- Every world-changing call stands alone; its observation becomes the next turn's input.
- The model is **DeepSeek-V4.1-Flash**, run "fully zero-shot: no VLA, no robot training and no task-specific memory".

No paper is linked. Code is at [github.com/hao-ai-lab/ORA](https://github.com/hao-ai-lab/ORA); the post itself is the reference.

### Headline results

Official success checks, one attempt per case, RPent's case lists.

| Benchmark | ORA (DeepSeek-V4.1-Flash) | Comparison |
|---|---|---|
| RoboTwin C2R | **69.2%** (173/250) | RPent + GPT-5.5 62.4%; RPent + Opus-4.7 58.4%; best VLA (LingBot-VLA) 50.4% |
| LIBERO-Pro | **81.4%** (651/800) | RPent + GPT-6 Astra 92.6%; RPent + Opus-4.7 82.4%; π_RLinf 50.0%; π0.5 11.0% |
| Standard LIBERO | 83.5% | LIBERO-trained VLAs ~94–97% |
| RoboDojo | 18/126 rounds | First scan, earlier harness version ("not an evaluation") |

On a real robot, two household tasks (open a drawer, put a candy bar in a box) were completed with an operator approving each motion. No success rates are given.

{{video: https://github.com/hao-ai-lab/hao-ai-lab.github.io/releases/download/website-demo-media-v2/ora--img--videos--ora-teaser.mp4 caption="ORA blog: DeepSeek-V4.1-Flash operating robots through ORA, zero-shot"}}

## Key Points

{{viz: viz/harness.html height=560 caption="ORA's prompt bundle, tool groups and context layers (drawn by Claude from the post, clickable)"}}

### Where it sits (Table 1 of the post)

| Family | Decides | Examples |
|---|---|---|
| VLAs / WAMs | Every control step | — |
| Planner + learned policy | Per subtask | RPent |
| Code-as-policy | Once or a few times per task | CaP-Agent0, ASPIRE, RATs |
| **ReAct robot-use agents** | Once per tool call | Guava, OpenRUA, Agent as Policy, Robo-Harness K1, ORA |

The post's stated trade-off:

- Code-as-policy is cheap but runs open-loop between revisions.
- ReAct agents see every result, but at today's latencies and prices they are slower and costlier.

### Prompt bundle: seven layers

System policy, evidence rules, benchmark boundary, robot card, task contract, tool schemas, round facts.

- Every derived number goes through a `compute` tool, not the model's own arithmetic.
- Evidence rules separate *direct / inferred / candidate / executed / verified*.
- "An identical call against an unchanged premise is not a recovery."
- The **completion contract** restates the official success test in plain words, next to the benchmark's unchanged instruction.

### 20 tools

| Group | Tools |
|---|---|
| Look | `vision_ground`, `vision_segment` (SAM 3 masks looked up in depth), `mark_point` |
| Measure | `geometry_query`, `compute`, `grasp_plan` (Contact-GraspNet), `align_plan` |
| Act | `move_pose`, `set_gripper`, `grasp_execute` and others, with cuRobo IK and planning |
| Episode | `check_task` (official verdict), `finish_episode`, `report_issue`, `artifact_read` |

Refusals say *why*, for example:

```
straight path reachable for 75% of the way, nearest reachable orientation tilts 15°
```

### Context management: four layers

| Layer | Treatment |
|---|---|
| This turn | In full |
| Recent turns | Verbatim |
| Older images, results over 50 KB | Replaced by exact references that can be reopened |
| Completed rounds | Folded into ~1,200-token checkpoints once input passes ~150k tokens |

- In one 123-turn session, 104 of 122 later requests extended the previous one byte for byte (estimated 86% cache hits).
- Cutting observations to about half their length dropped RoboDojo success from 17 to 10 of 27 rounds.

### What the analysis suggests

The post stresses that most comparisons do not isolate one component.

| Change | Effect |
|---|---|
| Exact benchmark wording vs paraphrased LIBERO instruction | 10/10 vs 2/10 seeds |
| Completion contract (206 paired RoboTwin cases) | 64.1% vs 53.4% |
| Target centre as seen from above (two LIBERO task families) | 29 → 42 of 59 states |
| Refusals naming the nearest reachable orientation (offline replay) | 69 of 77 refused moves resolved |
| Second round vs first (148 two-round sessions) | 72 vs 63 successes |

### Cost

DeepSeek off-peak rates; they self-host, so these are API-equivalent.

| Benchmark | $ per solved case |
|---|---|
| RoboTwin | 0.35 |
| LIBERO-Pro | 0.35 |
| LIBERO | 0.30 |
| RoboDojo scan | 2.74 |

- An attempt produces ~100k output tokens.
- Uncached input is most of the cost ($157 of $227 on LIBERO-Pro).

### Failures

- RoboTwin: 31 of 50 tasks are solved in ≥4 of 5 seeds.
- RoboTwin: eight tasks solved at most once account for 36 of the 77 failures, mostly bimanual or multi-object.
- RoboDojo scan: 64 of 108 failed rounds failed in motion, where "the target was reasonable, but the motion did not achieve it".

{{viz: viz/libero-pro-six.html height=470 caption="LIBERO-Pro six-suite means across the library's agents, from the ORA post and the HexaShell paper (drawn by Claude; hoverable, with table view)"}}

## Claude's Take

> [!claude] The comparison to RPent is system vs system, and the post says so
> ORA "leads" on RoboTwin by running only randomized scenes with one attempt. The RPent agents explore clean scenes first to build task memory, and also drive a VLA.
>
> ORA's model may also call `check_task` (the official verdict); the authors have not confirmed this for the RPent agents. A mid-episode success oracle is a real advantage: [[democratizing-rua]] explicitly withholds verifier feedback.
>
> The interesting claim survives anyway: **a Flash-class open model with no robot training and no task memory is in the same range as frontier-model agents** on LIBERO-Pro and RoboTwin. RoboDojo (18/126, earlier harness) remains the hard case; [[democratizing-rua]] reports 21.39% SR there for the same DeepSeek model.

> [!claude] The completion contract is task knowledge, just written in advance
> The contract "restates the official success criteria in plain words", e.g. that RoboTwin's "move the playing card away" requires the card to end far left or right.
>
> It is written per task from the success test, so it plays the role of [[hexashell]]'s "Judging" skill section, the kind of fact HexaShell found worth the most. "No task-specific memory" is true only in a narrow sense.
>
> It also explains part of the RPent comparison: 64.1% vs 53.4% with and without the contract on paired RoboTwin cases.

> [!claude] The most honest paragraph is about the success checks
> In one solved RoboTwin episode per task, watched by eye, **7 of 46 did not do what the instruction asked** (e.g. shake tasks only check that the bottle is raised).
>
> The same caveat applies to every LIBERO-Pro / RoboTwin number in this library ([[hexashell]], [[aspire]], [[rax]]), not only ORA's. Treat 90%+ results on these benchmarks as upper bounds.

> [!claude] Speed is the elephant in the room
> Median episodes take **14–25 minutes**, with the simulator paused while the model thinks.
>
> That is the opposite end from [[fast-rua]] (<1 s per decision) and [[cleo]] (a frontier agent builds a fast policy instead of acting).
>
> ORA's stated next step, turning verified episodes into training data for a small on-robot model, is the Fast-RUA / HexaModel-27B recipe. The three approaches are converging.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## TODO

- [ ] Check the hao-ai-lab/ORA repo for whether the per-task completion contracts are released, and how many tasks they cover
