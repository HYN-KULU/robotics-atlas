---
type: paper
title: "RoboSimStudio: An Interactive Toolkit for Human and Agent Rapid Real2Sim of Robot Manipulation Tasks"
short: RoboSimStudio
authors: [Kaiyuan Chen, Shuangyu Xie, Uksang Yoo, Xinyue Zhu, Cael Magner, Alvin Zhu, Daehwa Kim, Eric Heiden, Erwin Coumans, Miles Macklin, Spencer Huang, Ken Goldberg]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2610.18835
website: https://robosimstudio.github.io
code:
categories: [simulation-real2sim, agentic-robotics, datasets-benchmarks]
keywords: [real-to-sim, coding agent, multiphysics simulation, deformable object manipulation, Newton, human-in-the-loop, force feedback, sim-to-real, harness]
tldr: "A simulation toolkit on NVIDIA's Newton that keeps solver, contact model and material parameters as editable scene entries, with a browser studio (Viser sliders, Gello force-feedback teleop) for humans and text/visual state feedback for coding agents. The authors build 18 contact-rich sims by hand. In one pilot, Claude Code or Codex rebuilds a bimanual sponge-wiping task from a phone video in about an hour; a GaP policy trained there goes 0% → 100% wiped area in sim and runs on the real robot. All sim-vs-real agreement is qualitative."
status: to-read
tier: B
tier_why: "Newton-based studio behind GaP; systems/demo paper"
added: 2026-12-10
reviewed: 2026-12-10
cover: figs/fig1-overview.webp
related:
  - id: gap
    note: Companion paper by the same group; GaP's self-learning loop rehearses graphs in RoboSimStudio, and RSS's pilot trains a GaP policy
  - id: agentic-real2sim2real
    note: Also a coding agent building a sim from a real demo, but in plain MuJoCo with rigid objects and with real success rates reported
  - id: string
    note: Another agent-built multi-physics simulator (FEM, MPM, strings) for deformable tasks, with its own solver stack
  - id: cleo
    note: Coding agent rebuilds the real scene in sim to train teachers; RSS adds the shared human-agent tuning interface
  - id: embodiverse
    note: Another simulation platform built on Newton
  - id: robocodeverse
    note: Simulator-in-the-loop verification of agent-written assets, the same "sim feedback grounds the agent" idea at asset level
---

## Summary

**Problem.** Building a simulation that behaves like the real task is still manual trial and error: pick a solver and contact model, then tune stiffness and friction until it looks right. Frontier models can already rebuild *visually* plausible scenes from video, but **visual realism ≠ physical accuracy**, especially for sponges, cables and cloth.

**Idea.** Make every physics choice an explicit, editable scene entry: which solver, how solvers are coupled, the contact model, material parameters. Then expose the scene to:

- **humans**, through a browser studio (drag objects, sliders, live parameter edits, force-feedback teleop);
- **coding agents**, through simulator-state feedback (target error, object motion, contacts, grasp or slip, task progress).

Both can work on the same scene at the same time.

**Contributions.**

- the toolkit;
- the human and agent interfaces;
- 18 contact-rich task sims;
- a single-task agentic Real2Sim2Real pilot that uses [[gap]] as the policy.

## Method

![Paper Fig. 1: phone video → coding agent builds a MuJoCo + SuperDex sim → stiffness and layout variation → GaP self-learning (0 → 100% completion) → real robot, with real failures fed back](figs/fig1-overview.webp)

| Layer | What it does |
|---|---|
| Physics | Newton: MuJoCo-Warp for robots and rigid bodies, Vertex Block Descent for cables and cloth; soft bodies via external engines (SuperDex, Genesis), coupled by exchanging poses and contact wrenches |
| Robot interface | Franka, UR5e, single and bimanual YAM; FK/IK (e.g. PyRoki), Cartesian and guarded moves, cuRobo planning; privileged state kept apart from observations |
| Human studio | Viser in the browser; inspector shows each parameter with units and range; live edits, with rebuild-required parameters flagged |
| Force feedback | Gello leader arm drives the sim robot; the gap between commanded and simulated joints is rendered as force, with a speed-dependent deadband so lag isn't felt as contact |
| Agent interface | A rollout is split into motion primitives; simulator state becomes spatial-temporal text feedback alongside images |

The design rule: objects say **what they are**, the scene says **which solver models them**. Switching a sponge from rigid to FEM is one line, not a rewrite.

## Key Results

There are no quantitative benchmarks. The evidence is three case studies.

| Study | What was shown | Numbers reported |
|---|---|---|
| Human Real2Sim, visual | 18 sims built by hand (Fig. 5): USB-C insertion with sub-mm clearance, leaf pressing (shells), strip polishing (material removal via Preston's equation), towel folding, film peeling… | Count of tasks only |
| Human Real2Sim, force | Tool-hanging teleop where the operator feels the sim contact | None |
| Agentic Real2Sim2Real | Sponge wiping from a phone video, without CAD or calibration | Verified sim in 56 min; GaP wiped area 0 → 29 → 71 → 100% at iterations 0/9/11/14; real deployment succeeded (no trial count) |

{{viz: viz/real2sim2real.html height=590 caption="Click through the sponge-wiping pilot (only the reported time and completion points are plotted) and the authors' feature comparison with other simulators (redrawn by Claude from paper §4.3, Fig. 7 and Table 1)"}}

![Paper Fig. 7: (a–c) input video, challenges and the agent's 56-minute build; (d–f) multi-physics sim, stiffness and layout variation, GaP improvement; (g–i) real deployment, a real failure from a support the sim had fixed, and the agent's fix](figs/fig7-sponge-wiping.webp)

**The closed loop is the interesting part.** In one real rollout the wipe pushed a bar support that the sim had glued to the world. The agent got the failure video plus a description and changed the constraint from fixed to a free rigid body. The revised sim then reproduces the bar sliding and tipping.

![Paper Fig. 5: the 18 contact-rich simulations built with RoboSimStudio](figs/fig5-18-tasks.webp)

## Limitations (per the authors)

- A developing system with only a **pilot** study. Sim-to-real is tested on one task, and sim-vs-real agreement is judged mainly by eye.
- Agents can only use the material models, couplings and robot assets RoboSimStudio already provides.
- Co-simulation with external engines adds overhead and limits throughput.
- Future work: quantitative evaluation of sim accuracy, contact forces, trajectories, build time and real success rates.

## Claude's Take

> [!claude] This is a systems/demo paper; read it as GaP's infrastructure
> There is no metric for whether a sim is "right": no force or trajectory error against real, and no real success rate. The 0 → 100% curve measures GaP improving *inside* the sim, not how well the sim matches reality. Its real value is as the rehearsal engine behind [[gap]]'s self-learning numbers.

> [!claude] The real failure shows both why the tool is needed and its limits
> The sim was fixed only after a real failure plus a human description of it. An agent matching video still treated the support as fixed, because nothing in a successful demo video shows that the support *can* move. Video-driven Real2Sim cannot recover physics the video never exercises. That is the strongest case for the human sliders and the force-feedback arm, and against "phone video in, faithful sim out".

> [!claude] Table 1 is a self-assessment worth discounting
> The rows where only RoboSimStudio gets a ✓ ("video-driven agentic Real2Sim", "failure-driven refinement") are workflows this paper defines. Other engines are marked "Custom" for agent feedback, which any harness ([[agentic-real2sim2real]], [[cleo]]) adds in a few hundred lines. The substantive differences are Newton's solver coupling and the shared human/agent editing surface.

> [!question] Two agents, one timeline
> Claude Code (Claude Fable 5.1) and Codex (GPT-6 Astra) both "independently constructed" the sim in about an hour. Only one agent's 56-minute build is shown, and the paper doesn't say which. It also doesn't say whether the GaP policy was trained in that agent's sim.

## Discussion Log

- **2026-12-10**: Initial write-up.

## My Notes

## Related Work to Read

- Newton physics engine (NVIDIA/Google DeepMind/Disney) and MuJoCo-Warp
- SuperDex (Meta): implicit soft-body contact engine used for the sponge
- DexAgent (arXiv 2609.35318) and RPG "Reconstruct, practice, go real" (arXiv 2610.02204): agentic sim-rehearsal papers cited here

## TODO

- [ ] Check robosimstudio.github.io for released code and whether more tasks have quantitative sim-vs-real checks
