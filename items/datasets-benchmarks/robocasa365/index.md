---
type: paper
title: "RoboCasa365: A Large-Scale Simulation Framework for Training and Benchmarking Generalist Robots"
short: RoboCasa365
authors: [Soroush Nasiriany, Sepehr Nasiriany, Abhiram Maddukuri, Yuke Zhu]
year: 2026
venue: ICLR 2026
arxiv: https://arxiv.org/abs/2603.04356
website: https://robocasa.ai
code:
categories: [datasets-benchmarks]
keywords: [benchmark, simulation, mobile manipulation, household robotics, MuJoCo, MimicGen, multi-task learning, lifelong learning, VLA, robot pretraining data]
tldr: "Scales RoboCasa to 365 kitchen tasks (65 atomic, 300 composite) in 2,500 pretraining kitchens plus 10 held-out target kitchens, with 612 h of human demos and 1,615 h of MimicGen data for a mobile Franka. Benchmarks cover multi-task training (best: GR00T N1.5 at 20.0% average, composite tasks under 10%), pretraining → fine-tuning (51.1% vs 43.7% without pretraining, about 3× data efficiency) and lifelong learning (strong forgetting). The 1,615 h of synthetic data do not help downstream (Human300 alone: 52.5%)."
status: to-read
tier: B
tier_why: "Negative finding worth remembering: 1,615 h of MimicGen data don't help"
idea: benchmarks
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: enpire
    note: Evaluates agent-written scripts on 8 RoboCasa365 atomic tasks (≈77% vs ≈53% for GR00T N1.5 and ≈27% for CaP-X*, read from a figure); shares the author Yuke Zhu
  - id: fast-rua
    note: Uses 477 GPT-6 Astra robot-use trajectories collected in RoboCasa as SFT data; no RoboCasa evaluation
  - id: robodojo
    note: Lists RoboCasa365 in its benchmark comparison (MuJoCo, 365 tasks, 8 skills, 4 policies, no sim-and-real); a bimanual tabletop alternative with capability dimensions
  - id: robotwin-2
    note: A different design point for large simulation frameworks (bimanual tabletop, LLM-generated programs, heavy visual randomization) vs RoboCasa365 (mobile kitchen tasks, human teleop + MimicGen)
---

## Summary

RoboCasa365 is the large-scale successor to RoboCasa (RSS 2024). It is a MuJoCo/robosuite kitchen simulator with a mobile Franka (Omron base).

The paper's goal: a benchmark large enough to study *what data makes generalist policies better*.

### RoboCasa vs RoboCasa365

| | RoboCasa (2024) | RoboCasa365 |
|---|---|---|
| Tasks | 25 atomic + composite tasks (83 of which are reused here); demos for 30 tasks | **65 atomic + 300 composite = 365** (60 LLM-proposed activities in 6 families) |
| Scenes | 10 layouts × 10 styles (100 scenes with demos) | **2,500 pretraining** (50 Zillow-derived layouts × 50 styles) + the 10 original kitchens as **target** scenes; styles don't overlap |
| Fixtures | 20 interactable | 456 across 12 categories (fridges, ovens, dishwashers now articulated; toasters, blenders, kettles, stand mixers added) |
| Data | 100k demos | See the data table below |

### Data

| Dataset | Size |
|---|---|
| Human pretraining demos (300 tasks) | 30k demos, 404 h |
| MimicGen (60 atomic tasks) | 10k per task, 1,615 h |
| Human target demos (50 tasks) | 25k demos (500 per task), 208 h |

### Task facts

- 220 of the 365 tasks require mobile manipulation.
- Tasks need 1 to 16 subtasks.
- The longest target task (PackIdenticalLunches) has 15.

### The 50 target tasks

| Split | Tasks | In pretraining data? |
|---|---|---|
| **Atomic** | 18 | Yes |
| **Composite-Seen** | 16 | Yes |
| **Composite-Unseen** | 16 | No (but their 500 target demos are used in post-training) |

Evaluation: 30 trials per task, binary success predicate, average over tasks.

![RoboCasa365 overview](figs/fig1-overview.webp)
*Paper Fig. 1: scenes, objects, fixtures, skills, long-horizon mobile manipulation and semantic-reasoning tasks*

![Kitchen scenes](figs/fig2-kitchen-scenes.webp)
*Paper Fig. 2: samples of the 2,500 pretraining kitchens (top) and all 10 target kitchens (bottom)*

## Benchmark design

### Policy interface (all protocols)

| Setting | Value |
|---|---|
| Conditioning | Vision + language |
| Cameras | Wrist + two third-person, 256×256 |
| Other input | Proprioception |
| Action | 12-D: 7 arm/gripper + 5 base/torso/mode |
| Control | 20 Hz OSC |

### Three protocols

| Protocol | Training | Evaluation |
|---|---|---|
| **Multi-task** | 300-task human pretraining set | 50 target tasks **in pretraining kitchens**; Composite-Unseen is zero-shot |
| **Foundation model** | Pretrain on Human300 + MimicGen60, then fine-tune per split on 10/30/100% of target data | **In the 10 target kitchens** |
| **Lifelong** | Four sequential phases: 65 atomic → 20 tasks with 2–3 stages → 20 with 4–5 → 20 with 6+ | All tasks seen so far, after each phase |

![Composite tasks](figs/fig3-composite-tasks.webp)
*Paper Fig. 3: the 60 activities in 6 families, with representative composite tasks*

## Key Results

{{viz: viz/results.html height=580 caption="Multi-task, pretraining/data-composition, lifelong and library comparisons (redrawn by Claude from paper Tables 1–4, 8, 11, App. H, and ENPIRE Fig. 6; hoverable, with table views)"}}

### Multi-task (Table 1, average over 50 target tasks)

| Policy | Average |
|---|---|
| GR00T N1.5 | **20.0** |
| π0.5 | 16.9 |
| π0 | 15.0 |
| Diffusion Policy | 6.1 |

GR00T N1.5 by split: Atomic 43.0, Composite-Seen 9.6, Composite-Unseen 4.4.

### Foundation model (Table 2)

| Training | 100% target data |
|---|---|
| Pretraining only | 15.1 |
| Target only | 43.7 |
| Pretrain + target | **51.1** |

Data efficiency:

- Pretrain + 10% target (35.9) ≈ target-only 30% (34.3).
- Pretrain + 30% target (42.2) ≈ target-only 100% (43.7).

### Pretraining mixture (Table 4)

| Pretraining data | 10% target | 100% target |
|---|---|---|
| None | 21.0 | 43.7 |
| Human50 | 34.7 | 50.0 |
| **Human300** | **40.0** | **52.5** |
| Human300 + MG60 | 35.9 | 51.1 |

### Other results

| Setting | Result | Source |
|---|---|---|
| Scene diversity (17 atomic, zero-shot) | 5 scenes 29.6 · 25 scenes 39.6 · 2,500 scenes 44.7 | App. Table 8 |
| Lifelong, atomic tasks after phases 1→4 | 41.5 → 13.9 → 13.9 → 10.6 | Table 3 |
| Real world, 4 tasks, GR00T N1.5 | Real only 61.8 vs sim-and-real 79.8 | Table 5 |

### Composite tasks are the hard part

- Even the best fine-tuned model gets 0% on GetToastedBread (Table 11).
- DeliverStraw: 3%.
- GatherTableware: 7%.
- The appendix's failure analysis blames unreliable picks and places, fixture interaction and navigation, not misunderstood instructions.

### Robustness (App. H.2, composite tasks)

| Perturbation | Cost |
|---|---|
| Novel phrasing | ~2–3 points |
| Camera, initial-joint or base-pose noise | ~9–13 points |
| Example: Composite-Seen with camera perturbation | 40.6 → 28.8 |

### Recipe details matter a lot (GR00T N1.5)

| Choice | Result |
|---|---|
| Multi-task, LoRA vs full fine-tuning | 1.2% vs 20.0% |
| One-phase co-training vs two-stage recipe | 22.5% vs 51.1% |

## Who uses RoboCasa365 in this library

| Item | Protocol | Numbers | Comparable? |
|---|---|---|---|
| [[enpire]] | 8 atomic tasks, a fixed list of 40 (seed, layout, style) triplets per task; agent-written Python scripts | Agent scripts ≈77%, GR00T N1.5 ≈53%, CaP-X* ≈27% (read off a bar chart with large error bars) | Partly (see below) |
| [[fast-rua]] | 477 GPT-6 Astra trajectories in RoboCasa used as SFT data (harness with 3D perception tools) | None reported on RoboCasa | — |

### ENPIRE in detail

ENPIRE's scripts can use:

- RGB-D input;
- SAM3 detection;
- cuRobo/Pyroki planning;
- AnyGrasp;
- a VLM query;
- an option to call GR00T.

Oracle APIs are disabled.

All 8 tasks are RoboCasa365 Atomic target tasks. The paper's own best GR00T N1.5 averages **67.5%** on them (Table 11, my mean), well above ENPIRE's ≈53%.

> [!question] Which GR00T N1.5 did ENPIRE compare against?
> ENPIRE's GR00T baseline is about 15 points below RoboCasa365's own pretrain + target GR00T on the same tasks. Possible reasons:
> - a multi-task checkpoint (Table 1, Atomic 43.0% in pretraining kitchens);
> - different scenes (ENPIRE samples layout/style IDs);
> - 40 vs 30 trials.
>
> The ENPIRE note doesn't settle it, and the size of its "agent beats VLA" margin depends on it.

## Limitations (per the authors)

- Kitchens only; transfer to other household settings is unclear.
- Simulation doesn't capture the full sensory and physical complexity of the real world.
- The multi-task ranking (GR00T > π0.5 > π0 > DP) is not claimed to be conclusive.
- Compute (batch size), data composition and which backbones are fine-tuned all matter.
- MimicGen data varies in quality; better use of large mixed-quality datasets is future work.

## Claude's Take

> [!claude] The most useful finding is a negative one: 1,615 hours of MimicGen data don't help
> The synthetic data is 72% of the advertised "2,200+ hours". Adding it to the 404 h of human pretraining *lowers* downstream success (Table 4):
>
> | Target data | Human300 | + MG60 |
> |---|---|---|
> | 10% | 40.0 | 35.9 |
> | 100% | 52.5 | 51.1 |
> | 10%, Composite-Unseen only | 32.3 | 22.7 |
>
> The headline Table 2 still uses the MG60 mixture, so the best number (52.5) is not the main configuration. MimicGen covers only 60 atomic tasks: 100× more atomic data doesn't buy composite competence, while more distinct tasks (Human50 → Human300: 34.7 → 40.0) do.

> [!claude] "Seen" vs "Unseen" and "pretraining" vs "target" kitchens: read the column headers
> The same split name means different things in different tables.
>
> | Protocol | Composite-Unseen means | Kitchens |
> |---|---|---|
> | Multi-task (Table 1) | Truly zero-shot (GR00T 4.4%) | Pretraining |
> | Foundation model | 500 target demos each | Target |
>
> That's why Unseen (42.1) can beat Seen (40.6) in the foundation-model tables.
>
> The kitchen shift is large too: Composite-Seen 9.6% in pretraining kitchens (Table 1) vs 0.0% in target kitchens (Table 2, pretraining only), though the runs also differ in mixture and steps. Any "RoboCasa365" number needs its protocol, kitchens and split.

> [!claude] Small numbers that don't quite add up
> - Table 5 says 20 real trials per task, but 52% and 84% would need 10.4 and 16.8 successes. Perhaps trial counts differ by task.
> - The text says the sim-and-real gain is 18.1 points; the table averages differ by 18.0 (61.8 vs 79.8).
> - Human pretraining data is 404 h in Table 7 but 411 h in Section 4.2.
>
> The real-world result is thin evidence of transfer: 4 tasks on a DROID-style Franka, with sim mid-training on the 150 best-performing tasks and co-fine-tuning that includes sim versions of the four real tasks.

> [!claude] As a benchmark it measures recipe sensitivity as much as model quality
> Within one model, protocol choices swing results by 20–50 points (LoRA 1.2 vs full 20.0; joint 22.5 vs two-stage 51.1). Only four policies are compared, each with one budget, and there are no seeds or confidence intervals. Gaps of 2–3 points (π0 15.0 vs π0.5 16.9) shouldn't be over-read.
>
> The lasting value is the infrastructure: 365 tasks with success predicates, 2,500 scenes and an open dataset. That's why agentic papers like [[enpire]] can drop scripts into it with fixed seed lists.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **Predecessor**: RoboCasa (Nasiriany et al., RSS 2024)
- **Data generation**: MimicGen; DexMimicGen; sim-and-real co-training (Maddukuri et al., RSS 2025)
- **Other large simulation benchmarks**: BEHAVIOR-1K; LIBERO; [[robotwin-2]]; [[robodojo]]; ManiSkill; RoboLab
- **Results on RoboCasa365 in the library**: [[enpire]]; CaP-X (the coding-agent baseline in ENPIRE)

## TODO

- [ ] Check the RoboCasa365 repo for an official leaderboard or a fixed evaluation seed list, and which protocol (multi-task vs foundation-model, which kitchens) later papers use
- [ ] Find which GR00T N1.5 checkpoint ENPIRE used for its RoboCasa365 baseline
