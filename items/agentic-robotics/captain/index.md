---
type: paper
title: "CaPtain: Post-Training Open Robot-Use Agents with a Physics Critic"
short: CaPtain
authors: [Yijia Fan, Xilin He, Yilei Jiang, Dongming Wu, Jiaxu Wang, Xiangyu Yue]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2610.40799
website: https://waltstephen.github.io/captain/
code: https://github.com/waltstephen/CaPtain
categories: [agentic-robotics, code-as-representation]
keywords: [robot-use agent, code as policies, supervised fine-tuning, reinforcement learning, credit assignment, asymmetric actor-critic, LIBERO-Pro, sim-to-real, real-time control]
tldr: Post-trains Qwen3.5-4B into a robot-use agent that writes Python against 22 low-level perception, measurement and guarded-motion primitives (no grasp skills, no VLA). It uses in-harness SFT on mostly GPT-6 Astra episodes, then multi-turn RL in which a critic reading privileged simulator state credits each request by its change in predicted success. Held-out LIBERO goes 0% → 55.4% (SFT) → 73.8% (RL), LIBERO-PRO reaches 78.5% (GPT-6 Astra in the same harness 68.5%), critic-free GRPO ends below its SFT start, and the local model finishes SO-101 twin tasks 4–15× faster than frontier models.
status: to-read
tier: B
tier_why: "4B agent on low-level primitives; the credit-assignment idea is better shown by InSync"
idea: open-rua
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: fast-rua
    note: Same problem (SFT on GPT-6 Astra traces, then RL in LIBERO) with a 27B model, higher-level 3D tools and plain GRPO; Fast-RUA cites CaPtain as concurrent work. CaPtain's ablation suggests critic-free GRPO stalls at its level of control
  - id: pear
    note: RL-only recipe on Qwen3.8-27B with JSON pose deltas; both report LIBERO (73.8 vs 74.4, different episode sets) and RoboDojo near the floor. Not cited by CaPtain
  - id: aspire
    note: Frontier-API code agent; CaPtain lists its 71.7% on LIBERO-PRO (copied, test-time oracle/memory protocol) below its own 78.5%
  - id: agenticroborl
    note: Also post-trains an open planner for LIBERO-PRO, but around an RL-tuned π0.5 skill; CaPtain lists it at 81.3% and contrasts its +5.9 RL gain with its own +19.4
  - id: fewer-tokens
    note: Source of the "GPT-6 Astra solves 94.0% of LIBERO-PRO with a coding harness" claim and of the PyRUA-Lean-4B RoboTwin baseline (52.4% vs CaPtain 22.6%, different protocol)
  - id: rax
    note: Frozen coding agent that compiles per-task programs on LIBERO-Pro; same "code against a robot API" idea with no weight updates. Not cited
---

## Summary

### The problem

**Robot-use agents** (RUAs) drive a robot the way a computer-use agent drives a computer: look at images, write code against primitives, read back what happened.

Today's capable RUAs are not trained:

- Some prompt a closed frontier model every episode.
- Others delegate the actual manipulation to a VLA or skill, so code only re-sequences skills.
- Small open VLMs fail outright: **Qwen3.5-4B solves 0% of LIBERO** in this paper's harness.

### The approach

CaPtain (CUHK MMLab) post-trains a small open VLM to make *every* manipulation decision itself. One component per requirement:

| Requirement | Component |
|---|---|
| Expose every decision to learning | **CaPtain-Harness**: 22 low-level primitives, no `grasp()`, no VLA, a text receipt after every call |
| A starting point that ever succeeds | **In-harness SFT** on ~26k rows of mostly GPT-6 Astra episodes |
| Credit for ~30 requests from one outcome | **Multi-turn RL with a physics critic** on privileged simulator state, removed at test time |

### Headline numbers

| Setting | Result |
|---|---|
| Held-out LIBERO initial states | 0% → 55.4% (SFT) → **73.8%** (RL) |
| LIBERO-PRO, 3 suites | **78.5%** (GPT-6 Astra in the same harness: 68.5%) |
| RL gain on 3 untrained perturbation suites | +17.6 to +21.2 points |
| SimplerEnv WidowX / CaP-Bench, zero-shot | 83.3% / 75.0 |
| Real SO-101 after sim-twin adaptation | 38/40 trials |
| Median time to success vs frontier models | 24 s vs 101–357 s |

Weights, SFT data and the RL infrastructure are released.

![CaPtain overview](figs/fig1-overview.webp)
*Paper Fig. 1*

## Method

{{viz: viz/pipeline.html height=700 caption="One request in CaPtain-Harness, the post-training pipeline, and an illustrative demo of same-t credit vs standard TD vs outcome-only GRPO (drawn by Claude, clickable)"}}

### The harness: the policy decides, the harness measures

- The harness measures, checks and executes; the policy decides.
- `measure_object_geometry` returns centre, extents, heights, yaw and offset to the destination, never a grasp pose.
- The policy computes grasp position, orientation, approach height, speed and jaw timing in its own Python.
- `move_to` is a straight Cartesian sweep with IK, self-collision checks and force-guarded stops.
- A completion gate checks the agent's own measurements and may reject `finish()` twice.

Two success metrics:

| Metric | Definition |
|---|---|
| Host success | The benchmark's goal predicate on the final state |
| Strict success | Host success **and** the agent called `finish()` |

A motion receipt looks like this (Appendix A.6):

```
move_to: ok; stopped_reason=target_reached executed_distance_m=0.1681 max_observed_force_n=5.198
```

![Method overview](figs/fig2-method.webp)
*Paper Fig. 2: inference in CaPtain-Harness (top); SFT, RL with the physics critic, and test (bottom)*

### SFT

- Loss on agent tokens, reasoning included.
- Turns stuck in failure or recovery loops are masked out (~3.6% of requests).
- Visual QA is mixed in at loss weight 0.5.
- Earlier `mark_point` pixel coordinates are masked with p = 0.2, so the model must look at the image.

| Data source | Tokens |
|---|---|
| GPT-6 Astra | 654M |
| GPT-6.1 Sol | 63M |
| GPT-6 Sol | 14M |
| Successful RL rollouts | 52M |

**Lesson on layouts (B.2).** SFT data from official LIBERO states (objects move ~1.4 cm between states) made the model memorise positions and ignore the image. Data was therefore collected on wide layouts (~15 cm).

### RL with the physics critic

The critic $V_\phi(s_t, t)$ is an ensemble of five MLPs over 36 privileged features, the request index and the task. The credit for request $t$ is

$$\delta_t = c_t + V_\phi(s_{t+1}, t) - V_\phi(s_t, t)$$

- Both terms use the same $t$ ("same-t"), so a request that only perceives gets ≈0 one-step credit.
- The clock running down is not charged to anyone.
- GAE (λ = 0.9) passes credit back to the perception that enabled a grasp.
- A group-relative outcome term over G = 4 rollouts ranks episodes from the same start.

| Terminal outcome | Return |
|---|---|
| Success + `finish()` | 1 |
| Success, missed finish | 0.25 |
| Other failure | 0 |
| Budget exhausted | −0.1 |
| False finish | −0.3 |

| RL setting | Value |
|---|---|
| Update | Streaming SAO-style, keep tokens with 0.2 < ratio < 4, KL to SFT (β = 0.002) |
| Batch | 1,024 episodes per optimizer step (gradient-noise scale is in the thousands) |
| Starts | 5,600 wide-layout + 1,760 official LIBERO states; 240 evaluation states excluded |
| Early stop | Critic cuts rollouts judged lost (24–26% of episodes) |
| Length | 300 rounds = 75 updates = 76.8k episodes |
| Compute | 1,290 H100-h RL + 120 H100-h SFT |

Background on GRPO and critics: [[sft-grpo-primer]].

## Key Results

{{viz: viz/results.html height=640 caption="SFT vs RL across the LIBERO family, the LIBERO-PRO comparison, RL ablations, speed, and what lines up with Fast-RUA / PEAR (redrawn by Claude from the paper; hoverable, with table views)"}}

### LIBERO family

| Suite | SFT | RL | Reference |
|---|---|---|---|
| LIBERO held-out states, host / strict | 55.4 / 52.1 | **73.8 / 67.5** | base 0.0 |
| LIBERO-PRO 3 suites | 59.5 | **78.5** | GPT-6 Astra (same harness) 68.5 |
| LIBERO-PRO 4 suites | 49.2 | 68.6 | |
| LIBERO-Plus (700-case sample) | 48.6 | 66.1 | |
| LIBERO-MAX Dynamic | 40.0 | 61.2 | |

### Zero-shot transfer

| Benchmark | CaPtain-4B | Reference |
|---|---|---|
| SimplerEnv WidowX | 83.3% | ManiAgent (GPT-5) 86.8 · π0.5 57.1 |
| CaP-Bench | 75.0 | CaP-X Gemini-3-Pro 73.5 · CaP-RL 7B 62.0 |
| RoboTwin 2.0 Hard | 22.6% | π0.5 (trained on it) 46.0 · PyRUA-Lean-4B 52.4 (other protocol) |
| RoboDojo, SR / Score | 0.8% / 1.7 | GPT-6 Astra agent 22.5% / 29.0 |

### Real robot and speed

| Setting | Result |
|---|---|
| SO-101, 4 tasks × 10 trials | 10, 10, 8, 10 / 10 (no baseline) |
| Robot time per request | ≈1.2 s (0.76 s model) on two RTX 4090s |
| Median time to success, SO-101 twin | **24 s** vs DeepSeek-V4.1-Flash 101 · GPT-6.1-Sol low 151 / high 357 |
| Policy compute per LIBERO episode | ≈52 GPU-s (~$0.03–0.06) |

*Paper Tables 1–4, 14, 16; Fig. 5; Sections 4.1–4.6; Appendix D.2. Baselines are copied from their papers except GPT-6 Astra and Guava, which the authors ran in CaPtain-Harness.*

![Real-robot episodes](figs/fig4-real-robot.webp)
*Paper Fig. 4: (a) SO-101 stacking, (b) XR1 "put the cube that has the color of the sky into the container that is not round"*

{{video: https://waltstephen.github.io/captain/assets/video/real_a_fast.mp4 caption="Project page: XR1, 'put the yellow cube in the wooden tray' (23 requests, ~157 s including inference; sped up)"}}

## What matters: ablations and analysis

### The physics critic (Table 3)

Each variant is one 128-round run from the SFT checkpoint.

| Variant | Host | Strict |
|---|---|---|
| CaPtain-4B (round 128) | 72.5 | 66.2 |
| w/o same-t | 69.6 | 55.8 |
| w/o critic credit | 65.4 | 59.2 |
| w/o early stop | 62.9 | 50.8 |
| SFT only | 55.4 | 52.1 |
| Critic-free GRPO | 49.6 | 34.2 |
| Value head on policy state | 0.0 | 0.0 |

- Critic-free GRPO matches the full method until round 50, then declines **below the SFT start**.
- The value-head variant learns that stopping without `finish()` is the cheapest failure; by round 128 every episode does this.

### What the critic credits

- Perception-only requests: 59% of requests, 0.95% of one-step credit (19.6% with the standard TD difference).
- Grasps: 4.6% of requests, 31.5% of credit.
- Critic AUC: 0.874 within a start-state group, 0.962 overall.

### Finish collapse late in RL

- After about round 340, host success holds at ~65% but strict success falls from ~60% to 44%.
- The policy keeps re-verifying solved scenes until it runs out of requests.
- The critic sees every post-success state as V ≈ 1, so stopping gets no credit. Hence the round-300 checkpoint.

### What the policy reads

- Swapping in images from another start makes `mark_point` coordinates 0.515 nats/token less likely.
- A linear probe decodes "object held" at AUC 0.956, even with all images masked: physical state is read mostly from receipts.
- The policy doubts or rejects 67% of bad measurements and 7% of good ones.

### Transfer is uneven

- Strong: SimplerEnv 83.3%, CaP-Bench 75.0.
- Weak: RoboTwin 22.6%, with 0 of 35 simultaneous two-arm instances solved.
- Near zero: RoboDojo 1.7; 21 of 46 first failures are reach / IK limits of the X5 arms.
- Several backend adapters are benchmark-specific (Table 6).

### Benchmarks in common with library items

| Benchmark | CaPtain | Library item | Comparable? |
|---|---|---|---|
| LIBERO | 73.8 (240 held-out states) | [[pear]] 74.4 (2,000 eval eps); [[fast-rua]] 88.76 (training curve) | No: different episode sets and metrics |
| LIBERO-PRO Pos+Task, states 1–10 | 68.6 (4 suites) | [[agenticroborl]] 71.0 | Same episodes; AgenticRoboRL trains on these tasks and uses a VLA |
| LIBERO-PRO, other aggregations | 68.6 | [[pear]] 62.1 (mean of 4 perturbation types) | No |
| RoboDojo | 0.8% / 1.7 | [[pear]] 5.50; [[fewer-tokens]] 51.6% (frontier planner) | Same benchmark, different task counts |
| RoboTwin 2.0, 250 scenes | 21.6% | [[fewer-tokens]] Coder-4B 52.4% with a VLA tool | Same scenes, different tools |

Neither PEAR nor Fast-RUA is cited, and there is no RoboLab-120 number to compare with Fast-RUA's 50.8%.

> [!question] What tasks and simulators are in the SFT data?
> Table 7 splits the SFT data by source ("broad-coverage", "hard-task targeted", RL rollouts), not by benchmark.
>
> - Appendix B.2 implies wide-layout LIBERO starts across all suites.
> - If any data came from perturbed LIBERO-PRO/Plus scenes or the transfer benchmarks, the "never seen in training" claims would weaken.

> [!question] How much twin data does real-robot adaptation use?
> Section 4.5 says CaPtain-4B is fine-tuned "on episodes from each arm's simulated twin".
>
> - The episode count, who generated them, and whether this is SFT or RL are not given.
> - So "no real-world data" holds, but the real-robot model is a twin-adapted variant, not the LIBERO checkpoint.

## Limitations (per the authors)

The paper has no limitations section. Its failure analyses list:

- Simultaneous two-arm motion is unsolved (0/35 on RoboTwin).
- Unfamiliar arms' reach limits dominate RoboDojo failures.
- Late in RL the agent over-verifies instead of calling `finish()`; they suggest giving stopping its own target.
- On the SO-101, 17% of motion commands are rejected as unreachable for a 5-joint arm.
- ~7 mm head-camera calibration error causes the stacking failures.

## Claude's Take

> [!claude] The real contribution is credit assignment
> [[fast-rua]] and [[pear]] both use outcome-only GRPO with a 0/1 reward. CaPtain shows, with a controlled ablation, that at fine-grained control critic-free GRPO can stall and then fall below its SFT start.
>
> - The same-t trick is small and clean: time is in the critic's input but held fixed inside each difference.
> - Caveat: one seed per variant, 128 rounds.
> - Caveat: the GRPO variant also loses early stopping and sub-goal rewards, so not all of its 22.9-point gap is credit assignment.
> - One possible reason plain GRPO was enough for Fast-RUA: a higher-level harness and only 30 updates (CaPtain's GRPO run still matched the full method at round 50 ≈ 12 updates).

> [!claude] "Held-out LIBERO" means held-out initial states, and checkpoint selection touched them
> RL trains on all 40 LIBERO tasks. The 73.8% is on official states 11–16 of those same tasks.
>
> - Fig. 8's checkpoint sweep, which motivates picking round 300, evaluates "40 official seed-11 episodes". Seed 11 is one of the six test states: mild leakage into model selection.
> - The better evidence is the perturbation suites: +17.6 to +21.2 points with paired McNemar tests.
> - Even there, RL starts randomise lighting, camera and materials, which overlap with LIBERO-Plus's light, camera and background categories.

> [!claude] The LIBERO-PRO table is protocol soup, except for two rows
> Table 1 mixes latched success, 100–500 turn budgets, test-time oracles, ground-truth depth and different trial counts, all copied from other papers (the authors flag this).
>
> - Like-for-like rows: **GPT-6 Astra 68.5%** and Guava 13.8%, both run in CaPtain-Harness.
> - Beating the teacher that generated most of the SFT data by 10 points is the cleanest student-beats-teacher result in the library. Fast-RUA's similar claim (88.76 vs 80.6) compares a training curve with someone else's evaluation.
> - [[agenticroborl]] (81.3%) and Harness VLA (87.7%) rank higher but lean on an RL-tuned π0.5 trained on LIBERO.

> [!claude] Speed is real, but measured against slow frontier settings
> 1.22 s per request comes from 4-bit weights, an MTP speculative-decoding head and a 256-token thinking cap.
>
> - The 4–15× speedup is against frontier models in the **Codex harness**, not in CaPtain-Harness.
> - No success rates are given for that comparison.
> - Re-grasping a moved object in 12–15 s vs 72–890 s is still a meaningful reaction-time result.
> - The four real-robot tasks (38/40) have no baseline.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **Post-training robot agents (concurrent)**: [[fast-rua]]; [[pear]]; [[agenticroborl]]; [[fewer-tokens]] (PyRUA); Guava; SPARK; SenseNova-RoboRSI; CaP-X / CaP-RL
- **Frontier RUAs on LIBERO-PRO**: OpenRUA; Harness VLA; K1; WAA; [[aspire]]; RACaP; RATs
- **RL machinery**: SAO (streaming RL); asymmetric actor-critic; turn-level credit for multi-turn agents
- **Benchmarks**: LIBERO, LIBERO-PRO, LIBERO-Plus, LIBERO-MAX, RoboTwin 2.0, SimplerEnv, CaP-Bench, RoboDojo

## TODO

- [ ] Check the released SFT dataset (YijiaFan/CaPtain-SFT-Data) for which benchmarks and layouts the episodes come from
- [ ] Read Guava and SPARK, the other open-weight LIBERO-PRO agents in Table 1
