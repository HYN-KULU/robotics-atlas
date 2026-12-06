---
type: paper
title: "Scaling Online Exploration for Robot Agents"
short: RAX
authors: [Runhan Huang, Xiangcheng Zhang, Haoyu Chen, Yitong Li, Yen-Jen Wang, Bohan Lyu, Haotian Ye, Chuye Hong, Yixuan Wang, Chloe Su, Haoyu Xiong, Yangzhen Wu, Enze Xie, Travis Manderson, Stefano Ermon, Pieter Abbeel, Antonio Torralba, Dawn Song, Weirui Ye, Yilun Du]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2610.22496
website: https://robot-agent-exploration.com/
code: https://github.com/robot-agent-exploration/rax
categories: [agentic-robotics, code-as-world]
keywords: [coding agent, robot agent, online exploration, code as policy, skill library, continual learning, multi-embodiment, peg-in-hole, demonstration-free, LIBERO-Pro]
tldr: A frozen coding agent (Claude Code / Codex) controls robots through tool calls, explores a task for a fixed budget of episodes, and compiles what worked into a standalone Python program (agent-written 3D perception, IK planning, per-stage checks) that is rehearsed and then evaluated on unseen scenes. Without action demonstrations it beats the strongest learned policies by +37.4 points on average over five simulation benchmarks (e.g. 84.4% vs 42.3% on LIBERO-Pro position perturbation) and solves real Franka/RB-Y1 tasks including 0.1 mm-clearance peg insertion, at a total API cost of over $100k.
status: to-read
rating:
added: 2026-12-06
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: aspire
    note: Closest prior coding-agent system; RAX's direct baseline on LIBERO-Pro (63.2% vs RAX 84.4%), developed on the perturbed split itself
  - id: enpire
    note: Agentic self-improvement on a real bimanual fleet, but with automatic resets and neural policy training; RAX positions itself as policy-training-free
  - id: pear
    note: Opposite design choice on the same benchmark family (LIBERO) — PEAR trains a reasoning model with RL to use robots, RAX keeps the LLM frozen and learns into code and notes
  - id: code-as-world
    note: Same "agent writes executable code, verifies against observations, revises" loop; Code-as-World writes simulator worlds, RAX writes perception-and-control programs (including its own articulated object models)
  - id: play2perfect
    note: Both tackle sub-mm insertion; Play2Perfect learns an RL policy in sim (0.5 mm, 60% zero-shot), RAX gets an agent to probe and tilt pegs into 0.1 mm holes on a real Franka
---

## Summary

Demonstration-trained policies (VLAs, world action models) need a new teleoperation corpus for every robot or task and are bounded by what they imitate. RAX (**Robot Agent eXploration**) asks whether robot capability can instead scale with **online exploration by a general-purpose coding agent**, with no action demonstrations, no hand-designed action primitives, no value function, and no weight updates.

The agent (Claude Code with Claude Opus 5.5, or Codex with a GPT-6 model) gets a task text, at most a few goal images, and a budget of exploration episodes. It first solves the task by driving the robot through tools, then **compiles its decision process into a Python program** that perceives (RGB-D → point cloud → fitted geometric models), plans (IK, collision checks) and verifies each stage, and raises an exception when it meets a state it wasn't built for. The program is rehearsed, frozen and evaluated on unseen scenes. Learning lives in a persistent workspace: notes within a session and a versioned **skill repository** across sessions.

Contributions:
- A frontend/backend architecture where a new robot joins by exposing a tool interface plus documentation; the same agent setup runs single-arm, bimanual, dexterous, mobile and humanoid platforms.
- A "systematic" study of performance vs exploration budget on six simulation benchmarks (RoboDojo, BEHAVIOR-1K, HumanoidArena, DexJoCo, LIBERO, LIBERO-Pro), with a headline **+37.4 points** over the strongest prior learned models.
- Real-robot case studies on a Franka FR3 (find-the-cube, air fryer, wiping, ManipulationNet peg-in-hole at 0.1 mm clearance, Bandu tower) and a Rainbow RB-Y1 (6-stage tidy-up composed from skills of earlier sessions).
- Open-source release: code, [skill library](https://github.com/robot-agent-exploration/skills-lib), and a [session-log dataset](https://huggingface.co/datasets/robot-agent-exploration/robot-session-logs) with agent transcripts, tool calls, state logs and camera recordings.

![RAX overview](figs/fig1-overview.webp)
*Paper Fig. 1*

## Method

{{viz: viz/pipeline.html height=540 caption="A RAX session from task input to evaluated program (drawn by Claude, clickable)"}}

- **Frontend–backend separation** (Fig. 4). The backend owns drivers/simulator, low-level control (joint PD/impedance, OSC, the SONIC whole-body tracker on the Unitree G1) and safeguards (every command checked against workspace, joint limits and self-collision, and refused with the violated limit). The agent only sees tools: observations, pixel→3D lifting, camera poses, raw control, FK/IK, motion planning where available, and a robot-only preview. The agent's programs call exactly the same tools, so interactively developed code runs unchanged.
- **Exploration → program** (Section 3.3). Explore by tool calls until a confirmed success; turn it into code whose steps check preconditions and outcomes; run that code on every later episode and patch where it fails; rehearse it alone (costs one episode); submit. Measurements made during exploration (grasp offsets, gait step length, crossing windows) become program constants.
- **Skills are documents, not primitives** (Appendix B). The provided "skills" describe frames, action spaces, limits and the exploration workflow (e.g. "start from a confirmed manual success, turn it into observation-driven code"). Object models, perception pipelines, grasps and control code are all agent-written.
- **Memory.** Notes (PROGRESS.md, TIPS.md, a hand-off note) persist within a session through context compression. On real robots a per-robot skill repository is versioned like code: each session works on a branch, and a skill is merged only with evidence of unattended success. In simulation benchmarks, sessions start from an empty workspace.
- **Parallelism.** With several environments the agent can start subagents that share the workspace and the episode budget.
- **Evaluation forms.** *Fully automated program* (no agent, no edits, no retries) for RoboDojo, HumanoidArena, DexJoCo, LIBERO/LIBERO-Pro; *agent-in-the-loop* (a fresh agent copy starts from the frozen workspace on each test scene) for 5 of the 6 BEHAVIOR-1K tasks.

![RAX architecture](figs/fig2-architecture.webp)
*Paper Fig. 2: the agent, its memory, and a condensed agent-written air-fryer program with `raise Unsure()` exits*

## Key Results

{{viz: viz/results.html height=520 caption="Budget scaling, margins over prior work, LIBERO-Pro robustness, and agent-vs-program cost (redrawn by Claude from the paper's tables, hoverable, with table views)"}}

| Benchmark (eval set) | Strongest prior | RAX | What RAX was given |
|---|---|---|---|
| RoboDojo, 7 tasks (30–50 layouts each) | VPP2 24.9 | **78.3** | rubric, 1 goal image, budget 4–64 |
| BEHAVIOR-1K, 6 tasks (10 test instances) | 8.2 (best challenge entry) | **46.5** Q-score | 128 episodes, keyframes; agent-in-the-loop on 5 tasks |
| HumanoidArena, 7 tasks (60 episodes each) | WB-WAM 81.9 (100 demos/task) | **89.8** | 3 teleop demos, budget up to 128 |
| DexJoCo, 11 tasks (150 episodes each) | ME-Dex 65.3 | **96.7** (budget 32) | 3 goal images, no actions |
| LIBERO, 40 tasks | VPP2 98.8 | 98.5 | 3 goal images, ≤20 episodes |
| LIBERO-Pro position perturbation | ASPIRE 63.2* / VPP2 42.3 | **84.4** (76.0 without adaptation) | ≤5 adaptation episodes on perturbed layouts |

\* RAX's 63.2 for ASPIRE folds in a zero-shot Long-suite score (22.6, skill library built on LIBERO-90; Table 6 footnote ‡). ASPIRE's own paper reports 77% on position perturbation with Opus 4.6 under its own protocol; see [[aspire]].

*Paper Tables 2–6 and Appendix F. "+37.4" is the mean of the Fig. 1 margins (53.4, 38.3, 7.9, 45.5 on DexJoCo's five bimanual tasks, 42.1 vs VPP2 on LIBERO-Pro).*

- **Budget scaling.** DexJoCo average rises 31.9 → 44.8 → 86.9 → 91.3 → 96.7 at 2/4/8/16/32 episodes; HumanoidArena 52.1 → 80.7 from 2 to 32. Individual tasks are non-monotone (DexJoCo Assembly 96.0 at 16 but 72.0 at 32; Glasses 100.0 at 8, 55.3 at 16).
- **Depth matters** (Table 8). RGB-D beats RGB-only on all four matched RoboDojo pairs, by 17.3 points on average (31.1 vs 13.8). The RGB-only agent replaces depth with hand-tuned constants; 36 of its 45 make-toast evaluation episodes ended at the lever stage.
- **Parallel exploration** (Table 7, make toast). 4 Claude Code agents in 4 envs: score 92.2 in 4.9 h vs 63.3 in 13.7 h for one agent with a larger budget.
- **Without action data on the humanoid** (Table 10). Stripping actions from the 3 demos (and raising the budget to 64–256) gives 81.9%, equal to WB-WAM trained on 100 action demos per task.
- **Agent → code** (Table 9). Air fryer: 72.3 min inference / 262.4k tokens for the agent's first success vs 18 s / 2.0k for the program; robot time 2.9 vs 2.5 min.

## Real-Robot Case Studies

All real-robot runs use Claude Code at maximum reasoning effort with only the typed task text: no demonstrations, object models or trained policies.

- **Peg-in-hole (ManipulationNet, App. G.4).** Transparent acrylic board, unchamfered steel pegs, rows L1–L4 at 3 / 1 / 0.1 / 0.02 mm clearance. The agent probes surfaces with the closed gripper (1.5 mm steps, force drop of 3–4 N), finds the board top at 24.7 mm (CAD: 25 mm) and a table tilt of ~3.4 mm per 10 cm, fixes a 6.4 mm camera offset by touch, finds the 1 mm hole with a ring pattern of probes around the predicted position (the 36th probe drops in), and enters the 0.1 mm hole corner-first at a 6° tilt before rotating upright and wiggling down. Final seating depths 20.8 / 19.7 / 21.0 mm of 21.8 mm. **L4 (0.02 mm) was not attempted**, and this task never ran as an unattended program: it was direct tool calls and scripts, supervised by the user, with the board taped down after it slipped.
- **Air fryer (G.2).** ~1,500 lines of agent-written perception and planning with no learned detector or VLM; an articulated fryer model (prismatic drawer) fitted from point clouds, with the predicted basket rim 6.5 mm from the measured one. 4 of the 9 program runs were clean unattended successes, including on a moved and a rotated fryer.
- **Find the cube, wiping, Bandu tower.** Programs adapted on the spot when the operator changed the task (cube dropped into a cup, a red wedge instead of the cube, paper towels instead of a wet towel), reusing 20 of 41 functions in one case. The Bandu program rebuilt a 7-piece tower fully automatically once, aligning the knob to 0.19 mm by vision.
- **RB-Y1 tidy-up (G.6).** Six chained subtasks composed from chair, cups, bucket and box skills learned in five earlier sessions; all six completed in each of 3 trials, with the operator in the loop (trial 3: 98 minutes).

![Peg insertion procedure](figs/fig32-peg-insertion.webp)
*Paper Fig. 32: board registration, touch-probing for the 1 mm hole, and the tilt-then-upright entry into the 0.1 mm hole*

## Limitations (per the authors)

The paper has no dedicated limitations section. What it does concede:
- Contact-rich whole-body humanoid tasks need much more exploration once action demonstrations are removed (10–16.6 points lower on VisNavi, Boxing, P&PBox, DoubleDesk despite larger budgets).
- RGB-only perception is substantially worse; the method leans on metric depth and calibrated cameras.
- Real-robot exploration costs operator time (resets, re-arming, re-seating pegs); several real tasks needed operator interventions or supervised scripts (e.g. leftover paper towels).
- Total API cost across experiments: over $100k (Appendix H).

## Claude's Take

> [!claude] The +37.4 headline mixes favorable choices; read the per-benchmark margins
> The abstract's +37.4 is the mean of the Fig. 1 margins, which (a) compare only with *learned policies*, (b) use only DexJoCo's five bimanual tasks, and (c) on LIBERO-Pro compare with VPP2 (42.3) rather than the coding agent ASPIRE (63.2). Against the strongest prior of any kind, the margins are +31.4 on DexJoCo and +21.2 on LIBERO-Pro, a mean of about +30. That is still large, but the "99.5%" DexJoCo number is a best-session-per-task max across budgets, and on unperturbed LIBERO RAX (98.5) is not better than VPP2 (98.8). The honest headline is: **robustness to layout change** (LIBERO-Pro) and **tasks demo-trained policies fail on** (BEHAVIOR-1K, RoboDojo pour-by-language), not across-the-board superiority.

> [!claude] The comparisons are not like-for-like in information or interface
> RAX gets things the baselines don't: metric depth with calibrated camera poses, IK/motion planning, a VLM (Gemini) callable inside the program, the benchmark's evaluator as a success oracle during exploration, and task descriptions built from the public rubric (on two RoboDojo tasks, a summary of the official task code). On BEHAVIOR-1K, 5 of 6 tasks are scored as **agent-in-the-loop** with a fresh frontier agent per test instance, and on three tasks each copy also receives review-model reports of the program's runs **on the other nine test instances**. With only 10 test instances, that is close to test-set feedback. Most cells are single sessions with no variance reported, and per-task curves are visibly non-monotone (Assembly 96 → 72), so budget-scaling claims on individual tasks are weak. The "budget" also hides cost: a 32-episode DexJoCo session runs about 1.8 h of agent time, and the humanoid DoubleDesk session ran 10.7 h.

> [!claude] The 0.1 mm peg insertion is a supervised demonstration, not an evaluation
> It is the most interesting result for insertion, but: one board, three pegs, no unattended program, the user giving advice in chat (e.g. to lower the peg further before turning it upright), the board taped down after slipping, and the operator extracting pegs the robot couldn't pull out. The tightest row (0.02 mm) was not attempted, and there is no success rate. What *is* convincing is the strategy the agent arrived at, because it matches how a skilled engineer would do it: calibrate the surface and camera by touch, probe in a pattern around the predicted hole, enter corner-first on a tilt, then right the peg while wiggling. Treat it as evidence that a frontier agent can *design* a contact strategy, not that RAX solves tight insertion reliably.

> [!claude] What is genuinely valuable: re-perceiving programs and the infrastructure
> The LIBERO-Pro result explains itself. Programs that locate every object from depth each episode don't memorize positions, so they keep 76% under perturbation where π0/OpenVLA/X-VLA drop to ~0. Interpretable code also makes failures diagnosable (the stage tables in App. D.3) and repairable with tiny edits (a 36-line mirror layer fixed a mirrored cabinet, 0 → 100%). The "241× faster" claim is about LLM deliberation, not task time: robot time is unchanged (2.9 vs 2.5 min). The reusable parts are the tool-contract design (agent and program share one interface; safeguards in the backend), the rehearsal-before-submit protocol, and the session-log dataset, which is probably the most useful artifact for anyone wanting to distill agent behavior into policies.

## Connection to My Research

> [!question] Can agent-discovered contact strategies seed a general insertion policy?
> The agent rediscovered a classic tight-fit recipe: touch-calibrate the surface, probe-pattern search, tilted corner-first entry, then rotate upright while wiggling. For a general 6-DoF insertion framework, could an agent like this generate per-geometry strategies (or rollouts from them) as a teacher or prior, and could the session logs on HuggingFace serve as a first dataset? What fraction of its 0.1 mm success came from the strategy itself versus the user's hints and the taped board?

> [!question] What control interface would let an agent reach the 0.02 mm row?
> On the Franka the agent only had straight-line EEF moves, joint moves and force-controlled grasps over joint impedance, and it sensed contact as "force drops by 3–4 N" during 1.5 mm stepped descents. It never ran a compliant, closed-loop insertion controller. If my framework exposed a hybrid force/position or impedance-insertion primitive with F/T readings at control rate, would an agent compose L4 insertions, or is 20 µm clearance fundamentally a reactive-policy problem that per-step tool calls can't reach?

> [!question] Code for perception, learned policy for contact?
> RAX's strength is agent-written geometric perception (circle/plane fits, CAD registration, re-measurement before every step, sub-mm checks like the 0.66 mm Hanoi placement error). [[play2perfect]] has the opposite profile: a learned contact policy with simpler perception. Is the right split for insertion an agent-built, verifiable pose-estimation and approach program that hands off to an RL-trained contact-phase policy at the hole mouth?

## Discussion Log

- **2026-12-06**: Initial write-up.

## My Notes

## Related Work to Read

- **Coding agents for robots**: ASPIRE ([[aspire]]); ENPIRE ([[enpire]]); CaP-X; FAEA (demonstration-free control via LLM agents); Encore; Baton; SimEX; RPG (Reconstruct, Practice, Go Real); EmbodiedSWE
- **Trained robot-use reasoning models**: PEAR ([[pear]])
- **Classic LLM-for-robots**: Code as Policies; VoxPoser; Inner Monologue; Voyager (skill library); Reflexion
- **Benchmarks**: ManipulationNet peg-in-hole; DexJoCo; HumanoidArena; LIBERO-Pro; RoboDojo
- **Baselines worth knowing**: VPP2; WB-WAM; ME-Dex; PointWAM

## TODO

- [ ] Look through the peg-insertion session in the HuggingFace session logs to separate the agent's own strategy from the user's chat advice
- [ ] Check in the RAX repo which force/torque signals the Franka backend exposes and at what rate
