---
type: paper
title: "RoboLab: A High-Fidelity Simulation Benchmark for Analysis of Task Generalist Policies"
short: RoboLab
authors: [Jenai Xuning Yang, Rishit Dagli, Alex Zook, Hugo Hadfield, Ankit Goyal, Stan Birchfield, Fabio Ramos, Jonathan Tremblay]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2604.09860
website: https://research.nvidia.com/labs/srl/projects/robolab/
code: https://github.com/NVlabs/RoboLab
categories: [datasets-benchmarks]
keywords: [benchmark, simulation benchmark, RoboLab, generalist robot policy, VLA, DROID, Isaac Sim, sensitivity analysis, partial credit, policy evaluation]
tldr: "NVIDIA's Isaac Sim benchmark for policies trained only on real data: RoboLab-120 has 120 hand-made DROID-style tabletop tasks rated simple/moderate/complex and tagged visual/relational/procedural, scored by success plus partial credit. In the paper the best DROID policy, π0.5, reaches 28.0% (vs 5.0% for π0). On the live leaderboard (2026-12-09) an agentic LM leads at 86.0%; in this library Fast-RUA reports 50.8% and PEAR 37.3%."
status: to-read
tier: B
tier_why: "Real-data-only protocol; know the protocol, not the tasks"
idea: benchmarks
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: fast-rua
    note: Reports RoboLab-120 zero-shot 20.0 → 42.1 → 50.8% (base+harness → SFT → RL) on 2 episodes per task, with baselines copied from PEAR and the leaderboard
  - id: pear
    note: Reports RoboLab-120 37.3% (simple/moderate/complex 44.6/35.8/13.2) over two runs, next to leaderboard DROID baselines
  - id: libero
    note: RoboLab's main foil; it argues LIBERO trains and tests in near-identical environments
  - id: libero-pro
    note: Cited as a perturbation-based fix for LIBERO; RoboLab instead removes simulator training data altogether
---

## Summary

RoboLab is an Isaac Sim evaluation framework for **generalist policies trained on real-world data**. The simulator is used only for testing, never for training.

The authors' complaint about existing benchmarks (LIBERO, RLBench, CALVIN, …) is that policies are trained and tested in the same simulated environments. That trivialises success rates and saturates quickly.

Three contributions:

1. **A scene/task authoring workflow.** Drag-and-drop scenes plus a language instruction, or an LLM loop that proposes and repairs scenes and task code.
2. **RoboLab-120.** 120 hand-curated pick-and-place-style tasks with difficulty levels and competency tags.
3. **Analysis tools.** Partial-credit scores, event logs (wrong object grasped, drops, collisions), trajectory smoothness, and Bayesian sensitivity analysis over scene parameters.

![RoboLab overview](figs/fig1-overview.webp)
*Paper Fig. 1: scene, task and environment generation (top); evaluation axes, metrics, sensitivity analysis and real-world correlation (bottom)*

## Benchmark design

{{viz: viz/anatomy.html height=480 caption="How tasks are rated and scored (interactive; the score panel is illustrative), and the Table II sensitivity study (drawn by Claude from the paper)"}}

### Setup

| Setting | Value |
|---|---|
| Simulator | Isaac Sim / Isaac Lab |
| Robot | DROID setup: 7-DoF Franka Panda + Robotiq 2F-85, ZED 2i external + ZED mini wrist camera |
| Action space | 7 joint positions + binary gripper |
| Assets | ~300 objects from YCB, HOT3D, HOPE, HANDAL, VoMP, with mass and friction |
| Policies in the paper | π0.5, π0-FAST, π0, PaliGemma, GR00T N1.6, all fine-tuned on DROID only |
| Episodes | 10 per task (the leaderboard also accepts 25) |

### Task taxonomy

**Difficulty** = number of subtasks + the weight of the hardest skill involved.

- Skill weights: visual identification 0, spatial reasoning 1, procedural 2, reorientation/dynamic 3.
- Levels: simple ≤ 2, moderate 3–4, complex ≥ 5.

**Competency axes** (a task can carry several tags):

| Axis | Sub-categories | Tasks (Table IV) |
|---|---|---|
| Visual | color, semantics, size | 84 |
| Relational | conjunction, counting, spatial | 42 |
| Procedural | affordance, reorientation, stacking | 22 |

### Metrics

- **Success rate**: the final world state satisfies the task predicates.
- **Score**: partial credit. Each task splits into sequential subtasks, each with parallel events (Grasp → Hover → Drop → Done). The score averages the completed events.
- **Trajectory quality**: SPARC smoothness, end-effector speed, path length.
- **Events**: wrong object grasped, object dropped, gripper collision.
- **Language variants**: each task has vague / default / specific instructions.

### Scene and task generation

- **Scenes**: an LLM writes a plan with placement predicates (`place-in`, `place-on`, `cluster-around`, `place-on-base`).
- A geometric solver turns the plan into poses. Isaac Sim settles the scene for 300 steps.
- Any object that moves more than ~0.02 m is reported back to the LLM as an error to fix.
- **Tasks**: an LLM (o1) writes task code from the scene catalog, predicate library and competency templates. Syntax and asset checks feed errors back to it.
- On 812 generated tasks, an o1 judge rates 0.91 mean instruction–code alignment. 76% of tasks are fully aligned (Table IX).
- RoboLab-120 itself is hand-made, not generated.

## Key Results

{{viz: viz/results.html height=720 caption="RoboLab-120 leaderboard (fetched 2026-12-09) with the library's agents inserted, success by difficulty, and instruction-specificity sensitivity (compiled by Claude from the leaderboard page, the paper, and the PEAR / Fast-RUA notes; hoverable, with table views)"}}

### Paper results (Table I / IV)

| Policy (DROID) | Success % | Score | Simple | Moderate | Complex |
|---|---|---|---|---|---|
| π0.5 | **28.0** | 0.43 | 29.7 | 31.5 | 13.5 |
| π0-FAST | 15.5 | 0.27 | 20.2 | 13.3 | 2.9 |
| GR00T N1.6 | 7.2 | 0.17 | 8.8 | 7.9 | 0.0 |
| π0 | 5.0 | 0.12 | 7.2 | 3.6 | 0.0 |
| PaliGemma | 3.4 | 0.10 | 3.4 | 4.9 | 0.0 |

- **Partial progress hides in failures.** π0.5 succeeds on 13.5% of complex tasks but scores 0.44. Its failed complex episodes alone average 0.35.
- **Relational is easiest, procedural hardest.** π0.5 reaches 65.7% on counting and 43.8% on conjunctions, but 21.0% on spatial relations and 10.0% on affordance tasks.
- **Vague instructions hurt.** π0.5 drops from 28.0% to 15.3% (Fig. 8a).
- **Clutter and horizon hurt.** Success falls as objects or subtasks are added (Fig. 8b–c).
- **The horizon curve has an artefact.** A spike at 7 subtasks comes from one repetitive cube-sorting task (Appendix A-D).

![Effect of instruction specificity, clutter and horizon](figs/fig8-complexity-axes.webp)
*Paper Fig. 8: success rate vs (a) instruction specificity, (b) number of objects, (c) number of subtasks*

### Sensitivity analysis (Table II, Fig. 9)

Run on two simple banana tasks only.

- π0.5 stays at 90–100% under lighting changes and 85–87.5% under background/table texture changes.
- π0 scores 0% under shadows and overexposure.
- 30 cm object-pose jitter drops π0.5 to 62.5%.
- Wrist-camera displacement hurts more than external-camera displacement (π0.5: 60% vs 85%).
- The neural-posterior analysis says success needs the wrist camera near its nominal pose.
- It also says objects about 0.5 m from the robot base succeed most often.

### Real-world correlation (Fig. 10)

The paper compares RoboLab-120 success with **RoboArena Elo**. The caption and text report Spearman ρ = 1.00 and Pearson r = 0.68 over four policies. See Claude's Take for a mismatch with the figure itself.

![RoboLab vs RoboArena](figs/fig10-roboarena.webp)
*Paper Fig. 10: RoboLab-120 success vs RoboArena Elo. The figure shows five policies and r = 0.75, ρ = 0.90.*

### Live leaderboard (fetched 2026-12-09)

- 22 entries. Since 2026-12-07 they are split into three tracks: RFMs, LMs and Systems.
- The leader is **AMP1**, an agentic LM: 86.0% at 25 episodes per task, with a listed inference time of 38 s.
- Next are TG-WGI-RSI (VLA, 61.0%), SenseNova RoboRSI (agentic LM, 57.1%) and Lakeside (LWM, 51.0%).
- Cosmos3-Nano-Policy is at 36.8%. π0.5 is at 28.0%, unchanged from the paper.
- Filters mark entries that used RoboLab/Isaac data or other simulation data in training.

## Who reports RoboLab in this library

| Item | Reported | Protocol | Comparable? |
|---|---|---|---|
| [[fast-rua]] | 50.8% (SFT → RL). Ablations: 45.0 direct RL, 42.1 SFT only, 20.0 base + harness, 30.8 / 18.3 for 9B / 4B SFT | 120 tasks × **2 episodes** (240 total), default layouts. Trained on 4 other simulators (RoboDojo, LIBERO-PRO, RoboTwin 2.0, RoboCasa) | Same metric and tasks, but much higher variance (Wilson 95% ≈ 44.5–57.1, my calculation). Not on the leaderboard |
| [[pear]] | 37.3% overall; 44.6 / 35.8 / 13.2 by difficulty. LIBERO-only checkpoint 22.1%. Base 5.4% | Mean of two runs, 2,400 episodes. Trained by RL on LIBERO + RoboDojo | Yes, same protocol as the leaderboard (10 episodes per task). Not on the leaderboard |

### Things to watch

- **Baselines are copied.** π0.5 28.0, Cosmos3-Nano-Policy 36.8, DreamZero 25.7 and GR00T N1.6 7.2 come from the leaderboard.
- Fast-RUA's PEAR number is copied from PEAR.
- **Fast-RUA vs PEAR is the cleanest held-out comparison** between the two: same base model, same tasks.
- 50.8 vs 37.3 is outside Fast-RUA's ±6-point interval.
- Fast-RUA doesn't report the difficulty split, so where the gain comes from is unknown.
- **Neither agent is "trained on real data only"**, RoboLab's premise. Both trained entirely in other simulators, which the leaderboard's "Other simulation data in training" flag covers.
- **Neither reports the vague or specific instruction variants**, RoboLab's main language-sensitivity axis.

## Limitations (per the authors)

- Rigid-body tabletop scenes only; no deformables (cloth, cables, bags).
- Contact-rich, force-controlled skills are underrepresented and limited by physics fidelity.
- The subtask scoring breaks down for open-ended long-horizon tasks ("clean up all the laundry"), where human judgment is needed.
- A residual visual sim-to-real gap remains and needs more real-world validation.
- With 10 episodes, a per-task 95% CI is about ±30% at p = 0.5. Use aggregates, or ≥100 episodes per task for per-task claims (Appendix A-A).

## Claude's Take

> [!claude] The real-world correlation rests on 4–5 points, and the figure disagrees with the text
> - The caption says four policies, ρ = 1.00, r = 0.68.
> - The plotted Fig. 10 has **five** (DreamZero included) and prints **r = 0.75, ρ = 0.90**.
> - DreamZero has the highest RoboArena Elo but lower RoboLab success than π0.5. That is what breaks the perfect rank order.
> - Even taking ρ = 1.00 at face value, 4 policies are perfectly rank-ordered by chance 1 time in 24 (my calculation).
>
> Benchmark-level correlation with the real world is plausible but not established.

> [!claude] RoboLab's value is the protocol, not the 120 tasks
> **No policy is trained in this simulator.** That makes RoboLab-120 a genuine held-out test, unlike LIBERO, where models train on the test tasks' demos.
>
> It suits the robot-use agents in this library ([[pear]], [[fast-rua]]), which are evaluated zero-shot on unseen tasks and scenes. Two caveats:
> - The premise is "real data only", and those agents are sim-trained, which the leaderboard now flags.
> - The leaderboard top is at 86% vs 28% for the paper's best model. If LM agents keep climbing, the fixed 120 tasks will saturate like LIBERO did.

> [!claude] Watch episode counts when comparing library numbers
> RoboLab recommends aggregates because N = 10 per task is noisy.
> - Fast-RUA ran **N = 2** per task, a fifth of the standard.
> - Its 50.8% has a ±6-point interval vs about ±3 for a standard 1,200-episode run (my calculation).
> - Fast-RUA's 45.0 vs 50.8 "SFT helps" comparison (both 240 episodes) is within noise.
> - Leaderboard entries mix 10 and 25 episodes per task. That affects intervals, not means.

> [!claude] Inconsistent bookkeeping in the paper
> - **Difficulty counts**: 65 / 38 / 18 in the introduction and Sec. IV-A (sum 121). Table IV and the leaderboard say 64 / 39 / 17.
> - **Competency counts**: 44 relational / 91 visual / 36 procedural in the text vs 42 / 84 / 22 in Table IV.
> - **Lighting**: the text says "90–100% success", but π0 scores 0% under shadows and overexposure, and 6.7% under colour shifts.
> - **Textures**: the text claims "<5% degradation", but Table II gives no unperturbed success rate for those tasks, so no degradation can be computed.
> - **Vague instructions**: π0.5 is 15.3% in the paper and 15.2% on the leaderboard.

> [!question] Which policies does the Fig. 10 correlation actually use?
> The caption says four (π0.5, π0-FAST, π0, PaliGemma) with ρ = 1.00, r = 0.68. The figure plots five, adding DreamZero, with ρ = 0.90, r = 0.75. GR00T N1.6 is in neither. It is also not stated which RoboArena Elo snapshot was used.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **Real-world benchmark it validates against**: RoboArena
- **Real-to-sim evaluation**: SimplerEnv ("Evaluating real-world robot manipulation policies in simulation"); Polaris; RobotArena ∞; REALM
- **Sim benchmarks it positions against**: [[libero]], [[libero-pro]]; RLBench; CALVIN; BEHAVIOR-1K
- **Evaluation methodology**: "Robot learning as an empirical science" (Kress-Gazit et al.); TRI LBM evaluation study

## TODO

- [ ] Check in the NVlabs/RoboLab repo which tasks are "complex", to see whether PEAR's 13.2% complex score and Fast-RUA's gains come from particular task families
- [ ] See whether PEAR or Fast-RUA submitted to the leaderboard under the LM or Systems track, and whether they report the vague-instruction variant
