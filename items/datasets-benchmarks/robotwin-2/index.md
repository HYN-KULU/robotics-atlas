---
type: paper
title: "RoboTwin 2.0: A Scalable Data Generator and Benchmark with Strong Domain Randomization for Robust Bimanual Robotic Manipulation"
short: RoboTwin 2.0
authors: [Tianxing Chen, Zanxin Chen, Baijun Chen, Zijian Cai, Yibin Liu, Zixuan Li, Qiwei Liang, Xianliang Lin, Yiheng Ge, Zhenyu Gu, Weiliang Deng, Yubin Guo, Tian Nian, Xuanbing Xie, Qiangyu Chen, Kailun Su, Tianling Xu, Guodong Liu, Mengkang Hu, Huan-ang Gao, Kaixuan Wang, Zhixuan Liang, Yusen Qin, Xiaokang Yang, Ping Luo, Yao Mu]
year: 2025
venue: arXiv
arxiv: https://arxiv.org/abs/2506.18088
website: https://robotwin-platform.github.io
code: https://github.com/robotwin-Platform/RoboTwin
categories: [datasets-benchmarks]
keywords: [benchmark, data generation, bimanual manipulation, domain randomization, SAPIEN, code generation, VLM feedback, sim-to-real, cross-embodiment, RoboTwin]
tldr: "A SAPIEN-based bimanual data generator and 50-task benchmark. An LLM writes task programs against a skill API and repairs them from execution logs plus a VLM observer, a 731-object library (RoboTwin-OD) supplies clutter, and scenes are randomized in clutter, lighting, 11k textures, table height and language. Single-task policies trained on 50 clean demos collapse under randomized evaluation (Pi0 46.4% → 16.3%, DP3 55.2% → 5.0%), and adding 1k randomized sim trajectories to 10 real demos lifts real RDT success from 9.0% to 42.0% in the hardest setting."
status: to-read
tier: B
tier_why: "Bimanual robustness benchmark; know the setting"
idea: benchmarks
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: robodojo
    note: Successor benchmark from the same lead author and group (Isaac Sim, 42 tasks, sim-and-real); claims stronger randomization than RoboTwin 2.0 (25 vs 10 clutter objects) and 77.4 vs 44.6 interactions/s
  - id: fast-rua
    note: Uses 482 GPT-6 Astra robot-use trajectories collected in RoboTwin 2.0 as part of its SFT data; reports no RoboTwin evaluation
  - id: far-1
    note: Uses RoboTwin sequences (via SpatialBench-dynamic) as a depth / camera-pose evaluation set, not as a manipulation benchmark
  - id: robocasa365
    note: The other large simulation framework in this batch; RoboTwin 2.0's comparison table lists RoboCasa (25 tasks) as lacking automatic data generation and dual-arm focus
---

## Summary

RoboTwin 2.0 is mainly a **data generator**, with a benchmark built from what it generates.

It targets three gaps the authors see in synthetic bimanual data:

- no automatic quality control for new tasks;
- "superficial" domain randomization;
- no handling of embodiment differences.

### The four pieces

| Piece | What it does |
|---|---|
| **Expert code generation** | An LLM writes a `play_once()` program; simulation runs plus a VLM observer drive repairs |
| **RoboTwin-OD** | 731 annotated objects in 147 categories |
| **Domain randomization** | Five axes: clutter, textures, lighting, table height, instructions |
| **Embodiment-aware grasping** | Grasp candidates biased toward reachable directions, for five arm types |

### Released

- 50 tasks.
- More than 100,000 pre-collected trajectories on Hugging Face.
- A leaderboard.

![RoboTwin 2.0 overview](figs/fig1-overview.webp)
*Paper Fig. 1. The "Auto Code Generation" panel compares RoboTwin 2.0 + MM FB (71.3%) with RoboTwin 1.0 variants only; RoboTwin 2.0 without feedback already reaches 62.1%.*

## Method

### 1. Expert code generation

![Expert code generation](figs/fig3-codegen.webp)
*Paper Fig. 3: code agent → 10 simulated runs → execution log + VLM observation → repair*

1. An LLM (DeepSeek-V3) writes a `play_once()` program against a skill API (`grasp_actor`, `place_actor`, functional points).
2. Each program runs 10 times in simulation.
3. A VLM observer (a Kimi vision model) inspects keyframes to localize the failing step.
4. The code agent repairs the program.
5. The loop stops at >50% success or after 5 iterations.

### 2. RoboTwin-OD

| Source | Objects |
|---|---|
| Reconstructed in-house with Rodin | 534 |
| Objaverse | 153 |
| PartNet-Mobility (articulated) | 44 |
| **Total** | **731 in 147 categories** |

- Each object has grasp, functional and placement point/axis annotations.
- Each object has 15 language descriptions.

### 3. Domain randomization

![Domain randomization](figs/fig4-domain-randomization.webp)
*Paper Fig. 4: fixed scene vs randomized clutter, lighting, table height, background and language; the 11k texture library*

| Axis | Setting |
|---|---|
| Clutter | Distractors; objects similar to the task objects are excluded |
| Textures | 11,000 Stable-Diffusion textures, filtered from 20,000 |
| Lighting | Randomized |
| Table height | Up to 3 cm |
| Instructions | 50 train / 10 eval templates per task; 12 / 3 object descriptions |

### 4. Embodiment-aware grasping

- Multiple grasp candidates per object, biased toward reachable directions.
- Five arm types: Aloha-AgileX, ARX-X5, Piper, Franka, UR5.

### Benchmark protocol (Sec. 4.5, App. J–K)

| Setting | Value |
|---|---|
| Training | Single-task, **50 clean expert demos per task** |
| Embodiment | Aloha-AgileX |
| Rollouts | 100 per task per setting |
| **Easy** | Clean scenes, like the training data |
| **Hard** | Randomized clutter, lighting, textures, table height + unseen instructions |
| VLAs (RDT, Pi0) | Fine-tuned from released weights |
| ACT, DP, DP3 | Trained from scratch |

"Hard" is a train-clean / test-randomized generalization test, not a harder task.

## Key Results

{{viz: viz/results.html height=560 caption="Benchmark Easy vs Hard per policy and per task, the data-generator experiments, and the sim-to-real study (redrawn by Claude from paper Tables 1–4 and 10; hoverable, with table views)"}}

### Benchmark average, 50 tasks (Table 10)

| Policy | Easy | Hard |
|---|---|---|
| DP3 | 55.2 | 5.0 |
| Pi0 | 46.4 | 16.3 |
| RDT | 34.5 | 13.7 |
| ACT | 29.7 | 1.7 |
| DP | 28.0 | 0.6 |

- Pretrained VLAs keep more under Hard than from-scratch policies.
- DP3 is best on Easy. The authors note this "partly stem[s] from perfect point clouds and clean background segmentation".

### Code generation ASR (Table 1, 10 tasks)

| Variant | RoboTwin 1.0 | RoboTwin 2.0 |
|---|---|---|
| One-shot (vanilla) | 47.4 | 62.1 |
| + execution logs (FB) | 60.4 | 66.7 |
| + VLM observer (MM FB) | 63.9 | **71.3** |

On all 50 tasks, the same R2.0 + MM FB pipeline averages **43.34%**, with 18 tasks at 0% (Table 9).

### Expert data collection by arm (Table 2)

| Arm | RoboTwin 1.0 → 2.0 |
|---|---|
| Piper | 2.4 → 25.1% |
| Aloha | 65.1 → 78.8% |
| Franka, UR5 | Unchanged |
| Average | 52.2 → 60.5% |

### Pretraining (Table 3, 8 tasks, randomized evaluation)

| Policy | Released weights | + 9,600 clean traj. | + 9,600 randomized traj. |
|---|---|---|---|
| RDT | 18.8 | 14.6 | **24.8** |
| Pi0 | 22.5 | 24.9 | **29.1** |

The authors read RDT + Clean not beating released RDT as evidence that the low VLA numbers are not a real-to-sim gap.

### Sim-to-real (Table 4)

Setup: four tasks on a COBOT-Magic arm, RDT backbone, ±1 cm camera-pose jitter in sim.

| Training data | Unseen background + clutter |
|---|---|
| 10 real | 9.0% |
| 10 real + 1k sim | 42.0% |
| 1k sim only | 29.5% |

- Sim data helps on average in every configuration.
- It doesn't help on every task. Handover Block, seen + cluttered: 16% → 12%.
- Click Bell, seen + clean: 36% → 24%.

## Who uses RoboTwin 2.0 in this library

| Item | How | Comparable numbers? |
|---|---|---|
| [[robodojo]] | Successor benchmark, same lead author. Uses RoboTwin 2.0 as the randomization baseline (at most 10 clutter objects vs 25) and throughput reference (44.6 vs 77.4 interactions/s) | No RoboTwin scores reported |
| [[fast-rua]] | 482 of its 2,793 SFT trajectories are GPT-6 Astra robot-use traces collected in RoboTwin 2.0 | No RoboTwin evaluation |
| [[far-1]] | RoboTwin sequences appear in the SpatialBench-dynamic depth / pose evaluation | Different task (3D geometry) |

Also: Hy-Embodied-0.5-VLA's RoboDojo recipe follows "its official open-source evaluation setting on RoboTwin 2.0".

No item in the library reports policy success on the RoboTwin 2.0 benchmark, so there is nothing to compare yet.

## Limitations (per the authors)

- The VLM observer is unreliable (numbers in Claude's Take).
- It misses subtle orientation errors.
- It misses failures from invisible factors, such as wrong grasp-axis parameters.
- DP3's strong Easy results depend on simulator-perfect point clouds and segmentation.
- Future work: real-world deployment and multi-object task complexity.

## Claude's Take

> [!claude] The headline relative gains come from the hardest cell
> The abstract's "367%" (real + sim) and "228%" (sim only) are exactly the **unseen background + cluttered** cell: 9.0 → 42.0 and 9.0 → 29.5. Fig. 1's "4.7×" is the same cell.
>
> - Over all four configurations, the average goes from 17.0 to 41.4 (my average of Table 4), still ~2.4×.
> - The baseline is RDT on only **10** clean real demos, so almost anything helps.
> - Trial count per cell isn't given (all values are multiples of 2%).

> [!claude] The automated code generator is a weaker pillar than the framing suggests
> The 71.3% ASR is on **10** tasks. On all 50 tasks the same pipeline gets **43.34%**, with **18 at 0%** (Open Laptop, Hanging Mug, Turn Switch, Shake Bottle, ...). Yet all 50 tasks have expert data, so the released data presumably comes mostly from human-written programs (App. G.5 shows a human-written `place_shoe`).

> [!claude] The VLM observer is a noisy critic
> On 130 curated executions it reaches accuracy 0.431. My reading of the confusion matrix (29 successes, 101 failures):
>
> | Measure | Value |
> |---|---|
> | Failed runs labeled successful | **61 of 101** |
> | Failed runs caught | 40 |
> | Failure-step localization | 12/40 = 30% |
>
> The text calls this "over-predict[ing] errors", the opposite of what the matrix shows. The +4.6-point gain from VLM feedback (66.7 → 71.3) is real but modest.

> [!claude] As a benchmark: a clean robustness probe, not a capability ladder
> The clean-train / randomized-test split isolates visual robustness, and 100 rollouts per setting is well powered. But it's single-task, 50-demo imitation: it measures few-shot robustness of an architecture, not generalist capability.
>
> [[robodojo]] addresses exactly this with multi-task data, capability dimensions and an Open split. The numbers here date from mid-2025 (Pi0, RDT, DP3); check the online leaderboard before quoting a "state of the art".

> [!question] Unclear numbers in the paper
> - **"10.9% gain in code generation success rate"** (abstract): only R2.0 + MM FB vs **R1.0 + FB** (71.3 − 60.4) gives 10.9 in Table 1. Other pairs: +9.2 vs R2.0 Vanilla, +7.4 vs R1.0 + MM FB, +23.9 vs R1.0 Vanilla.
> - **Five vs eight tasks**: Section 4.3 says "five unseen tasks", but Table 3 has eight.
> - **Table 2 vs Appendix Table 11**: Aloha RoboTwin 1.0 is 65.1 vs 65.3; Piper gain +22.7 vs +22.8.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **Predecessor**: RoboTwin 1.0 (CVPR 2025, generative digital twins); RoboTwin dual-arm collaboration challenge report (CVPR 2025 MEIS workshop)
- **Successor**: [[robodojo]]
- **LLM-generated simulation data**: GenSim2; RoboGen; RoboCodex; RoboScript
- **Other simulation benchmarks / generators**: [[robocasa365]]; ManiSkill2; RoboVerse; LIBERO; Meta-World
- **Policies evaluated**: RDT-1B; π0; DP3; ACT; Diffusion Policy

## TODO

- [ ] Check the current RoboTwin 2.0 leaderboard (robotwin-platform.github.io/leaderboard) for newer VLA / WAM entries under the Easy / Hard protocol
- [ ] Check in the repo how many of the 50 released task programs are LLM-generated vs human-written
