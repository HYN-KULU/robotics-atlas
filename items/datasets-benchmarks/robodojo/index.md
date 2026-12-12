---
type: paper
title: "RoboDojo: A Unified Sim-and-Real Benchmark for Comprehensive Evaluation of Generalist Robot Manipulation Policies"
short: RoboDojo
authors: [Tianxing Chen, Yue Chen, Zixuan Li, Junyuan Tang, Kailun Su, Haoran Lu, Weijie Wan, Baijun Chen, Songling Liu, Yao Mu, Hao Dong, Wojciech Matusik, Mingyu Ding, Wenbo Ding, Ping Luo, Masayoshi Tomizuka]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2607.04434
website: https://robodojo-benchmark.com/
code: https://XPolicyLab.github.io
categories: [datasets-benchmarks]
keywords: [benchmark, RoboDojo, bimanual manipulation, Isaac Sim, sim-and-real evaluation, leaderboard, VLA, world action model, domain randomization, policy evaluation]
tldr: "A bimanual manipulation benchmark with 42 Isaac Sim tasks in five capability dimensions (Generalization, Memory, Precision, Long-Horizon, and Open, which has no training data) plus 18 real tasks on a standardized remote-evaluation rig across three arm types. Of 30 fine-tuned policies, the best reaches 8.80% average success in sim (Hy-Embodied-0.5-VLA) and 12.8% in the real world (π0.5), against 76.03% and 100% for expert teleoperators. The overall score is a mean over dimensions, so the 8 Open tasks carry a fifth of it."
status: to-read
tier: B
tier_why: "Know the five dimensions and that 'Open' changes what 'trained on' means"
idea: benchmarks
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: robotwin-2
    note: Predecessor benchmark from the same lead author (Tianxing Chen) and group; RoboDojo claims stronger randomization (up to 25 vs 10 clutter objects) and compares throughput against it
  - id: vpp2
    note: Reports 32.26% overall success on RoboDojo-Sim (leaderboard, Oct 2026), the top entry, with per-dimension tables that also list GPT-6-Astra (22.48%)
  - id: pear
    note: RL-trains a reasoning VLM on two RoboDojo Open tasks and reports 5.50% on the full benchmark under the official rule, next to the agent-track entries GPT-5.5 and DeepSeek-Flash
  - id: fast-rua
    note: Uses 594 GPT-6 Astra RoboDojo trajectories as SFT data and reports 90.0% on the general_pickup task
  - id: rax
    note: Evaluates agent-written programs on 7 RoboDojo tasks with the native partial-credit score (78.3 vs 24.9 for VPP2)
  - id: agentic-robotics-behind-schedule
    note: The essay's backdrop is frontier VLMs (GPT-6 Astra) doing well on benchmarks like RoboDojo
  - id: robocasa365
    note: Listed in RoboDojo's benchmark comparison table (365 tasks, MuJoCo, single-arm, no sim-and-real)
---

## Summary

RoboDojo is three things in one release: a benchmark suite, a public leaderboard, and a policy-integration framework.

The authors' complaint about existing benchmarks: they are either narrow (many variants of one pick-and-place skill) or sim-only / real-only. RoboDojo offers both tracks behind one policy interface.

### The four components

| Component | What it is |
|---|---|
| **RoboDojo-Sim** | 42 bimanual tasks on a simulated ARX X5 (Isaac Sim / Isaac Lab, built on MagicSim), in 5 capability dimensions |
| **RoboDojo-RealEval** | 18 real tasks (6 each on ARX X5, Piper, Piper X) on a standardized enclosed rig with remote cloud evaluation |
| **XPolicyLab** | A shared `update_obs / get_action / reset` interface over WebSocket + MessagePack; 30 policies integrated and fine-tuned |
| **Heterogeneous parallel sim** | Different tasks and scenes in one vectorized Isaac process |

### Data

| Track | Training data |
|---|---|
| Sim | 3,500 trajectories: 100 per training task (34 tasks) + 100 domain-randomized "DLC" trajectories; 20.66 h at 25 Hz |
| Sim, Open dimension | None (evaluation-only by design) |
| Real | 1,800 teleop trajectories: 100 per task from 4 operators; 17.91 h at 25 Hz |

Real and sim tasks are deliberately **not paired**. The real track tests deployability, not sim-to-real transfer.

### Headline

- Best sim policy: Hy-Embodied-0.5-VLA, **8.80%** average success. Human teleop: 76.03%.
- Best real policy: π0.5, **12.8%** success. Human teleop: 100%.
- Open tasks: best fine-tuned policy **1.67%** (π0.5).

![RoboDojo overview](figs/fig1-overview.webp)
*Paper Fig. 1: sim and real tracks, XPolicyLab, and the leaderboard (frozen 1–3 Jul 2026)*

## Benchmark design

{{viz: viz/anatomy.html height=700 caption="The five dimensions, their tasks and which library items used them, plus a worked example of the dimension-averaged score (drawn by Claude, clickable)"}}

![RoboDojo tasks](figs/fig2-tasks.webp)
*Paper Fig. 2: the 42 simulation tasks by dimension, the domain-randomization and DLC scenes, and the 18 real-world tasks*

### The five sim dimensions

| Dimension | Tasks | Training demos | What it tests |
|---|---|---|---|
| Generalization | 12 | 100 per task, standard scene only | Unseen backgrounds, lighting, up to 25 clutter objects, new object instances |
| Memory | 6 | 100 per task | Acting on something seen earlier (e.g. an object that left the conveyor) |
| Precision | 8 | 100 per task | Tight tolerances, contact-rich steps |
| Long-Horizon | 8 | 100 per task | Many dependent sub-steps, handovers |
| Open | 8 | **None** | New task specifications built from skills seen elsewhere |

### Sim evaluation protocol

| Setting | Value |
|---|---|
| Episodes per task | 50 (Generalization: 25 standard + 25 randomized) |
| Seeds for leaderboard entries | 3 → 150 episodes per task |
| Horizon | 1.2× the 90th-percentile demo length (1.5× for short auto-generated tasks) |
| Metrics | Success rate (binary) and score (partial progress) |
| Dimension value | Mean over its tasks |
| **Overall value** | **Mean of the 5 dimensions** |

Two consequences:

- One Open task weighs 1/40 of the total; one Generalization task weighs 1/60.
- The sim score is never defined in the paper. [[rax]] quotes "native score tiers", e.g. 25/50/100 for make_toast.

### Real evaluation protocol

| Setting | Value |
|---|---|
| Trials | 10 per task, 180 per policy |
| Reset | Pre-collected layouts replayed via a transparent overlay on the live camera view |
| Horizon | 1.5× the 90th-percentile demo length |
| Scoring | 3 blind raters score success and sub-steps; averaged |
| Training seeds | 1 per embodiment |

![RoboDojo-RealEval rig](figs/fig7-realeval.webp)
*Paper Fig. 7: the RoboDojo-RealEval platform (1.5 m × 1.5 m frame, 1.2 m × 1.2 m table, one head + two wrist cameras, fixed mounts)*

### Leaderboard rules (Sec. 3.3, App. A.2)

To be a **verified** entry, a submission must:

1. run through the official online evaluation system;
2. report 3 sim seeds and all 3 real embodiments;
3. pass **hidden verification layouts** (to catch overfitting to public layouts);
4. release checkpoint, code and configs through XPolicyLab;
5. release evaluation videos.

Unverified results go to a separate "closed-source track".

According to [[pear]], the leaderboard also has an **agent track** for language models used as policies. The paper itself doesn't describe it.

## Key Results

{{viz: viz/results.html height=730 caption="Paper leaderboard per dimension, full-benchmark numbers cited in library items, and task-subset numbers (redrawn by Claude from RoboDojo Table 1, VPP2 Tables 3/7, PEAR App. E, RAX Table 2, Fast-RUA Sec. 4.1; hoverable, with table views)"}}

### Sim leaderboard (Table 1, frozen 3 Jul 2026)

Score / success %:

| Policy | Gen | Prec | LH | Mem | Open | **Avg** |
|---|---|---|---|---|---|---|
| Hy-Embodied-0.5-VLA (best avg) | 11.77 / 8.39 | 13.81 / 8.00 | 25.74 / 14.92 | 13.37 / 12.11 | 0.65 / 0.58 | **13.07 / 8.80** |
| Spatial Forcing | 14.12 / 9.33 | 17.33 / 10.58 | 23.26 / 14.58 | 5.43 / 4.11 | 1.78 / 1.58 | 12.38 / 8.04 |
| π0.5 | 13.37 / 8.17 | 12.40 / 5.50 | 23.54 / 14.67 | 5.78 / 4.56 | 1.98 / 1.67 | 11.41 / 6.91 |
| X-VLA | 10.48 / 6.78 | 18.32 / 12.00 | 16.53 / 9.75 | 4.76 / 3.56 | 0.55 / 0.50 | 10.13 / 6.52 |
| OpenVLA-OFT (last) | 0.04 / 0.00 | 0.20 / 0.00 | 0.70 / 0.00 | 0.00 / 0.00 | 0.08 / 0.08 | 0.21 / 0.02 |
| Human expert (teleop) | 90.05 / 87.83 | 68.06 / 64.00 | 83.63 / 74.25 | 75.25 / 74.33 | 85.13 / 79.75 | 80.42 / 76.03 |

*30 policies in total; full list in the viz.*

### Randomization (Table 3, Generalization score)

| Policy | Standard | Random | Relative drop |
|---|---|---|---|
| Hy-Embodied-0.5-VLA | 21.98 | 1.57 | 92.9% |
| π0.5 | 20.92 | 5.82 | 72.2% |
| Spatial Forcing | 21.25 | **6.98** | 67.2% |

The authors credit Spatial Forcing's 3D alignment for retaining more than its π0.5 base.

### Leader by dimension

- Generalization: Spatial Forcing (9.33%).
- Precision: X-VLA (12.00%).
- Long-Horizon and Memory: Hy-Embodied-0.5-VLA.
- Open: π0.5 (1.67%).

### Real world (Table 2, overall score / success %)

| Policy | Score | Success |
|---|---|---|
| π0.5 | 22.9 | 12.8 |
| InternVLA-A1 | 12.0 | 7.2 |
| GalaxeaVLA | 9.0 | 4.4 |
| Xiaomi-Robotics-0 | 7.9 | 3.9 |
| DM0 | 0.0 | 0.0 |

- Piper X is nearly unsolved; π0.5's 9.1 / 3.3 is the best average there.
- Sim and real rankings are "partially aligned": InternVLA-A1 and GalaxeaVLA rank higher in real than in sim.

### Stability and cost

| Measurement | Result |
|---|---|
| Cross-GPU std of sim average (3 policies, layout 0) | ≤ 0.5 pp success |
| Std of real overall success over 3 reruns | ≤ 1.3 pp |
| Largest per-task real std | 23.1 pp (π0.5, store_in_safe) |
| Sim throughput, zero action, heterogeneous vs not | 77.4 vs 40.0 interactions/s |
| Sim throughput with π0.5 inference | 64.0 vs 39.2 interactions/s |
| Full real evaluation of π0.5 | 202.0 min for 180 trials |
| 5-object scene reset | 14 s on average |

## Who reports on RoboDojo in this library

| Item | What they report | Protocol | Comparable to the leaderboard average? |
|---|---|---|---|
| [[vpp2]] | Overall **32.26%** SR / 39.26 score, plus per-dimension Table 7 | Official protocol; post-trained on RoboDojo demos + history frames; baselines copied from the leaderboard (Sept/Oct 2026) | **Yes**: same metric, leaderboard numbers |
| [[pear]] | Full benchmark **5.50%** (21/540); general_pickup 71.2%, align_blocks 78.8% | Official rule, but **10 episodes per task setting**; RL-trained on **two Open tasks** | Same metric, much noisier, Open contaminated |
| [[fast-rua]] | general_pickup **90.0%** (45/50) | After SFT on 594 GPT-6 Astra RoboDojo trajectories, which include Open tasks | No: single task, in-domain |
| [[rax]] | 7 tasks, mean **78.3** vs VPP2 24.9 | Score (partial credit), agent-written programs with RGB-D, IK and the rubric; 30–50 layouts | No: subset, score not SR, different inputs |

Other entries quoted in those papers (from the leaderboard):

| Entry | Overall success | Source |
|---|---|---|
| GPT-6-Astra | 22.48% | VPP2 Table 7 |
| Xiaomi-Robotics-1 | 13.93% | VPP2 Table 7 |
| OpenWAM-α | 11.92% | VPP2 Table 7 |
| π0.5 | 6.93% (paper: 6.91%) | VPP2 Table 7 |
| DeepSeek-Flash (agent track) | 1.92% | PEAR Fig. 11 |
| GPT-5.5 (agent track) | 0.88% | PEAR Fig. 11 |

> [!claude] The Open dimension is where "trained on" quietly changes meaning
> RoboDojo keeps the Open tasks free of training data. Two library agent papers train on them anyway:
> - [[pear]] runs RL on general_pickup and align_blocks, both Open.
> - [[fast-rua]] SFTs on traces that include Open tasks (its Fig. 3 example is solve_equation).
>
> My breakdown of PEAR's 5.50% from its App. E: Open 22.5%, Memory 5%, everything else 0. So **3.75 of the 5.50 points come from the two RL-trained tasks**. PEAR is open about this, but the number shouldn't sit next to leaderboard entries without that note.

> [!question] How is GPT-6-Astra evaluated on RoboDojo, and is it a verified entry?
> VPP2 cites "An unexpected robot policy" (Zhang et al. 2026) for the 22.48% entry. The RoboDojo paper (v3, July) has neither GPT-6-Astra nor an agent track. No library note states Astra's harness, episode count or hidden-layout verification.

## Limitations (per the authors)

- Real and sim tasks are not matched, so sim-to-real transfer isn't measured directly.
- The real track is "compact rather than exhaustive": 6 tasks per embodiment, 10 trials each.
- Per-task real variance is large.
- Isaac Sim rendering adds minor cross-GPU nondeterminism.
- Coverage is tabletop bimanual arms with parallel grippers only. Dexterous hands, humanoids, tactile and mobile manipulation are future extensions.

## Claude's Take

> [!claude] Dimension averaging is a design choice with real consequences
> Each Open task gets 1.5× the weight of a Generalization task. A method that cracks two Open tasks moves the overall score far more than one that solves two Generalization tasks (see the PEAR worked example in the viz).
>
> The single average also bundles opposite profiles:
>
> | | Overall | Open | Gen. random |
> |---|---|---|---|
> | VPP2 | 32.26 | 4.08 | 12.56 |
> | GPT-6-Astra | 22.48 | 31.00 | 28.33 |
>
> Read RoboDojo per dimension, never by the average alone.

> [!claude] Score vs success, and the missing score definition
> Every table reports "score / success", and the gap is used as evidence of partial progress. But the paper gives no per-task score rubric for sim or real. RAX's comparison uses *score*; VPP2's headline uses *success*. "RAX 78.3 vs VPP2 32.26" mixes the two.

> [!claude] The 100% human real-world reference says little
> Teleoperators score 100 / 100% on all 18 real tasks. They are also the people who collected the data (>1,500 h experience each). That shows feasibility, nothing more. The sim human reference is more useful: 76.03% average, only 64.00% on Precision.

> [!claude] Strong infrastructure; the policy findings are mostly "everything is low"
> The reusable parts:
> - XPolicyLab with 30 actually fine-tuned policies and their hyperparameters (App. K);
> - heterogeneous-parallel Isaac evaluation;
> - hidden-layout verification and mandatory artifact release.
>
> The six "findings" explain numbers in the 0–15% range. At 150 episodes per task, ~1 pp gaps (Spatial Forcing 8.04 vs π0.5 6.91) are within plausible seed variance, and seed std isn't reported. Most baselines were fine-tuned by the benchmark team with one recipe each (e.g. ACT for 6K steps), so low ranks partly reflect budgets.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **Predecessors / siblings**: [[robotwin-2]]; RMBench (memory); MagicSim (simulation backbone); ManiTwin (assets)
- **Other manipulation benchmarks**: LIBERO, LIBERO-Pro, [[robocasa365]], RoboLab, BEHAVIOR-1K, SimplerEnv, CALVIN
- **Real-world evaluation**: RoboArena; RoboChallenge; ManipulationNet
- **Results on RoboDojo**: [[vpp2]], [[pear]], [[fast-rua]], [[rax]]; "An unexpected robot policy" (GPT-6 Astra on RoboDojo)

## TODO

- [ ] Find the per-task score tiers for RoboDojo-Sim in the benchmark docs (robodojo-benchmark.com/doc) and check whether the agent track uses the same horizons and hidden-layout verification
- [ ] Read "An unexpected robot policy" for GPT-6 Astra's RoboDojo protocol (the 31.00% Open number)
