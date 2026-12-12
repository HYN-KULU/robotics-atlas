---
type: paper
title: "RobotUse: Allocating Computation, Context, and Decisions"
short: RobotUse
authors: [Junhoo Lee, Injun Baek, Seungyeon Kim, Suhyun Jeon, Minkyu Kim, Baekseung Kim, Nojun Kwak]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2610.04929
website: https://robotuse-team.github.io/
code: https://github.com/robotuse-team/RobotUse
categories: [agentic-robotics]
keywords: [robot-use agent, harness, subagents, context management, visual prompting, grasp selection, playbook, continual learning, RoboLab, frontier VLM]
tldr: A robot-agent harness where a main agent plans in language and hands each subgoal to a subagent that picks targets, grasp candidates and pose edits on images, while the backend does geometry, planning and control; a refiner edits a persistent Markdown playbook between episodes. With Gemini-3.8-Flash it reaches 45.0% on 40 RoboLab tasks (CaP-X 38.3%, Cosmos 3 42.3%) at about 3× CaP-X's API cost, loses only 12.5 points when the grasp tool is removed (CaP-X 27.5), and subagents cut tokens 4.9× vs one long conversation.
status: to-read
tier: B
tier_why: "Main agent + image-space subagent; small margin over CaP-X at 3× cost"
idea: harness-design
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: fast-rua
    note: Fast-RUA cites RobotUse (Lee et al., 2026) among the prior tool-harness designs it builds on. Both evaluate on RoboLab, but on different task subsets with different models, so the scores are not comparable
  - id: hexashell
    note: Concurrent RUA harness. HexaShell gives the model a flat Python API and keeps task knowledge as reviewed one-page skills; RobotUse hides code behind visual selection, splits context into subagents and learns a playbook automatically
  - id: democratizing-rua
    note: Concurrent unified harness; RobotUse uses a frontier API model (Gemini-3.8-Flash), the Democratizing paper targets open models
  - id: aspire
    note: Cited as the "repair programs and accumulate a skill library" route; RobotUse retains experience as playbook prose with the execution code fixed
  - id: pear
    note: Both treat the VLM as a robot-use agent choosing actions from images; PEAR outputs raw end-effector deltas, which RobotUse's project-page RoboDojo comparison (Direct EEF) argues is the weaker interface
---

## Summary

### The problem

Every robot-agent harness decides **which choices the model makes and which the backend makes**.

- Code-as-policies tools hide choices like *where to grasp* inside a scoring rule.
- Exposing the full perception-to-motion code buries the agent in execution details, and its history grows with every retry.

### The idea

**RobotUse** (KAIST + SNU) organizes the harness around *specifying and revising physical intent*:

| Part | Who | What it does |
|---|---|---|
| Main agent | LLM, language | Picks the next subgoal; reads short reports |
| Subagent | Same LLM, fresh context | Points, picks grasp candidates, edits poses on images |
| Backend | Code | Geometry, motion planning, control |
| Refiner | LLM, between episodes | Edits a Markdown playbook from main-agent turns |

Model weights and backend code never change; only the playbook does.

### Headline results

All language agents use Gemini-3.8-Flash on 40 RoboLab tasks.

| Result | RobotUse | Comparison |
|---|---|---|
| RoboLab success | **45.0%** (54/120) | CaP-X 38.3%, Cosmos 3 42.3% |
| Grasp tool removed | −12.5 points | CaP-X −27.5 |
| Subagents vs one long conversation | 4.9× fewer tokens | 40.8% success without subagents |
| Real Franka, 3 tasks | 25/25 each | Cosmos 3 80–92%, π0.5 20–68% |

![RobotUse overview](figs/fig1-overview.webp)
*Paper Fig. 1: main agent (language) → subagent (image) → backend; the refiner edits the playbook between episodes*

## Method

{{viz: viz/pipeline.html height=560 caption="RobotUse's main agent, subagent, backend and playbook loop (drawn by Claude, clickable)"}}

### Specification vs realization

The agent samples a specification $z_t$ from the subgoal, its local history and the playbook (Eq. 3). The backend turns it into a motion $\xi_t$.

- Previews and feasibility diagnostics come back *before* motion.
- An infeasible request returns diagnostics without moving.

### Handoff unit

The main context grows only by (subgoal, report) pairs (Eq. 4).

- A subagent returns when the subgoal is done, or when its constraints must be reconsidered.
- The report holds the outcome, the reason, the current image and open issues.
- Pointing, grasp selection, placement and pose review each have their own role prompt and tool subset (App. B).

### Visual tools

- **Targets** are clicked on calibrated RGB-D images and registered as references.
- **Candidates** for grasps and placements come from the backend, with camera projections.
- **Pose cards** show side, top and closing-plane views of measured points and the gripper mesh.
- **Edits** translate in robot-base axes (mm) and rotate about the gripper contact centre (degrees).
- **Stale candidates** are rejected after the scene changes.

### Playbook revisions (Table 6)

| Version | Observed issue | Change |
|---|---|---|
| v1 | Targets lost or miscounted mid-task | + checklist of targets, counts, order, relations |
| v1 | Rotation limits blocked a needed pose | − yaw-only constraint, allow tilt |
| v2 | Screen and robot directions confused | + front/back/left/right in the robot frame |
| v2 | Rejected grasps retried unchanged | + diagnose the rejection before retrying |
| v3 | Leftover stacked objects missed | + re-check the original location |
| v3 | Gripper closure mistaken for reorientation | M confirm orientation from observations |

![Qualitative comparison with CaP-X](figs/fig3-vs-capx.webp)
*Paper Fig. 3: butter-box and Rubik's-cube tasks. RobotUse corrects imperfect tool output from the images; CaP-X's programs crash (10 of 11) or use one fixed grasp orientation*

## Key Results

{{viz: viz/results.html height=560 caption="RoboLab comparison, cost vs success, grasp-tool removal, playbook revisions, real robot, and the project page's RoboDojo budget results (redrawn by Claude; hoverable, with table views)"}}

### RoboLab, 40 tasks (Table 1)

| Method | Overall | Simple (21) | Moderate (13) | Complex (6) | Episodes |
|---|---|---|---|---|---|
| **RobotUse** | **45.00** | **53.97** | 35.90 | **33.33** | 120 |
| Cosmos 3 | 42.25 | 44.76 | **45.38** | 26.67 | 400 |
| CaP-X | 38.33 | 42.86 | 35.90 | 27.78 | 120 |
| π0.5 | 30.75 | 30.48 | 33.08 | 26.67 | 400 |
| mini-SWE | 20.83 | 25.40 | 17.95 | 11.11 | 120 |
| Open Robot Skill | 20.00 | 31.75 | 10.26 | 0.00 | 120 |

- By attribute (Table 8), RobotUse is highest or tied among language agents on 9 of 10.
- Cosmos 3 leads on the three relational attributes and on semantics and affordance.

### Cost (Table 7)

| Method | $/episode | Time (s/ep.) | $/success |
|---|---|---|---|
| CaP-X | 0.167 | 643 | 0.44 |
| RobotUse | 0.511 | 1,881 | 1.20 |
| Open Robot Skill | 1.380 | 1,186 | 7.13 |

### Context: subagents vs single agent (Table 3)

| | Success | Mean input / call | Peak input | Tokens / episode | $/episode |
|---|---|---|---|---|---|
| RobotUse | 45.0% | 13.07k | 27.45k | 596.8k | 0.511 |
| Single agent | 40.8% | 55.01k | 95.74k | 2,909k | 1.221 |

The main agent alone is not cheaper than CaP-X's code agent (9.12k vs 7.37k input tokens per request). The savings are system-wide.

### Grasp tool removed (Table 10, seed 1)

| | With tool | Without |
|---|---|---|
| RobotUse | 50.0% | 37.5% |
| CaP-X | 45.0% | 17.5% |

Without the tool, RobotUse clicks a point, approaches above it and corrects from the wrist view.

### Real Franka (Fig. 9), 25 trials per task

| Task | π0.5 | Cosmos 3 | RobotUse |
|---|---|---|---|
| Pick and Place | 68 | 92 | 100 |
| Stack Cube | 20 | 80 | 100 |
| Press Button | 40 | 88 | 100 |

- The playbook is refined until each task's first success, then frozen.
- Carrying the pick-and-place playbook over, stacking succeeded on its first attempt.
- Pressing succeeded on its second attempt.

### Project page only

- **PIVOT** on the same 40 seed-0 layouts, same model: 0/40 (RobotUse 19/40).
- **RoboDojo** with Gemini 4 Carbon, 50 episodes, $0.75 cap: RobotUse 46% vs direct end-effector control 6%.

![Playbook changes](figs/fig8-playbook.webp)
*Paper Fig. 8: robot-frame guidance fixes "in front of the bowl" (left); re-checking the original stack completes unstacking (right)*

## Limitations (per the authors)

The paper has no limitations section. The project page notes:

- Execution limits, rerun selection and episode counts differ by method, so this is a system-level comparison.
- The physical Panda adapter is not released.
- The real-robot videos are selected records that "do not establish an aggregate physical-robot success rate".

## Claude's Take

> [!claude] Sound design idea; the margin over CaP-X is small and costs 3×
> The useful idea is the **decision boundary**: the model chooses *which* grasp and *how* to tweak it on an image, and never touches frames, IK or point clouds. The grasp-tool-removal result (−12.5 vs −27.5 points) is the best evidence.
>
> But 45.0 vs 38.3 is **8 episodes out of 120**, with different stopping rules (RobotUse: 60 minutes; CaP-X: one program + 10 regenerations). RobotUse also uses ~3× the API cost and ~2.9× the time per episode. At equal budgets the comparison could look different.
>
> It runs on a 40-task RoboLab subset with Gemini-3.8-Flash. Its 45% cannot be lined up with [[fast-rua]]'s 50.8% on RoboLab-120 or [[pear]]'s 37.3%.

> [!claude] "Learning from experience" is in-sample and small
> The curve goes **19 → 20 → 22 → 22 of 40**, on the same seed-0 tasks (fixed placements) the refiner was reading.
>
> - That is +3 episodes in-sample.
> - [[hexashell]]'s paired re-runs show harmless tweaks flip 15–19% of episodes both ways, so 3/40 is within noise.
> - The project page's data notes say revisions "include implementation and execution changes alongside playbook updates".
>
> The individual fixes in Table 6 are plausible and useful. The number does not show that the playbook generalizes.

> [!claude] The real-robot 100% needs heavy qualification
> - Three short tasks: pick-and-place into a tray, stack one cube, press a button.
> - The playbook is refined **until the first success on each task**, then evaluated.
> - π0.5 and Cosmos 3 are "fine-tuned" with no description of their data.
> - The project page says its physical demos "do not establish an aggregate physical-robot success rate".
>
> The interesting part is the claimed **transfer** of the playbook to the next task.

> [!question] Which Cosmos 3, and why do seed-1 numbers differ?
> The project page's data file says the Cosmos 3 numbers are an "author-supplied per-task report; raw server logs not independently inspected". π0.5 and Cosmos 3 also use a different initialization protocol (10 rollouts, native init) from the agents' 3 seeds.
>
> The grasp-tool comparison (seed 1) shows RobotUse 50.0% and CaP-X 45.0% "with tool", while the 3-seed means are 45.0% and 38.3%. Possibly seed variance; the paper does not discuss it.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **Agent harness design**: Continual Harness (Karten et al., 2026b); Prime Agent; Recursive Language Models; Deep Agents context organization (LangChain); SWE-agent
- **Robot agents compared here**: CaP-X; Open Robot Skill / GaP; PIVOT; [[aspire]]
- **Other RUA harnesses**: [[hexashell]]; [[democratizing-rua]]; [[ora]]
- **Benchmark**: RoboLab

## TODO

- [ ] Check the RobotUse repo for the RoboDojo budget-cap setup (task list, uncapped success rate, which model "Gemini 4 Carbon" refers to)
