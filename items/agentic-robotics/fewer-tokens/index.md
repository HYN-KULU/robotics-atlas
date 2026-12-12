---
type: paper
title: "Fewer Tokens, Better Action: GPT-6 Astra Robot Agents with 14% Higher Success Rate but 65% Fewer Tokens"
short: PyRUA-Lean
authors: [Ruiyang Si, Jianxin Bi, Shunyu Yang, Rui Ni, Wenbo Huang, Qiang Wang, Shulong Jiang, Yintianrun Zhang, Feixiang Ruan, Kewei Zhang, Duomin Wang, Xiuyu Li, Haiwen Feng, Zhen Dong, Daquan Zhou]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2610.01939
website: https://dagroup-pku.github.io/PyRUA-Lean/
code: https://github.com/DAGroup-PKU/PyRUA-Lean
categories: [agentic-robotics]
keywords: [robot-use agent, code as policies, tool use, CodeAct, token efficiency, VLA, GRPO, RoboDojo, LIBERO-Pro, frontier VLM]
tldr: PyRUA-Lean lets a GPT-6 Astra robot agent compose RPent's primitives (VLA calls included) in Python cells that check, retry and return only what they print or request. Against tool calling with the same planner and primitives on 700 sim instances, success rises 63.1% → 71.7% with 49% fewer LLM calls and 65% fewer input tokens on jointly solved instances. With a few geometric primitives and no VLA it reaches 51.6% on RoboDojo, 19.4 points above the leaderboard's top entry, and GRPO on 45 instances turns Qwen3.5-4B into a planner that goes 18.8% → 44.1% on unseen instances.
status: to-read
tier: B
tier_why: "Code cells vs tool calls with the same planner: code wins. Title + result is enough"
idea: harness-design
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: captain
    note: Quotes this paper's 94.0% LIBERO-PRO (GPT-6 Astra + code) and uses PyRUA-Lean Coder 4B as its RoboTwin baseline (52.4% vs 22.6%, different protocol). CaPtain is the low-level, no-VLA counterpart for small open models
  - id: agenticroborl
    note: Both build on RPent, the harness released with Harness VLA. AgenticRoboRL keeps tool calling and post-trains the planner; PyRUA-Lean changes the interface to Python cells
  - id: fast-rua
    note: Same "one Python tool, short replies" idea for latency rather than tokens; Fast-RUA trains a 27B model, PyRUA-Lean mainly studies the interface with a frontier planner
  - id: pear
    note: PEAR's RL-only 27B agent scores 5.50 on the full RoboDojo; PyRUA-Lean's frontier agent scores 51.6% SR, showing how far interface + frontier model is ahead of small open models there
  - id: vpp2
    note: VPP2 is the top RoboDojo leaderboard entry (32.26% SR) that PyRUA-Lean's 51.6% is compared against
  - id: aspire
    note: Cited as a code-based robot agent that accumulates skills across trials; PyRUA-Lean deliberately disables cross-episode memory
---

## Summary

### The question

A robot agent that calls one tool per LLM call pays twice:

- Each dependent step (locate → move → check) costs another LLM call.
- Every result, including three camera images per move in RPent, is re-read in every later call.

PyRUA-Lean (Peking University, NVIDIA and others) asks whether letting the agent write **Python cells** fixes both. A cell can chain primitives, check and retry locally, and return only what it prints or asks to see.

### Three results

| Part | Setup | Headline |
|---|---|---|
| Interface (Section 3) | GPT-6 Astra, tool calling vs code, same RPent primitives and VLAs, 700 sim instances | 63.1% → **71.7%**; 49% fewer LLM calls, 65% fewer input tokens |
| RoboDojo (Section 4) | Same planner, own geometric primitives, **no VLA**, RGB only | **51.6%** SR, +19.4 over the leaderboard's top entry |
| Coder-4B (Section 5) | Qwen3.5-4B, GRPO on 45 LIBERO-PRO instances | 18.8% → **44.1%** on unseen instances |

The "14% higher success rate" in the title is relative: +8.6 points on 63.1%.

![PyRUA-Lean at a glance](figs/fig1-overview.webp)
*Paper Fig. 1: (a–c) code vs tool calling with the same planner, (d) RoboDojo, (e) the trained 4B coder on unseen tasks*

## Method

{{viz: viz/pipeline.html height=720 caption="Tool calling vs a PyRUA-Lean cell, the Coder-4B training loop, and the evaluation settings (drawn by Claude, clickable)"}}

### The interface

- The robot is a Python object, `robo`, reached through one `python(code)` tool.
- Variables and helper functions persist across cells within an episode.
- Images reach the model only when the code calls `robo.show(camera)`.
- There is no memory across episodes.

![Primitive composition with selective feedback](figs/fig2-interface.webp)
*Paper Fig. 2: (a) tool calling, (b) a PyRUA-Lean cell that composes, checks and retries, (c) one cell replacing four LLM calls*

### What a cell looks like

Cell 2 of a LIBERO-PRO episode, as written by GPT-6 Astra (Listing 1, abridged):

```python
approach = robo.move_to(prepose, gripper=robo.OPEN)
if approach.reached and not robo.done:
    picked = robo.pi0_pick('pick up the black bowl between the plate and the ramekin', max_chunks=20)
if not robo.done:
    robo.show('agentview')
```

### The RoboDojo agent

- Primitives are the authors' own, written for the dual-arm ARX-X5 station.
- There is no pick, place or grasp primitive and no VLA.
- `locate` measures objects from SAM 3 masks across the three RGB cameras.
- The agent gets no depth, no simulator state and no success signal during an episode.
- Budget: 100 LLM calls and 90 minutes per episode.

### Training the 4B coder

| Setting | Value |
|---|---|
| Base | Qwen3.5-4B, full fine-tuning |
| Data | 45 LIBERO-PRO instances (3 tasks × 3 suites × 5 seeds) |
| Algorithm | GRPO, 0/1 success reward, clip 0.2 / 0.28, no KL |
| Scale | 30 iterations × 128 episodes = 60 optimizer steps |
| Compute | One 8-GPU node, about 12 hours |
| SFT | None |

Background on GRPO: [[sft-grpo-primer]].

## Key Results

{{viz: viz/results.html height=600 caption="Tool vs code per benchmark, one episode's token curve, ablations, RoboDojo, the 4B coder, and comparability with library items (redrawn by Claude; hoverable, with table views)"}}

### Tool calling vs code (Table 2)

| Benchmark | Success, tool → code | Input tokens per solved episode | Cost per solved episode |
|---|---|---|---|
| LIBERO-PRO (200) | 83.0 → **94.0** | 1.23M → 273k (4.5×) | $2.49 → $0.79 |
| RoboTwin 2.0 (250) | 60.0 → 69.2 | 415k → 245k | $1.00 → $0.66 |
| RC365 atomic (90) | 78.9 → 86.7 | 261k → 171k | $0.62 → $0.54 |
| RC365 composite (160) | 34.4 → 39.4 | 1.22M → 603k | $2.01 → $1.25 |
| **All (700)** | 63.1 → **71.7** | 788k → 276k (2.9×) | $1.63 → $0.74 |

*Token and cost columns use only instances both agents solved.*

### RoboDojo (Table 5)

| Entry | Average SR / Score |
|---|---|
| **PyRUA-Lean (GPT-6 Astra, RGB, no VLA)** | **51.62 / 58.20** |
| VPP2 (leaderboard #1, WAM) | 32.26 / 39.26 |
| PhysicalRSI (best agent entry, + VLA) | 31.38 / 36.27 |
| GPT-6 Astra, direct end-effector control | 22.48 / 28.97 |

- Highest on all five capability dimensions and above every entry on 22 of 42 tasks.
- With depth (not admitted on the board), three seeds give 52.9% with a standard deviation of 0.35.
- One seed (2,100 episodes) costs about $5,100: ~$2.4 and 12.7 minutes per episode.

### The 4B coder (Table 8)

| Planner | Unseen instances (655) | RoboTwin 2.0 |
|---|---|---|
| Qwen3.5-4B | 18.8 | 14.0 |
| Qwen3.5-27B | 29.2 | 20.8 |
| **Coder v0.1-4B** | **44.1** | **52.4** |
| GPT-6 Astra (different loop) | 69.8 | 69.2 |

### Real robot (project page only)

The project page shows two episodes on an AF8 dual-arm robot, "Put every tabletop block into the central teal bowl": 5/5 blocks each, 41–42 cells, about 22 minutes. The paper has no real-robot evaluation.

{{video: https://dagroup-pku.github.io/PyRUA-Lean/static/videos/real-01_run_A_5of5.mp4 caption="Project page: AF8 dual-arm, run A, 5/5 blocks, 41 cells, 21:34 (planner not stated on the page)"}}

## What matters

### Where the savings come from

- Fewer LLM calls explain most of it: on LIBERO-PRO, 2.55× fewer calls × 1.76× fewer tokens per call = 4.48×.
- On RC365 atomic, cells are bigger than tool calls, yet fewer calls still win.
- On-demand images alone don't help: tool calling with images on request drops from 83.0% to 68.5% on LIBERO-PRO.

### Where the extra successes come from

- Code alone solves 96 instances; tool calling alone solves 36.
- In 52 of the 96, tool calling ran out of LLM calls.
- In the other 44, about a quarter differ only in whether the same VLA call happened to succeed.
- The rest are scripted recoveries: closing the gripper by hand, fitting a plane to a fallen pot's lid, fitting a circle to find a cabinet hinge.

### Removing the VLA or the guides (Table 3)

- Code stays ahead in every setting.
- Without the VLA, the gap grows: RoboTwin 42.8 → 68.8%, RC365 atomic 45.6 → 65.6%.
- Removing the operating guides *helps* tool calling on RoboTwin without VLA (42.8 → 60.4%).

### Benchmarks in common with library items

| Benchmark | PyRUA-Lean | Library item | Comparable? |
|---|---|---|---|
| RoboDojo | 51.6% SR (frontier planner, no VLA) | [[captain]] 0.8% SR / 1.7 Score; [[pear]] 5.50; [[vpp2]] 32.26 | Same protocol, very different systems |
| LIBERO-PRO | 94.0% (40 tasks × 5 seeds, π0.5 VLA) | [[captain]] 78.5 (3 suites); [[agenticroborl]] 71.0 | No: different task/seed sets, success flag readable here |
| RoboTwin 2.0 | Coder-4B 52.4% (250 scenes, VLA tool) | [[captain]] 21.6% on the same 250 scenes, no VLA | Same scenes, different tools |

## Limitations (per the authors)

- The interface comparison uses one planner (GPT-6 Astra), RPent's primitives, simulation only, and one run per instance.
- It does not isolate composition vs persistent state vs selective feedback.
- On RoboDojo, the split between gains from the perception primitive and from programs is not measured.
- RoboDojo failures cluster on contact the agent gets no feedback on (button presses) and tight fits; these were not analysed episode by episode.
- The 4B coder is one size, one run, 45 instances, success-only reward, and is far below the frontier model.

## Claude's Take

> [!claude] The interface comparison is clean; the token numbers are flattering
> Planner, primitives, VLAs and budgets are held fixed, so +8.6 points is an interface effect.
>
> - The 65% token saving is measured only on instances both agents solved.
> - Including failures, the ratio shrinks, down to 1.1× on RC365 atomic, where both agents cost the same ($0.94 vs $0.96).
> - One run per instance, and a quarter of the code-only wins are VLA luck.

> [!claude] The 94.0% LIBERO-PRO is not a number to compare against
> [[captain]] quotes "GPT-6 Astra with a coding harness solves 94.0% of LIBERO-PRO" from this paper.
>
> - The Section-3 agents can read the benchmark's success flag (`robo.done`), and the runtime stops a cell once the task has succeeded.
> - They also call a π0.5 VLA trained on LIBERO.
> - The task/seed selection (40 tasks × seeds 0–4) differs from the Pos+Task splits used by CaPtain and AgenticRoboRL.
>
> CaPtain's own Table 1 marks this kind of test-time success signal as an advantage for other baselines.

> [!claude] RoboDojo is the striking result
> The same GPT-6 Astra goes from 22.5% (direct end-effector control) to 51.6% when it writes programs over a handful of geometric primitives.
>
> - That is a 2.3× gain from interface and perception, with no robot training.
> - It is RGB only, with no success signal, and checked across three seeds (with depth).
> - It also sets the scale of the gap for small open models: [[captain]] scores 0.8% SR and [[pear]] 5.50 on the same benchmark.
>
> The price is ~$2.4 and ~13 minutes per episode.

> [!claude] The 4B coder learned discipline, not manipulation
> GRPO with a 0/1 reward and no SFT worked here, unlike [[captain]]'s critic-free GRPO ablation.
>
> - The likely reason: the VLA and primitives do the manipulation, and the planner only learns to write one cell per call and stop flooding its context with images.
> - The authors say the same: "We do not claim that training improved manipulation skill as such."
> - Its RoboTwin 52.4% relies on a RoboTwin-trained VLA tool, which is why it is far above CaPtain's 21.6% on the same scenes.

> [!question] Is RoboTwin success latched?
> CaPtain's protocol notes say PyRUA-Lean Coder's RoboTwin number uses latched success. This paper says the runtime stops a cell once the task has succeeded and counts any episode whose success check passed. That amounts to latching, but the paper doesn't say so explicitly.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **Harnesses**: RPent / Harness VLA (Zhang et al.); CaP-X; CodeAct; Show-Harness
- **Frontier RUAs**: "An unexpected robot policy" (GPT-6 Astra on RoboDojo, 22.5%); RoboRSI / PhysicalRSI
- **Open-model RUA training**: [[captain]]; [[agenticroborl]]; [[fast-rua]]; [[pear]]
- **Benchmarks**: LIBERO-PRO, RoboTwin 2.0, RoboCasa365, RoboDojo

## TODO

- [ ] Check the repo for how `robo.done` is exposed and whether the RoboTwin evaluation latches success
- [ ] Look up the RoboDojo leaderboard for whether PyRUA-Lean's entry was admitted
