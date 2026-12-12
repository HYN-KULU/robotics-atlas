---
type: paper
title: "Democratizing Robot-Use Agents: A Unified Harness with Open Models"
short: uni-robot-agent
authors: [Jiarui Yuan, Yuxin Zuo, Xiaoyu Huang, Wenbo Zhang, Kwanyoung Park, Junlin Yang, Tianxiang Zhang, Ruoqu Chen, Yutao Ouyang, Bingxiang He, Xingtai Lv, Hongjin Wu, Jiajun Liu, Jiahao Zhao, Tianwei Luo, Haozhan Li, Cheng Qian, Jiaxin Ge, Huan-ang Gao, Kaisen Yang, Jiaqi Deng, Qixin Xu, Siqiao Huang, Bowen Zhou, Mengdi Xu, Zhiyuan Liu, Pieter Abbeel, Ning Ding]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.01560
website: https://uni-robot-agent.com/
code: https://github.com/Open-RUA/uni-robot-agent
categories: [agentic-robotics]
keywords: [robot-use agent, harness, open-weight models, tool use, RoboDojo, spatial grounding, camera calibration, pipelined execution, frontier VLM, real-world evaluation]
tldr: uni-robot-agent is a modular harness (shared motion, perception, skill and episode tools; one adapter per environment; reasoning pipelined with motion) evaluated without simulator depth or verifier feedback. Out of the box, open-weight Qwen3.8-Flash-Next scores 31.39 on RoboDojo, above the RoboDojo team's published GPT-6 Astra result (28.97) and listed VLA/WAMs, at $1.09 vs $21.29 per episode for Astra in the same harness (51.90). On 19 real dual-arm tasks it scores 53.50/100 vs 47.75 for fine-tuned π0.5, and a sweep over 13 models ties robot use to general visual, grounding, geometry-coding and embodied-reasoning skills.
status: to-read
tier: B
tier_why: "Open-weight model in a modular harness ≈ Astra; one more data point for 'harness > model'"
idea: harness-design
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: fast-rua
    note: Fast-RUA cites this paper (Yuan et al., 2026) among the tool-harness designs it builds on. Here Qwen3.8-27B with the harness but no training reaches 8.06% SR on RoboDojo; Fast-RUA post-trains the same 27B model on a similar harness (but reports no full-RoboDojo number)
  - id: pear
    note: Same open-model motivation, opposite approach. PEAR trains Qwen3.8-27B with RL and no harness (5.50% on full RoboDojo); this paper uses no training and a richer harness (Qwen3.8-27B 8.06%, Qwen3.8-Flash-Next 25.00%)
  - id: hexashell
    note: Concurrent harness on the same benchmark. With GPT-6 Astra, HexaShell reports 69.9% SR (own eval, xhigh, no skills) vs 46.67% here (medium effort, 6 episodes per task). Both add task-rule knowledge for press-by-number and build-tower
  - id: robotuse
    note: Concurrent harness; RobotUse also argues for context management (subagents vs this paper's image eviction and compaction), but uses a frontier API model
  - id: agentic-robotics-behind-schedule
    note: The essay's open problems (robot data, RL environments, real-time control) are what this paper's open harness and its training-ready interaction records are meant to unlock
  - id: aspire
    note: Cited as the "task-specific skills" route this paper avoids; here the skill library adds ~1 point
---

## Summary

### The problem

The strongest robot-use agents (RUAs) run on closed frontier models, which blocks research on *training* them.

Before blaming open models, the authors argue, one needs a harness that gets the most out of them without privileged help.

### The harness

**uni-robot-agent** (Tsinghua + UC Berkeley, GitHub org Open-RUA) has five layers:

| Layer | Contents |
|---|---|
| 01 Agent | Codex / Claude Code runtimes; prompts and context policy |
| 02 Orchestration | MCP adapters; resource-aware ToolExecutor |
| 03 Tools | One shared implementation: GripperTools, SceneTools, SkillTools, EpisodeTools |
| 04 Services | Environment, actor and perception services |
| 05 Backends | RoboDojo / Libero / RoboLab adapters; SAM 3; OpenPI π0.5 |

It runs **without privileged inputs**:

- Allowed: RGB, camera calibration, proprioception, robot description, task instruction.
- Withheld: simulator depth, CAD, verifier feedback, web access.

### Headline results

| Result | Value |
|---|---|
| Qwen3.8-Flash-Next, RoboDojo | **Score 31.39 / SR 25.0%** |
| GPT-6 Astra + RoboProbe (RoboDojo team, published) | 28.97 / 22.48% |
| Best listed VLA/WAM (Xiaomi-Robotics-1) | 20.07 / 13.93% |
| GPT-6 Astra in this harness | 51.90 / 46.67% |
| Qwen, real 19-task benchmark | 53.50/100 (fine-tuned π0.5 47.75) |

A 13-model sweep finds robot use already present in GPT-5.6 Sol but absent in every Qwen before 3.8.

![uni-robot-agent overview](figs/fig1-overview.webp)
*Paper Fig. 1: harness overview (top) and the headline simulation and real-world scores (bottom)*

## Method

{{viz: viz/harness.html height=560 caption="uni-robot-agent's layers and shared tools (drawn by Claude, clickable)"}}

### Shared tools: N + M instead of N × M

Each tool is written once against an environment interface (Section 2.2).

- Adding an environment means writing an adapter and a config.
- Common request and feedback formats make logs from different environments poolable as training data.

### Pipelined execution

Background tool calls return job handles, so the model keeps reasoning while the arm moves (Section 2.3).

- Calls on the same resource run in submission order.
- `flush_queue` cancels calls that have not started when the plan changes.

### Six reliability details (Section 2.5, App. D)

| Design | What it prevents |
|---|---|
| One immutable snapshot of images, calibration and state | Reading a pixel with a newer camera pose |
| Request IDs and execution receipts | Re-sending a physical action after a lost reply |
| `move` takes pose and gripper opening together | Separate move-then-grip commands |
| Waypoints from measured poses; stop on arrival / stall / limit | Fixed step counts that stop early or waste steps |
| Pose errors + stop reasons + images after each motion | Treating "motion done" as "task done" |
| Batch image eviction, then compaction | Context overflow and broken prompt caches |

### Spatial grounding is left to the model

- Without depth, the agent picks the same feature in two calibrated views.
- A triangulation tool rejects pairs with large reprojection error.
- App. E shows Qwen writing its own ray-intersection code.

![Five logical layers](figs/fig2-architecture.webp)
*Paper Fig. 2: five layers. Agent runtimes call one shared tool implementation, which reaches simulators, robots, SAM 3 and π0.5 through services and backends*

## Key Results

{{viz: viz/results.html height=600 caption="RoboDojo by harness, the 13-model sweep, depth and skill ablations, the real-world rubric and cost / pipelining (redrawn by Claude; hoverable, with table views)"}}

### RoboDojo: same model, different harness (Table 1)

| Model | Harness | Score | SR |
|---|---|---|---|
| Qwen3.8-Flash-Next | RoboProbe | 1.90 | 0.83% |
| Qwen3.8-Flash-Next | RPent | 7.75 | 4.31% |
| Qwen3.8-Flash-Next | GAP (Hybrid, + π0.5) | 21.01 | 16.11% |
| Qwen3.8-Flash-Next | **uni-robot-agent** | **31.39** | **25.00%** |
| DeepSeek-V4.1-Flash | uni-robot-agent | 27.11 | 21.39% |
| GPT-6 Astra | RoboProbe (official) | 28.97 | 22.48% |
| GPT-6 Astra | uni-robot-agent | 51.90 | 46.67% |

Setup: 42 tasks × 3 seeds × 2 layouts (252 episodes), up to 3 h per episode. Brief rule clarifications were added to two task instructions.

### Qwen3.8 models on RoboDojo across the library

All different harnesses and protocols; for orientation only.

| Model / system | RoboDojo SR | Source |
|---|---|---|
| Qwen3.8-27B, PEAR's JSON interface, no training | 0.08% | [[pear]] |
| [[pear]] (Qwen3.8-27B + RL) | 5.50% | PEAR appendix |
| Qwen3.8-27B + uni-robot-agent (1 seed × 1 layout) | 8.06% | this paper, Fig. 7 |
| Qwen3.8-27B + [[hexashell]] | 13.1% | HexaShell README |
| HexaModel-27B (Qwen3.8-27B SFT on HexaShell traces) | 35.7% | HexaShell README |
| Qwen3.8-Flash-Next (125B) + uni-robot-agent | 25.00% | this paper, Table 1 |

### Real world (Tables 2 and 4)

Rubric points with partial credit, not success rates. Dual-arm ARX X5, 19 tasks.

| Capability (of 20) | π0.5 (fine-tuned) | Dream-1 | GPT-6 Astra | Qwen3.8-Flash-Next |
|---|---|---|---|---|
| Spatial understanding | 11.25 | 6.50 | 17.00 | 9.00 |
| Object generalization | 12.50 | 13.50 | 17.50 | 10.00 |
| Instruction following | 14.00 | 9.50 | 18.00 | 13.50 |
| Compositional generalization | 6.00 | 10.00 | 20.00 | 13.00 |
| Unseen tasks | 4.00 | 4.00 | 8.00 | 8.00 |
| **Total (of 100)** | 47.75 | 43.50 | **80.50** | 53.50 |

- The agents get D405 depth; π0.5 and Dream-1 get RGB only.
- π0.5 is fine-tuned on 10 hours of demonstrations per task.
- Nobody scores on "take bowl from microwave" or "unfold rag".

### Cost (Figs. 12–13)

| Model | Score | Tokens / episode | $ / episode | Minutes to Score 25 |
|---|---|---|---|---|
| GPT-6 Astra | 51.90 | 16.78M | 21.29 | 42.6 |
| Qwen3.8-Flash-Next | 31.39 | 37.67M | 1.09 | 95.5 |
| DeepSeek-V4.1-Flash | 27.11 | 48.76M | 0.94 | 99.2 |

Pipelining shortened five GPT-6 Astra episodes by 4.8–73.7% (one episode each).

## What enables robot use

### Generation beats size (Fig. 7)

| Model | RoboDojo SR |
|---|---|
| Qwen3.5 / 3.6 / 3.7 Flash and Plus, Qwen3.5-122B | 0% |
| GLM-5.3 Flash | 0% |
| Qwen3.8-27B | 8.06% |
| GPT-5.6 Sol | 19.17% |
| Qwen3.8-Flash-Next (125B) | 25.00% |
| GPT-6.1 Sol | 37.50% |

The Qwen Plus models are >150B parameters, yet score zero.

### Four failure modes (Fig. 8)

| Failure | Measure | Numbers |
|---|---|---|
| Visual understanding | Misreading objects or outcomes | 12.2–23.8% of trials (earlier Qwen); 0% for strong models |
| Spatial grounding | Triangulation calls rejected | GPT-6.1 Sol still 31.5% |
| Geometry code | Wrong transforms / quaternions | 47.3–81.8% (earlier Qwen) vs 8.2% Qwen3.8-Flash, 0.7% GPT-5.6 Sol |
| Embodied reasoning | Bad grasp poses not corrected | GLM 26.2% |

### General benchmarks track RoboDojo (Fig. 9)

Pearson r across six models: ERQA 0.97, MMMU-Pro 0.93, LiveCodeBench v6 0.75, ScreenSpot-Pro 0.69.

### Depth and skills barely matter (Section 5)

| Input | GPT-6 Astra | Qwen3.8-Flash-Next |
|---|---|---|
| RGB + depth + calibration | 55.83 | 35.89 |
| RGB + calibration (main setting) | 55.04 | 31.39 |
| RGB only | 31.29 | 9.13 |
| RGB + calibration, no skill library | — | 30.31 |

Astra's ablation uses 1 seed × 1 layout, so its 55.04 differs from its Table 1 score (51.90).

![General capability correlations](figs/fig9-general-capabilities.webp)
*Paper Fig. 9: RoboDojo Score vs ERQA, MMMU-Pro, ScreenSpot-Pro and LiveCodeBench v6 across six models*

## Limitations (per the authors)

- Precise manipulation and reliable long-horizon execution remain hard.
- On long-horizon tasks, Qwen and DeepSeek are below Xiaomi-Robotics-1 and OpenWAM-α.
- Embodied reasoning (e.g. bimanual coordination) still limits even GPT-6 Astra.
- App. G: a six-rollout evaluation can vary by several Score points between subsets.

## Claude's Take

> [!claude] "Open model beats GPT-6 Astra" is the least interesting reading, and within noise
> The 31.39 vs 28.97 comparison pits an open model *in the authors' harness* against Astra *in someone else's harness*. In the same harness Astra scores 51.90.
>
> The paper's own App. G gives a 95% subsampling range of **30.65–38.51** for a six-rollout evaluation of a similar Qwen setup, about ±4 points. A 2.4-point margin is not a ranking.
>
> The robust result is the harness effect for a fixed model: **Qwen 1.90 → 31.39, Astra 28.97 → 51.90**. That echoes [[hexashell]]'s 22.5% → 69.9% and says the RoboDojo "Astra baseline" mostly measures RoboProbe.

> [!claude] Task-rule clarifications are a quiet form of task knowledge
> The authors add "brief clarifications of these task rules" to the press-by-number and tower-building instructions. Elsewhere they argue the skill library barely matters (30.31 vs 31.39).
>
> [[hexashell]] found exactly these facts are where skills help most (build tower 14 → 29 of 30). So "no task-specific knowledge" is not quite true: the most valuable task knowledge went into the instruction instead of a skill. It is small and disclosed, but matters when comparing with entries that used the raw instructions.

> [!claude] The capability correlations rest on very few points
> Fig. 9's r = 0.97 and 0.93 come from **six models, three of which score ≈0**, with GPT-6 Astra as the single high point. That shape gives a high r almost regardless of the benchmark.
>
> The failure-mode analysis (Fig. 8) is more convincing, because it measures things inside the agent's own trajectories. "Train the four capabilities jointly" is plausible, but these plots do not establish it.

> [!claude] For this library, the Qwen3.8-27B row is the useful number
> Qwen3.8-27B in this harness with **no training** gets 8.06% on RoboDojo (one seed, one layout).
>
> - That beats [[pear]]'s full-RoboDojo 5.50% after RL.
> - HexaShell's README reports 13.1% for the same model in its harness.
>
> Harness choice alone moves the 27B model about as much as PEAR's RL did here. Neither [[fast-rua]] nor PEAR reports the same model in a strong harness on full RoboDojo, the obvious missing baseline for post-training papers.

> [!question] Real-world trial counts
> Table 3 gives per-task maximum points (e.g. "one point per success", max 4), suggesting about 4 trials per task for most entries. The number of trials is never stated, so the 53.50 vs 47.75 Qwen-vs-π0.5 gap cannot be judged for significance.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **RUA harnesses**: RoboProbe (RoboDojo team's GPT-6 Astra agent); RPent; GAP (GPT-as-Policy); RoboDawn; Robo-Harness K1; OpenRUA (Chu et al., native ROS 2 through a terminal); [[ora]]; Harness VLA; [[hexashell]]; [[robotuse]]
- **Background**: Isola, "Robot-use agents"; Show-Harness; CaP-X; [[aspire]]
- **Benchmarks**: RoboDojo; ERQA; ScreenSpot-Pro

## TODO

- [ ] Check the uni-robot-agent repo for the RoboDojo task-rule clarifications and whether a clean-mode (four-tool) baseline result exists
