---
type: paper
title: "SPAR: Scaling Native Robot Control in Foundation Models from Pre-Training to Real-Time Deployment"
short: SPAR
authors: [Manyuan Zhang, Pingrui Zhang, Jinjia Lin, Guanglu Wan, Jie Hu]
year: 2026
venue: Meituan tech report
arxiv:
website: https://manyuan97.github.io/spar/
code: https://github.com/manyuan97/spar
categories: [foundation-model, agentic-robotics, reinforcement-learning]
keywords: [robot-use agent, VLM, continual pre-training, co-training, supervised fine-tuning, reinforcement learning, credit assignment, chain of thought, LIBERO-Pro, real-time control]
tldr: Trains an unmodified Qwen3.5-9B (no action head, no harness) to output JSON end-effector deltas through a full foundation-model pipeline. The stages are ~45B tokens of joint robot+VLM continual pre-training on ~500K real trajectories, 7-suite Co-SFT with VLM data, and multi-turn RL with a new credit scheme (FDPO). SPAR-9B scores 99.5% on LIBERO with zero thinking tokens (PEAR-27B 74.4%), 79.2% on LIBERO-Pro (π0.5 53.3%), 87.5% on RoboDojo-2, +5 pp on 16 VLM benchmarks, and runs at 92 ms per step on one RTX 5090D.
status: to-read
tier: A
tier_why: "The 'native model, no harness' bet: full CPT + SFT + RL pipeline, zero CoT. The opposite design choice to Fast-RUA"
idea: open-rua
added: 2026-12-12
reviewed: 2026-12-12
cover: figs/fig1-overview.webp
related:
  - id: pear
    note: The direct predecessor and main baseline. Same CUA-style JSON ΔEEF protocol, but PEAR is RL-only from the base model; SPAR adds CPT + Co-SFT and gets 9B to beat 27B
  - id: fast-rua
    note: Another answer to PEAR's thousands-of-tokens reasoning. Fast-RUA keeps a tool harness and trains concise reasoning; SPAR drops tools and runs with zero CoT
  - id: pyrua-coder
    note: Same goal (an open local robot-use model that beats frontier VLMs at low latency) by the opposite route. PyRUA-Coder writes Python against primitives; SPAR emits raw ΔEEF JSON
  - id: zap
    note: Also post-trains a Qwen VLM to output motion directly with GRPO in sim and no action head; ZAP trains in simulation only, SPAR adds large-scale real-robot CPT
  - id: libero-pro
    note: Main OOD benchmark. SPAR reports the 4-perturbation macro-average, where every action-head VLA tops out at 44–53%
  - id: robodojo
    note: Dual-arm benchmark used for RoboDojo-2, the full 54-task sweep and the RL-objective comparison
  - id: agenticroborl
    note: Post-trains Qwen3.5-9B as a robot planner, but inside a harness that calls a frozen π0.5; SPAR trains the same base model as the whole policy
  - id: dapo
    note: The binary-outcome RL baseline that FDPO is compared against on RoboDojo
  - id: unexpected-robot-policy
    note: Zero-shot GPT-6 Astra as a whole policy, the frontier-VLM version of the native robot-use idea that SPAR trains into an open 9B model
---

## Summary

**Native robot-use agents (RUAs)** drive a robot the way computer-use agents drive a desktop. Each turn they read camera images and robot state, optionally think, and emit a JSON end-effector target that IK and an impedance controller track. There is no action head and no tool harness.

[[pear]] showed this can be trained with RL alone, but RL from the base model has two problems:

- it tops out at 74.4% on LIBERO;
- it only works with thousands of thinking tokens per turn. At low effort PEAR falls to 21.9%.

SPAR (*Scaling Pre-training for native Agentic Robot-use*, Meituan) argues this is not a limit of native control. The training pipeline is just incomplete. It runs the **full foundation-model lifecycle** on an unmodified **Qwen3.5-9B**:

| Stage | What | Scale |
|---|---|---|
| Data engine | Converts 7 real-robot datasets + 7 sim suites into replay-verified ΔEEF dialogues | ~500K real trajectories, ~16B robot tokens |
| 1 · Embodied CPT | Joint robot + VLM continual pre-training, with a second-stage "kinematic anneal" toward 3-camera dual-arm data | ~45B tokens (35% robot / 65% VLM) |
| 2 · Co-SFT | Full-episode multi-suite SFT + 8–16% VLM data, ~22-token kinematic CoT or no CoT | ~550K episodes, 278K context |
| 3 · Multi-turn RL | KL-regularized RL with **FDPO** credit assignment | 128 parallel Isaac Sim envs, G=8 |
| Edge engine | Prefix cache, suffix speculation, FP4 MLPs, persistent megakernel | 92 ms/step on one RTX 5090D |

![SPAR overview](figs/fig1-overview.webp)
*Paper Fig. 1*

Headline results:

- **LIBERO:** 99.50% with zero thinking tokens, 99.15% in Think mode.
- **OOD:** 89.71% on LIBERO-Plus and 79.15% on LIBERO-Pro, where π0.5 gets 53.30%.
- **Dual-arm:** 87.46% on RoboDojo-2.
- **VLM ability:** +5.09 pp over the base model on 16 VLM benchmarks.
- **Real robots:** dual-arm AgileX Piper at ~268–293 ms P50 with 3 cameras.

## Method

**Interface.** The interface is the same as PEAR's CUA-style multi-turn protocol. Each turn adds 2–3 camera images plus measured state, and the model answers with something like:

```
<think>Stage: approach target (4/17). arm large move right/down (-0.2,-2.0,-6.9), keep gripper open.</think>
{"arm": {"x": -0.2, "y": -2, "z": -6.9, "roll": 0, "pitch": 0, "yaw": 0}, "gripper": {"width": 0}}
```

In **Fast mode** the think block is empty and the model emits the JSON directly. Setpoints stream at 6–10 Hz to a high-rate impedance controller. The same interface runs single-arm Franka (sim), 14-DoF dual-arm ARX (sim), and real AgileX Piper, YAM and SO-101.

**Data engine.** Raw 15–30 Hz trajectories from YAM, Galaxea R1/R1-Lite, AgiBot G1, CobotMagic, DROID and RoboCOIN are resampled into macro ΔEEF setpoints. They are kept only if replaying them reproduces the trajectory: the LIBERO replay pass rate is 99.9%, and all-zero action turns drop from 31.0% to 0.6%.

**Stage 1 · CPT.** Four robot tasks are interleaved with VLM data: subtask control, inverse dynamics, multi-step planning, and 2D–3D grounding. The second ~17B tokens anneal the robot stream toward aligned 3-camera dual-arm platforms. That curriculum, not the token count, is what moves dual-arm control (see below).

**Stage 2 · Co-SFT.** Training uses whole episodes (up to 278K tokens) from LIBERO, RoboDojo, RoboCasa-24, RoboTwin 2.0, BridgeV2, Fractal and CALVIN, plus 8–16% VLM data. Robot turns carry either a ~22-token "kinematic" CoT (stage + metric ΔEEF) or no CoT. The final Co-SFT checkpoint is a 50/50 weight average of a balanced and a dual-arm-upweighted 46-task run.

**Stage 3 · RL with FDPO** (Frontier-Discounted Policy Optimization), which is critic-free and has three parts:

- **Frontier-gated shaping.** Positive shaping is paid only when task progress exceeds its previous high-water mark $m_t=\max_{s\le t}p_s$. Drops are penalized, and a drop followed by a re-grasp back to the old frontier earns zero, so "drop-and-regrasp" reward hacking does not pay. Returns are discounted ($\gamma=0.94$), so a pure binary task reduces to sharp, discounted terminal credit.
- **Trajectory-balanced normalization.** Each rollout gets equal weight $1/G$ in the group baseline, so long stalled episodes don't dominate token-pooled statistics.
- **SCAH** (self-calibrating adaptive horizon). Rollouts that stall on a progress frontier for 24 turns are truncated. Removing it doubles mean rollout length (28.0 → 55.2 turns).

![FDPO](figs/fig6-fdpo.webp)
*Paper Fig. 6*

**Edge engine.** The engine has four parts:

- a hybrid Gated-DeltaNet/KV prefix cache;
- periodic vision compaction, keeping context under 15K tokens;
- a zero-parameter suffix-tree speculative decoder, which exploits the fact that JSON keys repeat across turns;
- 4-bit quantization of only the stateless MLPs, fused into one persistent CUDA megakernel.

The recurrent and attention blocks stay FP8/BF16, because 4-bit rounding accumulates in the recurrent state over long rollouts.

## Key Results

{{viz: viz/results.html height=620 caption="Main comparison, reasoning budget, CoT format, VLM retention, RL objective and full-RoboDojo scaling (redrawn by Claude from the report's tables; hoverable, with table views)"}}

| | LIBERO | LIBERO-Plus | LIBERO-Pro | 16-Bmk VLM |
|---|---|---|---|---|
| GPT-6 Astra (Max) † | 80.6 | — | — | — |
| π0.5 | 96.90 | 85.70 ‡ | 53.30 | collapse |
| Best other VLA (Xiaomi-Robotics-0) | 98.10 | 82.07 | 49.67 | 3.16 |
| PEAR-27B (xhigh, 3.23k tok/turn) † | 74.4 | 62.2 | 62.1 | 69.82 |
| PEAR-27B (low, 0.86k tok/turn) † | 21.9 | 16.64 | 18.55 | 69.82 |
| SPAR-9B Co-SFT, Fast (pre-RL) | 90.75 | 78.91 | 68.86 | 73.09 |
| **SPAR-9B, Fast (0 CoT)** | **99.50** | 89.21 | **79.15** | 72.84 |
| **SPAR-9B, Think** | 99.15 | **89.71** | 78.11 | **73.25** |

*Report Table 3. † numbers reported by PEAR. ‡ reported by Flex-π. Qwen3.5-9B base: 0.15% LIBERO, 68.16% VLM.*

Other results:

- **RoboDojo-2 (dual-arm, 7-task RL):**
  - FDPO reaches 84.10% at Step 30, vs Binary RL 81.04% and Progress RL 75.84%;
  - within ~11 h it reaches 87.46%, vs PEAR-27B's reported 75.0%;
  - on unseen layouts it scores 88.07%.
- **Full RoboDojo (54 tasks, held out):** 12.27% with 24/54 tasks non-zero, vs PEAR-27B at 4.16% with 7/54. This bimanual-only RL also lifts RoboTwin 2.0 (45 → 50%) and LIBERO-Pro (68.86 → 75.73%) zero-shot.
- **Latency:** 92.0 ms P50 on LIBERO and 175–176 ms on 3-camera dual-arm, on one RTX 5090D. That is a 12.26× speedup over a 2-GPU BF16 HTTP baseline, with zero open-loop action error.
- **10,000-episode quantization audit:** the megakernel gets 97.80% on LIBERO vs 98.70% for cached BF16. Uniform 4-bit, including the recurrent state, falls to 95.95% (90.80% on LIBERO-10), even though its single-step error looks harmless.
- **Real robot (AgileX Piper, 0-CoT):** qualitative rollouts of rainbow sorting (122 turns), sandwich assembly with slip recovery (97 turns), and spelling MEITUAN with 7 blocks (186 turns). There is also rim-error self-correction and a zero-shot re-ordered spelling (T-I-M-E).

![Real robot rollouts](figs/fig15-real-robot.webp)
*Paper Fig. 15*

## What matters: Ablations

{{viz: viz/what-matters.html height=530 caption="CPT curriculum, data mix and VLM co-supervision, CPT vs bigger SFT, and the latency stack (redrawn by Claude from Tables 8 and 10)"}}

**CPT curriculum beats CPT volume.** Going from ~31B to ~44B uniformly-mixed tokens leaves RoboDojo-2 at 46.04%. Annealing the second 17B toward dual-arm 3-camera platforms gives 60.67% (+14.6 pp).

**CPT can't be replaced by more SFT.** The same 46-task, ~550K-episode Co-SFT gets 17.38% on RoboDojo-2 from the base model and 41.77% from the CPT backbone. RoboTwin 2.0 goes 28 → 46%.

**Multi-suite co-training transfers.** RoboDojo-only SFT + CPT gets 38.72% on RoboDojo-2; adding 6 other suites gets 60.67% (+21.95 pp). Single-domain SFT has the *lower* validation loss (0.0728 vs 0.0870), so offline loss ranks the two the wrong way round.

**8% VLM data removes forgetting.** Action-only SFT keeps MMLU but collapses 2D pointing by 44.4 pp (RoboRefIt 86.4 → 21.6%). Adding 8% VLM tokens brings the 16-benchmark average back to 71.55% and lifts LIBERO by 10.65 pp.

**Train on short kinematic CoT, then drop it.** The CoT format comparison (Table 5) under the same Co-SFT recipe:

| Training CoT | LIBERO (0-CoT) | LIBERO (Think) | RoboDojo-2 (0-CoT) |
|---|---|---|---|
| Verbose visual prose (~70 tok) | 80.10 | 70.60 | 18.90 |
| No robot CoT | 68.12 | — | 44.21 |
| Kinematic short CoT (~22 tok) | **87.00** | **93.90** | **60.67** |

Verbose prose is worse *with* thinking than without it. With short CoT, zero-CoT beats Think on RoboDojo-2 (60.67 vs 50.91%), which the authors attribute to text diluting long 3-camera histories.

## Limitations (per the authors)

- **Next steps:** scale to larger backbones, broader real-world multi-embodiment corpora and more physical deployments.
- **Not covered:** force/tactile feedback and whole-body mobile manipulation; they plan to extend the setpoint tokenization to both.

## Claude's Take

> [!claude] The real result is "zero CoT works", not 99.5% on LIBERO
> LIBERO is saturated by the VLAs too (96–98%), so 99.5% mainly closes the gap between native RUAs and VLAs. The new finding is that, after CPT + Co-SFT, the model needs no test-time reasoning at all. That reverses PEAR's dependence on 3k tokens per turn. The CoT-format ablation also suggests reasoning is useful as a **training scaffold** that gets internalized, not as test-time compute.

> [!claude] The LIBERO-Pro gap is the number to remember, but read the protocol
> 79.15% vs 44–53% for every action-head VLA is a big gap. It is the 4-perturbation macro-average excluding "none". The VLA numbers come from released checkpoints, and SPAR co-trained on far more diverse data (7 suites + 500K real trajectories) than those LIBERO-only VLAs saw. Some of the OOD gap is data breadth, not only "native token space vs action head".

> [!claude] Many baselines are copied, and PEAR is evaluated two ways
> GPT-6 Astra/Sol and PEAR's LIBERO numbers come from PEAR, and π0.5's LIBERO-Plus from Flex-π. On RoboDojo-2 the headline "+12.46 pp over PEAR" uses PEAR's reported 75.0%. SPAR's own re-evaluation of the released checkpoint gives 71.04%, which makes the gap even larger. The VLM audit, on the other hand, was run by the authors on every model, which makes it the most controlled comparison in the report.

> [!claude] FDPO's win is real but modest
> At matched Step 30, FDPO beats Binary RL by 3.1 pp (84.10 vs 81.04) with 26% less wall-clock. Part of the speed comes from SCAH truncating stalls, which is orthogonal to the reward design. Each comparison is a single run, and there are no seeds or error bars.

> [!claude] Real-robot evidence is qualitative
> The Piper rollouts (slip recovery, rim-error self-correction, re-ordered spelling) are compelling single episodes with turn-by-turn traces. However, the report gives no real-world success rates or trial counts. The 5-task real model is also trained on those tasks, so "zero-shot" applies only to the re-ordered spelling.

> [!claude] It's a systems paper as much as a model paper
> The latency stack is unusually well documented: each optimization step is measured, and the closed-loop quantization audit shows uniform 4-bit looks fine open-loop but drifts in recurrent state over 50 turns. This matters for anyone deploying hybrid linear-attention VLMs as policies. Compare [[pyrua-coder]], which reaches similar edge latency by using code and speculative decoding instead.

## Discussion Log

## My Notes

## Related Work to Read

- PEAR (Tang et al., 2026): [[pear]], the RL-only predecessor.
- LIBERO-Plus (Fei et al., 2026) and Flex-π (Yan et al., 2026), source of the π0.5 LIBERO-Plus number.
- Neso (the undiscounted "Progress RL" baseline) and MolinX Team (2026) on progress-guided multi-turn advantages.
- Xiaomi-Robotics-0/1, LingBot-VLA v1/v2, HY-VLA-0.5: the foundation VLAs in the forgetting audit.

## TODO

- [ ] Check whether the released SPAR-9B checkpoints include the real-robot 5-task model, and whether any real-world success rates appear later
- [ ] Compare SPAR's LIBERO-Pro protocol with the one [[pyrua-coder]] and [[fast-rua]] report before putting them on one chart
