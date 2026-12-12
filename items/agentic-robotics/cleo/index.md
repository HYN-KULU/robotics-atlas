---
type: paper
title: "Cléo: From Robot-Use To Robot-Dev Agents"
short: Cléo
authors: [Junyi Zhang, Wenli Xiao, Zihan Wang, Jiaxin Ge, Chuyao Fu, Haozhe Jiang, Ken Zheng, Shaofeng Yin, Xiuyu Li, Pieter Abbeel, Guanya Shi, Trevor Darrell, Angjoo Kanazawa, Haiwen Feng]
year: 2026
venue: arXiv (technical report)
arxiv: https://arxiv.org/abs/2612.07934
website: https://cleo.blog/
code:
categories: [agentic-robotics, code-as-representation]
keywords: [robot-dev agent, robot-use agent, coding agent, real-to-sim, teacher-student distillation, DAgger, sim-to-real, VLA, frontier VLM, real-time control]
tldr: Argues that frontier agents should build the robot stack rather than be the controller. A coding agent (GPT-6 Astra or Claude Opus 5.5) rebuilds the real scene in simulation, writes privileged-state teachers (scripts or RL), distills them into a π0.5 student with sim and real DAgger loops, and leaves a fast policy (~45 ms per step) running on the robot. Real pickup on six objects rises from 18.3% to 88.3% over six rounds; in sim the agent-as-controller baseline (Astra) gets 65.7% and needs 74.2 s of inference per success vs ~0.3 s for the VLA. Everything else is shown as 1× demo videos without success rates.
status: to-read
tier: S
tier_why: "Frames the direction shift: frontier agents should build the robot stack (sim, teachers, distillation) rather than be the controller"
idea: agent-as-engineer
added: 2026-12-07
reviewed:
cover: figs/fig1-teaser.webp
related:
  - id: enpire
    note: Cited as running a similar DAgger-style improvement loop on real robots; shares author Wenli Xiao (and Guanya Shi), and the project's web assets live under a "rats-enpire" path
  - id: agentic-robotics-behind-schedule
    note: Black names real-time control as the open problem for frontier VLMs driving robots; Cléo's answer is to take the agent out of the control loop entirely
  - id: pear
    note: Opposite answer to the same problem; PEAR RL-trains an open 27B VLM (Qwen3.8-27B) to be the robot-use agent, Cléo fine-tunes the same base model only as a slow skill-selector above a fast VLA
  - id: fast-rua
    note: Also targets the latency of robot-use agents, but by making an open 27B robot-use agent itself real-time rather than distilling into a VLA
  - id: rax
    note: Coding agent explores on the robot and compiles a standalone program; the program-as-output counterpart to Cléo's policy-as-output (not compared or cited)
  - id: aspire
    note: Code-as-policy agent that debugs in simulation with execution traces; close to what Cléo's teacher stage does, but ASPIRE deploys the program itself
  - id: code-as-world
    note: Agent writes executable simulator worlds from observations and verifies them; Cléo's "agentic real2sim" step is the same idea used as a data engine for policy training
---

## Summary

**The problem.** "Robot-use agents" (Isola's term): a frontier model decides at run time what the robot does next, either as end-effector targets (GPT-6 Astra on robot arms) or as code-as-policy programs (CaP-X, RATs). Either way, the robot pauses whenever the agent needs to reason, so the controller runs at agent speed. The paper's TL;DR: "Robots should be fast and reactive. Existing robot-use agents are not."

**The idea.** A **robot-dev agent** uses the frontier model to *develop* the robot stack instead of operating it: build an environment, generate data in it, train a policy, iterate, and then step out of the control loop. "The agent reasons during development, and the robot runs a fast policy in the real world." Inside the simulation the agent can still act as a robot-use agent, but there it can read privileged state, pause and run many trials, and the training step amortizes that search into a fixed-cost policy.

**Cléo** is one such agent (sim-based, teacher–student BC). From a single observation of the real scene, it rebuilds the scene in simulation, writes teachers there, distills them into a π0.5 student and iterates through sim and real loops, with **zero task-specific human demos**. The report shows real 1× videos of pickup and pick-and-place with unseen objects, air hockey, ping-pong juggling, tool-bit handover and pin insertion, flashlight assembly, marker capping/uncapping, writing "BAIR" on a whiteboard, pen tossing and six-arm cup sorting/stacking.

![Cléo featured demos](figs/fig1-teaser.webp)
*Paper Fig. 1: six-arm cup sorting, two-arm air hockey, pin insertion, ping-pong juggling (all real, 1×)*

The paper is a short (9-page) technical report and a static copy of [cleo.blog](https://cleo.blog/), which hosts all videos. No code is linked.

## Method

![Robot-use vs robot-dev agent](figs/fig2-use-vs-dev.webp)
*Paper Fig. 2*

{{viz: viz/pipeline.html height=620 caption="Robot-use vs robot-dev, the Cléo stages and the deployed two-model hierarchy (drawn by Claude, clickable)"}}

- **Who does the work.** A frontier coding agent, "such as GPT-6 Astra or Claude Opus 5.5", carries out the whole process.
- **Build the simulation.** "Agentic real2sim" rebuilds the scene from one real observation. The simulator, asset pipeline and how geometry/physics are recovered are not described.
- **Generate data (teacher).** Depending on the task, the agent writes controllers or runs RL, using privileged simulator state. On failures it inspects the sim state, revises, and "retries until the fix holds across many cases." Motivating number: Astra's sim pickup success rises from **65.7% to 100%** when given privileged state.
- **Train the policy (student).** Post-trained **π0.5** maps camera images + robot state to **joint actions**. An alternative student is **Qwen3.6-35B-A3B** emitting NAT-style action tokens (~83 ms per chunk).
- **Two loops.** *Sim loop*: where the student fails in sim, the teacher takes over from those states and the corrections become DAgger data (no real robot needed, so it runs many times per deployment). *Real loop*: real rollouts reveal what the sim missed; the one example given is widening the cup-placement range after real cups landed outside it.
- **Deployment.** π0.5 runs at ~45 ms per inference on an RTX 5090. For multi-step tasks, a fine-tuned **Qwen3.8-27B** decision model (~140 ms, separate GPU, asynchronous) chooses to continue, re-predict, return home or switch skill, and sends the next skill to the policy as a text instruction.

![Cléo pipeline](figs/fig3-pipeline.webp)
*Paper Fig. 3*

## Key Results

The only quantitative evaluation is **pickup** (Figs. 6–7). Exact counts and CIs below come from the chart tooltips on cleo.blog, which match the paper's plots.

{{viz: viz/pickup.html height=520 caption="Pickup success over self-improvement rounds, by object difficulty, the Qwen3.6 student, and inference time (redrawn by Claude from paper Figs. 6–7 and the cleo.blog chart data; hoverable, with table views)"}}

| Pickup (π0.5 student) | Base | V1 | V2 | V3 | V4 | V5 | V6 |
|---|---|---|---|---|---|---|---|
| Simulation (70 trials) | 0% | 14.3 | 77.1 | 88.6 | 88.6 | 82.9 | **94.3** |
| Real robot (60 trials) | 0% | 18.3 | 50.0 | 61.7 | 63.3 | 76.7 | **88.3** |
| Real, easy objects (30) | – | 16.7 | 60.0 | 90.0 | 83.3 | 93.3 | 96.7 |
| Real, hard objects (30) | – | 20.0 | 40.0 | 33.3 | 43.3 | 60.0 | 80.0 |

*Paper Figs. 6a, 7a. Easy = white squishy toy, dongle, ping-pong paddle; hard = keys, bracelet, pliers (3 objects × 10 trials per group).*

- **Agent as controller (sim only):** GPT-6 Astra (RoboCurve harness) 65.7%; with privileged state 100% (70/70, 95% CI 94.8–100%).
- **Inference time per successful sim pickup** (Fig. 6b): VLA 0.32–0.61 s across versions ("25 ms per call"); Astra (ultrafast) **74.2 s** on average (95% CI 47.9–109.0 s), labeled "~200×" in the figure and "more than 100 times longer" on the site.
- **Qwen3.6-35B-A3B + NAT student** (sim, Fig. 7b): 0 → 25.7 → 31.4 → 64.3 → **84.3%** (V4), above Astra's 65.7%.
- **Everything else** (reactive, precision, forceful, six-arm) is qualitative: real-robot 1× videos with no trial counts or success rates.

![Pickup over time](figs/fig6-pickup-over-time.webp)
*Paper Fig. 6*

{{video: https://www.junyi42.com/rats-enpire/blog-assets/v2/air-hockey.mp4?v=rallies-swapped caption="Two arms rally in air hockey (cleo.blog, 1× with 0.25× replays)"}}

{{video: https://www.junyi42.com/rats-enpire/blog-assets/v2/cup-stacking-hero.mp4 caption="Six-arm cup sorting and stacking (cleo.blog)"}}

{{video: https://www.junyi42.com/rats-enpire/blog-assets/v2/bit-handle-pickup-and-insertion.mp4 caption="Tool handle pickup, alignment and pin insertion (cleo.blog)"}}

## Limitations (per the authors)

- **Complex objects are hard to simulate.** Rope and paper deform in ways the simulator gets wrong, so sim policies don't transfer (the rope video shows the same plan on the real robot and in sim; the paper-handling sim needs "grasp assist").
- **Complex tasks are not solvable zero-shot.** For shoelace tying and box folding the agent can't write a working policy even in simulation; it needs reference videos in context (ALOHA Unleashed, ABC) or human guidance, and only sim results are shown.

## Claude's Take

> [!claude] The framing is the contribution; the evidence is one task
> The robot-use vs robot-dev distinction is clean and useful: it puts [[rax]], [[aspire]] and frontier-VLM control (see [[agentic-robotics-behind-schedule]]) on one side and "agent as engineer" on the other. But the only measured task is **pickup** with six real test objects. Air hockey, juggling, pin insertion, flashlight assembly, writing and six-arm stacking are shown purely as videos with no success rates, number of attempts, or how many agent iterations and human interventions each took. "Fast, agile, reactive, precise, and forceful" is therefore demonstrated, not measured.

> [!claude] The Astra comparison is sim-only, and isn't the fair one
> Astra appears only in simulation (65.7%), never on the real robot, so Fig. 6a's lines invite a "88.3% real vs 65.7%" reading that mixes settings. Cléo's V6 also had six rounds of agent-driven iteration on this task, while Astra is a single zero-shot robot-use run. The most interesting baseline is missing: a robot-use **code agent** (CaP-X, RATs, [[rax]], [[aspire]]) whose compiled program also runs without per-step LLM calls, so the latency argument doesn't apply to it. The 74.2 s vs ~0.3 s figure is genuine but it compares a step-wise VLM loop with a VLA; it doesn't separate "robot-dev" from "any compiled controller". Easy to misread too: those seconds are model inference on **successful** episodes only.

> [!claude] The learning curve is noisy and the real gain is on hard objects
> Sim success is non-monotone (88.6 → 88.6 → 82.9 at V3–V5) and the easy-object curve dips at V4 (90.0 → 83.3), consistent with 95% CIs roughly ±10–17 points wide at 30–70 trials. The real story in Fig. 7a is that easy objects are basically solved by V3 while hard objects (keys, bracelet, pliers) only move from 33–43% to 80% in V5–V6. What changed in those rounds (sim fixes vs DAgger data vs more data) isn't reported, so we can't attribute the gain to either loop. The "sim-to-real gap narrowed" claim rests on V5–V6 alone.

> [!claude] What's new vs [[enpire]] and classic teacher–student sim-to-real
> Privileged-teacher → student distillation with DAgger is a standard sim-to-real recipe; what's new is that a frontier coding agent writes the sim, the teacher, and the fixes, per task, without human demos. That makes the hidden costs important: agent hours/tokens per task, how much human prompting the "zero task-specific human demos" setup still involves (the limitations admit human guidance for hard tasks), and whether one real observation really suffices for scenes like air hockey. Compared with [[pear]] and [[fast-rua]], which make the 27B model itself the controller, Cléo keeps Qwen3.8-27B only as a 140 ms skill selector, a modest but sensible System 2 / System 1 split.

> [!question] Which agent built which policy?
> The report says the process is carried out by "a frontier coding agent, such as GPT-6 Astra or Claude Opus 5.5" but never states which agent produced which result, how long each task took to develop, or whether the 70 sim pickup trials use held-out objects (the real trials use six fixed objects, with "different objects" from sim).

## Discussion Log

- **2026-12-07**: Initial write-up.

## My Notes

## Related Work to Read

- **Robot-use agents**: Isola, "Robot-use agents" (blog); RoboCurve, GPT-6 Astra on robot arms; CaP-X (ICML 2026); RATs, Playful agentic robot learning (CoRL 2026)
- **In the library**: [[enpire]] (real-robot self-improvement loop), [[pear]], [[fast-rua]], [[rax]], [[aspire]], [[code-as-world]]
- **Student / action side**: π0.5; NAT (causal neural action tokenizers)
- **Limitation tasks**: ALOHA Unleashed (shoelace); ABC, scalable behavior cloning (box folding)

## TODO

- [ ] Read RATs (Zhang et al., CoRL 2026, arXiv 2606.19419), the code-as-policy robot-use agent Cléo positions itself against
- [ ] Watch the air hockey and six-arm videos on cleo.blog and check how much of each is scripted skill switching vs learned reaction
