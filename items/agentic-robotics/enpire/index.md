---
type: paper
title: "ENPIRE: Agentic Robot Policy Self-Improvement in the Real World"
short: ENPIRE
authors: [Wenli Xiao, Jia Xie, Tonghe Zhang, Haotian Lin, "Letian \"Max\" Fu", Haoru Xue, Jalen Lu, Yi Yang, Cunxi Dai, Zi Wang, Jimmy Wu, Guanzhi Wang, S. Shankar Sastry, Ken Goldberg, "Linxi \"Jim\" Fan", Yuke Zhu, Guanya Shi]
year: 2026
venue: CoRL
arxiv: https://arxiv.org/abs/2606.19980
website: https://research.nvidia.com/labs/gear/enpire/
code: https://github.com/NVlabs/ENPIRE
categories: [agentic-robotics]
keywords: [physical autoresearch, coding agents, real-world RL, automatic reset, reward synthesis, code as policies, robot fleet, tight insertion, RLPD, BC regularization]
tldr: A harness that lets coding agents (Codex, Claude Code, Kimi Code) run robot-learning research on real hardware. Agents first build a frozen environment (safety limits, binary success detector, scripted reset) with human feedback, then autonomously edit training code, run rollouts and share ideas over Git across up to 8 robots. Pin insertion into 4 mm holes reaches near-perfect success in about 40 min with 8 agents versus over 1.5 h with one, and policies reach 99% success within 8 in-context retries on the showcased tasks.
status: to-read
rating:
added: 2026-12-06
reviewed:
cover: figs/fig2-overview.webp
related:
  - id: aspire
    note: Sibling work from the same group (agentic skill discovery); ENPIRE moves the agent loop onto real hardware
  - id: rax
    note: Also targets real-world insertion; compare how the learning loop and success signal are set up
  - id: play2perfect
    note: Precise insertion learned in simulation with sparse rewards; ENPIRE instead hill-climbs insertion directly on real robots with an agent-written success check
  - id: code-as-world
    note: Same propose → execute → verify → revise agent loop, but closed over a simulator instead of a physical robot
---

## Summary

Real-world policy learning still needs people behind the scenes: resetting scenes, judging success and tweaking the algorithm. Coding agents already automate research in purely digital settings (Karpathy's autoresearch, AI Scientist), but they can't run a physical experiment by themselves. The paper argues that what's missing is a **repeatable physical feedback loop**: reset the scene, run a policy, check the outcome, refine.

**ENPIRE** is a harness that provides this loop to off-the-shelf coding agents, in two stages:

1. **EN, Environment construction (human-guided, one-time).** With human feedback, the agent builds hard safety limits, an automated binary success detector and a scripted automatic reset out of perception and planning tool calls. These are then frozen behind a Gym API.
2. **PIRE, autonomous research.** The agent edits the training code (**P**olicy **I**mprovement), runs policies on the robot (**R**ollout), reads logs and videos, and shares or merges ideas with other agents over Git (**E**volution). No human is involved.

Tasks are on bimanual 6-DoF YAM stations: Push-T, pin insertion into a pin box (4 mm holes), GPU seating in a motherboard socket, and zip-tie cutting with scissors. There is also a RoboCasa365 simulation benchmark. The paper reports policies reaching **99% success with up to 8 in-context retries**. It also shows that scaling from 1 to 8 robot–agent pairs cuts wall-clock time, and proposes Mean Robot Utilization (MRU) and Mean Token Utilization (MTU) to measure how efficiently agents use the fleet.

![ENPIRE overview](figs/fig2-overview.webp)
*Paper Fig. 2: build the environment (left), the agent research loop (right), the pin-insertion hill-climb timeline and the four real tasks*

{{video: https://research.nvidia.com/labs/gear/enpire/videos/pin-fleet.mp4 caption="Pin insertion running across the robot fleet (project page)"}}

## Method

{{viz: viz/pipeline.html height=660 caption="ENPIRE pipeline, generic and pin-insertion views (drawn by Claude, clickable)"}}

- **Hard safety constraints.** The robot's configuration space and motions are limited. Violating a limit ends the episode as a failure and triggers a reset. The gripper runs in a torque-limited compliant mode, so a bad contact stalls safely instead of damaging hardware, which matters for unattended fleet operation (App. B.3).
- **Automated verification.** From a few minutes of labeled success and failure clips, the agent writes a binary reward that maximizes prediction accuracy and minimizes latency. Example: a zip-tie check that combines SAM3 segmentation with a two-view geometric test, compiled to ONNX to run under 150 ms (Fig. 4, App. A.2). The held-out evaluation clips are sandboxed: the agent can study them but not train on them or change the metric.
- **Automated reset.** CaP-X–style procedural skills built from SAM3 (detection), BundleSDF (6-DoF tracking), cuRobo (collision-free planning), torque-checked grasps and bimanual handovers. A key choice is to reset to the **start of the hardest phase** (pin hovering over the hole, GPU above the slot, scissors ready to grasp), so learning focuses on the precision bottleneck.
- **Policy improvement.** The agent gets write access to a "streamlined" training codebase. It can use heuristics or code-as-policy, BC, iterative BC, offline, online or offline-to-online RL, or VLA plus tool calls. The real-world RL path reuses the PLD-RL pipeline (their earlier residual-RL VLA work) with a SERL-style asynchronous actor/learner and RLPD-style mixing of demo and online data.
- **Multi-agent evolution.** N agents on N robots branch from the same repo and coordinate only through Git (push, pull, cherry-pick, merge). The prompt (Fig. 10) tells them to fan out subagents over RL, BC and hybrid methods and to watch the other agents' branches.
- **Transfer.** For GPU insertion, the agent receives a written markdown summary of the earlier pin-insertion session. Raw logs and checkpoints from that session are removed.
- **Metric.** Success means completing the task in one rollout with **up to 8 in-context retries**, each one after seeing the previous failure. The paper stresses that this is not i.i.d. best-of-8 and that it measures recovery as well as precision.

### Pin insertion in detail

This is the task closest to precise insertion, so here is everything the paper and the released code say about it.

| Aspect | What ENPIRE does | Source |
|---|---|---|
| Geometry | Pins plugged into **4 mm-diameter** holes of a pin box. Sec. 2.2 calls it "a tight 4mm clearance", which contradicts this. The actual pin–hole clearance, pin diameter and chamfer are **not given** | Sec. 2.2, Sec. 3 |
| Episode start | The reset leaves the pin **already grasped and hovering over the hole**, so the policy only learns the final approach and insertion | Fig. 9 task description, Sec. 2.1 |
| Reset routine | Pin on table: SAM3 detect → hover → compliant grasp (left arm, force 0.5) → cuRobo handover → pre-insertion hover pose. Pin in hole: unplug. The project page says the reset "keeps trying until it resets the pin to a pre-insertion pose" | Fig. 9, project page |
| Success check | Binary AND of three checks: (1) SAM3 pin center aligned with hole center, (2) end-effector z ≤ configured height, (3) force estimated from joint torques and angles is within bounds. Failure modes shown: out-of-range, too high, too much force. **No accuracy numbers are reported for this detector** | Fig. 9, Sec. 2.1 |
| Policy class (released config) | `SACMini`: plain SAC with no residual/base policy. Frozen **ResNet-10** encoder, **right wrist camera only**, proprio = R_z, R_rot6d, R_grip. Action = **3-D delta end-effector position**, with rotation and gripper held fixed. Step cap 0.3 mm (x, y) / 0.6 mm (z) per 30 Hz step. Human success demos go in a separate demo buffer. Batch 1024 | repo `pin_insertion_delta_eef.yaml`, `remote_yam_right_pos3.yaml` |
| What the agent may edit | Policy and training code only. The written contract forbids changing the environment, reset, verifier, safety limits, evaluation seeds or scoring code | repo `autoresearch_instruction.md` |
| What it tried | BC; iterative BC with online data aggregation; online, offline and offline-to-online RL with a BC regularizer; batch size, actor-critic update rate and BC-weight tuning; "compensate controller" | Sec. 3.2, Fig. 12 |
| Goal given to the agent | "Achieve a 100% success rate over each window of 50 consecutive episodes." The released scorer computes rolling 50-episode success over the online episode stream, with a separate "pure-RL" rate that excludes episodes containing human actions | Fig. 10, repo `sr_rolling_window.py` |

![Pin insertion reward and reset](figs/fig9-pin-reward-reset.webp)
*Paper Fig. 9: the agent-built reward (alignment + height + force) and the reset routine (detect pin → hover → pre-grasp → compliant grasp)*

The released config is the *starting* recipe (batch 1024), not necessarily the one the agents ended with: the idea tree records a later change to 512. The paper never states the final pin-insertion recipe.

## Key Results

{{viz: viz/results.html height=620 caption="Pin-insertion idea gains, coding-agent comparison, fleet scaling and resource cost (redrawn by Claude from paper figures; values read off plots are marked ≈)"}}

The paper has **no results tables**. All quantitative results are in plots, and the numbers below marked ≈ are my reads off those plots.

| Result | Number | Source |
|---|---|---|
| Showcased tasks, success within 8 retries | 99% | Abstract, project page |
| Pin insertion, time to near-perfect success, 1 vs 8 agents | > 1.5 h vs ≈ 40 min | Sec. 3.3 |
| Push-T, time to normalized score 1.0, 1 vs 8 agents | ≈ 5 h vs ≈ 2 h | Sec. 3.3 |
| Pin insertion idea gains | I16 online RL + demo mix +3.8 pp; I37 BC regularization +10.8 pp; I56 BC weight +0.4; I66 batch 1024→512 +0.9; I76 controller compensation +1.3 | Fig. 12 |
| Pin insertion after 4 h, by agent | Claude Code ≈ 97%, Codex ≈ 95%, Kimi Code ≈ 79% | Fig. 3 (≈) |
| Real Push-T after 8 h, by agent | Codex ≈ 94%, Claude Code ≈ 75%, Kimi Code ≈ 63% (two of three "fail" in the real world) | Fig. 3 (≈), Sec. 3.1 |
| Sim Gym-PushT | Claude Code and Codex reach 95% in ≈ 2 h; Kimi takes about twice as long | Fig. 5 |
| RoboCasa365, 8 tasks × 40 fixed seeds | Ours ≈ 77% vs GR00T N1.5 ≈ 53% vs CaP-X* ≈ 27% (large error bars) | Fig. 6 (≈) |
| Fleet cost, pin insertion (1 / 4 / 8 agents) | Robot utilization ≈ 49 / 31 / 30%; tokens to success ≈ 2.5 / 7.7 / 16.9 M; time to success ≈ 4.5 / 3.2 / 2.0 h | Fig. 7 (≈) |
| Push-T ablations (simplified task) | Time to success: Codex 54.41 min, Claude Code 62.01, Codex harness + Opus API 105.00. Native vision reaches first success first; a text-only agent beats one calling a VLM as a vision tool | Figs. 14, 15 |

![Agents and fleet size](figs/fig3-agents-fleet.webp)
*Paper Fig. 3: coding-agent comparison (left) and team-size scaling (middle) on Push-T and pin insertion*

![Pin insertion idea tree](figs/fig12-idea-tree.webp)
*Paper Fig. 12: 86 ideas from the agent team on pin insertion; solid nodes raised the team-average best success rate*

## Limitations (per the authors)

- **Resources go unused.** Robots sit idle while agents read logs, write code, debug or wait on the LLM. Robot utilization *drops* as the fleet grows, because teams spend more time summarizing peers' branches. Agents also fail to launch enough parallel training jobs to saturate the GPU.
- **Token cost grows super-linearly with fleet size.** MTU tracks the linear projection up to 4 agents and then jumps at 8. Bigger fleets finish sooner but need a disproportionately larger token budget.
- (Implicit in App. D) Simulation scripts are limited by the perception API: SAM3 misses small or ambiguous RoboCasa objects (10/20 correct at 256×256 with the original prompts; 17/20 with agent-rewritten prompts at higher resolution).

## Claude's Take

> [!claude] The real contribution is the frozen environment contract, not the agent
> Reset to the precision bottleneck, a binary verifier built from tools, hard safety limits, force-limited gripping, and a written rule that the agent cannot touch reset, verifier or scorer. Together these turn real-robot RL into something a coding agent (or a grad student) can optimize without supervision. The "agent" part then does what a careful RL engineer would do: add demo mixing, add BC regularization, tune batch size. Fig. 12 shows that two standard ideas (+3.8 and +10.8 pp) account for most of the gain. That's useful, but it is evidence for **good infrastructure plus known recipes**, not for agents discovering new algorithms.

> [!claude] The headline numbers are easy to over-read
> - **"99%" is pass@8 with in-context retries**, not single-shot success. The project page itself notes a policy that can't recover "stays ~13%, not 99%", which makes clear the per-attempt rate can be much lower. No pass@1 numbers are reported for any real task.
> - The hill-climb curve plots the **team-average *best*** success rate, a running maximum over noisy evaluations, so it can only go up. The project page credits a pure "Re-evaluate" step with **+12.5 pp**, more than any code change. Evaluation noise is evidently as large as the gains being claimed.
> - There are **no tables, no number of runs per condition, and fleet curves without error bars**. Several figures disagree: pin success starts near 50% at t = 0 in the agent panel but at 0% in the team-size panel. Single-agent time to success is ≈4.5 h in Fig. 7 but > 1.5 h in Fig. 3. The Fig. 12 run takes more than 3 h, while the 8-agent run takes ≈40 min. The appendix code snippets are broken: all three print the agent prompt instead of the code.
> - The claim that pin insertion converges "faster than a frontier human-in-the-loop method [PLD]" comes with no number and no matched comparison.

> [!claude] Pin insertion here is a 3-DoF, top-down, start-from-hover problem
> The released config learns only a **3-D translational delta** with rotation fixed, from one wrist camera, starting with the pin already grasped above the hole. Tolerance isn't specified ("4 mm diameter" vs "4 mm clearance"; a 4 mm *clearance* would not be tight). Steps are capped at 0.3 mm laterally, so the action space itself works like a search-and-press prior. This is a reasonable benchmark for an autoresearch harness, but it's far from 6-DoF tight-tolerance insertion. The paper reports nothing on clearance, chamfer, orientation error, or generalization to new holes or pins.

> [!claude] Where it is genuinely useful
> The agent-built **success detector** for insertion (vision alignment + depth from proprioception + joint-torque force) and the **reset-to-hover** routine are directly reusable patterns. The Git-only multi-agent coordination is a clean, debuggable way to run parallel hypothesis testing on real hardware. MRU and tokens-to-success are the right metrics to report. The honest finding that robot utilization falls as fleets grow (≈49% → 30%) is more informative than the speed-up headline.

## Connection to My Research

> [!question] Can an agent-built verifier be trusted at sub-millimetre tolerance?
> Their pin reward ANDs SAM3 alignment, end-effector height and torque-estimated force, but they report no false-positive or false-negative rates for it. For a general 6-DoF insertion framework, what verifier would be reliable enough to run unattended: F/T thresholds plus depth, a contact-signature classifier, or vision? How would I measure its precision and recall the way ENPIRE does for the zip tie (held-out labeled clips, a latency budget)?

> [!question] Reset-to-hover plus a frozen contract as my real-world training setup
> Could I adopt their pattern directly: a scripted reset that re-grasps the part and parks it at a randomized pre-insertion pose, a frozen verifier, and an online RL learner with demo mixing and a BC regularizer? Their two biggest gains (demo mixing +3.8 pp, BC regularization +10.8 pp) suggest those two ingredients matter more than anything an agent searched for. Would the same hold with full 6-DoF actions and tighter clearance than their 3-D-action, fixed-rotation pin task?

> [!question] What would an autoresearch agent find on a harder insertion?
> On pin insertion the agent's search mostly re-discovered RLPD-style tricks. If I give a similar harness my task family (various clearances and orientations) and a policy codebase, does it find anything non-obvious (e.g. compliance or controller changes like their "compensate controller" step), or does evaluation noise swamp single-digit-pp ideas, as the +12.5 pp "Re-evaluate" step suggests?

## Discussion Log

- **2026-12-06**: Initial write-up.

## My Notes

## Related Work to Read

- **PLD / residual RL for VLAs** (Xiao et al., "Self-improving vision-language-action models with data generation via residual RL"): the RL pipeline ENPIRE builds on and the "human-in-the-loop" baseline it claims to beat
- **CaP-X** (Fu et al.): coding-agent benchmark for manipulation; source of the reset and tool-call style
- **SERL / HIL-SERL** (Luo et al.), **RLPD** (Ball et al.): the real-world RL infrastructure and data-mixing recipe the agents converged to
- **Eureka, DrEureka, Text2Reward, Language to Rewards**: LLM-written rewards, closed in simulation
- **Autonomous research agents**: Karpathy's autoresearch, AI Scientist v1/v2, MLE-bench
- Same-group sibling: [[aspire]]; insertion-related: [[rax]], [[play2perfect]]

## TODO

- [ ] Check the ENPIRE repo for the final pin-insertion recipe and any reported pin/hole clearance or pass@1 numbers
- [ ] Compare against PLD's pin/insertion results to see whether "faster than human-in-the-loop" holds under matched conditions
