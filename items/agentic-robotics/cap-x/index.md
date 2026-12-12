---
type: paper
title: "CaP-X: A Framework for Benchmarking and Improving Coding Agents for Robot Manipulation"
short: CaP-X
authors: [Letian Fu, Justin Yu, Karim El-Refai, Ethan Kou, Haoru Xue, Huang Huang, Wenli Xiao, Guanzhi Wang, Dantong Niu, Fei-Fei Li, Guanya Shi, Jiajun Wu, Shankar Sastry, Yuke Zhu, Ken Goldberg, Linxi "Jim" Fan]
year: 2026
venue: ICML
arxiv: https://arxiv.org/abs/2603.22435
website: https://capgym.github.io
code:
categories: [agentic-robotics, code-as-representation, datasets-benchmarks]
keywords: [code as policies, coding agent, benchmark, CaP-Bench, test-time compute, skill library, visual feedback, GRPO, LIBERO-Pro, sim-to-real]
tldr: A gym (CaP-Gym, 187 tasks over Robosuite, LIBERO-PRO and BEHAVIOR) and benchmark (CaP-Bench, 7 tasks × 8 tiers × 12 models) for LLM agents that control robots by writing code. Removing human-written macros drops every model sharply (Gemini 3 Pro 66 → 28% on a 6-task average), while multi-turn feedback through a text "visual differencing" module wins most of it back. The training-free CaP-Agent0 reaches 68% on low-level primitives and matches human expert code on 4 of 7 tasks; CaP-RL (GRPO on a 7B coder) lifts Lift/Stack on a real Franka from 24/12% to 84/76%.
status: to-read
tier: A
tier_why: "Its abstraction-tier ladder (remove human macros step by step) is the reusable evaluation idea"
idea: harness-design
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: aspire
    note: Builds directly on CaP-Gym's Robosuite tasks and uses CaP-Agent0 as its baseline (18% vs 72% on LIBERO-Pro); adds evolutionary skill discovery on top of the same primitives
  - id: openrua
    note: Reuses CaP-Bench and the human-expert and CaP-Agent0 rows; argues CaP-X's primitive API is the bottleneck (no force access, Nut/Peg at 0) and reaches 99.0% with a raw ROS 2 terminal
  - id: harness-vla
    note: Reports CaP-X as an 18.2% LIBERO-Pro baseline; realizes the "hybrid CaP-VLA" direction that CaP-X lists as future work
  - id: rax
    note: Another coding agent over generic tools with no demonstrations; lists CaP-X as related work but does not compare against it
  - id: enpire
    note: Uses CaP-X-style procedural code for its reset skills, and runs a CaP-X variant as a RoboCasa365 baseline (≈ 27% vs ENPIRE ≈ 77%, read from a figure)
  - id: fast-rua
    note: Same move as CaP-RL (RL on a small open model in a code/tool harness), at larger scale and with real-time latency as the goal
  - id: sft-grpo-primer
    note: Background for CaP-RL's GRPO setup
  - id: code-as-world
    note: Code as an executable representation of the world rather than of the policy; shares the "offload geometry to code" idea
---

## Summary

### The question

Code-as-Policies works well when the agent gets **human-written high-level macros** such as `stack_objs_in_order()`. CaP-X asks how much of that success comes from the agent and how much from the macros.

It also asks what helps when the macros are taken away: more feedback, more test-time compute, or training.

### Four pieces

| Piece | What it is |
|---|---|
| **CaP-Gym** | A REPL-style Gymnasium wrapper over Robosuite (7 tasks), LIBERO-PRO (130) and BEHAVIOR (50): 187 tasks. Each "turn" is one executed code block; the scene is never reset within a trial. |
| **CaP-Bench** | 7 Robosuite tasks × 8 tiers × 12 models, 100 trials per cell, compared against human expert code written with the same primitives. |
| **CaP-Agent0** | A training-free agent: low-level primitives + visual-differencing feedback + a synthesized skill library + parallel candidate generation. |
| **CaP-RL** | GRPO on Qwen2.5-Coder-7B with environment reward, transferred to a real Franka. |

### Headline numbers

- Frontier models trail the human reference by a wide margin once macros are removed (Gemini 3 Pro: 28% vs human 88.5% at S3, 6-task averages).
- CaP-Agent0 reaches **68%** average on the 7 tasks with low-level primitives only, up from 24% for single-turn Gemini.
- CaP-RL lifts the 7B coder from 25/4/30% to **80/44/93%** on Lift/Stack/Wipe in sim, and from 24/12% to **84/76%** on a real Franka.

![CaP-Bench success over model release date, and the CaP-Gym environments](figs/fig1-overview.webp)
*Paper Fig. 1: top, single-turn S4 success of 12 models by release date vs the human-expert line (88.5%); bottom, CaP-Gym's simulators and real-robot tasks*

## Method

### CaP-Bench tiers

The benchmark varies three things independently:

- **Abstraction**: human macros (S1, S2) vs the low-level APIs those macros are built from (S3, S4).
- **Iteration**: one program (S tiers) vs several turns with execution feedback (M tiers).
- **Grounding**: raw images (M2) vs a text description of what changed (M3, M4).

{{viz: viz/tiers.html height=560 caption="The eight CaP-Bench tiers and Gemini 3 Pro's per-task success at each (click a tier)"}}

The Visual Differencing Module (VDM) is a separate VLM (Gemini 3 Pro). At turn 1 it describes the scene. On later turns it describes what changed since the previous image and whether the task looks done.

S1 uses ground-truth object poses and masks. The authors use it as a "reasoning upper bound" that separates planning errors from perception errors.

### The low-level API

The S3/S4 primitives are taken directly from each package's API:

- Perception: SAM 3 text-prompted segmentation, Molmo pointing, depth-to-point-cloud.
- Grasping: Contact-GraspNet grasp sampling.
- Motion: PyRoki IK, `move_to_joints`, gripper open/close.
- Utilities: NumPy, SciPy, OpenCV, Open3D.

The simulated API has **no force or torque primitive**. The real AgiBot G1 API exposes force-wrench readings.

### CaP-Agent0

![CaP-Agent0 architecture](figs/fig7-capagent0.webp)
*Paper Fig. 7: parallel coding agents propose candidates, an ensemble agent merges them, the program runs in a sandbox, and stdout/stderr plus VDM text return as feedback*

Three additions on top of the M4 tier:

1. **Visual differencing.** Feedback is VDM text, not raw images. Raw images (M2) hurt most models.
2. **Skill library.** Gemini 3 Pro reads the function definitions from all successful S3 rollouts (all 12 models, all 7 tasks) and keeps recurring, task-agnostic helpers. The result is 9 functions, e.g. `depth_to_point_cloud`, `pixel_to_world_point`, `select_top_down_grasp`.
3. **Parallel reasoning.** Each turn samples 9 candidate programs. "+1M" uses Gemini at temperatures 0.1–0.9. "+3M" uses 3 each from GPT-5.2, Claude Opus 4.5 and Gemini. A central agent merges them into one program.

### CaP-RL

- Model: Qwen2.5-Coder-7B-Instruct.
- Algorithm: GRPO with environment reward, 50 iterations.
- Training tier: S1 (privileged state), to remove perception noise during training.
- Training tasks: Lift, Stack, Wipe.
- Evaluation: the same three tasks at the non-privileged S2 tier, in sim (100 trials) and on a real Franka (25 trials).

## Key Results

### Summary table

| Setting | Result | Comparison |
|---|---|---|
| CaP-Bench S4, human expert | 88.5% (paper's headline) | 82.6% over all 7 tasks (Claude's computation from Fig. 17) |
| Gemini 3 Pro, 7-task avg | S2 39 · S3 24 · M3 60 · M4 54 | Fig. 6 |
| CaP-Agent0 (+3M), 7-task avg | **68.29%** | Human ≥ on Peg (80 vs 0) and Handover (91 vs 20) |
| LIBERO-PRO, 6 cells | **18.0%** | π0.5 12.8%, OpenVLA and π0 0% |
| BEHAVIOR, task success | Radio 56%, Soda can 72% | Human S3 code 36% / 72% |
| CaP-RL, sim Lift/Stack/Wipe | 80 / 44 / 93% | Base 25 / 4 / 30% |
| CaP-RL, real Franka Lift/Stack | 84 / 76% | Base 24 / 12%, human 92 / 84% |

{{viz: viz/results.html height=600 caption="CaP-X results: model × tier heatmap (pick a task), CaP-Agent0 ablation and per-task comparison, LIBERO-PRO with later papers for context, CaP-RL sim and real, and wall-clock per tier"}}

### Takeaways from the benchmark

- **Abstraction is a crutch.** Every model drops from S1/S2 to S3/S4. Gemini 3 Pro goes from 65.7% (S1) to 28.3% (S3) on the 6-task average.
- **Examples matter at low level.** Removing usage examples (S3 → S4) costs about 20 points on average for most models (Fig. 18).
- **Text feedback helps, images hurt.** M1 (stdout/stderr) beats S2 for most models. M2 (raw RGB) is worse than M1. M3 (VDM text) is best.
- **Low-level + feedback ≈ high-level + feedback.** Gemini at M4 (54%) is close to M3 (60%) and well above S2 (39%).
- **Peg insertion is a perception failure.** With privileged state (S1), o1 reaches 83% and GPT-5.2 79%. Without it, every model is at 0–3%, while human code reaches 80% with the same primitives.

![CaP-Agent0 ablation and per-task performance](figs/fig8-ablation.webp)
*Paper Fig. 8: left, ablation from S3 to +3M; right, per-task CaP-Agent0 vs human vs S3 baseline*

### Wall-clock

Gemini 3 Pro on Cube Stack (Table 9, N = 20):

| Tier | Code generation | Total trial |
|---|---|---|
| S1 | 6.8 s | 12.9 s |
| S2 | 9.6 s | 20.0 s |
| S3 | 23.8 s | 28.4 s |
| M1 | 20.1 s | 60.8 s |
| M3 | 15.8 s | 113.6 s |

A full CaP-Agent0 Robosuite trial takes about 2 minutes.

## The Human Baseline

The human reference is not a one-shot attempt (Appendix K.1):

- 7 of the authors, each with 2+ years of robot programming experience.
- One script per task per tier, using the same primitives as the model.
- Iterated offline by trial and error until reliable.
- Cube Lift and Cube Stack: under a day each.
- Peg Insertion and Two-Arm Handover: **2–3 weeks per task**.

The authors frame the comparison as "static code iterated extensively by a human" vs "an interactive agent that recovers at deployment time".

## Real-World Demos

- **Franka**: CaP-RL Lift and Stack, 25 trials each (numbers above).
- **AgiBot G1**: qualitative, zero-shot CaP-Agent0 runs through a chat UI, with no success rates.
  - Tasks shown: needle in a haystack, mechanical search, math blocks, stacking, pressing an elevator button.
  - Users can type feedback between turns.

## Limitations (per the authors)

- Code is brittle for contact-rich behaviors that need tight visual servoing (insertion, pouring).
- They propose hybrid CaP-VLA policies: the agent handles task logic and recovery, a VLA handles low-level execution.
- IK-only motion with joint-space interpolation is suboptimal; optimization-based, collision-aware primitives are needed.
- LIBERO-PRO failures: SAM 3 confuses similar objects (alphabet soup vs tomato sauce), angled grasps fail, and there is no collision-aware planning.
- Only CaP-Agent0, not all 12 models, is run on LIBERO-PRO and BEHAVIOR, because of cost.

## Claude's Take

> [!claude] The lasting contribution is the tier design, not the agent
> Separating abstraction, iteration and grounding is what made this the shared yardstick. [[aspire]], [[openrua]], [[harness-vla]] and [[enpire]] all report against CaP-Bench, CaP-Agent0 or a CaP-X variant.
>
> The S1-vs-S2 split is the most useful diagnostic. It shows Peg insertion fails at perception, not planning.

> [!claude] The "task-agnostic" skill library is distilled from the test tasks
> The 9 skills come from successful rollouts on the same 7 Robosuite tasks that CaP-Agent0 is then scored on.
>
> The functions look generic (`normalize_vector`, `transform_points`). But `select_top_down_grasp` encodes a strategy that matters for these tasks. The +SL gain (55 → 59) should be read as in-distribution. [[openrua]] marks this as experience access.

> [!claude] Peg at 0% is not evidence that force is missing
> [[openrua]] argues the CaP-X API fails Nut/Peg because it lacks force access. The tier data points elsewhere.
>
> With ground-truth state (S1), models reach 47–83% on Peg. Human code reaches 80% without force using the same non-privileged primitives. The bottleneck is estimating the peg and hole pose from noisy perception.

> [!claude] "Matches human experts on 4 of 7 tasks" compares different things
> CaP-Agent0 runs 9 candidates per turn across three frontier models, with VDM feedback, for about 2 minutes per trial. The human row is single-turn code, iterated offline for up to weeks.
>
> Neither is a clean upper bound for the other. The two tasks where humans win by a lot (Peg 80 vs 0, Handover 91 vs 20) are the contact-rich and bimanual ones.

> [!claude] CaP-RL shows sim-to-real transfer, not generalization
> Training and evaluation use the same three tasks; only the tier changes (S1 → S2).
>
> The result that holds up is transfer: real success is as high as sim or higher (Lift 84 vs 80, Stack 76 vs 44). Code over perception APIs has little to lose crossing the gap.
>
> Real Stack beating sim Stack by 32 points, with 25 trials, suggests the real setup is easier rather than that RL helps more on hardware.

> [!claude] LIBERO-PRO 18% is now a floor
> On the same six cells, later systems in the library score 87.7% ([[harness-vla]], Opus 4.7) and 91.8% ([[openrua]], Opus 5). Protocols differ.
>
> CaP-Agent0 used 2025-era models and no task-specific exploration. Citing "CaP-X 18%" as a coding-agent baseline today mostly measures model age.

> [!question] Which models did the LIBERO-PRO and BEHAVIOR runs of CaP-Agent0 use?
> Section 4.2 and Appendix J describe CaP-Agent0 on LIBERO-PRO and BEHAVIOR but do not say whether these runs used the +3M ensemble or a single model. This matters for cost comparisons with later papers.

> [!question] Is the paper's 88.5% human number a 6-task average?
> Appendix K.1 calls 88.5% the "average success on single-turn tiers". From Fig. 17, the human S2–S4 values average 88.5 only if Re-Stack is left out (82.6 with it). [[openrua]] quotes 82.6.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **Original code-as-policies**: Code as Policies (Liang et al.); VoxPoser
- **Built on or compared with CaP-X**: [[aspire]]; [[openrua]]; [[harness-vla]]; [[enpire]]
- **Agent skill libraries**: Voyager (Wang et al., 2023)
- **Benchmarks used**: LIBERO-PRO; BEHAVIOR-1K; Robosuite

## TODO

- [ ] Check whether the CaP-Gym code has been released (the project page's code link is a placeholder)
- [ ] Find which model(s) CaP-Agent0 used for LIBERO-PRO and BEHAVIOR (not stated in Sec. 4.2 or Appendix J)
