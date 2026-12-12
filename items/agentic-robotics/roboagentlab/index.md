---
type: paper
title: "RoboAgentLab: A Taxonomy and Open Research Platform for Agentic Robotics Across Acting, Building, and Evolving"
short: RoboAgentLab
authors: [Jingxiang Guo, Jiaqi Bai, Weize Li, Yujie Zang, Haoyuan Deng, Haichao Liu, Puming Jiang, Huang Huang, Peiqi Yu, Zihan Ding, Quanyi Li, Zeyi Li, Jiayi Li, Yanzhe Chen, Yiyuan Pan, Shangtao Li, Siyuan Cen, Haoyi Duan, Chen Gao, Jindou Jia, Jiachen Li, Zhigen Zhao, Kaixin Li, Kevin Qinghong Lin, Kevin Yuchen Ma, Anxing Xiao, Cunjun Yu, Kaiyuan Chen, Yongxi Lai, Shuangyu Xie, Xiaopan Zhang, Haoyu Zhao, Uksang Yoo, Zehao Wang, Yuhang Zheng, Xinyue Zhu, Kaichen Zhou, Zhenyu Wei, Mike Zheng Shou, Ziwei Wang, Yan Wu, Mingyu Ding, Zhuo Xu, Jiachen Li, Yilun Du, Yuke Zhu, Jiajun Wu, David Hsu, Ken Goldberg, Jianfei Yang, Shuicheng Yan]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.39431
website: https://roboagentlab.github.io/
code: https://github.com/RoboAgentLab/RoboAgentLab
categories: [agentic-robotics, code-as-representation]
keywords: [agentic robotics, survey, taxonomy, robot-use agent, coding agent, harness, code as policies, self-improvement, skill library, policy evaluation]
tldr: A survey that sorts agentic robotics into three roles. An Actor directs robot behavior, classified on a 3×3 grid of observation access (sensors / supplied perception / privileged state) × action authority (pick a behavior / orchestrate tools / write code). Infrastructure builds environments, data, training, evaluation and diagnosis. An Evolver revises the system and keeps only validated changes. It ships an open platform built on the pi agent toolkit, but its own experiment is just 18 ManiSkill cube runs with GPT-6 Astra (all succeed in both A2 and A3 modes). The most useful part is the evidence it collects that construction checks, agent completion claims and harness choices can move reported success by 20–90 points.
status: to-read
tier: A
tier_why: "The map of agentic robotics (Actor / Builder / Evolver); read the grid and the evidence table to place every new paper"
idea: agent-benchmarks
added: 2026-12-09
reviewed: 2026-12-09
cover: figs/fig1-overview.webp
related:
  - id: openrua
    note: Placed at O1 · A3 (code synthesis from raw sensors). The survey's §7.2 "agent decides stop" number (RoboICL on RoboDojo, 83.2 → 63.5) comes from an "OpenRUA Team" report
  - id: rax
    note: Classified in four places (O1 · A3, O2 · A3, Programs & Skills, Knowledge & Memory). It is the survey's main example of agent-built perception staying O1
  - id: embodied-turing-machines
    note: The survey's worked example of phase-specific privilege. Oracle state is used during development (O3) but not at deployment (O1). Measured vs oracle state gives 63% vs 83%; deployed code reaches 70.24% on RoboDojo
  - id: aspire
    note: O2 · A3 Actor and Programs & Skills / Knowledge & Memory Evolver (trace-guided repair, stored repair guidance)
  - id: cap-x
    note: Used for the interface-tier point (S1 ground-truth vs S2 estimated perception = O3 vs O2) and for helper-function extraction as skill acquisition
  - id: hexashell
    note: O2 · A3 Actor, and the survey's example of "Model Revises Tool Code" (pixel-footprint area-check fix)
  - id: zap
    note: Source of the survey's harness-sensitivity number. GPT-6 Astra gets 96.7% real-robot success in the ZAP harness vs 36.7% in Robocurve's
  - id: enpire
    note: The library item that spans the most Infrastructure functions (training experiments, success-check design, learning-bottleneck diagnosis)
  - id: robotuse
    note: O2 · A2 Actor and Knowledge & Memory Evolver in Fig. A1
  - id: democratizing-rua
    note: uni-robot-agent placed at both O2 · A2 and O2 · A3
  - id: fewer-tokens
    note: PyRUA-Lean appears as a logo in the O2 · A3 cell
  - id: astranomy
    note: Placed at O1 · A1 (Code executor) and O1 · A2. The platform experiment also uses GPT-6 Astra
  - id: robolab
    note: Cited as a feedback-driven scene composer (§4.1.2) and supported as a platform simulator (Isaac 6.1)
  - id: robodojo
    note: Recurring benchmark in the survey's evidence (ETM 70.24%, RoboICL stop-decision gap, Anthropic's internal RoboDojo eval)
  - id: cleo
    note: Not classified by the survey, but Cléo's "agent builds the stack" thesis is exactly the Infrastructure role
  - id: agentic-robotics-behind-schedule
    note: The survey's §7.1 (stale observations, live-clock evaluation) is the same real-time objection the essay raises
---

## Summary

### What it is

A large survey (36 pages of text, 38 pages of references, a fold-out taxonomy in App. A) with a small software platform attached. It comes with a curated awesome list and released interaction datasets.

The question is: when a foundation-model agent is involved in a robot system, **what responsibility does it actually hold**?

![Paper Fig. 1: Acting, Building, Evolving](figs/fig1-overview.webp)
*Paper Fig. 1. The three roles.*

### The three roles

| Role | The agent… | Classified by |
|---|---|---|
| **Actor** (§3) | directs robot behavior | observation access (O1–O3) × action authority (A1–A3) |
| **Infrastructure** (§4) | builds resources and workflows | collection → training → inference stage |
| **Evolver** (§5) | revises the system **and retains** validated changes | update target (artifacts, components, harness, successor) |

### Scope rule

Using a foundation model is not enough to count as agentic. Ordinary VLA inference, implicit reasoning, fixed scoring and fixed (post-)training are all excluded.

The agent must **decide** robot behavior or a development intervention. Each evaluated configuration is classified separately, so one paper can occupy several cells.

### Contributions (per the authors)

1. The role-based taxonomy (§2–5, full map in Fig. A1).
2. A cross-role synthesis of trade-offs and evaluation requirements (§7, App. C).
3. RoboAgentLab, an open platform (Apache-2.0) linking robot actions to the observations, tool calls and code that produced them (§6, App. B).

## Method

### The Actor grid

The observation axis follows what is **initially supplied** to the agent:

- **O1 Sensory input**: images, depth, proprioception, touch. If the agent writes its own perception from these, it is still O1.
- **O2 Perception tools**: supplied detectors, pose estimates, scene graphs, query services.
- **O3 Privileged state**: simulator oracle. This takes precedence and is assessed **per phase**: a system can be O3 in development and O1 at deployment (ETM).

The action axis follows the authority the agent **exercises**:

- **A1 Behavior selection**: requests to a fixed executor (code or learned model).
- **A2 Tool orchestration**: picks existing APIs, supplies arguments, coordinates handoffs.
- **A3 Code synthesis**: writes new logic (conditions, loops, computation). Calling a Python API alone is still A2.

{{viz: viz/taxonomy-map.html height=850 caption="Where library items sit in the paper's taxonomy: Actor grid, Infrastructure stages and Evolver targets. Only placements the paper itself makes (drawn by Claude, clickable)"}}

### Infrastructure: five functions

| Stage | Function | Example decision |
|---|---|---|
| Collection | Environment generation (§4.1) | assets, scenes, real-to-sim twins, task programs |
| Collection | Dataset construction (§4.2) | experts, physical collection, segment admission |
| Training | Learning and experiments (§4.3) | rewards, curricula, policy priors, experiment scheduling |
| Inference | Evaluation (§4.4) | test design, trial orchestration and resets, assessment |
| Inference | Diagnosis (§4.5) | execution / system / sim-mismatch / learning / spec failures |

### Evolver: what gets retained

The Evolver's defining feature is the **incumbent-vs-candidate** loop: feedback → candidate revision → validate against the incumbent → keep or reject → reuse next cycle.

![Paper Fig. 11: Evolver cycle](figs/fig11-evolver-cycle.webp)
*Paper Fig. 11. Update targets: A = artifacts (programs, memory, rewards, environments, morphology), C = components (model, tool code), H = harness (representation, state, tool interface, workflows), R = research successor.*

Boundary cases the paper draws explicitly:

- Updating a stored lesson changes an **artifact**. Changing how lessons are stored or retrieved changes the **harness**.
- Revising a tool's algorithm changes a **component**. Revising its calling contract changes the **harness**.
- **Successor AI R&D** (an agent trains a model that takes over research) has only non-robotics examples so far.

### The platform

RoboAgentLab is a package for **pi**, an existing open-source agent toolkit. It adds robot extensions and downstream services, with no new agent loop.

{{viz: viz/platform.html height=700 caption="RoboAgentLab architecture: planner → pi → extension → services → world, plus the three action modes (redrawn by Claude from Fig. B1, clickable)"}}

{{video: https://roboagentlab.github.io/assets/media/stack.mp4 caption="Environment replay from the project page"}}

The key design choice: one **per-robot primitive manifest** generates both the A2 tool schema and the A3 Python API, digest-checked so they cannot drift.

![Paper Fig. B1: platform architecture and workflow](figs/figb1-platform.webp)
*Paper Fig. B1. Implemented architecture (a) and configure → run → record → reuse workflow (b).*

## Key Results

This is a survey, so its "results" are of two kinds: the evidence it collects from cited work, and one small platform demo.

### Evidence the survey collects

The recurring finding is that **the number you see depends on who judges success and what interface was given**.

{{viz: viz/evidence-gaps.html height=450 caption="Numbers the survey quotes: checks vs real success, harness choice, retained revisions (redrawn by Claude; hover rows, table view inside)"}}

| Finding | Numbers (as quoted in the survey) | Section |
|---|---|---|
| Build checks ≠ task success | Video2World: build 87.6–93.1%, task success 1.5–25.5% | §4.1 |
| Static checks ≠ feasibility | FATE: 93.8% pass scene validity, 65.4% feasible, 92.1% with execution-based repair | §4.1 |
| Agent's "done" is unreliable | RoboICL on RoboDojo: 83.2 (simulator stops) → 63.5 (agent stops), 50 eps. RoboARCade agents prematurely marked 24–39% of subtasks complete | §7.2 |
| Eval-stack bugs look like policy failures | X-VLA LIBERO 97.8% → 42% with wrong proprio source; abs/delta action confusion → 0% | §4.5.2 |
| Perception bottleneck | ETM same program: 63% measured state vs 83% oracle | §3.3 |
| Harness dominates | GPT-6 Astra real robot: 96.7% (ZAP harness) vs 36.7% (Robocurve) | §3.5 |
| Accepted edits can hurt alone | AgentCanvas history tags alone: 39.4% → 35.8% on MapGPT | §5.8.2 |

### The platform demo (§6, App. B.2)

| Setting | Value |
|---|---|
| Planner | GPT-6 Astra, high reasoning, 40 turns / 900 s budget |
| Sim | Panda in ManiSkill 3.0.1, NVIDIA L40S |
| Tasks | PickCube, PushCube, StackCube × seeds 0–2, once each per mode |
| Modes | A2 (`view_env_state`, `move_delta`) vs A3 (+ depth, calibration, absolute servo) |
| Result | All 9 task–seed pairs succeed in **both** modes (18/18) |

![Paper Fig. 13: A2 vs A3 run on PickCube seed 0](figs/fig13-a2-vs-a3-runs.webp)
*Paper Fig. 13. Same start state. A2 nudges with `move_delta` and succeeds at simulator step 99. A3 back-projects depth, fits the goal with least squares and succeeds at step 52.*

### Memory and development records (App. B.3)

- **Memory reuse**: one PushCube exploration run wrote a task-family note, which five later runs read. There was no performance-based acceptance gate.
- **Replay**: a recorded PickCube tool sequence solved its source seed and 1 of 2 other seeds with no model calls.
- **Prompt patch**: a coding-agent session diagnosed failed memory-file probes. Targeted tests went from 5/11 failing to 11/11 passing, and 4 follow-up episodes had no failed probes.

## Evaluation protocol for retained improvements (App. C)

The paper's practical proposal for benchmarking self-evolving systems:

1. **Fix starting conditions**: model versions, task distribution, observation access, action interface, human input, budget. Compare against a fixed-pipeline control, independent restarts, and runs with the retained library removed.
2. **Record each revision**: parent, candidate, motivating feedback, validation, decision, and which later trials used it. Keep development and held-out tasks separate.
3. **Measure stage-specific costs**: usable trajectories per robot-hour, compute to reach a capability, latency, model/tool calls, and resets and human interventions in the full-cycle budget.
4. **Check outcomes independently**: the agent's stopping claim and a verified outcome are distinct measurements.
5. **Test retention, transfer, attribution**: held-out tasks, regressions on solved tasks, ablations of individual updates.

## Future directions (§7)

| Direction | Concrete suggestion |
|---|---|
| Fast decision models | Compare TinyAstral-style distillation vs ZAP-style SFT+RL under matched interfaces. Evaluate with the world clock running (SenseNova protocol). |
| Benchmarking self-evolution | Matched budgets, independent success checks, regression and transfer tests (App. C). |
| Robotics R&D successors | Train an open-weight model on development records. Start with bounded tasks such as controller improvement. |

## Limitations (per the authors)

The paper has no limitations section. These are caveats it states itself:

- Successor AI R&D examples are **all non-robotics**. Extending succession to robots is left open.
- The platform's memory reuse was recorded **without a performance-based acceptance gate**. One replay failed, so "retention requires evaluation beyond the episode that produced the asset".
- A2 and A3 runs differ in sensing and motion access (depth, calibration, absolute pose), so resource differences reflect the interfaces, not only the action authority.
- Literature retrieval and schematic figures were assisted by ChatGPT/Codex and Claude. The authors say they checked original method descriptions before classifying.

## Claude's Take

> [!claude] The grid is the contribution; the platform is not yet evidence
> The O×A grid and the "Evolver = revise **and retain after validation**" definition give a precise vocabulary. For example: [[openrua]] (re-solves every episode) is a pure Actor, while [[rax]] and [[aspire]] are Actors *and* Evolvers. The platform experiment does not test anything. It is 18 runs on three cube tasks where both modes score 100%, with resource numbers only as a chart (Fig. B2) and none in the text. "Open research platform" here means released software and a schema, not a result.

> [!claude] The evidence table is the most reusable part
> The survey's best service is collecting the cautionary pairs: build checks vs task success, simulator vs agent stopping, eval-stack bugs, harness swaps. These apply directly to library items that report one number under one harness, such as [[zap]]'s own 96.7% vs 36.7% harness comparison. Before trusting a robot-agent result, check who decides success and which O-level the agent really had.

> [!claude] The library is lopsided, and the map shows it
> Placing library items on the grid shows that almost everything sits in O2 · A2 or O2 · A3 (harnesses and code-writing agents with supplied perception). Nothing sits in O2/O3 behavior selection, rewards, morphology, model training, or harness-improves-harness. That is partly a reading bias and partly where 2026 activity concentrated.

> [!claude] Mind the source quality
> Many of the classified works are 2026 preprints, blog posts, GitHub repos or announcements (e.g. a repo for glm-skills-embodied, Waddle's announcement, a "123-round study"). Many placements in Fig. A1 have no stated rationale. The tables and prose give reasons for only a few representative works, and some works appear in several cells (Astranomy at both O1 · A1 and O1 · A2) with no indication of which configuration is which.

> [!question] What are the A2 vs A3 resource numbers?
> Fig. B2 plots motion calls, simulator steps, model calls, tokens and wall-clock time for all 18 runs, but the text gives no values, so the note cannot say whether A3 was cheaper or dearer overall. Fig. 13 only shows one pair (99 vs 52 simulator steps on PickCube seed 0).

> [!question] Where does Harness VLA sit?
> [[harness-vla]] is in the bibliography (Zhang et al. 2026cu), but its name does not appear in the extracted Fig. A1 text. It may be shown only as a logo, or it may not be placed.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- *Towards Agentic Robots: Model, Data, Environment, and Harness* (Qin et al. 2026, arXiv 2610.20442). The closest prior survey, and the source of the "fair comparison" principles App. C extends.
- *When the World Is the Test Suite* (Li et al. 2026). Classifies executable programs for physical tasks by role and evidence.
- APPL (Jiang et al. 2026). The survey's richest worked example for A1 with learned executors (skill descriptions: 8 → 2 of 16 unseen compositions when removed).
- RPG (Wang et al. 2026). The incumbent-vs-candidate gate with per-task regression limits.

## TODO

- [ ] Read the Fig. B2 chart values off the PDF (or the released run records on Hugging Face) to get the A2 vs A3 token/time comparison
- [ ] Skim *Towards Agentic Robots* (2610.20442) to see whether it adds anything beyond this taxonomy
