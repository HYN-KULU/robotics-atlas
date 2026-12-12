---
type: paper
title: "Embodied Turing Machines: Stateful Code for Robot Recursive Self-Improvement"
short: Embodied Turing Machines
authors: [Kairui Hu, Siyuan Hu, Fangzhou Hong, Zhaoxi Chen, Ziwei Liu]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2610.12369
website:
code:
categories: [code-as-representation, agentic-robotics]
keywords: [code as policies, coding agent, self-improvement, explicit state, skill library, model-free execution, RoboDojo, bimanual manipulation, data generation]
tldr: Treats robot + world as a Turing machine whose tape is the measured state, and lets Claude Opus 5.5 coding agents write and improve, offline, a shared Python library (~66k lines) that measures that state from RGB and proprioception and makes every decision with no VLM or VLA at run time (Code-Only-as-Policy, COAP). On RoboDojo's 42 bimanual tasks it scores 70.24% vs 31.38% for the previous best (PhysicalRSI). The code relies on the benchmark's published cameras, meshes and object sizes, and the results are simulation-only.
status: to-read
tier: B
tier_why: "Agents grow a large perception library offline; mostly task-specific code"
idea: agent-as-engineer
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: harness-vla
    note: One of the two "Agent Harness" designs COAP argues against (model in the loop, task memory as text); COAP replaces the memory with code variables and drops the VLA
  - id: openrua
    note: Opposite end of the same idea. OpenRUA has the agent write fresh code in every episode and keeps nothing; COAP writes code once per task, keeps it in a shared library and runs it with no agent
  - id: aspire
    note: Closest prior work. Coding agents also distil a persistent skill library offline, but on top of SAM/Molmo perception primitives; COAP measures state with its own NumPy/OpenCV code
  - id: cap-x
    note: Cited as code-as-policy with skill discovery; CaP-X's privileged S1 tier shows the same "accurate state makes code work" effect that COAP builds on
  - id: rax
    note: Also compiles exploration into a standalone program that runs without the agent
  - id: vpp2
    note: VPP2-Preview is a WAM baseline in COAP's RoboDojo table (25.62%); the VPP2 paper itself reports 32.26% on RoboDojo
  - id: agentic-robotics-behind-schedule
    note: The essay is about frontier VLMs as direct robot controllers (GPT-6 Astra) and sets coding agents aside; COAP takes the opposite route, using the model only offline, and scores 70.24% vs GPT-6 Astra's 22.48% on RoboDojo
  - id: cleo
    note: Same conclusion that the agent should build the controller rather than be it; Cléo distils into a VLA, COAP keeps the controller as code
---

## Summary

### The framing

A Turing machine has a tape and fixed rules. The paper maps a robot onto it:

| Turing machine | Embodied Turing Machine |
|---|---|
| Tape | Robot state + environment state (poses, sizes, relations) |
| Internal state | Task state (stage, retries, remembered facts) |
| Rules | The policy, written as code |

If the tape can be read accurately, the rules can be plain code. A new episode changes only the tape, so the same program runs every episode.

### Code-Only-as-Policy (COAP)

- Code measures and tracks the state from three RGB cameras and proprioception.
- Code makes every decision from that state.
- No VLM, VLA or agent runs at test time.
- Coding agents (Claude Opus 5.5) write and improve the code offline, in a closed loop with no human in it.
- All tasks share one layered library; a new task reuses, inherits or extends it.

### Headline numbers

| Result | Value |
|---|---|
| RoboDojo, 42 bimanual tasks | **70.24%** success (progress score 75.45) |
| Previous best (PhysicalRSI, agent + VLA) | 31.38% |
| Best WAM / VLA on the leaderboard | 29.64% / 27.96% |
| Share of code a new task runs that comes from the library | 83% |
| Median decision time | 0.3 ms on a CPU |

![COAP overview](figs/fig1-overview.webp)
*Paper Fig. 1: the Embodied Turing Machine (state as tape, code as rules), the three ways to act (VLA, agent harness, code only), the offline development loop, and RoboDojo results*

## Method

{{viz: viz/pipeline.html height=600 caption="The offline development loop and the frozen runtime (click a stage), and how the library's lines compare with what new tasks actually run (drawn by Claude from the paper)"}}

### The state (Sec. 3.1, 3.2)

Three parts, with the same form in every task:

- **Environment state**: pose, size and category of each object, plus relations such as "on top of". Each record stores its error, source and time.
- **Robot state**: joint angles, end-effector poses, gripper openings and reachable poses, from proprioception every step.
- **Task state**: current stage, arm per object, retry counts and anything to remember (e.g. the colour under each cup).

### Perception is ordinary code

Built on NumPy and OpenCV, with no learned model:

1. Project the robot mesh into the image with the measured joints and mask it out.
2. Pixels that differ from the table colour form candidate regions.
3. Intersect boundary-pixel rays with the table plane to place each candidate.
4. Fit the known 3D shape of the object over position and yaw; keep the best overlap.
5. Re-measure with a wrist camera before millimetre-precision approaches.

Camera models, robot meshes, object shapes and table height come from the benchmark's published assets. The paper treats them as constants ("part of the rules").

### The library (Sec. 3.3, Appendix Table 7)

| Layer | Holds | Lines | Used by (of 40 tasks) |
|---|---|---|---|
| Task programs | order, parameters, special cases | 23.5k | 2.5% |
| Object families | what an object is, how to hold it | 28.5k | 18% |
| Manipulation | pick, carry, place, push; grasping | 5.4k | 78% |
| Perception | look, measure, confirm | 5.3k | 100% |
| Motion | IK, planning, collision | 3.3k | 100% |

Grasping is written by method, not by object: top (28 tasks), side (6), handle (3), rim (3), edge (4), cloth pinch (1).

A new task extends the library in one of three ways:

- compose existing modules;
- inherit an existing task and override one decision;
- add a **default-off parameter** to a shared function, so every other caller runs identical code (Eq. 3).

### The improvement loop (Sec. 3.4)

1. Run the current code θk on agent-chosen development layouts; every step's state is recorded.
2. Agents compare the recorded state with simulator ground truth and videos to find the faulty variable or rule.
3. Each agent proposes a diff in its own git worktree; the diffs run as parallel branches.
4. CPU checks: a numeric dry run of every stage, and IK/collision checks at every waypoint.
5. Branches are scored on a separate validation split. A branch is merged only if it beats its parent by ≥ 4 of 30 episodes (Eq. 5).

Test layouts are never used in development.

![COAP development, shared library and execution](figs/fig3-coap.webp)
*Paper Fig. 3: development loop run by coding agents (left), the shared library (middle), and code-only execution on a CPU (right)*

## Key Results

{{viz: viz/results.html height=560 caption="RoboDojo leaderboard by dimension, all 42 tasks, success by task length, explicit state and recovery, branching and error classes (redrawn by Claude from the paper; hoverable, with table views)"}}

### RoboDojo (Table 2)

| System | Memory | Precision | Open | General. | Long-Hor. | Overall SR |
|---|---|---|---|---|---|---|
| **COAP** | **89.9** | **75.1** | **64.1** | **65.7** | **56.4** | **70.24** |
| PhysicalRSI (agent + VLA) | 46.6 | 32.5 | 24.9 | 15.6 | 37.3 | 31.38 |
| Awomo-0.5 (best WAM) | 41.2 | 33.5 | 22.9 | 23.8 | 26.8 | 29.64 |
| Simate-beta (best VLA) | 33.0 | 26.9 | 8.5 | 27.9 | 43.4 | 27.96 |
| GPT-6 Astra | 38.7 | 4.0 | 31.0 | 30.5 | 8.2 | 22.48 |
| π0.5 | 4.7 | 5.5 | 1.7 | 8.2 | 14.7 | 6.93 |

- 3 seeds × 50 layouts per task, official evaluation client.
- Overall SR is the mean of the five dimension averages. The plain mean over 42 tasks is 68.9% (Claude's computation from Table 9).

### Per task (Table 9)

- 22 of 42 tasks are at ≥ 85%.
- 8 are below 30%, including two tasks with no program at all (`plug_in_charger`, `store_tools_in_toolbox`: 0%).
- Generalization tasks: 77.3% on standard layouts vs 54.1% on randomized ones (new objects, rooms, up to 20 distractors).

### Validation vs test (Appendix B)

| Split | Standard layouts | Randomized layouts |
|---|---|---|
| Validation | 76.7% | 55.2% |
| Test | 74.9% | 52.8% |

On the 40 tasks with a program.

### By task length (Table 4)

| Step limit | Tasks | COAP | Agent Harness | VLA | GPT-as-policy |
|---|---|---|---|---|---|
| 200–500 | 12 | 78.1 | 47.3 | 21.9 | 26.5 |
| 550–800 | 15 | 78.4 | 30.6 | 38.0 | 26.9 |
| 900–1900 | 15 | 52.0 | 13.2 | 22.1 | 14.8 |

## What matters: the analyses

### Explicit state (Sec. 4.3.1)

- Memory tasks: COAP 90% vs Agent Harness 47% vs VLA 33%. Values stay in variables when objects are covered.
- Precision tasks: 75% vs 33% vs 27%.
- The same program scores 63% on its own RGB measurements and 83% on simulator oracle state. Each measurement fix narrows this gap.

### Recovery (Table 3)

In validation episodes where something went wrong:

| Outcome | Share |
|---|---|
| Reattempted, succeeded | 12% |
| Reattempted, failed | 22% |
| Noticed, reported, stopped | 42% |
| Hit the step limit | 1% |
| Not reported (believed done) | 22% |

### Extensibility (Sec. 4.3.3, Appendix A.2)

- Four new tasks were developed from scratch after the library was frozen. Average validation success reached 47% within 15 hours.
- In Fig. 14's examples, 78–99.5% of the code a new task runs comes from the library, and each new task changed 0 lines in existing files.
- Old tasks whose code did not change: 78.4% → 79.9% (Cochran–Mantel–Haenszel p = 0.16). The test can only rule out a regression of about 4 points or more.

### Branching (Fig. 10)

- Of 36 single-change branches, 17% were accepted, 36% made things worse.
- With 8 branches per round: 77% chance of an accepted change, +12.4 points expected gain, 2.3 h wall-clock for 18 GPU-hours.
- With 1 branch per round: 17%, +2.5 points.

### Error analysis (Fig. 11)

| Class | Share of failures | Example |
|---|---|---|
| Perception error | 35% | A dartboard recognized as the headset |
| Contact error | 27% | A shirt hem slips out of the jaws |
| Incomplete logic | 29% | A push stops although its own check fails |
| Poor code design | 8% | A fixed size threshold filters out a small watch |

![Error classes](figs/fig11-errors.webp)
*Paper Fig. 11: the four error classes, each with two frames of a failed episode and the fix*

## Limitations (per the authors)

- **Simulation only.** Perception relies on the benchmark's public cameras, robot meshes and object sizes, which the authors call "a major limitation". On a real robot these would have to be measured, and grip widths and carry speeds re-tuned.
- **Offline development cost.** Every new task needs development time, unlike a model such as GPT used directly as a policy.
- **Generalization.** Some code has hard-coded values; randomized layouts drop to 54.1%.
- **Task-specific logic.** COAP still needs some task-specific code, though the authors note harnesses also use task-level memory.

## Claude's Take

> [!claude] The "shared library" is mostly task-specific code
> The 83% figure is the share of *executed* code from the library. By lines, it is the other way round:
>
> - task programs + object families: 52k lines, each module used by few tasks;
> - shared manipulation, perception and motion: 14k lines.
>
> That is roughly 1,300 lines per task beyond the shared core. COAP is closer to "an agent-written, hand-engineered controller per task" than to a general policy.
>
> That is still a strong result. But the comparison with VLAs, which use one set of weights for all tasks, is not like for like.

> [!claude] The perception advantage comes partly from benchmark assets
> Shape fitting uses the exact meshes, object sizes, camera models and table height published with RoboDojo. During development the agents also compare measurements with simulator ground truth.
>
> None of this is used at test time, so it is within the rules. But it is privileged knowledge a VLA never gets, and it explains a lot of the Precision margin (75 vs 33).
>
> The 63% → 83% oracle gap shows that even with exact models, RGB measurement is the main bottleneck. On a real robot with unknown objects, this part of the system would need to be rebuilt.

> [!claude] The real contribution is the software-engineering loop, not the Turing-machine framing
> The useful pieces are concrete:
>
> - explicit, timestamped state records that make failures traceable;
> - default-off parameters as a no-regression guarantee for other tasks;
> - parallel branches with CPU pre-checks and a noise-aware acceptance margin.
>
> Together these let coding agents improve a 66k-line robot controller with almost no regressions. [[aspire]] has a similar skill-distillation loop but keeps learned perception. [[openrua]] keeps nothing between episodes.

> [!claude] The headline compares one-off engineering with general policies
> The 70.24% vs 31.38% gap is real on this benchmark. But the costs are not comparable:
>
> - COAP pays a large offline development cost per task, which the paper does not total up (only 15 h for the four new tasks, and 18 GPU-hours for one branching experiment).
> - Baselines are leaderboard entries, not re-run under the same conditions.
>
> The long-task results (52% vs 13% for the Agent Harness on 900–1900-step tasks) are the strongest evidence for the "no model in the loop" argument.

> [!question] How much total agent time and compute went into the library?
> The paper gives timelines for four new tasks and one branching experiment, but no total for building the 66k-line library across 40 tasks. Without it, "cheap at run time" is only half the cost picture.

> [!question] Which leaderboard entry is VPP2?
> This paper lists VPP2-Preview at 25.62% overall. The [[vpp2]] paper reports 32.26% on RoboDojo, which would beat PhysicalRSI's 31.38% "state of the art". The two may be different submissions or leaderboard dates.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **Code policies with outside state**: RHO ("Your coding agent is secretly a roboticist"); EmbodiedSWE
- **Code written online per episode**: PyRUA-Lean ("Fewer tokens, better action"); Skill2Real; Code as Policies
- **Agent harnesses on RoboDojo**: PhysicalRSI 1.0; "An unexpected robot policy" (GPT-6 Astra on RoboDojo); Show-Harness
- **Self-improvement loops**: RoboRSI (Noematrix); Voyager
- **Benchmark**: RoboDojo

## TODO

- [ ] Check whether code or a project page has been released (none listed on arXiv v1)
- [ ] Compare against the RoboDojo leaderboard to see where VPP2 and COAP stand on the same date
