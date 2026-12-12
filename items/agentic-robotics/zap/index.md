---
type: paper
title: "Pretraining Knows What, Simulation Teaches How: Compositional Generalization for Agentic Robotics"
short: ZAP
authors: [Benjamin Pikus, Daniel Saunders, Mircea Mironenco, Salman Mohammadi, Mathew Mathew, Sirou Zhu, Divya Makkar, Xuhua Huang, Qinbo Li, Supreeth Narasimhaswamy, Siyuan Cen, Dejia Xu, Shyamal Buch, Thomas Neff]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2610.35817
website: https://zero-real.github.io/
categories: [agentic-robotics]
keywords: [robot-use agent, VLM, supervised fine-tuning, GRPO, reward shaping, compositional generalization, sim-to-real, cross-embodiment, zero-shot transfer, real-time control]
tldr: Luma AI's Zero-real Agent Policy (ZAP) argues that a small open VLM already has the semantic reasoning for robot tasks and only lacks motion control. It teaches the latter to Qwen 3.6 27B entirely in simulation, on 40 simple tasks, from the model's own successes (GRPO warm-up + prefix-tree search → SFT → GRPO with a dense reward ladder), with no frontier teacher and no real data. Correct motion calls rise from 36% to 85%. It scores 74.0% on a bimanual RoboLab-120 port (GPT-6 Astra 72.2%), 29/30 real-robot trials (same as Astra, 3× faster and 17× cheaper), and 55.9% on single-arm Franka RoboLab-120 without training on that robot.
status: to-read
tier: A
tier_why: "Teacher-free: sim RL on 40 simple tasks alone, no frontier traces. The counterpoint to every distillation paper"
idea: open-rua
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: fast-rua
    note: Same goal (open ~27B robot-use agent, SFT then GRPO in sim, Franka RoboLab-120) but distils GPT-6 Astra; ZAP mines its own successes. RoboLab-120 Franka 55.9 (ZAP, zero-shot embodiment) vs 50.8 (Fast-RUA), different harnesses and unstated trial counts
  - id: pear
    note: The other teacher-free recipe (RL only, pose-delta JSON). Both use a bimanual YAM for real tests; ZAP adds SFT on self-mined traces, 3D perception readouts and a dense reward, and scores 55.9 vs 37.3 on Franka RoboLab-120 (not directly comparable)
  - id: captain
    note: Also argues small open models must learn low-level motion (no grasp macros) and also needs denser credit than a 0/1 outcome; CaPtain uses a privileged critic, ZAP a hand-designed reward ladder
  - id: rax
    note: Cited in ZAP's related work as compiling coding-agent exploration into robot programs; the opposite route (frozen frontier agent, per-task programs)
  - id: agentic-robotics-behind-schedule
    note: The essay's premise (frontier VLMs like GPT-6 Astra outputting end-effector poses) is ZAP's starting point; ZAP claims the capability mostly needs motion-control post-training, not frontier scale
---

## Summary

### The question

GPT-6 Astra driving a robot through a tool harness now beats VLAs and WAMs, but it is a trillion-parameter model.

- In this paper's harness it takes **397 s and $4.87** per real task.
- **ZAP** (Zero-real Agent Policy, Luma AI) asks whether a small open VLM already has most of what is needed.

### What vs how

The paper splits a robot-agent policy into two composable skills.

| Skill | Examples |
|---|---|
| **Semantic reasoning** ("what") | Which object is behind; how many bananas; the mate-in-one |
| **Motion control** ("how") | Grasp choice; approach height and angle; 3D perception → reachable poses |

Diagnosis of base **Qwen 3.6 27B** on RoboLab-120:

- Plans correctly in 95% of scenes.
- Succeeds in only 8.3%.
- Only **36% of its motion calls are correct**.
- 32% are physically impossible, 15% misdirected, 16% pointless.

Pretraining knows *what*; it lacks *how*.

### The recipe

ZAP teaches only the "how", entirely in Isaac Sim.

- **40 deliberately simple tasks**: pick, place, stack, reorient.
- Trained on **the model's own successes**.
- No frontier teacher and no real-robot data.

Three stages:

1. Mine successes with a short GRPO warm-up, plus a **prefix-tree search** over partial episodes for tasks that never succeed.
2. SFT on those self-generated traces (3.9k).
3. Long GRPO with a **dense per-task reward ladder** (approach → grasp → lift → transport → success).

### Headline numbers

| Setting | ZAP | Reference |
|---|---|---|
| RoboLab-120, bimanual YAM port | **74.0%** | GPT-6 Astra 72.2 · Opus 5.5 61.2 |
| Real YAM, 10 tasks × 3 trials | **29/30** | GPT-6 Astra 29/30 in the same harness |
| Time / cost per real task | **146 s / $0.29** | GPT-6 Astra 397 s / $4.87 |
| RoboLab-120, Franka (never trained on) | **55.9%** | Lakeside 51.0 (leading leaderboard VLA/WAM) |

Qualitative real demos:

- Seating a test tube in a rack.
- A mid-air bimanual handoff.
- Drawing an X in tic-tac-toe.
- A chess mate-in-one.

![ZAP overview](figs/fig1-overview.webp)
*Paper Fig. 1: trained on simple simulated tasks (left), tested zero-shot on real tasks with new objects, goals, strategies and reasoning (right)*

## Method

{{viz: viz/pipeline.html height=720 caption="The harness (tools, perception, controller) and the three training stages, with settings (drawn by Claude, clickable)"}}

### Harness (Section 3.1, Appendix A)

| Tool | What it does |
|---|---|
| `move_to` | Absolute end-effector pose for one or both arms, synchronized |
| `set_gripper` | Open / close |
| `change_query` | What SAM 3.1 should segment |
| `update_todo` | A plan that survives context truncation |
| `done` | End the episode |

- **No grasp macros or motion primitives.** In earlier versions they "raise the floor but also cap the ceiling".
- **Perception runs in the background.** SAM 3.1 masks + depth give each object's 3D centroid, height and principal axes, drawn as numbered boxes on the images.
- **Readable orientation.** Three angles (slot yaw, tilt, tilt direction) replace Euler angles or quaternions, avoiding the singularity at side grasps.
- **Controller feedback.** Each pose is validated, a straight Cartesian path is planned with dense IK, and the result is reported as reached / short / incomplete / not attempted with measured errors.
- **Swapping the robot** means swapping a declarative embodiment description.

![One interface across robots](figs/fig2-interface.webp)
*Paper Fig. 2: the same interface on the simulated YAM, the real YAM and a simulated Franka; only the system prompt changes*

### Self-mined SFT (Section 3.3)

- Rejection sampling from the base model is too inefficient: many tasks never succeed in hundreds of tries.
- A short GRPO warm-up (several dozen steps, oversampling hard tasks) produces successes from a slightly evolved model.
- For tasks that still never succeed, a **prefix-tree search** resets the simulator, replays a stored partial episode, restores the agent's context and samples a new continuation.
- Nodes are scored by branch success, progress and novelty.
- Up to ~1,000 leaves per task.

### GRPO settings

| Setting | Value |
|---|---|
| Objective | Dr. GRPO style (no std or length normalisation) |
| Groups | 2 groups × 8 rollouts per task → 640 episodes per batch |
| Parameters | **LoRA rank 64** |
| Episode | ≤ 50 turns; 127k max sequence length |
| Training | Asynchronous, prime-rl style, staleness ≤ 5 |

Background on GRPO: [[sft-grpo-primer]].

### The reward ladder

Partial credit is judged on the final scene and hand-designed per task type. For pick-and-place:

| Stage | Reward |
|---|---|
| Approach | up to 0.2 |
| Grasp | 0.2 |
| Lift | up to a further 0.55 |
| Transport | raises the total to at most 0.9 |
| Success | **5.0** minus a small length penalty |

- Success must hold for 0.5 s, to block reward hacking.
- Turns with no tool call or an invalid motion get a negative advantage regardless of outcome.
- That cut those error rates from 4% / 34% to 0% / 3%.

![How ZAP learns motion](figs/fig3-training.webp)
*Paper Fig. 3: GRPO warm-up and prefix-tree search mine successful episodes → SFT → long GRPO with a dense reward ladder*

## Key Results

{{viz: viz/results.html height=560 caption="Motion-call taxonomy and the what/how diagnosis, RoboLab-120 (bimanual), real-robot success with Wilson CIs, and Franka RoboLab-120 next to Fast-RUA and PEAR (redrawn by Claude; hoverable, with table views)"}}

### Diagnosis

| Metric | Base | ZAP |
|---|---|---|
| Motion calls correct | 36% | **85%** |
| Success when perception matches | 9.0% | 73.6% |

### Simulation

| Setting | Result |
|---|---|
| RoboLab-120, bimanual YAM port | **74.0%** (SFT only 58.3; base 8.3) |
| RoboLab-120, single-arm Franka (never trained on) | **55.9%** (leaderboard: Lakeside 51.0, FLUX 3 Action 42.9) |
| Same recipe, Qwen 3.5 9B trained on Franka sim tasks | 53.4% |

### Real YAM (10 tasks × 3 trials)

| Policy | Success |
|---|---|
| **ZAP** | **96.7%** (29/30, CI 83–99) |
| GPT-6 Astra, same harness | 96.7% |
| GPT-6 Astra, Robocurve harness | 36.7% |
| MolmoAct2 | 33.3% |
| Base Qwen 3.6 27B | 16.7% |

### Cost

| Policy | Per task | Per turn |
|---|---|---|
| **ZAP** | **146 s / $0.29** | 6.2 s |
| GPT-6 Astra | 397 s / $4.87 | 19.0 s |

ZAP is served with vLLM on one B300 ($7.10/h) with a 2-token MTP head.

*Paper Tables 1–5, Fig. 4, Sections 3.2–4.5.*

{{video: https://zero-real.github.io/media/real_handoff.mp4 caption="Project page: mid-air bimanual handoff of a test tube, then placing it in the rack (no bimanual training data)"}}

## What matters

### The diagnosis is the paper's best idea

- Failures are split into plan / perception / motion.
- Every motion call is labelled correct, impossible, misdirected or pointless.
- After training, base and ZAP agree on goals in >90% of scenes and on perception in 70%.
- Motion correctness goes from 36% to 85%.

That supports "training changed motion, not understanding", at least on these benchmarks.

### Data mining dominates

| SFT data | RoboLab-120 (bimanual) |
|---|---|
| 455 early-mined traces | 17.2% |
| 3.9k longer-mined traces | 58.3% |
| + GRPO | 74.0% (+15.7) |

- The reward-ladder values "were not ablated".
- The prefix-tree search has no ablation.

### Harness matters as much as model

- GPT-6 Astra scores 96.7% in ZAP's harness and 36.7% in the Robocurve harness on the same real tasks.
- So "matches GPT-6 Astra" holds within one harness designed alongside ZAP.

### Benchmarks in common with library items

| Benchmark | ZAP | Library item | Comparable? |
|---|---|---|---|
| RoboLab-120, Franka | 55.9 (zero-shot embodiment) | [[fast-rua]] 50.8; [[pear]] 37.3 | Loose ranking only: different harnesses, trials per task unstated |
| RoboLab-120, bimanual port | 74.0 | – | ZAP's own adaptation |
| Real bimanual YAM | 29/30 on 10 tasks | [[pear]] 18/30 on 2 tasks | Different task sets |

Further caveats on the Franka number:

- ZAP's harness adds SAM 3.1 3D readouts and uses 2 overhead + 1 wrist camera.
- Leaderboard references differ: ZAP cites Lakeside 51.0 / FLUX 3 Action 42.9; Fast-RUA and PEAR cite Cosmos3-Nano-Policy 36.8 / π0.5 28.0, an earlier snapshot.
- Base models differ: ZAP uses **Qwen 3.6 27B**; Fast-RUA and PEAR use Qwen3.8-27B.

> [!question] How many episodes per task on RoboLab-120?
> Neither the bimanual port (Table 1) nor the Franka transfer (Table 3) states seeds, layouts or episodes per task.
>
> - There are no confidence intervals for simulation.
> - Fast-RUA uses 120 tasks × 2 seeds on default layouts.
> - Without this, 74.0 vs 72.2 (Astra) and 55.9 vs 50.8 (Fast-RUA) can't be called differences.

> [!question] How does the reward ladder add up?
> Section 3.3 gives approach "up to 0.2", grasp "0.2", lift "up to a further 0.55", and transport "raises the total to at most 0.9".
>
> - Read cumulatively, 0.2 + 0.2 + 0.55 already exceeds 0.9.
> - So either lift is capped inside a shared budget or the terms overlap.
> - The paper doesn't give the formula; only the 5.0 success reward is unambiguous.

## Limitations (per the authors)

The paper has no limitations section. It notes:

- The partial-credit values were "holistically chosen" and not ablated.
- The complex real-world demos (test tube, handoff, tic-tac-toe, chess) are qualitative single episodes.
- The project page shows failures, e.g. dropping the fifth of five test tubes.
- Another: leaving one red fruit in the wrong bin when sorting by colour.

## Claude's Take

> [!claude] The strongest teacher-free result in the library, and it undercuts the distillation papers
> [[fast-rua]] and [[captain]] both start from GPT-6 Astra traces; [[pear]] is teacher-free but slow and weaker.
>
> - ZAP gets to Astra-level numbers **without any frontier traces**, by mining its own successes and searching from partial episodes.
> - If it holds up, it removes the main objection to the distillation recipes: an "open" agent that depends on the frontier model it replaces.
> - Caveat: the comparisons with Astra are in ZAP's own harness and its own RoboLab port, with no seeds or simulation CIs.
> - Caveat: "no real robot data" is true, but the sim YAM's cameras and arm dynamics were **calibrated against the real arms**. This is careful digital-twin sim-to-real.

> [!claude] "Compositional generalization" is shown by demos, and measured by pick-and-place
> The 29/30 real result is on 10 RoboLab-style tasks that are mostly pick-and-place, the same skill family as the 40 training tasks.
>
> - The genuinely compositional cases (handoff, test-tube reorientation, marker drawing, chess) are single episodes with no success rates.
> - The motion-call taxonomy, and the "behind" / "exactly three" tasks that MolmoAct2 fails, make a good case that semantics survive training.
> - But the claim that motion learned on simple tasks composes into new *strategies* rests on videos.
> - I'd want rates on the handoff and the test tube before believing it at the level the title suggests.

> [!claude] Four open-model papers, four answers to sparse credit
> A 0/1 reward gives zero advantage when every rollout fails. Each paper works around it differently:
>
> | Paper | Answer |
> |---|---|
> | [[pear]] | Curriculum: add tasks once they give signal |
> | [[fast-rua]] | SFT first, so RL starts at ~70% |
> | [[captain]] | A learned privileged critic |
> | ZAP | Hand-designed partial credit + per-turn penalties for invalid moves |
>
> - CaPtain's is the most controlled ablation (critic vs critic-free at the same budget).
> - ZAP does not ablate its ladder at all.
> - ZAP's GRPO uses **LoRA (rank 64)** while CaPtain does full fine-tuning, which makes "semantics are unchanged" less surprising.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **Compact trained robot agents**: Guava (frontier distillation into 4B); RACaP; Robo-Harness K1; Show-Harness; CaP-RL; [[captain]]; [[fast-rua]]; [[pear]]
- **Frontier agents as policies**: "Agent as policy for robotic manipulation"; Robocurve harness; GPT-6 Astra system card
- **RL machinery**: Dr. GRPO; STAPO; DPPO masking; prime-rl
- **Benchmarks**: RoboLab / RoboLab-120 and its leaderboard (Lakeside, FLUX 3 Action)

## TODO

- [ ] Check the RoboLab-120 leaderboard for ZAP's protocol (seeds, layouts) to see whether 55.9 can be compared with Fast-RUA's 50.8
- [ ] Look for success rates on the handoff / test-tube tasks on the project page
