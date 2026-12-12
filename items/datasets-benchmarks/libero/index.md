---
type: paper
title: "LIBERO: Benchmarking Knowledge Transfer for Lifelong Robot Learning"
short: LIBERO
authors: [Bo Liu, Yifeng Zhu, Chongkai Gao, Yihao Feng, Qiang Liu, Yuke Zhu, Peter Stone]
year: 2023
venue: NeurIPS 2023 (Datasets & Benchmarks)
arxiv: https://arxiv.org/abs/2306.03310
website: https://libero-project.github.io
code: https://github.com/Lifelong-Robot-Learning/LIBERO
categories: [datasets-benchmarks]
keywords: [benchmark, LIBERO, continual learning, lifelong learning, imitation learning, behavior cloning, procedural generation, knowledge transfer, simulation benchmark]
tldr: "A Robosuite-based benchmark for lifelong robot learning: 130 language-conditioned manipulation tasks with 50 human demos each, in suites that isolate spatial (LIBERO-Spatial), object (LIBERO-Object) and goal (LIBERO-Goal) knowledge, plus LIBERO-100 (LIBERO-90 + LIBERO-Long). The original study finds sequential fine-tuning has the best forward transfer, PackNet/ER the best overall AUC, and LIBERO-90 pretraining hurts downstream lifelong learning. Today the four suites are mostly used as a multitask success-rate benchmark, where demo-trained policies mostly report 94–99%."
status: to-read
tier: B
tier_why: "Know the four suites"
idea: benchmarks
added: 2026-12-09
reviewed:
cover: figs/fig1-suites.webp
related:
  - id: libero-pro
    note: Perturbed re-evaluation of the same four suites (objects, positions, instructions, environments) to separate memorization from generalization
  - id: pear
    note: RL-trains a robot-use VLM on all four suites without demos; its Table 2 gives per-suite numbers for frontier VLMs, PEAR and π0.5
  - id: fast-rua
    note: Runs GRPO on the four suites and reports LIBERO training-curve success (88.76%), not a held-out evaluation
  - id: pld
    note: Reports Spatial/Object/Goal only (no Long) and uses LIBERO-90 for task-coverage experiments
  - id: vpp2
    note: Reports the 4-suite average (98.8) next to nine other imitation policies copied from prior work
  - id: rax
    note: A coding agent with goal images and ≤20 exploration episodes per task scores 98.5 on 40 LIBERO tasks
  - id: aspire
    note: Seeds its skill library from LIBERO-90 for zero-shot transfer to LIBERO-Pro Long
---

## Summary

LIBERO was built to study **lifelong learning in decision-making (LLDM)**. One policy learns tasks one after another and loses access to earlier tasks' data.

It should learn new tasks quickly (forward transfer) and not forget old ones (backward transfer).

The authors' argument: robot tasks mix **declarative knowledge** (what and where objects are) with **procedural knowledge** (how to open a drawer), so failures are hard to attribute. They build task suites that change one factor at a time.

### Contributions

- **Procedural task generator** on Robosuite. Instruction templates are mined from Ego4D language annotations.
- Each task gets a PDDL-style scene file: object regions, initial predicates, and a goal as a conjunction of predicates (`On`, `In`, `Open`, `TurnOff`, …).
- **130 fixed tasks** in four suites.
- **50 human-teleoperated demonstrations** per task (SpaceMouse).
- Three reference architectures: ResNet-RNN, ResNet-T, ViT-T (all ≈13.5 GFLOPs).
- Five learning schemes: SeqL, ER, EWC, PackNet, MTL.
- An initial study of five topics: knowledge type, architecture, algorithm, task ordering, pretraining.

![LIBERO task suites and research topics](figs/fig1-suites.webp)
*Paper Fig. 1: the four procedurally generated suites (top) and the five research topics (bottom). The panel captions for Object and Spatial look swapped relative to Sec. 4.2 (see Claude's Take).*

## Benchmark design

{{viz: viz/anatomy.html height=490 caption="Task suites (clickable) and how LIBERO's lifelong metrics react to learning speed and forgetting (drawn by Claude; the metrics tab is illustrative, with formulas from paper Eq. 3)"}}

### Task suites

| Suite | Tasks | What varies | Knowledge type | Role in the paper |
|---|---|---|---|---|
| LIBERO-Spatial | 10 | Layout only; two identical bowls, put the right one on a plate | Declarative (spatial) | Lifelong sequence |
| LIBERO-Object | 10 | Which object to pick and place | Declarative (objects) | Lifelong sequence |
| LIBERO-Goal | 10 | The goal; same objects and layout | Procedural | Lifelong sequence |
| LIBERO-90 | 90 | Everything; short-horizon, kitchen / living room / study scenes | Mixed | Pretraining data (topic T5) |
| LIBERO-Long (LIBERO-10) | 10 | Everything; two sub-goals per task | Mixed | Lifelong sequence, downstream of pretraining |

![Procedural generation pipeline](figs/fig2-procedural-generation.webp)
*Paper Fig. 2: Ego4D-derived instruction templates → scene selection → PDDL file specifying objects and regions (A), initial configuration (B) and goal predicates (C)*

### Protocol (Sec. 5.1, Appendix D)

| Setting | Value |
|---|---|
| Training per task | 50 epochs of behavior cloning on 50 demos |
| Policy head / language | GMM action head; BERT task embedding by default |
| Evaluation during training | Every 5 epochs, 20 rollouts, max 600 steps |
| Checkpoint per task | The best evaluated checkpoint |
| Retention check | After each task, 20 rollouts on every earlier task |
| Seeds | 3 |

### Metrics (Eq. 3)

$c_{i,j,e}$ is the success on task $j$ after learning $i-1$ tasks and $e$ epochs on task $i$.

- **FWT**$_k$: mean of $c_{k,k,e}$ over the 11 evaluated epochs $e\in\{0,5,\dots,50\}$.
- FWT is the area under the **current task's** learning curve. It rewards learning fast, not zero-shot transfer.
- **NBT**$_k$: mean drop $c_{k,k}-c_{\tau,k}$ over later tasks $\tau>k$ (lower is better).
- **AUC**$_k$: mean of FWT$_k$ and all later $c_{\tau,k}$, i.e. learning plus retention.

## Key Results (original study)

{{viz: viz/results.html height=490 caption="All 12 algorithm × architecture combinations on the four suites, plus pretraining, task-ordering and language-embedding studies (redrawn by Claude from paper Table 8, Figs. 4–5 and Table 3; hoverable, with table views)"}}

### Main table

| ResNet-T, AUC ↑ (FWT / NBT) | LIBERO-Long | LIBERO-Spatial | LIBERO-Object | LIBERO-Goal |
|---|---|---|---|---|
| SeqL | 0.15 (0.54 / 0.63) | 0.20 (0.72 / 0.81) | 0.26 (0.78 / 0.76) | 0.22 (0.77 / 0.82) |
| ER | **0.32** (0.48 / 0.32) | 0.56 (0.65 / 0.27) | 0.44 (0.67 / 0.43) | 0.49 (0.64 / 0.34) |
| EWC | 0.02 (0.13 / 0.22) | 0.06 (0.23 / 0.33) | 0.16 (0.56 / 0.69) | 0.06 (0.32 / 0.48) |
| PackNet | 0.25 (0.22 / 0.08) | **0.63** (0.55 / 0.07) | **0.60** (0.60 / 0.17) | **0.75** (0.63 / 0.06) |
| MTL (success rate) | 0.48 | 0.83 | 0.54 | 0.80 |

*Paper Table 2 (= the ResNet-T rows of Table 8). Mean over 3 seeds; standard errors in the viz.*

### Algorithms

- **SeqL has the best FWT on every suite.** All lifelong methods slow down learning of the new task.
- **EWC is worse than SeqL** even in AUC.
- **PackNet wins the three 10-task "LIBERO-X" suites.**
- **ER wins LIBERO-Long** with ResNet-T (0.32 vs PackNet 0.25). The authors attribute this to PackNet's shrinking per-task capacity.

### Architectures

- Temporal transformers (ResNet-T, ViT-T) beat ResNet-RNN.
- With ER, ResNet-T beats ViT-T everywhere except LIBERO-Object.
- ViT-T + PackNet gives the best LIBERO-Long AUC (0.34).

### Other studies

| Study | Finding | Source |
|---|---|---|
| Language embedding | BERT, CLIP, GPT-2 and a "Task + ID" string are indistinguishable on LIBERO-Long (AUC 0.30–0.35). The authors read this as embeddings acting like task IDs | Table 3 |
| Task order | Five orderings move AUC 0.24–0.32 (ER) and 0.25–0.33 (PackNet); significant only for PackNet | Fig. 4 |
| Pretraining on LIBERO-90 | All five pairs score lower on LIBERO-Long after BC pretraining, e.g. ER + ResNet-T 0.32 → 0.22 | Fig. 5 |
| BC loss as proxy | EWC sometimes has the lowest loss but poor success, so checkpoints are selected by success | Appendix E.2 |

![Pretraining effect on LIBERO-Long](figs/fig5-pretraining.webp)
*Paper Fig. 5: LIBERO-Long lifelong performance with vs without pretraining on LIBERO-90, with multitask learning as a reference*

### LIBERO-90 multitask success (Table E.3)

The appendix reports multitask success on every LIBERO-90 task (20 rollouts each). My averages over the 90 tasks:

| Architecture | Mean success |
|---|---|
| ResNet-RNN | 15.4% |
| ResNet-T | 16.8% |
| ViT-T | 15.6% |

- Ten tasks are 0% for all three architectures.
- They include every LIVING ROOM SCENE1 task.

## Who reports LIBERO in this library

{{viz: viz/library.html height=640 caption="Every LIBERO number in the library, grouped by protocol, plus per-suite breakdowns where available (compiled by Claude from the notes of VPP2, PLD, PEAR, Fast-RUA and RAX; hoverable, with table views)"}}

No library item uses LIBERO as a *lifelong* benchmark. They all use the suites as fixed multitask tasks and report **success rate**, under different protocols.

| Item | What is reported | Protocol | Comparable with |
|---|---|---|---|
| [[vpp2]] | LIBERO-ID 98.8 (avg of 4 suites); baselines 86.6–98.6 | Trained on LIBERO demos; baselines copied from their papers | Other demo-trained 4-suite averages |
| [[pld]] | π0 93.4 → 97.2, OpenVLA 91.8 → 99.2 | Spatial/Object/Goal only, **no Long**; 50 episodes per task; residual RL + SFT on demo-trained VLAs | Only other 3-suite averages |
| [[pear]] | 1.6 → 74.4; GPT-6 Astra max 80.6; π0.5 96.9 | No demos; robot-use VLM outputs end-effector deltas; RL on the 4 suites; 2,000 eval episodes | Frontier VLMs under the same interface. Not π0.5, which was trained on the demos |
| [[fast-rua]] | 88.76 after 30 RL updates | **Training-curve** success of GRPO on the 4 suites, after SFT on GPT-6 Astra traces (including LIBERO-PRO) | Nothing directly; Fast-RUA's own note flags this |
| [[rax]] | 98.5 on 40 tasks | Frozen coding agent; 3 goal images and ≤20 exploration episodes per task | Loosely with demo-trained averages (different supervision) |
| [[aspire]] | No plain-LIBERO number | LIBERO-90 seeds a skill library for zero-shot LIBERO-Pro Long | n/a |

PLD also runs LIBERO-90 coverage and LIBERO-10 one-shot experiments.

### Things to watch

- **π0.5 96.9** appears in both PEAR and VPP2, copied in both cases (PEAR's note: from the openpi README).
- **π0** is 94.2 in VPP2 (4 suites) and 93.4 in PLD (3 suites, PLD's own SFT run). Different runs and averages, not a discrepancy.
- **3-suite and 4-suite averages differ.** Long is the lowest suite for every model that reports per-suite numbers, except the medium-effort frontier VLMs.
- **The top is within noise.** At 2,000 episodes, the binomial standard error of 98.8% is about 0.24 points (my calculation). VPP2's table doesn't state its episode count.
- VPP2 98.8, DiT4DiT 98.6, Cosmos-Policy 98.5 and RAX 98.5 can't be separated.

## Limitations (per the authors)

The paper has no limitations section. The conclusion lists open directions:

- better architectures for spatial and temporal information
- algorithms that improve forward transfer (all tested lifelong methods hurt it)
- pretraining methods that help rather than hurt later lifelong learning
- user privacy, since the lifelong learner learns from humans

Implicit limits of the study:

- behavior cloning only, with small (≈13.5 GFLOP) policies
- three seeds
- three classic lifelong algorithms

## Claude's Take

> [!claude] The benchmark that won is not the benchmark that was designed
> LIBERO was designed for *sequential* learning. Its own multitask baseline reached only 0.48 on LIBERO-Long and ~17% on LIBERO-90 (my average of Table E.3).
>
> The field now uses the four suites as a *multitask, in-distribution* success benchmark. Policies train on the same tasks, demos and initial-state distribution they are tested on.
>
> On that use it is saturated: nine of ten demo-trained models in VPP2's table are at 94–99%. A 98.8 vs 98.6 gap says nothing.
>
> What LIBERO still measures well:
> - **sample efficiency without demos** (PEAR 1.6 → 74.4; frontier VLMs 48–81)
> - **robustness to layout or instruction changes**, through [[libero-pro]]

> [!claude] One name, five protocols in this library
> The tempting comparisons are all invalid:
> - Fast-RUA 88.76 vs PEAR 74.4: training curve vs evaluation.
> - PEAR 74.4 vs π0.5 96.9: no demos vs 50 demos per task.
> - PLD 99.2 vs VPP2 98.8: 3 suites vs 4.
>
> Valid comparisons exist only within a protocol group, which is how the library viz is organised.

> [!claude] "Forward transfer" means learning speed here
> FWT$_k$ never compares against learning task $k$ from scratch, so it can't show positive transfer.
>
> SeqL's "surprising" best FWT follows almost by construction. ER, EWC and PackNet all constrain plasticity, so they learn the new task more slowly.

> [!claude] Checkpoints are picked on the reported rollouts
> $c_{k,k}$ is the **max over 11 evaluations of 20 rollouts**, on the same rollouts that are reported (following Robomimic).
> - This biases $c_{k,k}$ upward.
> - It inflates NBT, since later evaluations are single draws.
> - It favours methods with noisy learning curves.
>
> The algorithm *ranking* is probably robust (the gaps are large). Absolute NBT values shouldn't be compared with held-out benchmarks.

> [!claude] "Pretraining hurts" is about weak pretraining
> The Fig. 5 policies reach only ~15–17% multitask success on LIBERO-90 itself. A model that barely solves the pretraining set is a poor initialisation.
>
> Large-scale VLA pretraining is a different regime the paper doesn't test. [[pld]]'s LIBERO-90 coverage study and [[aspire]]'s LIBERO-90 skill library are more interesting modern uses of the 90-task set.

> [!claude] Small inconsistencies
> - **Fig. 1 captions are swapped.** Object reads "Different layouts, same objects" and Spatial "Different objects, same layout". Sec. 4.2 and the images say the opposite.
> - **Fig. 5's y-axis says "Success Rate"**, but the from-scratch bars are Table 8 **AUC** values (e.g. ER + ResNet-T 0.32). Only the multitask bars are success rates.
> - **Sec. 5.2** introduces the task-ordering study as "Q4"; it is Q5.

> [!question] How is NBT handled for the last task, and how many rollouts define $c_{k,k}$?
> Eq. 3 averages NBT$_k$ over $k\in[K]$, but NBT$_K$ has a $1/(K-k)=1/0$ factor. Presumably the last task is skipped; the paper doesn't say.
>
> It is also unclear whether the max over epochs that defines $c_{k,k}$ reuses the reported 20 rollouts (the text implies yes).

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **Perturbed / robustness re-evaluations of LIBERO**: [[libero-pro]]; LIBERO-Plus (used in [[pear]])
- **Lifelong / continual robot learning benchmarks**: Continual World (Meta-World); CORA
- **Other manipulation benchmarks**: Robosuite; Meta-World; RLBench; ManiSkill2; BEHAVIOR-1K; [[robolab]]
- **Lifelong learning methods evaluated**: ER (Chaudhry et al. 2019); EWC (Kirkpatrick et al. 2017); PackNet (Mallya & Lazebnik 2018)

## TODO

- [ ] Check the LIBERO repo's evaluation script for how the best checkpoint is selected (separate rollouts or the reported ones) and how NBT$_K$ is computed
- [ ] Find the original source of the 4-suite, 500-episodes-per-suite multitask protocol that VLA papers report, and whether initial states are fixed across papers
