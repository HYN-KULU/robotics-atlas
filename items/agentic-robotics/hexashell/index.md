---
type: paper
title: "HexaShell: A Universal Harness for Robot Coding Agents in Simulation and the Real World"
short: HexaShell
authors: [Hongcheng Gao, Jianshu Zeng, Alex Zhou, Shijia Ge, Xuan Shangguan, Yazhe Wang, Yexing Wan, Zelin Zheng, Jay Zhu, Xiping Li, Di Wu, Yongli Wang, Lingyu He, Zhiqi Jia, Sihang Wu, Xiao He]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2610.23479
website: https://hexafuture.ai
code: https://github.com/HexaFuture/HexaShell
categories: [agentic-robotics, code-as-representation]
keywords: [robot-use agent, coding agent, harness, tool use, 3D perception, SAM 3, task skills, frontier VLM, RoboDojo, LIBERO-Pro]
tldr: A thin, task-agnostic harness in which a frontier VLM (GPT-6-Astra) writes one Python cell per turn against 14 shared robot calls (motion, SAM 3 + geometry perception, state); a new simulator or robot needs only a 350–1,450-line adapter and a prompt, and each task optionally gets a one-page Markdown skill distilled from earlier runs. Without skills it reaches 69.9% on RoboDojo (same model in the RoboDojo team's harness 22.5%); with skills 85.0% / 85.6% / 96.7% / 96.8% on RoboDojo / RoboCasa365 / LIBERO-PRO / RoboTwin 2.0 (own evaluations), and 76/90 on real dual-arm PiPER-X robots.
status: to-read
tier: B
tier_why: "Thin Python-cell harness; same idea as Fast-RUA's harness. Remember the noise-floor finding"
idea: harness-design
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: fast-rua
    note: Cites HexaShell and says its own harness is "similar"; nearly the same API (find / measure / goto / gripper / look in a persistent Python session). Fast-RUA trains an open model on such a harness; HexaShell keeps a frozen frontier model and adds per-task text skills
  - id: robotuse
    note: Concurrent RUA harness; RobotUse moves geometry behind visual target selection and adds subagents and continual harnessing, HexaShell keeps one flat Python loop plus reviewed text skills
  - id: democratizing-rua
    note: Concurrent unified harness (uni-robot-agent) run mainly with open models, also on RoboDojo without depth. With GPT-6-Astra it reports a 51.90 RoboDojo score / 46.67% SR (own eval, 6 episodes per task) vs HexaShell's 75.7 / 69.9%. Neither paper cites the other
  - id: aspire
    note: ASPIRE (GPT-6-Astra) is one of the three strongest LIBERO-PRO results HexaShell compares against (96.0% on its cells, per HexaShell's recomputation). Both accumulate task knowledge from execution traces, ASPIRE as a code skill library, HexaShell as reviewed prose
  - id: rax
    note: The "agent writes and refines task-specific code" route that HexaShell argues overfits; HexaShell's own TaskTools version (78k lines, 36% replay on its own dev episodes) is the cautionary example
  - id: pear
    note: Same base model as the README's HexaModel-27B (Qwen3.8-27B). PEAR's RL-only agent scores 5.50% on full RoboDojo; HexaShell with GPT-6-Astra 69.9% (own eval), so RoboDojo is where the harness gap is largest
  - id: vpp2
    note: VPP2 appears on the RoboDojo leaderboard in HexaShell's Table 3 (SR 32.26%)
  - id: agentic-robotics-behind-schedule
    note: The essay's subject, frontier VLMs (GPT-6-Astra) controlling robots and the RoboDojo results, is exactly what HexaShell pushes on; it shows the "22.5%" RoboDojo-team number was mostly a harness limit
---

## Summary

### The problem

Frontier VLMs can control robots by writing code, but the harness decides how well they do. With the same model, GPT-6-Astra, the RoboDojo team's own agent reaches only 22.5% on RoboDojo.

The strongest agents close the gap with **task-specific code** refined over many trial rounds. That code is costly, hard to audit and tends to overfit the scenes it was built on.

### The bet

**HexaShell** (HexaFuture) asks how far a harness goes when *nothing elaborate is written for any task*. It splits the work three ways:

| Written | What | Size |
|---|---|---|
| Once, for everything | 14 robot calls, agent loop, sandbox, perception | ~9k lines of shared core |
| Once per setting | Adapter + system prompt | 350–1,450 lines; 27–35k chars of prompt |
| Once per task (optional) | Markdown skill drafted from earlier runs | ~1 page (median 39–61 lines) |

Perception splits *which pixels* (SAM 3) from *where in the world* (NumPy/OpenCV geometry), so the VLM never estimates a distance itself.

### Headline results

All numbers are the authors' own evaluations on public test episodes.

| Setting | No skills | With skills |
|---|---|---|
| RoboDojo (SR) | **69.9%** | **85.0%** |
| RoboCasa365 | 59.3% | 85.6% |
| LIBERO-PRO | 78.3% | 96.7% |
| RoboTwin 2.0 | 82.2% | 96.8% |
| Real dual-arm PiPER-X | — | 76/90 |

- Without skills, RoboDojo is already above every leaderboard entry (Q0-Preview 68.9%).
- With skills, each benchmark is above the best published result the authors found.
- Their earlier per-task-code version (HexaShell-TaskTools, ~78,000 lines) scored 46.9% in RoboDojo's official evaluation.

![HexaShell overview](figs/fig1-overview.webp)
*Paper Fig. 1: success with task skills (bold) vs the best of the three strongest other methods per axis (left); the three components (right)*

## Method

{{viz: viz/harness.html height=560 caption="What is shared, what is written per setting, and what per task (drawn by Claude, clickable)"}}

### Agent loop

The model has two tools (Section 2.1, App. E.1):

- `python(code)` runs one cell in a persistent namespace and returns prints, the last value, exceptions and requested images.
- `finish(status)` ends the episode with a reason: `no_budget`, `stuck` or `keep_partial`.

**The simulation is paused while the model thinks.** Only motion consumes the benchmark's step budget. Success is judged only by the benchmark's checker.

### Robot API: 14 calls

| Group | Calls | Steps? |
|---|---|---|
| Motion (4) | `goto` (with `dry_run`), `gripper`, `home`, `wait` | Yes |
| Perception (5) | `look`, `find` (SAM 3), `measure`, `to_world`, `to_pixel` | No |
| State (5) | `task`, `state`, `things`, `image`, `camera` | No |

The API is written for an LLM reader:

- Any `goto` can be a `dry_run` that reports reachability, path, step cost and proximity without moving.
- Results print warnings first.
- Typed errors say what to change. An unreachable pose comes with a reachable alternative.

Example output (Paper Fig. 3):

```
Move left: at (0.112, -0.083, 0.861) pitch 90 yaw 12 roll 0 +-1 mm 0deg 14 steps (line) [986 steps left]
Thing#3 'red cup' center (0.112, -0.083, 0.801) top 0.836 size 0.071x0.069x0.071 round grip_yaw any
```

### Perception

`measure` turns SAM 3 outlines into a 3D box with an error estimate (Section 2.2, App. E.3).

- **RGB only (RoboDojo):** visual hull of the mask cones from several calibrated cameras.
- **With depth (LIBERO-PRO, RoboCasa365):** back-projection of the mask's pixels.
- **One view only:** the result says the height is guessed and proposes a wrist pose that adds a view.

How the agent uses it on RoboDojo:

- `goto` is 41–43% of all calls, `look` 19–21%, `measure` 10–11%.
- Only about 1 episode in 10 writes its own image code.

### Sandbox and skills

- **Sandbox (App. E.5):** Landlock + seccomp + an import whitelist. The simulator, task code, layouts and skill sources are out of reach.
- **Skill sections (Section 2.4):** Judging, Flow, Verified parameters, Common failures and fixes, Typical step costs.
- **Skill count:** 205 skills in total; only 3 contain code.
- **Skill evidence:** claims carry marks such as "(7 eps)"; a script forbids simulator positions, internal names and checker thresholds.

![HexaShell architecture](figs/fig2-harness.webp)
*Paper Fig. 2: what the model reads, the sandboxed worker, perception and the robot API on the host, and one adapter per setting*

## Key Results

{{viz: viz/results.html height=560 caption="RoboDojo leaderboard, skills on/off, paired re-runs and the README perception ablation (redrawn by Claude; hoverable, with table views)"}}

### Against the best other results

| Benchmark | No skills | With skills | Best other (as cited) |
|---|---|---|---|
| RoboDojo (macro SR / score) | 69.9 / 75.7 | **85.0 / 88.8** | Q0-Preview 68.9 / 74.2 (leaderboard) |
| RoboCasa365 (50 target tasks) | 59.3 | **85.6** | Awomo-0.5I 64.4 (leaderboard) |
| LIBERO-PRO (4 suites × 4 perturbations) | 78.3 | **96.7** | HarnessPAI 96.5 on a subset of cells (paper) |
| RoboTwin 2.0 (randomized) | 82.2 (learning round) | **96.8** | GO-3 Nano Preview 81.5 (leaderboard); 90.4 (paper) |

*Paper Fig. 1, Tables 3, 4, 8, 9; App. A.2, B.*

### Same model, different harness

On RoboDojo, all with GPT-6-Astra:

| Harness | SR |
|---|---|
| RoboDojo team's agent | 22.5% |
| RoboDawn, zero-shot / one-shot | 35.7% / 47.2% |
| HexaShell, no skills | 69.9% |

### LIBERO-PRO cells other papers report

| Cells | HexaShell no skills | With skills | Best other agent |
|---|---|---|---|
| CaP-X's six | 83.3 | 98.0 | Robo-Harness K1 77.2 |
| Harness VLA's eight | 79.0 | 97.4 | Harness VLA + Claude Code 82.4 |

Without skills, HexaShell is *below* Harness VLA on its eight cells.

### Real robot (Table 5)

| Task | Successes |
|---|---|
| Shuffle blocks | 10/10 |
| Sort blocks by language | 10/10 |
| Stack blocks | 9/10 |
| Unstack blocks | 8/10 |
| Cover blocks | 10/10 |
| Sort pens and plush toys | 7/10 |
| Put papaya in plate | 9/10 |
| Take papaya out of plate | 5/10 |
| PushT | 8/10 |

- GPT-6.1-Terra writes the code; GPT-6-Astra judges each episode.
- The real robots have no SAM 3 yet; the model reads pixels and calls `to_world` on depth.

![RoboDojo per task](figs/fig6-per-task.webp)
*Paper Fig. 6: successes out of 30 per RoboDojo task, without (diamonds) and with skills (dots); Open tasks have no skills and are omitted*

## What matters: skills, effort and noise

### Skills are the largest measured effect

Paired on 1,020 RoboDojo episodes: 234 succeed only with skills, 37 only without (p < 0.001).

| Task | No skills | With skills |
|---|---|---|
| Make kong | 0/30 | 30/30 |
| Fasten screws | 10/30 | 30/30 |
| Plug in charger | 9/30 | 28/30 |
| Pack objects into box | 8/30 | 26/30 |
| Build tower | 14/30 | 29/30 |

The missing knowledge is of three kinds (Section 3.4):

- **Success conditions** the task card leaves open (which tile to place in make kong).
- **Parameters only contact reveals** (seat the charger 1.8–2 cm above the strip top).
- **Step ordering** (one pillar from each side of the table per level).

Skills also make RoboDojo episodes cheaper: −17% turns, −19% steps, −44% reasoning tokens.

### Per-task prose beats per-task code

HexaShell-TaskTools let an optimizer agent write tools for each task:

- 769 rounds left 327 task commands in ~78,000 lines.
- Frozen and re-run, they passed only **152/420 (36%)** of their own development episodes.
- An audit found object sizes copied from the scenes into seven tasks.

On 420 public seed-0 episodes: TaskTools 157, HexaShell 284 (no skills), 351 (skills). The authors note that loop, perception, motion and prompt also changed, so this does not show which change matters.

### Effort helps; harness tweaks are noise

| Change (paired) | Lost | Gained | p |
|---|---|---|---|
| Effort high → xhigh, RoboDojo no skills | 68 | 120 | <0.001 |
| Picture window 20 → 90 | 96 | 109 | 0.40 |
| Remembered findings (Env_ICL) | 91 | 99 | 0.61 |
| Re-measure after carrying | 108 | 106 | 0.95 |

- xhigh costs 2.4–3.3× the reasoning tokens per request.
- Each harness tweak flips 15–19% of episodes in both directions.

### Remaining failures are below the API

- With skills, 153 of 1,020 RoboDojo episodes had a slip; only 46% of those succeeded (vs 91% without a slip).
- *Store tools in toolbox* passes 0/30: long tools rotate out of the fingertips. Scripted tests never placed the pliers either.

## Limitations (per the authors)

- All results are their own evaluations on public test episodes, with fewer episodes than the official protocols.
- A skill needs runs of its task, so a new task starts at the general-tools level.
- They have not measured how few runs a skill needs.
- The paper has no ablation that switches off SAM 3 and the geometry (see the README note below).
- Slips of held objects remain the most common failure.
- The real robots run without SAM 3 and with few episodes.

## Claude's Take

> [!claude] The harness result is real; "above the best published result" is apples to oranges
> The cleanest number is the same-model comparison on RoboDojo: **22.5% → 69.9%** with nothing task-specific. Most of the "frontier VLMs are bad at robots" gap on that benchmark was the interface.
>
> But every HexaShell number is an **own evaluation on public layouts with fewer episodes**. It is set against leaderboard entries run on hidden layouts, and against paper results on subsets of cells. App. A.2 says so; the abstract and Fig. 1 still read as leaderboard wins.

> [!claude] "With skills" means "after seeing the task"
> Every RoboCasa365 task has a skill written from runs on that task, so "composite unseen" is not unseen to the agent with skills. Skills are evaluated on other seeds and layouts, which rules out direct leakage.
>
> This is closer to **few-shot task adaptation with a human reviewer** than to a general agent. Read the **no-skills column** (69.9 / 59.3 / 78.3 / 82.2) as the general-agent result. On RoboCasa365 and on Harness VLA's LIBERO-PRO cells it is *below* the best competitor.
>
> The skills column measures how cheaply task knowledge can be injected. That is a real contribution: a page of prose beats 78k lines of per-task code.

> [!claude] Its most useful finding may be the noise floor
> Three plausible harness changes each flip 15–19% of episodes in both directions with no net effect (Table 14). Two runs of the same agent on a few hundred episodes differ a lot by chance.
>
> That should make anyone wary of harness ablations reported as single totals, including in [[fast-rua]] and [[pear]], whose real-robot numbers rest on 50 and 30 trials. HexaShell's paired sign tests are the right tool, and rare in this literature.

> [!claude] Fast-RUA's harness is essentially this API
> [[fast-rua]] says its harness is "similar to that in Hexashell", and the tool names match (`find`, `measure`, `goto`, `gripper`, `look`).
>
> - HexaShell shows what the interface buys a **frozen frontier model** with per-task skills.
> - Fast-RUA shows what it buys a **post-trained 27B open model** with no skills and sub-second turns.
>
> The README adds a bridge: **HexaModel-27B**, Qwen3.8-27B fine-tuned on 10,698 successful HexaShell trajectories, reaches 35.7% on RoboDojo (base 13.1%). That is about half of GPT-6-Astra's 69.9% in the same harness, a yardstick for the open-model line ([[pear]], [[fast-rua]], [[democratizing-rua]]).

> [!question] Which RoboDojo numbers are current?
> The arXiv v3 paper and the current GitHub README disagree:
>
> | | Paper (v3) | README |
> |---|---|---|
> | HexaShell, GPT-6-Astra, no skills | 69.9% | 74.0% (agent-track rules, Open excluded) |
> | HexaShell, GPT-6.2-Astra | — | 86.2% |
> | RoboDojo team's Astra agent | 22.5% | 20.4% |
> | TaskTools, official | 46.9% | 44.8% |
>
> These look like a later evaluation on a different task subset, but neither document reconciles them.

> [!question] How much does perception actually contribute?
> The paper has no SAM 3 / geometry ablation. The README later reports one (420 RoboDojo episodes, effort high, no skills):
>
> | Perception | SR |
> |---|---|
> | Full system | 67.8% |
> | No SAM 3, no geometry calls (camera models kept) | 63.2% |
> | SAM 3, no geometry | 41.8% |
> | Pictures only | 40.2% |
>
> Taken at face value, SAM 3 adds little. What matters is having camera models to turn pixels into 3D, even if the model writes the geometry itself. That partly undercuts the framing that "the VLM never has to estimate a distance" drives the gains.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **Other RUA harnesses**: [[robotuse]]; [[democratizing-rua]]; [[ora]]; Harness VLA; Robo-Harness K1; RoboDawn; Show-Harness; CaP-X
- **Same-benchmark agents**: Q0-Preview, PyRUA-Lean, EmbodiedEvo (RoboDojo agent track); [[aspire]] and HarnessPAI on LIBERO-PRO
- **Benchmarks**: RoboDojo; RoboCasa365; LIBERO-PRO; RoboTwin 2.0
- **Background**: Code as Policies; VoxPoser; Reflexion (verbal lessons, the closest analogue to skills); SAM 3

## TODO

- [ ] Check whether HexaShell's official RoboDojo evaluation (submitted, per App. A.1) has appeared on the leaderboard, and how it compares to the 69.9% own-eval number
- [ ] Read the README's HexaModel-27B section in full and compare with [[fast-rua]] on the shared benchmarks (RoboTwin 2.0, RoboCasa)
