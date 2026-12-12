---
type: paper
title: "EmbodiVerse: Benchmarking General Physical Intelligence for Open-World Embodiments"
short: EmbodiVerse
authors: [Chengyang Li, Bai Xu, Chi Su, Anqi Li, Haowen Sun, Kui Wu, Li Lin, Yiming Shi, Jinshan Ren, Fengrui Tian, Chenhao Li, Maximilian Schmitz, Zhiyang Dou, Zhen Wu, Zihan Wang, Shuangyu Xie, Kaiyuan Chen, Yuxin Chen, Thomas Tian, Boris Ivanovic, Yi Ru Wang, Kolento Hou, Yuxuan Kuang, Xiangtong Yao, Yi Xie, Jiahui Lei, Wentao Zhu, Yizhou Wang, Mingsheng Long, Yueqi Duan, Mingyu Ding, Alois Knoll, Jan Peters, Danica Kragic, Aude Billard, Robert Katzschmann, Dhruv Shah, Wojciech Matusik, Marco Pavone, Abhishek Gupta, Dieter Fox, Masayoshi Tomizuka, Ken Goldberg, Jitendra Malik, Zhaoshuo Li, C. Karen Liu, Jiajun Wu, Jianfei Yang, Shuran Song, "Linxi \"Jim\" Fan", Ming-Yu Liu, Pieter Abbeel, Jialong Wu, Fangfu Liu, Jiangran Lyu]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2612.04362
website: https://embodiverse.github.io
code: https://github.com/MirroS-Lab/EmbodiVerse
categories: [datasets-benchmarks, agentic-robotics]
keywords: [benchmark, simulation benchmark, cross-embodiment, frontier VLM, robot-use agent, robustness evaluation, real-to-sim, Isaac Sim, API cost, robot safety]
tldr: "A simulation benchmark of 1,000 real-world tasks on 143 embodiments (cranes, harvesters, surgical robots, Mars rovers, soft robots, hands…) that frontier models drive zero-shot through an MCP interface, plus hidden faults (no URDF, corrupted sensors, broken actuators). The best model, GPT-6.2 Astra, solves 47.0% of EmbodiVerse-100; on the 12-task disruption subset GPT-6 Astra falls from 58.3% nominal to 34.5% (single faults) and 25.0% (paired faults)."
status: to-read
tier: B
tier_why: "1,000 tasks on 143 embodiments; the asset pipeline is the contribution"
idea: agent-benchmarks
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: unexpected-robot-policy
    note: Same question (a frontier model as the whole policy, zero-shot) on RoboDojo's 42 bimanual tasks; EmbodiVerse widens it to 143 non-standard embodiments and adds faults
  - id: galbot-astra-policies
    note: Cited by EmbodiVerse ([8]) as prior evidence that GPT-6 Astra can act as an embodied policy; Galbot also finds contact-rich control is the weak spot
  - id: astranomy
    note: NVIDIA SRL's GPT-6 Astra on RoboLab (74.8%); a tabletop-arm counterpart to EmbodiVerse's open-world evaluation
  - id: robolab
    note: Another Isaac Sim evaluation-only benchmark, but for DROID-style tabletop policies; EmbodiVerse targets agents on unusual bodies instead
  - id: robodojo
    note: Isaac Sim benchmark with an "Open" (no training data) dimension; fixed bimanual arms rather than open-world embodiments
  - id: cap-x
    note: Also benchmarks frontier models controlling robots via code; CaP-Bench fixes the robot and varies the API abstraction, EmbodiVerse fixes a low-level channel API and varies the body
  - id: agentic-robotics-behind-schedule
    note: Kevin Black's argument about frontier VLMs as robot controllers; EmbodiVerse is a large-scale data point on where that works and where it breaks
---

## Summary

**Problem.** Robot benchmarks test new objects, scenes and instructions, but almost always on the same few bodies: tabletop arms, mobile manipulators, humanoids. They also assume the robot works perfectly.

**Idea.** Test "general physical intelligence" the way it would be needed in the wild. Hand a foundation model an unfamiliar machine (a tower crane, a forestry harvester, a surgical robot), its control channels and sensors, and a plain-language job. Then also break the machine.

**What they built.**

| Aspect | Detail |
|---|---|
| Scale | 1,000 tasks, 143 embodiments |
| Domains | Engineering, transport, services, agriculture, science |
| Simulator | NVIDIA Newton physics + Isaac Sim rendering |
| Agent interface | MCP: task server (observe / act / model files) + Python sandbox |
| Fault testing | Model file (M), observation (O), execution (E) disruptions |
| Released | EmbodiVerse-100 subset, evaluation code, leaderboards |

**Headline.** No model clears half the tasks: GPT-6.2 Astra 47.0% on EmbodiVerse-100. Models understand bodies and tasks surprisingly well but fail at precise contact and fast balance.

![EmbodiVerse overview](figs/fig1-overview.webp)
*Paper Fig. 1: the 143 embodiments span factories, construction, ports, farms, labs, hospitals, homes and underwater sites.*

## Method

### Tasks and embodiments

Each task fixes an embodiment, a scene, objects, an initial state, and a plain-language instruction with a simulated time limit. The instruction states the goal and constraints, never a solution.

Examples from the paper:

- Tower crane: deliver cement upstairs, seat a precast wall panel.
- Forestry harvester: fell a standing tree.
- Surgical robot: apply a vascular clip.
- Mars rover: collect a soil sample, replace a coring bit.
- Container ship: berth at a quay.
- Soft robot: crawl through a pipe.

Some embodiments are multi-machine systems, such as a wheelchair with a mounted arm, or a drill-pipe rig where one machine holds and another tightens.

### Observations and actions

| | What the agent gets |
|---|---|
| Cameras | Onboard (some steerable), plus external views where realistic. Intrinsics withheld |
| Joint state | Positions and velocities of exposed joints |
| Force | Wrist force/torque, fingertip tactile arrays, or task loads (e.g. axial load on a bearing press) |
| Control channels | Generic ids with type, unit, range, function: position, velocity, switch, thrust |
| Model files | URDF + meshes (removed under M) |

An action sets channel targets and a number of control steps. Unspecified channels keep their targets, and a velocity target persists until set to zero.

### The agent loop

![Evaluation protocol](figs/fig5-protocol.webp)
*Paper Fig. 5: the agent (model + harness) sends channel targets via direct control, code, or a trained policy; the evaluator checks success after every control step.*

Three ways to control, usable together:

1. **Direct control**: pick targets from observations.
2. **Code control**: write controllers or planners in the sandbox.
3. **Policy control**: train and deploy a learned policy.

Each model runs in its vendor's own CLI harness (Codex CLI, Claude Code, Antigravity CLI, Grok Build). DeepSeek and GLM run in Claude Code. Web search is off.

**The simulation pauses while the model thinks.** Simulation time excludes inference, so a model is never punished for being slow.

### Embodiment disruptions

![Embodiment disruptions](figs/fig4-disruptions.webp)
*Paper Fig. 4: model-file access (URDF withheld), observation errors (masked/blurred cameras, biased or noisy readings) and execution errors (delays, locked joints, restricted ranges).*

| Dimension | Conditions per task | What changes |
|---|---|---|
| M | 1 | URDF and meshes withheld |
| O | 4 | 2 numerical (scale+bias or noise), 2 image (view removed or masked, blur) |
| E | 2 | Command delay; joint lock or motion-range limit |
| Combined | 3 | M+O, M+E, O+E |

Fault type and strength are hidden and fixed per episode. Every disrupted variant is checked to still be solvable.

{{viz: viz/disruptions.html height=580 caption="Embodiment disruptions: the three fault dimensions, success per condition (Paper Table 6), and adaptation cases (click and hover)"}}

### Construction

An agentic pipeline with human review at key stages:

1. **Assets.** Official URDF/USD/MJCF if available, else CAD or visual meshes, else reconstruction from images. Missing joints, collisions, masses and actuators are added.
2. **Scenes.** Rigid bodies via Newton's MuJoCo solver; liquids, cloth, granular media and plants via XPBD, VBD and MPM; buoyancy and drag for underwater; lunar, Martian and zero gravity.
3. **Validation.** An engineered controller must solve each task within actuator limits. Humans then review instruction, success criteria and camera views.

## Key Results

### Evaluation sets

| Set | Tasks | Models | Condition |
|---|---|---|---|
| EmbodiVerse-100 | 100 (one per embodiment) | 10 | Nominal |
| EmbodiVerse-500 | 500 (contains the 100) | 4 | Nominal |
| EmbodiVerse-Disruptions | 12 × 10 conditions | 4 | Single and combined faults |

{{viz: viz/results.html height=600 caption="Nominal results: EmbodiVerse-100 leaderboard, success vs API cost, EmbodiVerse-500 with tool-call mix, and failure analysis (Paper Figs. 6, 8, 11, 16–18)"}}

### Nominal results

| Model | E-100 success | E-100 $/episode | E-500 success |
|---|---|---|---|
| GPT-6.2 Astra | **47.0%** | 16.46 | – |
| GPT-6.2 Sol | 40.0% | 9.82 | – |
| Gemini 4 Neon | 36.0% | 34.91 | – |
| Claude Fable 5.2 | 34.0% | 37.44 | – |
| GPT-6 Astra | 32.0% | 49.10 | 29.2% |
| Claude Opus 5.5 | 29.0% | 25.05 | 28.6% |
| Gemini 4 Carbon | 20.0% | 24.74 | – |
| DeepSeek-V4.1-Flash | 5.0% | 6.79 | 6.8% |
| GLM-5.3-Flash | 5.0% | 5.73 | 4.0% |
| Grok 4.7 | 3.0% | 57.17 | – |

- GPT-6.2 Sol is the value pick: 40.0% at $9.82. Astra adds 7.0 points for $6.64 more.
- On EmbodiVerse-500, GPT-6 Astra and Opus are tied, but Astra costs $51.62 vs $22.04 per episode.

### Under disruptions

| | GPT-6 Astra | Claude Opus 5.5 |
|---|---|---|
| Nominal (same 12 tasks) | 58.3% | 50.0% |
| Single-dimension | 34.5% | 35.7% |
| Combined | 25.0% | 25.0% |
| Hardest pair (M+E) | 16.7% | 16.7% |

Without a URDF, identifying the body costs time: mean simulation time rises 217.4 → 241.8 s for Astra (+11.2%) and 139.9 → 180.7 s for Opus (+29.1%).

### What models can do

- **Probe unfamiliar bodies.** On ArrayBot (a pin array), the agent tests single channels before moving groups of pins.
- **Fuse senses.** In bearing press-fitting the camera shows nothing; the agent reads an axial load of 226 N and a stalled ram, decides the bearing is seated, and retracts.
- **Reason about hidden state.** A forestry harvester has no "cut done" sensor; the agent test-lifts and sees load rise from 2.22 to 2.55 kN before moving the trunk.
- **Use odd hands.** It assigns separate fingers to barrel and plunger of a syringe, and runs a tendon-driven five-finger hand as a two-finger gripper.
- **Drive soft robots and recover quadrupeds** from falls.

### Two behavior styles

| | Feedback-driven (GPT-6 Astra) | Plan-then-execute (Claude Opus 5.5) |
|---|---|---|
| Style | Many short observe→act cycles | Compute a trajectory in code, run it long |
| Run-code share (E-500) | 8.5% of calls | 22.2% of calls |
| Bulb screwing | 145 calls, 22.7 min, human-like fingers | 279 calls, 102.2 min, hand collapses to a two-finger hook |
| Box pushing | 269 calls, 151.9 min, many corrections | 97 calls, 46.6 min, one clean pass |

Neither wins overall. Contact-rich dexterity favors frequent feedback; long-horizon transport favors planning.

## What breaks: Execution bottlenecks

![Failure cases](figs/fig15-failures.webp)
*Paper Fig. 15: failure cases grouped as force, spatial, dynamics and morphology errors.*

Every skill category fails in at least 72% of scored episodes (deformable worst at 91.79%). Failure causes:

| Cause | Share of failures | Example |
|---|---|---|
| Force | 31.7% | Massage force error beyond 35 N; knife slips while cutting a banana |
| Spatial | 27.7% | Wheelchair arm stops short of the elevator button and "sees" success |
| Dynamics | 17.4% | Excavator pushes a brick stack too fast and scatters it |
| Morphology | 12.2% | Astrobee drifts −1.64 cm/s instead of rising +5.0 cm/s (wrong frame) |
| Other | 11.0% | – |

**Fast balance is out of reach.** Aerial vehicles and humanoids crash or fall because they need high-frequency corrections the agent loop can't provide.

**VLAs and WAMs don't transfer.** Two public WAMs (Dream-1, Poke-Aurora) were tried qualitatively (App. C.2):

- Poke-Aurora solved a simplified banana pick-and-place in 2 of 5 trials.
- Both failed every full multi-step tabletop task, across prompts and camera setups.
- With custom IK adapters, Poke-Aurora made no progress on a wheelchair arm or a clamshell grab.

## Limitations (per the authors)

- **Synchronous inference.** The simulator waits for the model, so real-time latency is not tested.
- **Real-to-sim fidelity.** Some complex interactions use heuristic approximations that deviate from real physics.
- **No sim-to-real.** Everything is in simulation; real-platform validation is planned with partners.

## Claude's Take

> [!claude] The paused clock flatters the models
> The simulation waits for every action, and simulation time excludes inference. The helicopter and humanoid failures happen even with unlimited thinking time between steps.
>
> Wall-clock time is large: one bulb-screwing episode took 22.7 min (Astra) and 102.2 min (Opus). Read the 47% as an upper bound on "understands the machine", not as deployable control.

> [!claude] The disruption numbers sit on a small, easier subset
> The 12 disruption tasks have a nominal score of 58.3% (Astra), vs 29.2% on EmbodiVerse-500. So "34.5% under faults" is not comparable to the 500-task numbers.
>
> Granularity is coarse: 12 × 1 rows move in 8.3-point steps (one task). Opus beating Astra on E (37.5 vs 29.2) is 9 vs 7 episodes out of 24, within noise.

> [!claude] Rankings are model + harness + effort
> Each vendor runs in its own CLI (Codex, Claude Code, Antigravity, Grok Build) at different reasoning efforts. Each task appears to be run once, with no confidence intervals on success.
>
> The Astra-vs-Opus style contrast (feedback vs planning) may be as much a harness default as a model trait.

> [!claude] The real contribution is the asset pipeline
> 143 articulated, actuated, physically checked machines (cranes, harvesters, ships, rovers) with multi-physics tasks is the hard, reusable part. The authors suggest using it for RL training and harness comparisons too.
>
> Some exotic assets are reconstructed from images, so their quality is the main thing to check before trusting per-task results.

> [!claude] The VLA/WAM comparison is not a measurement
> "VLAs haven't shown zero-shot cross-embodiment" rests on a handful of qualitative trials with two WAMs whose action spaces don't fit most embodiments.
>
> For a crane with thrust channels it is true by construction. It says little about how a VLA would do with even small adaptation.

> [!question] How was failure attribution done?
> Figs. 16–17 give failure rates per skill and causes of failure. The paper does not say which models or set they cover, or whether causes were labeled by humans or a model.

> [!question] Tool-call shares and scene count
> The E-500 tool-call mix (e.g. GPT-6 Astra "Read file" 42.0%) is read from small labels in Fig. 8; only the Run-code shares are confirmed in the text.
>
> The website lists 355 application scenes; the paper gives no scene count.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- Embodied First Exam (arXiv 2611.12177): cited as the source of the three control modes; also broadens robot coverage.
- How Claude performs on robotics tasks (Anthropic, 2026-07): cited as prior evidence of frontier models acting physically.
- Towards the Harness of Embodied Agents (arXiv 2608.11246).

## TODO

- [ ] Try the EmbodiVerse-100 client and look at one exotic task (e.g. crane or harvester) to judge asset quality
- [ ] Check the online leaderboards for entries beyond the paper's ten models
