---
type: paper
title: "Agentic Visuomotor Policy Learning via Real-to-Sim-to-Real"
short: Agentic Real2Sim2Real
authors: [Kaifeng Zhang, Chao-Yuan Wu, Yunzhu Li]
year: 2026
venue: CoRL 2026 (late-breaking results)
arxiv:
website: https://agentic-real2sim2real.github.io/
code:
categories: [agentic-robotics, code-as-representation, simulation-real2sim]
keywords: [coding agent, harness, real-to-sim, sim-to-real, MuJoCo, domain randomization, data generation, imitation learning, zero-shot transfer, deformable object manipulation]
tldr: "A harness with two skills lets a coding agent (GPT-6 Astra, low effort) turn one real demo per task into a MuJoCo scene, a scripted expert, randomized demos and an ACT policy, all in sim. Zero-shot real success on 5 tasks (25 trials each): mug 88%, cups 80%, cable 76%, tape 72%, whiteboard 52%. The agent was good at scene building and weak at data and training choices."
status: to-read
tier: B
tier_why: "Same pipeline with one demo per task; the useful part is where agents fail"
idea: agentic-real2sim
added: 2026-12-09
reviewed:
cover: figs/fig1-teaser.webp
related:
  - id: cleo
    note: Same "agent builds the sim, trains the policy, then leaves the loop" thesis; Cléo distills into π0.5 with DAgger rounds, this paper trains ACT once from one demo per task
  - id: code-as-world
    note: Agent writes and verifies a MuJoCo world from video; here that step is only stage 1, followed by data generation and policy training
  - id: enpire
    note: Cited as automating parts of policy improvement on real robots; this paper keeps the whole loop in sim to avoid real failures
  - id: string
    note: Also a coding agent rehearsing one human demo in its own simulator, but STRING executes the rehearsed plan instead of training a visuomotor policy
  - id: robotwin-2
    note: LLM-written task programs plus domain randomization for data generation; here the agent also builds the scene from a real demo and designs the randomization
  - id: aspire
    note: Cited as an agentic skill-discovery system; the policy here is a trained network, not an agent-written program
  - id: cap-x
    note: Cited as evidence that coding agents can control robots via code; this paper argues trained visuomotor policies are still needed for speed and reactivity
  - id: real2sim-eval
    note: Same first author and lab; real-to-sim used to evaluate real-trained policies instead of to train sim-only ones
  - id: worldlabs-r2s2r
    note: World Labs' R2S2R engine (same idea, zero real data, sim eval); this paper was partly done during the first author's World Labs internship and hands the R2S2R loop to a coding agent
---

## Summary

**Problem.** Coding agents can now build 3D scenes and call motion planners. Training the *visuomotor policies* underneath still needs an expert to make choices about demos, training, evaluation and diagnosis. Doing that loop on a real robot is also risky.

**Idea.** Use real-to-sim-to-real and give the agent the whole loop in simulation:

1. One human demo per task → the agent rebuilds the scene in MuJoCo.
2. In sim, the agent writes an expert, randomizes, generates data, trains and evaluates a policy.
3. The policy runs zero-shot on the real robot, with the agent out of the loop.

**Contribution.** A harness with two skills, `/run-real2sim` and `/run-sim2real`, plus a 5-task real-robot test. All five policies transfer zero-shot (52–88% over 25 trials each).

**Format.** A 2-page CoRL 2026 late-breaking-results extended abstract. Most detail (per-level sim results, failure modes, discussion) is only on the [project page](https://agentic-real2sim2real.github.io/). No arXiv version or code.

![From one demo to a deployed policy](figs/fig1-teaser.webp)
*Paper Fig. 1: single real demos (left), randomized sim scenes (middle), real rollouts of the trained policy (right)*

## Method

![Harness overview](figs/fig2-harness.webp)
*Paper Fig. 2: harness overview*

{{viz: viz/pipeline.html height=620 caption="The harness step by step, colored by who does each step (drawn by Claude; click a step)"}}

### Stage 1: Real-to-sim (`/run-real2sim`)

- **Input:** calibrated recordings of one real demo.
- **Output:** a MuJoCo scene, a replay of the demo in sim, and a sim-to-real gap report.
- **Acceptance test:** the sim must reproduce the *whole* task-completing trajectory, not just look right. That forces plausible mass, friction and compliance.
- The gap report lists what was measured and what stays uncertain. It feeds the randomization ranges.

The project page shows real/sim pairs for five object types:

| Scene | Object type | Sim clip on the page |
|---|---|---|
| Mug + stand | Rigid | runs the agent's task expert |
| Box with hinged lid + tape | Articulated | runs the agent's task expert |
| Three cups | Nested contact | replays the demo's recorded robot commands |
| Network cable + clip | Deformable | runs the agent's task expert |
| Whiteboard + eraser | Erasable ink (custom effect) | runs the agent's task expert; ink wipes off in sim |

{{video: https://agentic-real2sim2real.github.io/assets/r2s/whiteboard_sim.mp4 caption="Whiteboard scene in sim: the agent implemented erasable ink, which MuJoCo does not support (project page)"}}

### Stage 2: Sim-to-real (`/run-sim2real`)

1. **Task expert.** The agent writes a scripted expert that reacts to object state, then revises it from test rollouts until it holds up under perturbations.
2. **Domain randomization.** Layout, materials, lighting, cameras, mass/friction, controller dynamics and latency, action noise, external pushes, image effects.
3. **Scale up.** The expert collects randomized demos.
4. **Train + evaluate.** An ACT policy is trained and evaluated in closed loop at three randomization levels (nominal, mild, broad). The agent revises data or hyperparameters if needed.

**Policy setup.**

| | |
|---|---|
| Architecture | ACT |
| Training data | Simulated MuJoCo demos only |
| Observations | 4 RGB cameras + proprioception |
| Actions | 15-step chunks of end-effector pose + gripper, at 15 Hz |
| Agent | GPT-6 Astra, low reasoning effort |
| Humans | Record the demo, set up each real trial, start every run |

**What the randomization looks like.** The project page has a browser of training episodes with their sampled values. Ranges across those *showcased* episodes (picked to show extremes, so not the full design):

| Task | Episodes shown | Max object offset | Pushes | Mass scale | Friction scale | Camera shift (cam 1) |
|---|---|---|---|---|---|---|
| Tape in box | 61 | 30 mm | all 61 | ×0.90–1.09 | ×0.84–1.14 | 2.3–12 mm |
| Cup nesting | 66 | 64 mm | all 66 | ×0.87–1.16 | ×0.80–1.16 | 1.4–11.8 mm |
| Whiteboard | 56 | 0 | none | ×0.91–1.12 | ×0.87–1.08 | 2.2–11.7 mm |
| Cable | 51 | 0 | none | not set | ×0.81–1.17 | 1.1–11.1 mm |

*From `assets/dr/index.json` on the project page (read 2026-12-09). Mug has no browser entry.*

## Key Results

{{viz: viz/results.html height=520 caption="Sim (mild, broad) vs zero-shot real success per task, with 95% intervals on the real rate (redrawn by Claude from the project page results table)"}}

| Task | Sim nominal | Sim mild | Sim broad | **Real (zero-shot)** | Real failure modes |
|---|---|---|---|---|---|
| Mug hanging | 1/1 | 20/20 | 20/20 | **22/25 (88%)** | missed pickup, mug not released, protective stops |
| Tape in box | 1/1 | 9/20 | 15/20 | **18/25 (72%)** | tape inside, lid left open |
| Cup nesting | 1/1 | 19/20 | 18/20 | **20/25 (80%)** | incomplete nesting, toppled stacks |
| Whiteboard wiping | 1/1 | 15/20 | 11/20 | **13/25 (52%)** | missed grasps, failed release |
| Cable routing | 1/1 | 15/20 | 10/20 | **19/25 (76%)** | missed grasps, incorrect placement |

*Project page Results table; real rates also in paper §3. Real trials recorded October 16–27, 2026.*

{{video: https://agentic-real2sim2real.github.io/assets/deploy/cable_08.mp4 caption="Cable routing, real robot, trained only in sim (project page)"}}

{{video: https://agentic-real2sim2real.github.io/assets/eval/box_broad_977206.mp4 caption="Tape in box: the policy in closed-loop sim under broad randomization (project page)"}}

{{video: https://agentic-real2sim2real.github.io/assets/deploy/tape_03.mp4 caption="Tape in box: the same checkpoint on the real robot (project page)"}}

## What the agent was good and bad at

From the project page's Discussion. This is the most useful part of the work.

| Good at | Weak at |
|---|---|
| Code-based 3D modeling: zero-shot real-to-sim "with relatively little additional scaffolding" | Best practices for data generation and training |
| Scenes with hard physics, without template code | Choosing what to randomize (e.g. too little visual randomization) |
| Motion plans in few iterations | Hyperparameters (action chunk too short, learning rate too low) |
| | Robust grasp choice (e.g. grasping near an object's edge) |

**What helped:** default values in the harness, plus an explanation of *when and why* to override them.

**The open tradeoff:** more detailed instructions make behavior reliable but constrain the agent's exploration, and still leave gaps.

## Limitations (per the authors)

- No contact-rich, high-precision, dynamic or open-world tasks.
- Only one combination tested: ACT + GPT-6 Astra.
- No pretrained VLAs (e.g. π0.5) or world action models.
- No real-world feedback driving further real-to-sim-to-real rounds.

## Claude's Take

> [!claude] The finding is where agents fail, not that transfer works
> Zero-shot transfer from one demo is impressive, but the more useful result is the split: scene building and motion planning were easy for the agent, and ML-engineering judgment (randomization coverage, chunk length, learning rate) was not.
>
> That is the opposite of what I'd have guessed. It also explains the design: the harness encodes robotics know-how as defaults, not as tools.

> [!claude] Sim scores don't predict real scores here
> Sim mild/broad results don't rank tasks the way real results do. Cable routing is 50% in broad sim and 76% real. Tape is 45% under *mild* but 75% under *broad*, which is odd since broad should be harder.
>
> With 20 sim episodes a 95% interval is roughly ±20 points, so much of this may be noise. Either way, these sim levels work as a sanity check, not as a predictor of real success.
>
> [[real2sim-eval]] is the same lab's attempt to make sim *predictive*.

> [!claude] Read the 52–88% with the human role in mind
> A human records the demo, sets up every trial and starts every run. The real test distribution is whatever layouts that human chose, and the page does not give the range.
>
> In the showcased training episodes, whiteboard and cable have no object-position randomization, so real success on those tasks probably reflects near-demo layouts.
>
> This makes the transfer numbers hard to compare with [[cleo]] or other sim-to-real work.

> [!claude] Closest neighbor is Cléo
> [[cleo]] makes the same argument (agent as robot *developer*, fast policy at run time) with π0.5 and repeated sim/real DAgger rounds. This paper is a leaner single pass: one demo, ACT, no real-world loop.
>
> Neither paper reports agent cost (tokens, wall-clock, human prompting) per task, which is the number that decides whether this beats a human engineer.

> [!question] How many demos per task, and how was the real layout varied?
> The visible paper and page never state the number of generated demos per task.
>
> The PDF's text layer for Fig. 2 contains hidden labels from an apparently different figure version ("Mug 12,331", "Whiteboard 1,000", "Cable 256", "Cups 136", "Box 128").
>
> They don't appear in the rendered figure, so I can't confirm they are the final counts. The range of real initial layouts is also not given.

> [!question] Why is tape-in-box sim success lower under mild than broad randomization?
> 9/20 under mild vs 15/20 under broad. Possibly different checkpoints or randomization draws; the page doesn't explain.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **Real-to-sim-to-real background (cited):** Villasevil et al., *Reconciling Reality through Simulation* (RSS 2024); Dai et al., *Digital Cousins* (CoRL 2024)
- **Agentic autoresearch (cited):** SimEX (Hu et al., 2026, arXiv 2609.38982)
- **In the library:** [[cleo]], [[code-as-world]], [[enpire]], [[aspire]], [[cap-x]], [[string]], [[worldlabs-r2s2r]]

## TODO

- [ ] Browse the project page's randomization browser and real-rollout carousel to see how varied the real test layouts are
- [ ] Compare against [[cleo]] once either paper reports agent cost per task
