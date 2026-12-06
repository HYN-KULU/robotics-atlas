---
type: paper
title: "ASPIRE: Agentic /Skills Discovery for Robotics"
short: ASPIRE
authors: [Runyu Lu, Yubo Wu, Ethan Kou, Haotian Lin, Letian Fu, Wenli Xiao, Ajay Mandlekar, Yinzhen Xu, Guanya Shi, Ken Goldberg, Ang Chen, Mosharaf Chowdhury, Jan Kautz, Yuke Zhu, Linxi "Jim" Fan, Guanzhi Wang]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2607.00272
website: https://research.nvidia.com/labs/gear/aspire/
code: https://github.com/NVlabs/ASPIRE
categories: [agentic-robotics, code-as-world]
keywords: [code as policies, coding agent, skill library, agentic discovery, evolutionary search, continual learning, execution traces, LIBERO-Pro, Robosuite, BEHAVIOR-1K, sim-to-real]
tldr: A coding agent (Claude Code / Codex) writes Python robot programs against a fixed perception-planning-control API, debugs them from per-primitive multimodal execution traces, widens the search with evolutionary sampling, and distills verified repairs into a shared markdown skill library. With Claude Opus 4.6 it reaches 72% macro success on LIBERO-Pro vs 18% for the CaP-Agent0 coding-agent baseline; with Opus 5.5 it hits 99% on all 80 LIBERO-Pro tasks and 100% on the reported Robosuite and BEHAVIOR-1K tasks.
status: to-read
rating:
added: 2026-12-06
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: code-as-world
    note: Cites ASPIRE as agentic discovery for robotics; both run propose → execute → inspect → revise loops, Code-as-World over simulated worlds, ASPIRE over robot programs
  - id: enpire
    note: Sibling work from the same NVIDIA GEAR group (cited as Xiao et al., 2026), on agentic robot policy self-improvement in the real world
  - id: rax
    note: Follow-up coding-agent system that uses ASPIRE as its LIBERO-Pro baseline; learns by online exploration and compiles standalone programs, including real 0.1 mm-clearance peg insertion
---

## Summary

**The problem.** Code-as-policy agents can write robot programs, but they usually get only coarse task-level feedback ("failed"). That doesn't tell them *which* part broke: perception, grasp, motion planning, or recovery. They also throw away what they learned once a task ends, "so the agent solving its hundredth task is effectively no more experienced than the agent solving its first."

**The idea.** Treat robot programming like software engineering done by a coding agent, and add three pieces around it:

1. A **robot execution engine** that logs every primitive call (inputs, outputs, return status, keyframes before/after, overlays, grasp candidates, motion-plan results), so the agent can localize failures.
2. A **skill library**: validated repairs stored as compact markdown guidance (failure signature, when-to-apply guard, strategy, code sketch). A fresh verifier agent must reproduce each skill before it is admitted.
3. **Evolutionary search** over whole programs for tasks that iterative debugging can't fix.

A coordinator runs the tasks as a curriculum, spawns one actor (coding agent) per task, and at the end reruns weak early tasks with the full library ("backward transfer").

**The headline.** With Claude Opus 4.6 it beats the CaP-Agent0 baseline and VLAs (OpenVLA, π0, π0.5) on LIBERO-Pro, Robosuite and two BEHAVIOR-1K tasks. Swapping in stronger LLMs nearly saturates all three. On a real bimanual YAM, sim-discovered skills reduce debugging tokens, and an online variant solves a Rubik's Cube.

![ASPIRE system overview](figs/fig1-overview.webp)
*Paper Fig. 1*

## Method

{{viz: viz/pipeline.html height=680 caption="ASPIRE's loop for one task (drawn by Claude, click any box for details)"}}

- **Harness.** One unified code-as-policy API (perception, geometry, motion planning) across LIBERO-Pro, Robosuite and BEHAVIOR-1K. Providers include SAM3, GraspNet, cuRobo and PyRoki. The API set and environments are fixed across all sim experiments. The agent is Claude Code with Claude Opus 4.6 (1M-token context) for the main results; GPT models run through Codex CLI.
- **Execution engine.** The trace keeps only frames immediately before and after each primitive call, plus overlays and return values, rather than full video. Fig. 2 is the worked example. In a BEHAVIOR-1K radio pickup, perception succeeds but `navigate_to_pose` keeps returning `PLANNING_ERROR` because the goals sit within ~20 cm of the table edge. The agent writes a multi-angle approach routine, and that routine becomes a navigation skill.
- **Skill admission.** The actor reports structured findings. A *fresh* verifier actor gets only the proposed skill and must reproduce the success on a subset of seeds. The coordinator then checks API-policy compliance. Admission happens once, with no re-validation later.
- **Evolutionary search (Alg. 1).** Each round proposes $K$ programs conditioned on the Top-3 programs so far, their failure traces and the library, and executes all of them on debug seeds. It stops at threshold $\theta$ or after $T$ rounds, then runs the best program **once** on held-out seeds. It is triggered for tasks below 90% success.
- **Evaluation protocol.** Debug and evaluation seeds are disjoint. For example, LIBERO-Pro debugs on seeds 51–65 and evaluates on 1–50, and Robosuite debugs on 101–125 and evaluates on 1–100. ASPIRE produces **one program per task**, while CaP-Agent0 regenerates a program per seed with test-time retries. BEHAVIOR-1K is the exception: ASPIRE generates code block by block at test time from the live trace.

![Trace-guided debugging](figs/fig2-trace-debugging.webp)
*Paper Fig. 2: the per-primitive trace localizes the failure to motion planning, and the patch becomes a reusable "Multi-Angle Approach" skill*

## Key Results

{{viz: viz/results.html height=800 caption="Main benchmarks, ablations and run variance, library-size scaling, LLM cost frontier and real-robot transfer (redrawn by Claude from the paper's tables, hoverable, with table views)"}}

| Held-out success (Claude Opus 4.6 agent) | CaP-Agent0 | ASPIRE |
|---|---|---|
| LIBERO-Pro, macro over Object/Goal/Spatial × Pos/Task | 18% | **72%** |
| Robosuite, mean of 7 tasks | 68% | **81%** |
| Robosuite two_arm_handover | 20% | **92%** |
| Robosuite nut_assembly | 0% | 9% |
| BEHAVIOR-1K radio pickup (task success) | 56% | **88%** |
| LIBERO-Pro Long zero-shot from LIBERO-90 library (overall) | 3.8% | **30.5%** |

*Paper Tables 5–8. VLAs on LIBERO-Pro: OpenVLA and π0 score 0% everywhere, π0.5 13% overall.*

- **Stronger LLMs nearly saturate the benchmarks.** With Opus 5.5: 98.9% on the 60 LIBERO-Pro Object/Goal/Spatial tasks and 97.9% on Long without evo search, 100% on all seven Robosuite tasks (nut_assembly 9% → 100%), and 100% on both BEHAVIOR-1K tasks (Tables 3, 4, 17, 21, 23).
- **Cost/success frontier** (Table 18, Goal·Pos, empty library, no evo search): Opus 5.5 99.2% at \$18.29/task, Sonnet 5.5 98.8% at \$12.11, GPT-6 Astra 94.4% at \$35.37, Kimi K3 (open weights) 78.4% at \$58.19, GPT-6 Luna 14.8% at \$0.83.
- **Real-robot transfer** (Table 1, Codex + GPT-5.5 on a YAM). With the sim skill vs without: soda can 13/20 → 19/20 with total tokens 61.94M → 6.58M; drawer 0/20 → 11/20 (the no-skill run exhausted its 334.92M-token budget); bowl 20/20 both ways, 8.65M → 5.11M tokens.
- **Rubik's Cube online learning** (GPT-6 Astra, 3 episodes). Episode 1 is unsolved after 50 min 54 s. Time per completed face turn falls 16.97 → 7.80 → 3.09 min, and tokens per turn 11.27M → 5.56M → 2.01M. The estimated cost per turn drops from \$16.85 to \$2.89 between the first and last episodes.

## What matters: ablations and case studies

- **Engine ≫ evo search.** LIBERO-Pro macro success, Opus 4.6: zero-shot with 15 example programs **14%** → + engine and library **62%** → + evolutionary search **72%** (Tables 10–11). For Opus 5, Opus 5.5 and Astra, evo search moves suite averages by ≤2% on Object/Goal/Spatial, but it rescues specific tasks. One example is mug-in-microwave (Long, Task), which goes from 0% → 42% with Opus 5.
- **Library size → zero-shot transfer.** LIBERO-Pro Long overall success climbs 4.7% (N=0) → 13.7% → 21.5% → 30.5% (N=90 LIBERO-90 tasks seeding the library). Per task it is very uneven: 3 of 10 tasks stay at 0% under both perturbations at N=90 (Table 9).
- **Backward transfer.** Rerunning 5 low-scoring tasks with the final library raises LIBERO-Pro Long (Opus 5) from 74.6% to 82.2% (Table 2).
- **Case study (Fig. 10).** Weaker models stick to grasp-and-move. Stronger ones change strategy: Opus 5.5 knocks the book flat and pushes it under the shelf (68%), and pushes a blocking bowl and box out of the way before pushing the plate (84%). No model finds the human's tilt-and-slide.

![Case study across models](figs/fig10-case-study.webp)
*Paper Fig. 10: one episode per model; percentages are held-out success over 50 seeds*

## Limitations (per the authors)

- **Not yet autonomous in the real world.** In the Rubik's Cube runs, a human provides initial guidance, scrambles and resets. Real deployment needs success detection, safe reset, safety monitoring and calibration maintenance.
- **Depends on the frozen LLM.** Weaker models reach only 15–59% on LIBERO-Pro Goal·Pos, and the best open-weight model reaches 78%.
- **Predefined robot API.** The agent can only compose the exposed primitives. New sensing or control capabilities need humans to extend the API.
- **Skill library management.** Skills are verified once at admission and never re-validated, so they can go stale or mislead new tasks. Pruning and retrieval-time ranking are needed.
- **Compute cost.** Many LLM calls and rollouts per task. For Opus 4.6, the evo-search phase on LIBERO-Pro Object/Goal/Spatial alone cost an estimated \$2,761 for 31 searched tasks (Table 20).

## Claude's Take

> [!claude] "One program per task" vs "per-seed retries" is not a matched comparison, and the budgets are very different
> ASPIRE gets a debugging phase on 15 seeds per task with thousands of sim rollouts: 12,214 rollouts and ~\$1,376 for the 60 LIBERO-Pro tasks with Opus 4.6, plus \$2,761 for evo search. It then executes a frozen program. CaP-Agent0 regenerates per seed at test time. The paper never reports CaP-Agent0's cost, and it never shows a baseline given the same debug-seed budget, e.g. CaP-Agent0 with its program tuned on the same 15 seeds, or plain Claude Code given the same sim access without the trace engine. The VLA baselines are all at or near 0% on LIBERO-Pro by design: the benchmark perturbs layouts and paraphrases to break memorization. That makes them weak foils, not evidence about learned policies in general. The clean internal comparison is the ablation (14% → 62% → 72%), and that's where the real evidence for the trace engine is.

> [!claude] Per-task numbers are noisy; trust suite averages, not single cells
> Table 25 reruns the same iterative-debugging pipeline three times on LIBERO-Pro Goal·Pos with Opus 4.6. The suite mean is stable (62.8 / 67.4 / 59.2%), but single tasks swing wildly: "Open middle drawer" 0 / 100 / 0%, "Open drawer + bowl inside" 62 / 0 / 0%. For the Opus 4.6 ASPIRE column, the per-task winner is also picked between two programs on a validation split. So per-task claims ("evo search fixed X") and the case-study percentages are best read as one draw. Also, the same Opus 4.6 Goal·Pos setting appears as 81% (Table 5, with evo and library), 47% (Table 10 w/o evo), 55.6% (Table 18, empty library) and 63.1% (Table 25 mean). These are all legitimately different conditions, but easy to conflate.

> [!claude] The headline scaling is mostly "the LLM got better", and the harness makes it usable
> Going from Opus 4.6 to Opus 5.5 does more than any component: Robosuite nut_assembly 9% → 100%, LIBERO-Pro Object/Goal/Spatial 62% → ~99% without evo search. Evolutionary search barely matters with strong models (≤2% on suite averages). What *does* look durable is the interface design: per-primitive traces with before/after keyframes, a skills-as-markdown library with a separate verifier, and disjoint debug/eval seeds. That's a reusable recipe for any "coding agent + robot API" stack. The open question is whether the skill library adds much once the model is strong. The library-size ablation (Table 8) is Opus 4.6 only.

> [!claude] Real-robot evidence is thin but suggestive
> Table 1 has three tasks, one run per condition, and 20 trials each. The token savings are large (up to 9.4×), but with n=1 runs we can't separate the skill's effect from run-to-run variance, which Table 25 shows is large. The Rubik's Cube is a striking demo of context-level learning: time per turn falls 5.5× over 3 episodes. But it is three episodes with a human providing guidance and resets, and the agent calls the Kociemba solver for the move sequence. The other real tasks in Fig. 18 (unscrewing a cap, putting a pill in a bottle and tightening the cap) are shown qualitatively, with no success rates.

## Connection to My Research

> [!question] Can trace-guided debugging help precise insertion, or does it stop at the API's resolution?
> The one insertion-like task, Robosuite nut_assembly, is the clearest failure for Opus 4.6 (9%; CaP-Agent0 0%), and it jumps to 98–100% with stronger models. What did the winning programs actually do: compliant search, wiggle, or just better pose alignment from perception? The predefined API exposes end-effector poses and motion planning, but no force/torque or impedance primitives. For a 6-DoF insertion framework, the question is which primitives (F/T thresholds, spiral search, compliance settings) must be in the API for a coding agent to discover insertion strategies at all, and whether the trace should include contact wrenches. [[rax]] reports real 0.1 mm-clearance peg insertion with a similar frozen-coding-agent setup, which makes it the better place to look for this.

> [!question] Skills-as-markdown for insertion know-how
> Their skill format (failure signature, when-to-apply guard, strategy, code sketch, verified by a fresh agent) is a neat container for insertion heuristics: chamfer-first approach, tilt-and-slide, jam recovery. Could a library like this sit *above* a learned insertion policy (e.g. a [[play2perfect]]-style RL controller) and choose or parameterize it per part, with the trace engine logging insertion-phase failures (misalignment vs jamming vs wedging)?

> [!question] Is "one program, many seeds" the right unit for precision tasks?
> ASPIRE freezes one program per task and evaluates it across 50–100 seeds. That works when perception absorbs pose variation. For sub-millimetre clearances, does a frozen program generalize across part tolerances and calibration drift, or would per-episode closed-loop correction (as in their BEHAVIOR-1K block-by-block mode) be required?

## Discussion Log

- **2026-12-06**: Initial write-up.

## My Notes

## Related Work to Read

- **Coding-agent baselines for robots**: CaP-X / CaP-Agent0 (Fu et al., 2026); GaP: graph-as-policy multi-agent self-learning harness (Chen et al., 2026); RoboClaw
- **Code as policies**: Code as Policies; ProgPrompt; RoboCodex; VoxPoser
- **Skill libraries and self-improvement**: Voyager; Lifelong Robot Library Learning; Uni-Skill; SkillFlow; ENPIRE ([[enpire]])
- **LLM-driven search**: AlphaEvolve; FunSearch; Eureka / DrEureka
- **Benchmarks**: LIBERO-Pro; Robosuite; BEHAVIOR-1K

## TODO

- [ ] Check the NVlabs/ASPIRE repo for the winning nut_assembly program (Opus 5 / 5.5) and the skills it used
- [x] Reconcile ASPIRE's LIBERO-Pro position-perturbation number: this paper reports 77% overall Pos with Opus 4.6 (Table 5), while [[rax]] lists ASPIRE at 63.2%. Resolved: RAX's Table 6 averages Spatial 51.0 / Object 98.0 / Goal 81.0 with a Long score of 22.6 that it marks as "zero-shot with a skill library built on LIBERO-90; included in the average", so RAX's 63.2 is not ASPIRE's own protocol. Both papers are quoted correctly.
