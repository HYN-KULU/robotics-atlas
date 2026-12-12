---
type: paper
title: "OpenRUA: Robot-Use Agents Are Zero-Shot Visuomotor Policies"
short: OpenRUA
authors: [Zhaoyang Chu, Earl T. Barr, Claire Le Goues, Peter O'Hearn, Mark Harman, Federica Sarro, He Ye]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2610.02459
website: https://openrua.sh
code: https://github.com/terminalworld/OpenRUA
categories: [agentic-robotics]
keywords: [robot-use agent, coding agent, harness, ROS 2, code as policies, zero-shot, LIBERO-Pro, CaP-Bench, RoboCasa365, test-time compute]
tldr: Gives an off-the-shelf coding agent (Claude Code or Codex) nothing but a terminal on the robot's native ROS 2 stack plus a workspace of docs and six starter scripts, and lets it write its own perception and control programs during each episode. With Claude Opus 5 it scores 99.0% on CaP-Bench, 87.0% on LIBERO-PRO (91.8% on the six Object/Spatial/Goal cells) and 39.4% on RoboCasa365, with no demonstrations, prior experience or success oracle. Simulation only; ~$8–22 per LIBERO-10 episode at list prices.
status: to-read
tier: B
tier_why: "'Zero abstraction' over raw ROS 2; the advantage mostly disappears against same-model baselines"
idea: harness-design
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: aspire
    note: Main "agent over primitives" baseline (Opus 4.6 numbers). ASPIRE's own paper shows that with the same Opus 5 it reaches 99% on the same seven CaP-Bench/Robosuite tasks and 96.4% on LIBERO-Pro Object/Goal/Spatial, which OpenRUA does not cite
  - id: harness-vla
    note: Main "agent orchestrates a frozen VLA" baseline on LIBERO-PRO (87.7 vs 91.8, six cells) and RoboCasa365 (48.6–57.1 vs 39.4 overall, but 13.8–15.0 vs 28.1 on unseen composites)
  - id: cap-x
    note: Source of CaP-Bench and of the CaP-Agent0, human-expert and VLA rows in Table 1; OpenRUA argues against CaP-X's primitive API
  - id: rax
    note: Same thesis (frontier coding agent + generic tools, no demos) but RAX compiles a standalone program after exploration, while OpenRUA re-solves every episode from scratch; not compared
  - id: fast-rua
    note: Opposite design point. Fast-RUA trains a 27B open model to use a fixed 3D-tool harness at <1 s per decision; OpenRUA uses frontier agents with no fixed tools at ~100 turns per episode. Fast-RUA lists OpenRUA in its related work
  - id: cleo
    note: Cléo argues the agent should build the stack rather than be the controller, citing ~74 s of inference per success; OpenRUA is the agent-as-controller extreme and only works because simulation pauses during deliberation
  - id: agentic-robotics-behind-schedule
    note: The essay's open problem of real-time control applies directly; OpenRUA's limitations section concedes its evaluation does not capture inference latency
  - id: embodied-turing-machines
    note: Both treat code as the universal robot interface; ETM keeps state across episodes for self-improvement, OpenRUA deliberately keeps none
---

## Summary

### The question

Do **robot-use agents (RUAs)** need bespoke harnesses? Prior systems give the agent either perception/control primitive libraries ([[cap-x]], [[aspire]]) or learned policies wrapped as tools ([[harness-vla]]).

OpenRUA asks whether a frontier coding agent can instead drive the robot through the same software stack a human engineer uses.

### The harness

**OpenRUA** (UCL / CMU, the TerminalWorld group) is a "zero-abstraction" harness. The coding agent gets:

- a terminal on the robot's onboard computer with **ROS 2** (`ros2cli`, `rclpy`);
- a workspace directory with a README, a generated `machine.yaml`, four docs and six small starter scripts.

Two framings:

- **Perception as file I/O.** The agent saves RGB/depth/joint/force messages to files and reads images with its own file tool.
- **Manipulation as coding.** The agent writes `rclpy` programs that send trajectory, gripper and velocity requests to the robot's controllers.

What it does *not* get:

- no prescribed workflow;
- no task primitives;
- no memory across episodes;
- no access to the benchmark's success predicate.

### Headline numbers

Claude Code + Claude Opus 5, high effort, all in simulation:

| Benchmark | Success |
|---|---|
| CaP-Bench | **99.0%** |
| LIBERO-PRO, 8 cells | **87.0%** (91.8% on the 6 cells others report) |
| RoboCasa365 | **39.4%** |
| RoboCasa365 composites, unseen vs seen | 28.1% vs 26.3% |

### Behavioral analysis

The second contribution is an analysis of 1,500 episodes. The share of episodes in which the agent writes its own:

- metric/geometry programs: 96.80%;
- motion-control clients: 95.87%;
- image-processing code: 72.67%;
- sensor-feedback control loops: 50.13%.

![OpenRUA overview](figs/fig1-overview.webp)
*Paper Fig. 1: an off-the-shelf coding agent operates the robot through ROS 2, reading and writing workspace files*

## Method

{{viz: viz/workspace.html height=560 caption="What the workspace supplies, the two channels, and what the agent builds for itself (drawn by Claude, clickable)"}}

### Workspace as harness (Section 3, Appendix H)

The opening prompt only says: survey the machine, do the task, verify it your own way.

- **Docs**: generic sections on perception, action and working patterns (act → verify, coarse-to-fine motion, approach–grasp–verify), plus a set of machine "facts".
- **Starter tools**: `cam_snap`, `px2world` (pixel + depth → world), `fjt_send`, `gripper_cmd`, `ik_move`, `base_goto`.
- **Memory**: the workspace doubles as within-episode memory (snaps/, scripts/, notes).

### Evaluation setup (Section 4.1, Appendix C)

| Benchmark | Protocol |
|---|---|
| CaP-Bench | 7 tasks × 100 trials |
| LIBERO-PRO | 4 suites × position/task perturbation × 10 tasks × 10 initial states = 800 episodes |
| RoboCasa365 target-50 | 10 seeds per task |

- Images are rendered at 640×480; control is by joint position.
- **Simulation is paused while the agent thinks.**
- Budget: 500 agent turns or 240 min of active wall-clock time.
- Success counts if the predicate holds at any step.
- All baselines are copied from their papers, not re-run. The authors say explicitly these are not controlled comparisons.

### Agents

- Claude Code with Opus 5, Sonnet 5 and Fable 5.1 (high effort).
- Codex with GPT-6 Astra (medium, high).
- The main results use Opus 5 only.

![Agent-built perception on CaP-Bench Nut](figs/fig4-nut-perception.webp)
*Paper Fig. 4: on CaP-Bench Nut the agent (a) reads the overhead image, (b) segments depth by height and back-projects to world coordinates, (c) zooms a crop with a pixel grid to read the handle, (d) checks the grasp with the wrist camera and finger gap*

## Key Results

{{viz: viz/results.html height=560 caption="CaP-Bench, LIBERO-PRO, RoboCasa365, model scaling and cost, and failure causes (redrawn by Claude from the paper, plus same-model ASPIRE numbers from the ASPIRE paper; hoverable, with table views)"}}

### Main table

| Benchmark | OpenRUA (Opus 5) | Best baseline in the paper's table | Notes |
|---|---|---|---|
| CaP-Bench (7 tasks, avg) | **99.0%** | ASPIRE (Opus 4.6) 81.0 · human-expert programs 82.6 | Nut: 100 vs 0 / 1 / 9 for CaP-Agent0 / RHO / ASPIRE |
| LIBERO-PRO, 6 cells (Obj/Spa/Goal × P/T) | **91.8%** | Harness VLA (CC, Opus 4.7) 87.7 · ASPIRE (Opus 4.6) 71.7 | Harness VLA has training, experience and oracle access |
| LIBERO-PRO, 8 cells (+ LIBERO-10) | **87.0%** | Harness VLA (CC) 82.4 | LIBERO-10: P 80, T 65 |
| RoboCasa365 overall / Comp.-Unseen | 39.4% / **28.1%** | Harness VLA (Codex) 57.1 / 13.8 · GR00T N1.5 + target data 51.1 / 42.1 | OpenRUA is lowest overall among the agent systems |
| LIBERO-10, model sweep | Fable 5.1 75.0 · Opus 5 72.5 · Astra (high) 69.0 · Astra (med) 62.5 · Sonnet 5 24.0 | – | 200 trials each; cost per success $11.2–$93.3 |

*Paper Tables 1, 4, 11. Baselines are copied from their papers, with different trial counts and seeds.*

### Test-time compute (Section 4.6, Fig. 8)

Measured retrospectively from when the predicate first held. Opus 5 on LIBERO-10:

| Turns | Episodes solved |
|---|---|
| ≤ 100 | 50% |
| ≤ 150 | 66% |
| ≤ 200 | 70% |

- Curves flatten within about 300 turns.
- GPT-6 Astra goes from 62.5% to 69.0% when effort is raised from medium to high.
- Higher effort is also cheaper per success for Astra ($19.1 → $14.4).

### Cost and turns (Table 11)

- Median turns per episode: 73 (Fable 5.1), 103 (Opus 5), 301 (Sonnet 5).
- Mean cost per episode: $8.4–$22.4 at list prices.
- Output tokens per turn: ~90–122 for Codex/Astra vs 760–1,058 for Fable/Opus.

### Failures (Table 5)

Of 413 Opus 5 failures:

| Class | Share |
|---|---|
| Benchmark criteria or undocumented machine behavior (A/B/C) | 58% |
| Physical limits (D) | 18% |
| Agent errors (E) | 24% |

Examples:

- a drawer pulled 62–136 mm when the predicate needs >140 mm;
- a LIBERO "left moka pot" goal that actually scores the right pot.

![Grasp recovery](figs/fig7-grasp-recovery.webp)
*Paper Fig. 7: the first grasp knocks the ketchup bottle over; the agent detects it from the finger gap and camera, reconstructs the fallen bottle from depth, and re-grasps it*

## What matters: emergent tool building

### Geometry is written, not given

- 90–94% of Cartesian motion targets trace back to coordinates computed by agent-written code (Table 6).
- Depth height-bands appear in 97–99% of episodes (Table 8).
- Centroids, plane fits and connected components are common.
- Multi-camera cross-checks appear in 16–33% of episodes.

### Feedback is mostly between segments, not servoing

- Feedback programs appear in 37–71% of episodes, depending on the task group (Table 9).
- Streaming velocity servos appear in only 3–12%.
- Typical loops: guarded descents in 2 mm steps with a 1.5 N force-change stop.
- Another typical loop: drawer pulls that stop when the finger gap collapses.

### Starter tools serve as references

- Every episode uses `cam_snap`.
- On CaP-Bench, `ik_move` is executed in only 3% of episodes, and read without being executed in 41% (Table 10).

## Limitations (per the authors)

- **Simulation only.** ROS 2 is shared with real robots, but nothing is shown on hardware.
- **Timing.** The simulator pauses during deliberation, so inference latency is not captured.
- **Real time.** Responsiveness, especially for dynamic tasks, is untested.
- **Sensing.** Simulated RGB-D lacks real noise, missing depth and calibration error.
- **Safety.** The failure analysis includes motions that would hit the table. Agent-written stopping conditions are not guaranteed; physical deployment would need independently enforced limits.

## Claude's Take

> [!claude] Against same-model baselines, the "zero abstraction beats primitives" story mostly disappears
> OpenRUA (Opus 5) is compared against [[aspire]] running **Opus 4.6**. The Nut result (100 vs 9) is credited to native force access that primitive APIs lack.
>
> But ASPIRE's own model ablation runs the same seven tasks with Opus 5:
>
> | | ASPIRE (Opus 5) | OpenRUA (Opus 5) |
> |---|---|---|
> | CaP-Bench 7 tasks | 100/100/99/98/100/96/99, mean **99%** (Table 17) | 99.0% |
> | Nut | 98% | 100% |
> | LIBERO-Pro Obj/Goal/Spatial | **96.4%** (Table 21) | 91.8% |
> | LIBERO Long / LIBERO-10 | **82.2%** (Table 23) | 72.5% |
>
> OpenRUA cites ASPIRE but uses only its Opus 4.6 rows. I can't tell whether the Opus 5 ablation was already in the ASPIRE version OpenRUA read.
>
> So with the same model, primitives + debugging are at least as good. The jump comes from the model generation, which ASPIRE's own Opus 4.6 → 5 ablation already showed (Nut 9 → 98).
>
> What OpenRUA does show: you can drop the primitive library *and* the per-task debugging phase and lose only a few points. That is a real and useful result, just not the one in the headline.

> [!claude] "Zero-abstraction" still carries a lot of engineering, now in the docs
> There's no new API, but Appendix H's six docs are full of hard-won simulator "facts":
>
> - the TF arm chain may be disconnected from the world tree, so use the FK service;
> - IK requests hang if they include finger joints;
> - the MoveIt planning frame is the arm base even when headers say world, so leave `frame_id` empty;
> - gripper commands are per-finger, and you should "Command a target width, never 0 against an object";
> - never end the turn while a motion is pending.
>
> These read like lessons from debugging these exact bridges and benchmarks. The paper does not ablate the docs.
>
> The harness engineering hasn't disappeared; it has moved from code to prose. A version without these notes would tell us how much it matters.

> [!claude] This is an offline solver, not yet a visuomotor policy
> The title says "zero-shot visuomotor policies", but each episode is:
>
> - 73–301 model turns;
> - $8–22 at list prices;
> - up to 240 min of wall-clock time;
> - run on a simulator that **stops the world while the model thinks** (Appendix C.2).
>
> Per-episode wall-clock time is never reported.
>
> Compare [[rax]] and [[aspire]], which pay the agent cost once per task and then run a frozen program. Or [[fast-rua]] (<1 s per decision) and [[cleo]] (distil into a ~45 ms VLA). OpenRUA pays the full agent cost on every episode and has no real-robot result.
>
> The interesting evidence is the behavioral analysis: frontier agents now write their own geometry, clients and guarded loops ~95% of the time. That is an argument for what to *distil*, not yet for deploying the agent as the controller.

> [!claude] The failure study is the most transferable part
> Classes A/B are a benchmark audit. 59 of 104 LIBERO-PRO failures end with the agent declaring success under its own (reasonable) reading of the instruction. Examples:
>
> - unstated drawer thresholds;
> - a 22 mm band for the wine-rack bottle;
> - a "left moka pot" goal that scores the right pot;
> - a 55 mm slot for a 100 mm mug.
>
> Demo-trained policies learn these hidden criteria from demonstrations; zero-shot agents can't. This matters for every agent number on LIBERO-PRO, including [[aspire]], [[rax]] and [[harness-vla]].
>
> Caveat: only one model's failures were classified, by the authors, by reading transcripts.

> [!question] How comparable are the RoboCasa365 rows?
> Trial protocols differ (Appendix C.1):
>
> - OpenRUA: 10 seeds for every task group.
> - Harness VLA: 10 for atomic and 5 for composite tasks, after reference-seed exploration.
> - GR00T rows: 30 trials per task.
>
> The "Unseen" composites are only unseen by the benchmark's pretraining set, and the post-trained GR00T row (42.1%) has their target data. So the cleanest claim is OpenRUA's flat Seen/Unseen profile, not any ranking.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **Agents over primitives**: [[cap-x]]; [[aspire]]; RHO ("your coding agent is secretly a roboticist"); RATS ("Playful agentic robot learning"); [[rax]]
- **Agents orchestrating learned policies**: [[harness-vla]]; Pigey ("Addressing the orchestration gap in generalist robots via physical agency"); Zetta; RoboHarness
- **Agents as direct controllers**: VIA (visual interface agent); Show-harness; "Claude plays robotics" (Anthropic); "GPT-6 Astra as an embodied policy"; Robocurve GPT-6 Astra report
- **Concept**: Phillip Isola, "Robot-use agents" (blog, Sept 2026)
- **Benchmarks**: LIBERO-PRO; RoboCasa365; TerminalWorld (same group)

## TODO

- [ ] Check the OpenRUA repo's docs/results.md for any real-robot runs or per-episode wall-clock times
- [ ] Look for a docs-ablation or a same-model (Opus 5) comparison with ASPIRE in a later version of the paper
