---
type: blog
title: "Building Worlds That Train Robots: Real-to-sim-to-real (R2S2R) as a scalable engine for training and evaluating robot policies"
short: World Labs R2S2R
authors: []
source: World Labs blog
url: https://www.worldlabs.ai/blog/real-to-sim-to-real
date: 2026-07-28
categories: [world-action-model, datasets-benchmarks, simulation-real2sim]
keywords: [real-to-sim, sim-to-real, world model, policy evaluation, domain randomization, deformable object manipulation, bimanual manipulation, cross-embodiment, sim-and-real evaluation]
tldr: World Labs' R2S2R engine (from SceniX) reconstructs one real task as an aligned simulation, varies it, and trains policies with zero real-world data; five ran one hour without intervention. On ALOHA cube handover, sim evaluation (2,000 trials per checkpoint) preserves the real (100-trial) ranking of π0.5 and GR00T N1.6 checkpoints.
status: to-read
tier: B
tier_why: "Industry version (World Labs) with zero real data on one task"
idea: agentic-real2sim
added: 2026-12-09
reviewed:
cover: https://wlt-ai-cdn.art/videos/2026-robotics-blog/diagram-1.2.jpg
related:
  - id: worldlabs-atlas
    note: World Labs' generative world model; the post says its world models will become "increasingly aligned" with what robots need, but does not say R2S2R uses Atlas
  - id: ctrl-world
    note: Same evaluation claim (sim success tracks real success and ranks policies) with a learned video world model instead of a reconstructed physics simulation
  - id: code-as-world
    note: Another real-to-sim route; recovers a scene as executable MuJoCo code with an agent, where R2S2R uses a proprietary generative system
  - id: cleo
    note: Also rebuilds the real scene in simulation and trains a π0.5 policy there, but keeps real DAgger rounds; R2S2R claims zero real training data
  - id: real2sim-eval
    note: Same team (partly done at SceniX); Gaussian-splatting + spring-mass sim with quantified sim–real correlation, the closest published look at what the engine may contain
  - id: agentic-real2sim2real
    note: Kaifeng Zhang's World Labs internship work; a coding agent builds the sim from one demo and trains a zero-shot policy
  - id: interactive-world-sim
    note: Yunzhu Li's lab; learned per-task world model used for policy training and evaluation
  - id: 3d-world-simulator
    note: Yunzhu Li's lab; multimodal 3D world model (vision + touch) with sim–real policy correlation

---

## Summary

A World Labs post published one week after **SceniX** (a robotics and simulation company) joined World Labs on July 21, 2026.

The claim in one line: turn **one real task** into an aligned, controllable simulation, then use it to

1. **train** policies with zero real-world training data, and
2. **evaluate** policies so that sim predicts which ones will work on hardware.

**What kind of source this is.** A results showcase with videos and one evaluation chart. There is no paper, no method description beyond "a novel, generative world modeling system", and no byline.

**Podcast.** A companion podcast has Fei-Fei Li ([[fei-fei-li]]) and Yunzhu Li ([[yunzhu-li]]) with Martin Casado (a16z) on the SceniX acquisition ([video](https://www.youtube.com/watch?v=-tabaM5l3s0)).

{{video: https://wlt-ai-cdn.art/videos/2026-robotics-blog/final-hero-video3.mp4 caption="Blog hero video"}}

## Key Points

### 1. The loop

{{viz: viz/r2s2r-loop.html height=470 caption="The R2S2R loop as the post describes it: click a stage for what the post says (schematic, not data)"}}

**Real-to-Sim** builds the world. **Sim-to-Real** uses it twice: to train and to evaluate. The post's "key result" is that the two halves close into one loop.

![One real task, thousands of variations](https://wlt-ai-cdn.art/videos/2026-robotics-blog/diagram-1.2.jpg)

*Blog figure: a real Flexiv task, its aligned world, and the six variation axes (appearance, object config, clutter, physics, robot state, camera).*

### 2. Real-to-Sim: validated by open-loop replay

**How alignment is checked.** The same action sequence is replayed open loop in sim and on the robot. Observations, object motion and outcomes are compared side by side.

**Why it is hard.** Shape, weight and friction are uncertain, cameras and robots drift from spec, and cables and packaging deform. The system "combines different representations and modeling techniques according to what matters for each task".

Paired-video demos:

| Task | Robot | Object type |
|---|---|---|
| Bimanual box packing | ALOHA | Articulated |
| Cable sliding, routing, plugging | YAM | Deformable |
| Elastic cable insertion | ALOHA | Deformable |
| Power-cord routing around a fridge | RB-Y1 | Deformable |
| Cube handover | ALOHA | Rigid |

{{video: https://wlt-ai-cdn.art/videos/2026-robotics-blog/circle-final.mp4 caption="Blog: elastic cable insertion with ALOHA, sim and real executing the same open-loop actions"}}

### 3. Training: zero real data, one hour without intervention

Policies are trained **entirely in simulation** and transferred directly. Five of them are shown running on real robots:

| Task | Robot | Real-world run |
|---|---|---|
| Power-cord routing | RB-Y1 | 1 hour, no intervention |
| Cable slide/route/plug/unplug | YAM | 1 hour, no intervention |
| Test-tube transfer | Flexiv | 1 hour, no intervention |
| Marker singulation from clutter | xArm | 1 hour, no intervention |
| Pencil singulation from clutter | xArm | 1 hour, no intervention |

A sixth, ALOHA bimanual box packing, is shown with and without lighting perturbation.

Two framing claims:

- **Embodiment-agnostic.** One reconstructed task can serve many policies and robots, "turning each world into reusable infrastructure".
- **Primary, not supplementary.** The post argues aligned sim can be the main source of training experience, not just a supplement to hardware data.

{{video: https://wlt-ai-cdn.art/videos/2026-robotics-blog/powercord-rby1-30x.mp4 caption="Blog: sim-trained power-cord policy on RB-Y1 (30× per filename)"}}

### 4. Evaluation: sim ranks checkpoints like reality

**Setup.** ALOHA bimanual cube handover. Closed-loop rollouts in both worlds.

| | Simulation | Real |
|---|---|---|
| Trials per checkpoint | 2,000 | 100 |
| In-distribution (ID) positions | 1,000 | 50 |
| Held-out (OOD) positions | 1,000 | 50 |
| Policies | π0.5, GR00T N1.6 | Same |

**The criterion.** Sim "need not match real-world success rates exactly". It must support the same decisions: where policies fail, which is better, and whether training gains carry over.

**The claims**, shown in one figure:

- Sim vs real success rates of all checkpoints lie close to the diagonal.
- Per-checkpoint curves track real improvements and plateaus over post-training iterations.
- Success/failure maps over cube position look similar in sim and real.
- Matched near-failures (edge grasps that still succeed) and matched failures appear in both worlds.

![Simulation predicts real-world policy performance](https://wlt-ai-cdn.art/videos/2026-robotics-blog/diagram-2.png)

*Blog figure: sim vs real success per checkpoint (left), training curves for π0.5 and GR00T N1.6 (middle), success maps over cube X/Y (right).*

{{video: https://wlt-ai-cdn.art/videos/2026-robotics-blog/success.mp4 caption="Blog: matched near-boundary success in sim and reality (edge grasp that still completes)"}}

## Claude's Take

> [!claude] The evaluation result is the substantive one
> It is the only part with a protocol: named policies, trial counts, ID/OOD split, a sim-vs-real scatter. The training section is demo videos plus "one hour without intervention", with no success rate, no cycle count and no policy architecture.

> [!claude] One task carries the whole evaluation claim
> Cube handover is the simplest (rigid) task in the post. The deformable tasks that motivate the engine (cables, power cord) only get open-loop replays and training demos, not a sim-vs-real evaluation.

> [!claude] The real side is noisy at 50 trials per split
> At 50 trials, a success rate near 50% has a binomial standard error of about ±7 points (my calculation, not the post's). The chart draws uncertainty ellipses, so ranking closely spaced checkpoints is less certain than the diagonal suggests.

> [!claude] "Closing the loop" is still a plan
> Real outcomes improving the world model is stated in the closing section but not shown. What is shown is real → sim (reconstruction) and sim → real (transfer, ranking), each once.

> [!question] What is the engine, and does it use Atlas?
> The post names only "a novel, generative world modeling system" mixing representations per task. Whether it builds on [[worldlabs-atlas]], Gaussian splatting or particle-based dynamics is not stated. The SceniX team's own papers may answer this.

> [!question] What policies were trained in simulation?
> The training demos give no architecture or training recipe, and no count of how many demos or sim episodes were used. Only the evaluation section names π0.5 and GR00T N1.6.

## Discussion Log

- **2026-12-09**: Initial write-up from the fetched post.

## My Notes

## TODO

- [ ] Watch the a16z podcast with Fei-Fei Li and Yunzhu Li for method details on the R2S2R engine
- [ ] Find SceniX's underlying papers and link them here
