---
title: "Reading queue: agentic robotics, code as world, physical reasoning"
short: Reading queue
keywords: [reading list, agentic robotics, code as world model, physical reasoning]
tldr: My to-read list as of 2026-12-06. Assigned papers are in the library (status to-read) and tick off here as I read them; suggested papers are not in the library yet.
added: 2026-12-06
related: [code-as-world, quantiphy, aspire, enpire, pear, rax, wm-craftnet, agentic-robotics-behind-schedule, pld, cleo]
---

## Assigned

Suggested order: start with the benchmark, then the code-as-world paper that uses it, then the agentic-robotics cluster.

- [ ] [[quantiphy]]: the benchmark behind Code-as-World's headline numbers; read first so the MRA results make sense
- [ ] [[code-as-world]]: executable MuJoCo worlds recovered from video/text by an LLM agent
- [ ] [[enpire]]: coding agents improving real-robot policies, including a pin-insertion task
- [ ] [[aspire]]: coding agents discovering reusable robot skills (same NVIDIA GEAR group as ENPIRE)
- [ ] [[rax]]: a coding agent explores online and compiles verified skills, no demos
- [ ] [[pear]]: a reasoning model trained with RL in simulation to control real robots directly
- [ ] [[wm-craftnet]]: world model over proprioception, depth and touch for robust in-hand rotation
- [ ] [[agentic-robotics-behind-schedule]]: Kevin Black's blog post on why frontier-VLM robot control arrived late; short, good framing for the agentic-robotics cluster
- [ ] [[pld]]: residual off-policy RL probes a frozen VLA and distills its own successes back via SFT; read before ENPIRE, which reuses its pipeline
- [ ] [[cleo]]: a coding agent builds the robot stack (sim scene, privileged teachers, DAgger into π0.5) instead of acting as the controller

## Suggested (not in the library yet)

Picked for relevance to these papers; all from established groups.

**Precise insertion, sim-to-real**
- *Blind Precise Assembly: Proprioceptive Sim-to-Real Peg-in-Hole for Diverse Parts*, Bronars, Park, Kedia, Agrawal (Pulkit Agrawal's group, MIT; Kedia is also a [[play2perfect]] author), [arXiv 2610.23849](https://arxiv.org/abs/2610.23849). Insertion, gear meshing and nut threading from proprioception only; 73% zero-shot real peg insertion; open-source MuJoCo assembly generator.
- *HydroShear: Hydroelastic Shear Simulation for Tactile Sim-to-Real RL*, Fazeli lab (U. Michigan) with Amazon, [arXiv 2603.00446](https://arxiv.org/abs/2603.00446). Tactile shear simulation for zero-shot GelSight policies; 93% average over four real tasks incl. peg insertion (25/30).

**Coding agents for robots (the ENPIRE / ASPIRE / RAX lineage)**
- *CaP-X: A Framework for Benchmarking and Improving Coding Agents for Robot Manipulation*, NVIDIA, UC Berkeley, Stanford, CMU (Goldberg, Fei-Fei Li, Jiajun Wu, Shi, Zhu, Fan), [arXiv 2603.22435](https://arxiv.org/abs/2603.22435). The benchmark and gym that this cluster builds on.
- *RHO: Your Coding Agent is Secretly a Roboticist*, UC Berkeley (Seshia, Zaharia), [arXiv 2606.16458](https://arxiv.org/abs/2606.16458). Coding agents evolve whole multi-file policy repos from reward; reports 70.0% on CaP-Bench Robosuite.

**Code as world models**
- *Code World Models for General Game Playing*, Google DeepMind, ICLR 2026, [arXiv 2510.04542](https://arxiv.org/abs/2510.04542). LLMs induce executable world models (state, legal moves, transitions, rewards) from rules plus play data, then plan with MCTS.
- *MPMWorlds: Material-Point-Method Simulations for Inferring and Extrapolating Physical Dynamics*, Kovačič and Ellis (Cornell), [arXiv 2606.01538](https://arxiv.org/abs/2606.01538). Benchmark of 95,805 MPM simulations; finds code generation extrapolates stably but struggles to recover physical parameters from video, which bears directly on the identifiability concern in [[code-as-world]].
