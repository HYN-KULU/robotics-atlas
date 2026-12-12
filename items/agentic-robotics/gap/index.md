---
type: paper
title: "GaP: A Graph-as-Policy Multi-Agent Self-Learning Harness For Variational Automation (VA) Tasks"
short: GaP
authors: [Kaiyuan Chen, Shuangyu Xie, Letian Fu, Justin Yu, William Pacini, Sandeep Bajamahal, Hudson Kim, Jaimyn Drake, Daehwa Kim, Haoru Xue, Jonathan Francis, Christian Juette, Peter Schaldenbrand, Muhammet Yunus Seker, Ruwan Wickramarachchi, Uksang Yoo, Guanzhi Wang, Adithyavairavan Murali, Balakumar Sundaralingam, S. Shankar Sastry, Spencer Huang, Yuke Zhu, Linxi Fan, Ken Goldberg]
year: 2026
venue: CoRL 2026 (Spotlight)
arxiv: https://arxiv.org/abs/2607.05369
website: https://graph-robots.github.io/gap
code: https://github.com/HCIS-Lab/GaP-alpha-open
categories: [agentic-robotics, code-as-representation]
keywords: [coding agent, harness, multi-agent system, code as policies, skill library, computation graph, self-improvement, real-to-sim, LIBERO-Pro, task and motion planning]
tldr: "A multi-agent coding harness writes a robot policy as a typed computation graph of skill nodes (51-skill library: SAM, GraspGen, cuRobo, ROS nodes…) and then refines it by rehearsing sampled task instances in simulation. On 'Variational Automation' tasks with a known workcell it holds 0.93–0.99 sim success where LIBERO-tuned π0.5/MolmoAct2 fall to 0.10–0.26, reaches 25/25, 28/30 and 18/20 on three real tasks, and self-learning lifts sim popcorn-making from 0.33 to 0.94."
status: to-read
tier: B
tier_why: "Policy as a typed graph of skill nodes refined in sim; gap mostly from known geometry"
idea: agent-as-engineer
added: 2026-12-10
reviewed: 2026-12-10
cover: figs/fig1-overview.webp
related:
  - id: robosimstudio
    note: Companion paper by the same group; the simulator GaP rehearses in (its sponge-wiping pilot uses GaP as the policy)
  - id: cap-x
    note: Same Berkeley/NVIDIA group's single-agent code-as-policies benchmark; run here as the "single agent, no self-learning" baseline
  - id: aspire
    note: Same group; grows a code skill library across simulated tasks instead of a per-task graph
  - id: enpire
    note: Same group; coding agents improving policies by real-world trial and error rather than simulated rehearsal
  - id: agentic-real2sim2real
    note: Also has a coding agent build the sim it trains in, but outputs a learned ACT policy rather than a skill graph
  - id: libero-pro
    note: GaP's grocery benchmark extends LIBERO-Pro's object-swap perturbation with larger pose variation
  - id: roboagentlab
    note: Survey of agentic robotics; GaP is a "builder + self-improving" system in its taxonomy
  - id: stage
    note: Also stages frozen VLAs from a planner; GaP's "VLA w/ GaP" rows hand over after a scripted pre-grasp move
---

## Summary

**Problem.** Generalist VLAs score high on LIBERO but break when object positions move. Hand-engineered automation is reliable but takes expert effort per task.

The paper names the middle ground **Variational Automation (VA)**:

- the workcell, robot, cameras and object CAD models are known;
- object poses and SKUs vary within a known range;
- the task repeats for months, so reliability and throughput (successes per hour) matter.

**Idea.** Let coding agents write the policy as a **computation graph**, not free-form Python:

- nodes are typed skills (perception, grasp planning, motion planning, ROS nodes, even VLAs);
- edges carry data or branch conditions (ROS-style dataflow plus behaviour-tree-style recovery);
- the graph is then improved by **rehearsing it in simulation** on sampled task instances.

**Contributions.**

- the VA task class with 8 open benchmarks (4 sim, 4 real);
- MORSL, a skill library with 51 initial skills;
- the multi-agent harness and its simulation-rehearsal self-learning loop, built on [[robosimstudio]].

## Method

![Paper Fig. 1: language + CAD + belief space → skill-aware segments → computation graph → self-learning in RoboSimStudio → optimized graph run by an edge executor; bottom: the 8 VA benchmarks](figs/fig1-overview.webp)

| Stage | What happens |
|---|---|
| Orchestration agent | Splits the task ("make popcorn") into semantic segments and writes the top-level workflow |
| Skill agents | One per segment; each fills its subgraph from MORSL skills |
| Static validation | Type and edge checks before anything runs |
| Self-learning | Sample N instances from the belief space, rehearse in parallel, diff object states and contacts before/after each node, LLM edits the graph |
| Deployment | An edge interpreter runs the final graph; **no agent at run time** |

**MORSL (51 skills).** Each skill declares typed inputs/outputs in a Skill.md-style file:

- perception: SAM2/3, Grounding DINO, OWL-ViT, Molmo, VLMs (15);
- grasping: Contact-GraspNet, GraspGen, M2T2 (5);
- motion: cuRobo v1/v2 (8);
- 2D/3D vision utilities (15);
- verification and control primitives, including a ROS translator and VLA calls (8).

**Graph edits allowed in self-learning:**

1. set a node's inputs (e.g. a perception prompt);
2. rewire edges;
3. rewrite an inline Python snippet;
4. swap a skill node;
5. verify with type checks and simulation.

An edit is **rejected** if success rate or cycle time gets worse on 100 fresh instances.

**Feedback is from simulator state, not a VLM.** For example: "pan coverage of burner ≤ 0.7", or "gripper closed, pan z = 0.024, contact = [table top]". Appendix E shows such a per-node report.

## Key Results

{{viz: viz/results.html height=530 caption="Table 1 sim results by condition, real-robot results, and self-learning before/after (redrawn by Claude from paper Tables 1–5; hover bars, table views inside)"}}

| Benchmark | Baseline | GaP |
|---|---|---|
| Sim grocery, "mixed all" (Table 1) | π0.5 0.20 · MolmoAct2 0.20 · TiPToP 0.24 · CaP-X 0.10 | **0.97** |
| Real Fulfill Grocery Orders | TiPToP 8/25 | **25/25** |
| Real Pack Grocery Items | TiPToP 10/30 | **28/30** |
| Real Make Popcorn | TiPToP 0/20 | **18/20** |
| Real USB-C insertion (GaP only) | – | 121/130 insertions |
| Sim Wash Crates (bimanual) | hand-engineered 0.99 | 0.95 |

- **VLAs get better when GaP stages them.** GaP moves the wrist camera above the target, then hands over to the VLA. "Mixed all" goes 0.20 → 0.39 for π0.5 and 0.20 → 0.66 for MolmoAct2.
- **Self-learning on popcorn: 0.33 → 0.94 in sim** over about 10 iterations:
  - iterations 1–3: swap GraspGen for GraspGen + bounding-box grasp;
  - iteration 4: prompt perception for the pan *handle*;
  - iterations 4–8: tune the placement offset.
- **Cycle-time self-learning on saturated tasks:** throughput 49.7 → 124.1 cycles/h (grocery orders) and 7.3 → 16.2 (packing), with success unchanged.
- **Cost:** under 30 Gemini calls (about $0.01) to generate a graph. Self-learning is dominated by simulation: about 15 min per iteration, up to 150 min for popcorn.

![Paper Fig. 3: per-iteration cycle time during self-learning; accepted edits by class (perception / motion / structure) and rejected proposals](figs/fig3-cycle-time.webp)

## What matters: Ablations

All in the grocery benchmarks (Sec. 5.4):

- **No graph** (one LLM writes raw Python against the services): success **0**. It gets method names and request schemas wrong from memory.
- **One agent instead of specialised agents:** success **0**. Every graph fails static checks (dangling references, node collisions), and with feedback it oscillates between error types.
- **No graph validation:** some segment agents produce subgraphs that would crash at run time. The effect is described qualitatively, with no number.

![Paper Fig. 5: hand-engineered ROS graph (left) vs the GaP graph built from the same four ROS nodes (middle) and reused inside a long-horizon 'even-numbered ports' graph (right)](figs/fig5-ros-vs-gap.webp)

## Limitations (per the authors)

- Reliability is not yet at industry level; more self-learning and tuning is needed.
- Cycle times are far from the industry standard of about 500 units/h (7 s per item). VLM calls and IK planning at run time are the bottleneck.
- The benchmarks are mostly quasi-static pick-and-place. Only cable insertion uses force; nothing deformable, dynamic or moving.

## Claude's Take

> [!claude] The headline gap is mostly "known geometry vs none"
> VA assumes CAD models, a fixed workcell and known pose ranges; the authors say so themselves. The VLAs are LIBERO-finetuned checkpoints seeing perturbations they were never trained on. CaP-X gets only an image and an instruction. The authors call the CaP-X comparison "not a fair comparison". The fairest baseline is TiPToP, a TAMP system with the same kind of geometric reasoning: 0.24 → 0.97 in sim and 8/25 → 25/25 real. Once given MORSL's perception and grasping, TiPToP reaches 0.53–0.60, so roughly half of its gap is the skill library, not the graph harness.

> [!claude] Self-learning is only tested where it was needed once
> On grocery tasks the first graph already scores 0.93–0.99, so no self-learning was run. The only success-rate demonstration is Make Popcorn (0.33 → 0.94), a single task with a reported curve. Cycle-time learning is shown on three tasks. How self-learning behaves on a harder task, where the first graph is poor, is not tested.

> [!claude] The ablations are binary and drastic
> "No graph → 0" and "single agent → 0" are framed as the case for structure. But both baselines must inline low-level gRPC service schemas from memory, which a modern single agent with a typed tool API would not need to do. The ablation shows that graph-shaped typed interfaces beat untyped code generation. It does not isolate multi-agent decomposition against a well-tooled single agent such as [[cap-x]]'s CaP-Agent0 or [[aspire]].

> [!claude] The most useful number may be the bimanual crate wash
> An agent-written graph reaches 0.95 success and 18.3 successes/h against an expert's 0.99 and 19.3/h over a 3-hour run. That directly answers the VA question: can an agent replace the integration engineer? It is in sim only, though, and the paper does not say how long the expert took to write the hand-engineered graph.

> [!question] Which coding model does what?
> Fig. 1 shows Claude, OpenAI, Gemini and DeepSeek logos. The experiments state Gemini-3.1-Flash-Lite at temperature 0.1 for GaP and CaP-X, so it is unclear whether other models were tried at all.

## Discussion Log

- **2026-12-10**: Initial write-up.

## My Notes

## Related Work to Read

- TiPToP (Gemini perception + M2T2 + cuTAMP): the TAMP baseline here
- Blox-Net / BrickGPT: physical-experiment feedback for LLM plans, which GaP builds on
- "A Controlled Study of Models, Skills, Feedback, and Curriculum in Agentic Robotics" (arXiv 2611.09030): companion study referenced by the GaP repo
- "Flip Anything with Agentic Robotics Self-Learning" (arXiv 2611.11941): applies GaP to bimanual flipping

## TODO

- [ ] Check the GaP-alpha-open repo for which LLMs the harness supports and how MORSL skills are declared
