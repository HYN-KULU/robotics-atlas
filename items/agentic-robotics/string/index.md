---
type: paper
title: "STRING: A Schema-Thinking Robot Agent That Learns from Embodied Experience in a Multiphysics World"
short: STRING
authors: [Zhi Cao, Zesen Zhao, Zixuan Lu, Yining Hong, Peihao Li, Yin Yang, Zhuoqing Mao, Chenfanfu Jiang, Li Fei-Fei, Jiajun Wu, Huang Huang]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.39251
website:
code:
categories: [agentic-robotics, dexterous-manipulation]
keywords: [coding agent, harness, subagents, physical schemas, multiphysics simulation, deformable object manipulation, dexterous hand, bimanual manipulation, real-to-sim, human video]
tldr: "A coding agent watches one human demo, rehearses it in STRING World (its own FEM, MPM, string and air simulator), keeps physical schemas rather than skills, then follows the rehearsed trajectory on the robot subgoal by subgoal. 50.0% over 10 real dexterous tasks vs 2.5% for GPT-6 Astra; 43.8% vs 27.5% for FACT on the 4 hardest."
status: to-read
tier: B
tier_why: "Rehearse a human demo in an agent-built deformable simulator; the simulator may outlast the schema idea"
idea: agent-as-engineer
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: robota-rsi
    note: The skill-library view STRING argues against; RSI accumulates and consolidates tools, STRING keeps relational schemas and treats skills only as primitives
  - id: rax
    note: Also a coding agent that explores, then rehearses a compiled program before deployment; RAX keeps the program, STRING keeps schemas + a reference trajectory
  - id: robotuse
    note: Similar harness shape (main agent + subagents + persistent notes); RobotUse's playbook is task text, STRING's records are force/contact predicates with evidence
  - id: cleo
    note: Also has a frontier agent rebuild the real scene in simulation, but Cléo distills a policy network from it; STRING explicitly trains no policy
  - id: code-as-world
    note: Agent-built simulated worlds again, there in MuJoCo for VQA; STRING's ablation shows the MuJoCo variant falling short on cloth, bread tearing and air
  - id: simtoolreal
    note: Same hand vendor (Sharpa) and the same one-human-video input, but SimToolReal trains an RL policy in IsaacGym; STRING uses no learned policy
  - id: galbot-astra-policies
    note: Shows GPT-6 Astra alone failing on contact-rich control; STRING's no-harness Astra baseline (2.5%) is consistent with that
---

## Summary

### Problem

Deformable, contact-rich dexterous tasks (knots, cloth, paper, liquids) are usually learned as policies from many teleoperated demos. They work only where the data reached.

LLM robot agents skip the data, but they pile up skills, programs or memories that **overfit to the task they were found on**.

### Idea

Learn like a person: **watch once, rehearse, perform**, and keep *schemas*, not skills.

- A **schema** is a relational physical pattern ("complete the support transfer first, then withdraw the hand"), written as predicates over simulated forces, contacts and phases.
- The agent gains that experience in **STRING World**, a multiphysics engine the authors built for it.
- On the robot, each predicate becomes a goal the cameras can check.

### Contributions

1. **STRING World**: one solver per material class (FEM solids and shells, MPM for fracture, granular and liquid, strings with audio, air coupled to thin shells), in one scene with the robot. It reports contact forces, air impulses and solver state to the agent.
2. **Schemas instead of skills** as the agent's unit of learning.
3. **Real-robot results** on 10 bimanual dexterous tasks with one human demo each and no teleoperation or policy network.

![](figs/fig1-overview.webp)
*Paper Fig. 1: watch one human demo (rope knot), rehearse in STRING World and abstract schemas, perform on the real robot from live 3D reconstruction.*

## Method

{{viz: viz/pipeline.html height=810 caption="Watch → rehearse → perform, the four STRING World sub-solvers and the four reasoning levels (click a stage or solver row; drawn by Claude)"}}

### STRING World, in one table

| Sub-solver | Matter | Notes |
|---|---|---|
| FEM | Ropes (tetrahedral), cloth, cards, paper, film (shells) | Implicit Euler; barrier-free augmented-Lagrangian contact certified by CCD; plastic hinges keep paper creases |
| MPM | Bread (damage), snow (granular), water (Tait pressure) | Explicit on GPU (Warp) |
| Strings | Harp strings + soundboard + cavity | ~1,000–3,000 fine steps per FEM step; outputs audio |
| Air | Air around paper | Octree flow maps; shell and air solved in one energy-consistent step by ADMM |

Table 1 claims only STRING World covers all of: solids/shells with intersection-free contact, fracture, granular, liquid, strings with audio, air, two-way shell–air coupling, and forces plus solver state. MuJoCo 4.0, Isaac Sim, Genesis and Newton each cover a subset.

![](figs/fig4-materials.webp)
*Paper Fig. 4: twelve simulated tasks grouped by material, plus three materials over time (paper plane in a hair-dryer jet, snow pressed into a ball, 52-card riffle).*

### What a schema is

σ = ⟨roles R, relations Φ, predicates P, phase graph G, failure signatures F, parameters Θ⟩

Example from the paper, TENSION:

- Binds a member between two anchors.
- **Active** when both anchors carry opposing contact reactions with no slip.
- **Fails** when the reaction drops at one anchor.

Each schema is stored as one JSON record with roles, guidance, evidence (event, channel, samples, value) and stated unknowns. All records keep the status "candidate experience".

![](figs/fig3-schemas.webp)
*Paper Fig. 3: quantities → events → schemas → tasks. Three schemas formed on the rope are recalled for card shuffling; right, the stored SUPPORT REDISTRIBUTION record.*

### The five rope schemas (Appendix F, condensed)

| Schema | Lesson |
|---|---|
| DIRECTIONAL SUPPORT | Judge support by signed vertical force and other supports, not squeeze. A 20.3 N press gave the rope only 0.07 N upward. |
| CONTACT IDENTITY | Total contact coming back does not mean the same region is held again. |
| SUPPORT REDISTRIBUTION | Transfer load to the table first (table force 5.30 → 10.85 N, hand 4.23 → 1.13 N), then release. |
| HOLD VALIDATION | A hold command is not a check; continue only if the region's contact persists and motion decays. |
| FEED BOUNDARY | A 5 cm carry that works may fail at 15 cm; compare whole plans from the same state. |

### The agent loop (rehearsal)

The agent is **a Codex thread** running a harness: a main agent plus **reviewer**, **diagnostician** and **verifier** sub-agents.

1. Recognize the task's schema assembly in the replayed demo.
2. Retrieve the closest stored assembly by **structural match** over role bijections. It ignores object attributes, so a rope matches a shoelace, not a rod.
3. Bind roles to the scene; initialize parameters from the match.
4. Simulate. On failure, predicates name the broken relation and contact pair; repair and restart from the last checkpoint.
5. Store the assembly with its parameters and failure signatures.

The seed text describes how people structure physical problems. It contains no "for task X, call skill Y" rules.

### Performing on the robot

Hardware: two YAM arms, two five-finger Sharpa hands, a head camera and two wrist cameras.

Per subgoal:

1. Reconstruct the scene from three RGB-D cameras (1 cm voxels kept where two cameras agree).
2. Move the rehearsed plan onto the measured target (one rope run: a 5.8 cm shift).
3. Fit the model hand to the real hand before contact (two fits cut landing error from 5.9 to 0.5 cm).
4. Execute the reference trajectory re-solved on the measured scene.
5. Re-reconstruct and check the visible goal; on failure undo the stage and retry with a small change.

Quantities with no sensor on the robot (contact multipliers, slip, air impulse) are used only in simulation, to pick and verify the reference trajectory.

## Key Results

{{viz: viz/results.html height=720 caption="Real-robot success vs agents and learned policies, per-subgoal bottlenecks, and simulator cost (Paper Tables 2–4 and Appendix I)"}}

### vs frontier agents (Table 3, 20 trials per task)

Baselines get the same demo, robot interface and STRING World, but **no harness**.

| | GPT-6 Astra [Max] | Opus 5.5 [High] | Fable 5.1 [High] | **STRING** |
|---|---|---|---|---|
| Mean over 10 tasks | 2.5% | 2.0% | 1.0% | **50.0%** |
| Tasks with any success | 3 | 2 | 1 | 10 |

STRING's per-task success ranges from 25% (shoelace) to 80% (card riffle). Execution takes 52 s to 15.8 min, 7.5 min on average.

### vs learned policies (Table 4, the four hardest tasks)

Policies are fine-tuned per task on 10 teleoperated + 90 human (tactile-glove) demos.

| Task | FACT | T-Rex | π0.5 | **STRING** |
|---|---|---|---|---|
| Tie the shoelace | 20 | 0 | 0 | **25** |
| Use the pipette | **40** | 0 | 0 | **40** |
| Shuffle the cards | 30 | 10 | 0 | **80** |
| Fly a plane by hair dryer | 20 | 10 | 0 | **30** |
| Mean | 27.5 | | | **43.8** |

![](figs/fig5-demo-to-robot.webp)
*Paper Fig. 5: human demo, STRING World rehearsal (rendered from the head camera) and real rollout for four tasks.*

### Where it fails

- Each task's success equals its weakest subgoal.
- The bottleneck is usually a small force on a thin or soft part: the shoelace's final pull (25%), the plane's second/third fold and launch (30%), pipette aspiration (40%).
- The riffle is the exception: release-and-withdraw is 100%; failures are cards escaping mid-riffle.

### Simulator cost (Table 2, one RTX 5090)

- MPM: 1.3–7.6 ms per step for 0.16–0.9 M particles.
- Harp strings 38.5 ms, 52-card riffle 355 ms, paper-plane coupled step 102.7 ms per step.
- No scene is real time: about 19 s (harp) to about 13 min (paper plane) of wall clock per simulated second.

## What matters: Ablations

The ablation is **qualitative**, on three simulated tasks, with the same agent:

| Variant | T-shirt | Bread | Hair-dryer plane |
|---|---|---|---|
| Bare agent (no harness, no STRING World) | Wrong cloth parameters; sleeve springs back | Two solid halves | Rigid plane in an assumed jet |
| + harness on MuJoCo | Folds sleeves and once across, but crumpled | Loaf of bonded blocks splits in two | Rigid plane with ellipsoid drag |
| Full STRING | Flat, squared fold | Torn crumb, loose crumbs | Sheet deforms in air solved with it |

- The authors say the runs were recorded separately and "it does not measure a success rate".
- **Initial state** (real robot): the same rope policy from two arm/rope layouts passes the same subgoals and finishes 4 s apart (13 min 43 s vs 13 min 47 s).

## Limitations (per the authors)

- No STRING World scene runs in real time; a robot rollout takes up to 16 minutes.
- Schema transfer across tasks is shown on one pair (rope → cards). How far a schema carries to new objects is not measured.
- Sim-to-real still loses accuracy: the hardest tasks succeed in 25–30% of trials.
- Schemas are checked only by camera on the robot.

## Claude's Take

> [!claude] The comparison mostly measures the harness, not schemas
> The 50.0% vs 2.5% gap compares the full system with frontier agents that lack the harness. That harness includes subgoal checks, the perception and hand-fitting loop, and retries, not only schemas.
> No real-robot run isolates schemas from "reference trajectory + closed-loop subgoal checks". The only component ablation is qualitative and in simulation.

> [!claude] Schema transfer is the headline idea, and the thinnest evidence
> - Transfer is shown once (rope → card shuffle), and the authors say so.
> - All records keep the status "candidate experience", and come from one simulated rope reviewed by the agent that wrote them.
> - The archive holds 41 candidate schemas over 7 tasks (Table 11), but no experiment measures whether recalling them raises success or cuts rehearsal time.

> [!claude] STRING World may be the more durable contribution
> A from-scratch engine with barrier-free shell contact, damage MPM, audible strings and two-way shell–air coupling is a big systems result on its own.
> - But Table 1's coverage table is self-assessed from each simulator's documentation.
> - The paper reports no quantitative match between simulated and real material behaviour.

> [!claude] "No policy network" is not "no per-task cost"
> Per task the system reconstructs the demo, fits material parameters and rehearses in a simulator that runs 19 s to 13 min per simulated second.
> Agent session time for full STRING is not logged (Table 13 shows "–"). The ablation variants that were logged took 67 min to 9 h 49 min of agent time for a single simulated task. The real cost of "one demo" is compute and agent time, not data.

> [!claude] Read the learned-policy table with care
> - FACT is the same group's model ([10], same first author).
> - π0.5 scoring 0 on all four tasks after fine-tuning on 100 demos says these are very hard, low-data tasks for VLAs, not that VLAs are broadly beaten.
> - With 20 trials, each trial is 5 points; 25 vs 20 on the shoelace is one trial.

> [!question] What exactly did the no-harness agents get?
> They receive "the same demonstration, robot interface and STRING World, but no harness". It is unclear whether "robot interface" includes the real-time 3D reconstruction, plan registration and hand fitting of Appendix G, or only raw robot control.

> [!question] Subgoal rates are not monotone
> Pipette: aspirate 40% then transfer 55%. Hair-dryer plane: pick up the dryer 40%, then the plane 70%. Overall success equals the lowest subgoal in every task.
> So subgoal rates cannot be cumulative over the 20 trials. Are later subgoals scored from a reset or after retries? The paper calls the rates approximate.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- FACT: multimodal force–action–track foundation model for human-to-robot dexterity (Cao et al., arXiv:2610.19155): the strongest learned baseline, same group.
- DexAgent: agentic Human2Sim2Robot with a self-evolving tool library (Wang et al., arXiv:2609.35318): overlapping authors; an earlier agentic pipeline with a tool library, whose lab-matched rendering STRING reuses.
- World In-Context Learning for agentic robot manipulation (Fang et al., arXiv:2611.12885): concurrent, also rehearses from one demo in simulation.
- Agent as Policy for robotic manipulation (Jia et al., arXiv:2609.12541): agent revises and reuses programs across trials.
- Robust and efficient penetration-free elastodynamics without barriers (Zheng, Luo, Li, TOG 2026): the contact solver STRING World builds on.

## TODO

- [ ] Look for a project page or code release (none found on arXiv on 2026-12-09)
- [ ] Read FACT to see what the 27.5% learned-policy bar actually is
