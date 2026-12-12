---
type: paper
title: "SOLVE: Sparse, Ordered Keyposes Make LLM Agents Versatile and Efficient Robot Manipulators"
short: SOLVE
authors: [Xiang Li, Hongyu Zhou, Ya-Li Li, Tao Li, Rui Zhang, Junjie Lai, Weihua Zhang, Shengjin Wang]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.34750
website: https://serenos.github.io/solve-website/
code:
categories: [agentic-robotics]
keywords: [robot-use agent, frontier VLM, end-effector control, action representation, keypose, 3D perception, self-improvement, RoboDojo, RoboLab, API cost]
tldr: A training-free agent in which a frontier LLM writes up to five absolute 6-DoF end-effector keyposes per call, grounded by a few queried pixels (epipolar triangulation, Depth Anything 3 or stereo), a motion planner joins them with straight lines, and the agent looks before writing the next batch; frozen rules merged from its own rollouts add the last few points. With GPT-6 Astra it gets 74.5% on the official RoboDojo evaluation (best entry 56.4%) and 84.5% on RoboLab (best entry 57.1%), and 75/85 zero-shot episodes on a real UR12e, at $1.7 per episode vs $21.1 for a step-wise Astra agent.
status: to-read
tier: A
tier_why: "A distinct action granularity (sparse 6-DoF keyposes + planner) that is cleanly isolated; worth borrowing as an interface"
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: unexpected-robot-policy
    note: The step-wise "GPT-6 Astra (RoboProbe)" baseline (22.5% RoboDojo) that SOLVE's ablation starts from; same model, keyposes + queries + notes take it to 68.3%
  - id: galbot-astra-policies
    note: Appears to be SOLVE's "GPT-6 Astra Direct" reference (Su, …, He Wang); its 50 public RoboDojo episodes (Direct 26%) are the subset behind the $21.1 vs $1.7 cost comparison and SOLVE's controlled ablations
  - id: astranomy
    note: Cited as an Astra direct policy that sends several absolute poses per call, each executed for a single control step; Astranomy's 74.8% on RoboLab vs SOLVE's 84.5% (different protocols)
  - id: robodojo
    note: Main benchmark; SOLVE + experience (GPT-6 Astra) 74.5% SR on the official hidden-seed evaluation
  - id: robolab
    note: Second benchmark; 84.5% on all 120 tasks with no guides, 27.4 points above the best entry it lists (SenseNova-RoboRSI)
  - id: robotwin-2
    note: Third benchmark (supplementary); 94.6 / 95.0% Easy / Hard from one demo per task, the only method not to lose under randomization
  - id: fewer-tokens
    note: PyRUA-Lean (50.4% leaderboard entry) is the strongest coding agent SOLVE beats on RoboDojo by 24.1 points; both attack the cost of one-call-per-step agents, PyRUA-Lean by code cells, SOLVE by keypose batches
  - id: hexashell
    note: RoboDojo leaderboard entry at 46.9% in SOLVE's Table 1, although the HexaShell paper reports 69.9% from its own evaluation
  - id: embodied-turing-machines
    note: Another RoboDojo result near 70% (COAP 70.24%) that is not in SOLVE's leaderboard table; COAP writes all decisions offline as code, SOLVE decides online with a frontier model every few keyposes
  - id: code-as-policies
    note: The "program written once, little feedback" end of the spectrum SOLVE positions against
  - id: voxposer
    note: Training-free VLM baseline family SOLVE contrasts with; VoxPoser's model produces value maps once and an optimizer makes motion, SOLVE's model writes end-effector keyposes at every call
  - id: vpp2
    note: Best WAM entry on SOLVE's RoboDojo table (32.3%)
  - id: harness-vla
    note: Cited as a harness that steers a frozen VLA as a tool; SOLVE uses no learned policy at all
---

## Summary

### The question

Frontier LLM agents can already drive robots, but they sit at two extremes:

- **Step-wise agents** issue one small motion per model call: seconds of latency and dollars per step, and errors compound.
- **Code-as-policy agents** write a program over a primitive library: uncovered tasks need new primitives, and feedback arrives only when the program returns.

SOLVE (Tsinghua and NVIDIA) asks what **action granularity** an agent policy should use.

### The observation

Teleoperated demonstrations are geometrically sparse. Compressed into straight-line end-effector keyposes at 2 cm / 10°:

| Data | Recorded actions per grasp/release | Keyposes | Travel on segments ≥ 5 cm |
|---|---|---|---|
| RoboDojo demos (25 Hz) | 56 | 4.9 (11× fewer) | 92.7% |
| DROID, 57,534 episodes (15 Hz) | 96 | 6.0 (16× fewer) | 91.3% |

A DROID episode shrinks to a median of 13 keyposes, about one per second.

### The answer

Let the LLM write a few **absolute keyposes per call**, ground them with a few **measured 3D points**, and let a motion planner do the dense part. No training, no primitive library.

| Benchmark | SOLVE | Best other entry |
|---|---|---|
| RoboDojo-Sim (official, GPT-6 Astra) | **74.5%** | 56.4% (GO-3 Nano Preview) |
| RoboLab-120 (no guides) | **84.5%** | 57.1% (SenseNova-RoboRSI) |
| RoboTwin 2.0 Hard (GPT-6.1 Sol) | **95.0%** | 84.8% (Awomo-0.6) |
| Real UR12e, 16 zero-shot tasks | **75/85 (88%)** | — |

![SOLVE overview](figs/fig1-overview.webp)
*Paper Fig. 1: (a) four ways to drive a robot through one primitive, (b) a teleoperation compressed to 6 keyposes, (c) SOLVE writing similar keyposes, (d) success and cost against the best entries*

## Method

{{viz: viz/pipeline.html height=700 caption="The SOLVE loop (clickable), how sparse demonstrations are, and step-wise vs keypose cost (drawn by Claude from the paper)"}}

### Tools: exactly one per model call

| Tool | What it does |
|---|---|
| `move_eef` | Up to 5 ordered absolute keyposes (arm, position, orientation, gripper), run by the executor |
| `query_points` | ≤32 pixels in any camera → world points, each tagged triangulated / monocular / stereo |
| `wait` | Hold the arms (e.g. for a person's Gomoku move) and return keyframes |
| `give_up` | End the episode with a reason and a hindsight note |
| `update_experience` | Offline only: edit the task's notes after a rollout |

### Keyposes: three design choices

- **Absolute targets**, so a long move is one keypose and the agent never plans waypoints.
- **Arrive, then actuate**: "go there and grasp" is a single keypose.
- **Agent-set speed**: a ramp of 0–12 steps per keypose (long to carry liquid, short to strike).

The executor splits each move into ≤5 cm / ≤20° segments solved by cuRobo. An unreachable segment stops the sequence and the feedback names the keypose.

### Sparse metric queries

Each keypose is an absolute commitment, so it must be metrically right. The agent asks only for the pixels it needs (a rim, a hole centre):

| Source | Where | Notes |
|---|---|---|
| Epipolar matching | Sim and real | Plane-induced patch warp + weighted NCC along the query ray, using other cameras and the last 6 wrist frames |
| Depth Anything 3 | Sim fallback | Rescaled per view by the known table plane; ~1 cm accurate, smooths edges |
| FoundationStereo | Real robot | Wrist camera's IR stereo pair |
| Table plane | Last resort | Ray ∩ table |

The source tag lets the agent decide whether to re-measure from a closer wrist view.

![SOLVE method](figs/fig2-method.webp)
*Paper Fig. 2: query points, the LLM agent, sparse keyposes and the executor, and offline self-evolution*

### Self-evolution: merge, then freeze

On layouts disjoint from evaluation:

1. Run 5 rollouts per task, writing notes after each (≤10 notes, ≤110 words).
2. Repeat 3 times independently.
3. One LLM call merges the 3 note sets into **≤5 rules** ("When situation: action"), each backed by ≥2 rollouts, with a bounded step cost and no coordinates.
4. A final call distils **8 general rules** that recur in ≥5 tasks.
5. Freeze. At test time the agent reads task rules + general rules.

RoboDojo also gets a **task guide**: the LLM's text summary of one demo, with every statement tagged GENERAL or DEMO LAYOUT. RoboLab and the real robot get none.

## Key Results

{{viz: viz/results.html height=720 caption="RoboDojo per dimension, ablation ladder, RoboLab tiers, RoboTwin Easy→Hard, keyposes per call, evolving notes, 3D-query accuracy and the real-robot tasks (redrawn by Claude; hoverable, with table views)"}}

### RoboDojo-Sim (Table 1, success rate %)

| Method | Type | Std Gen | Rand Gen | Prec | LH | Mem | Open | Avg |
|---|---|---|---|---|---|---|---|---|
| WALL-OSS-1.0-lite | VLA | 45.4 | 30.4 | 29.1 | 32.2 | 56.0 | 19.6 | 35.0 |
| VPP2 | WAM | 46.4 | 12.6 | 35.2 | 37.0 | 55.6 | 4.1 | 32.3 |
| GPT-6 Astra (RoboProbe) | Agent | 32.7 | 28.3 | 4.0 | 8.2 | 38.7 | 31.0 | 22.5 |
| PyRUA-Lean | Agent | 45.3 | 41.0 | 38.2 | 43.8 | 68.3 | 58.2 | 50.4 |
| GO-3 Nano Preview | Agent+WAM | 43.0 | 24.3 | 76.0 | 53.5 | 63.7 | 55.2 | 56.4 |
| SOLVE (Sol) | Agent | 56.7 | 50.0 | 60.0 | 40.0 | 96.7 | 57.5 | 61.5 |
| SOLVE + exp. (Sol) | Agent | 59.2 | 55.9 | 72.5 | 46.2 | 91.2 | 72.5 | 68.0 |
| **SOLVE + exp. (Astra)** | Agent | **61.7** | **64.4** | **81.5** | **61.0** | 94.3 | **72.8** | **74.5** |

- The Astra row is the official evaluation (hidden seed 3, 2,100 episodes). Sol rows are the authors' own runs (2 seeds × 5 episodes per task).
- RoboProbe drives the **same model** step by step to 22.5%: the 52-point gap is the interface.
- Open (no demos): 72.8% vs ≤22.9% for any VLA or WAM.

### Ablation ladder (Table 5, GPT-6.1 Sol)

| Variant | Avg SR | Calls / episode | Biggest gain |
|---|---|---|---|
| GPT-6 Astra (RoboProbe) | 22.9 | 154.6 | — |
| + Sparse keyposes | 49.5 | 31.9 | Memory 38.7 → 92.5, LH 8.2 → 37.5 |
| + Query points | 62.2 | 35.2 | Precision 32.5 → 60.0 |
| + Merged notes (SOLVE) | 68.3 | 34.1 | Open +15.0, Precision +12.5 |

### RoboLab-120 (Table 3)

| Method | Simple | Moderate | Complex | All |
|---|---|---|---|---|
| Lakeside (LWM) | 57.6 | 44.1 | 42.4 | 51.0 |
| SenseNova-RoboRSI (Astra as policy) | 59.4 | 56.2 | 50.6 | 57.1 |
| SOLVE, first rollout | 81.6 | 79.0 | 75.3 | 79.8 |
| **SOLVE + experience** | **85.0** | **84.6** | **82.4** | **84.5** |

SOLVE loses only 2.6 points from simple to complex; the others lose 8.8–20.9.

### Real robot (Table 4)

| Family | Tasks | Success | Calls | Keyposes | Min |
|---|---|---|---|---|---|
| Long-Horizon | 3 | 15/15 | 20.3 | 18.3 | 4.8 |
| Precision | 2 | 7/10 | 19.3 | 14.3 | 5.1 |
| Memory | 1 | 5/5 | 15.0 | 12.0 | 3.8 |
| Open (drawing, building) | 5 | 22/25 | 24.0 | 119.6 | 7.9 |
| In-context (rebuild after one demo) | 2 | 10/10 | 25.0 | 40.0 | 8.7 |
| Gomoku vs. human | 2 | 10/10 | 27.0 | 74.5 | 10.1 |
| Shirt folding | 1 | 6/10 | 17.0 | 26.0 | 3.5 |
| **All** | **16** | **75/85** | 21.9 | 57.3 | 6.6 |

- No demos, guides, notes or task-specific code; the prompt was frozen before any real run.
- Peg-in-hole with 1 mm clearance: 2/5. Gomoku: 10/10 against a person.
- A model call takes a median 11.7 s, executing its keyposes 6.1 s: inference sets the pace.

![Three settings](figs/fig4-settings.webp)
*Paper Fig. 4: RoboDojo-Sim (dual ARX-X5), RoboLab-120 (Franka) and the real UR12e with the same agent, tools and executor*

{{video: https://serenos.github.io/solve-website/assets/video/cam_gomoku_full.mp4 caption="Project page: a full Gomoku game against a person (98 keyposes, 12.4 min; time-lapse)"}}

{{video: https://serenos.github.io/solve-website/assets/video/cam_insert.mp4 caption="Project page: peg-in-hole with 1 mm clearance (12 keyposes)"}}

## What matters

### The interface, not the model

Same GPT-6 Astra, 50 public RoboDojo episodes:

| | Step-wise (Astra Direct) | SOLVE (Astra) |
|---|---|---|
| Success | 26% | **74%** |
| Model calls / episode | 154 | **36** |

### More keyposes per call saves calls, not success (Fig. 6)

| Cap per call | 1 | 3 | 5 |
|---|---|---|---|
| Success | 69.8% | 67.8% | 68.2% |
| Calls / episode | 56.6 | 36.2 | 33.7 |

Even with 5 allowed, 89% of calls send 1–3 keyposes: the agent splits primitives to look in between.

### The agent's keypose count matches the demos (Fig. 5)

Over 34 RoboDojo tasks, keyposes SOLVE writes per episode vs keyposes a demo needs: medians 39.5 vs 40.3, Spearman 0.90 (0.69 partial, holding grasps/releases fixed).

### 3D queries: millimetres where it answers (Table 7)

| Method | Coverage | Median error | ≤ 1 cm |
|---|---|---|---|
| Ray ∩ table plane | 100% | 51.6 mm | 10% |
| Object silhouettes | 97% | 20.0 mm | 36% |
| Epipolar + past wrists | 37% | 4.6 mm | 66% |
| **SOLVE chain** | **100%** | **5.4 mm** | **64%** |

On holes the gap is largest: 2.8 vs 36.4 mm (deposit coin). Online, success goes 55.5% → 59.8%, on par with simulator depth.

### Notes must be merged and frozen (Fig. 7)

- Raw notes add only ~3 points and vary by run; "verify more" advice burns the step budget.
- Notes left to evolve for 20 rounds peak at 69.0% then fall to 65.6%, with single rounds swinging 57.1–76.2%.
- Cause: once notes are full, the agent rewrites them around the latest episode.

### Controlled comparisons (Table 9, 49 public episodes, GPT-6.1 Sol)

| Config | Solved | Cost |
|---|---|---|
| Full SOLVE | 33/49 | $0.53 |
| − guide | 27/49 | $0.49 |
| − notes | 27/49 | $0.49 |
| − guide, − notes | 19/49 (p = 0.009) | $0.46 |
| Gemini 4 Argon (high) | 30/49 | — |

Guide and notes are partly interchangeable. Only differences of ~10 episodes are resolvable at this size.

### Failures are contact, not perception (Fig. 8)

On RoboDojo, grasp slips/empty grasps and placement/alignment errors cause over three quarters of failures for both models. None is attributed primarily to a wrong 3D measurement or to memory.

## Limitations (per the authors)

- Some real tasks need force or continuous feedback that keyposes cannot give.
- Each model call takes seconds, so SOLVE is confined to quasi-static scenes.
- Suggested next step: keyposes plus a learned low-level policy for contact-rich segments.
- The demo-compression analysis is geometric only; compressed trajectories were never replayed.
- RoboTwin uses 10 episodes per task (leaderboard: 100) and one demo as a guide, so it compares approaches, not policies trained on the same data.

## Claude's Take

> [!claude] The real contribution is an action granularity, and it is well isolated
> The ablation starts from the exact step-wise Astra baseline and adds one component at a time. Keyposes alone take it from 22.9% to 49.5% while cutting calls ~5×.
>
> The DROID compression is a neat, cheap argument for why this should work. The Spearman 0.90 between the agent's keypose counts and the demos' is the most convincing evidence that the agent picks a "natural" granularity on its own.

> [!claude] The 74.5% mixes protocols with other library numbers
> - Only the Astra row is the official hidden-seed evaluation; the Sol rows (61.5, 68.0) are the authors' 2-seed runs.
> - SOLVE's table lists [[hexashell]] at 46.9%, while HexaShell reports 69.9% from its own evaluation. [[embodied-turing-machines]] reports 70.24% and is not in the table.
> - So "leads the leaderboard" is true for official entries; it is not a ranking of all published RoboDojo agents.

> [!claude] "12× cheaper" compares different episode sets
> $1.7 is SOLVE's average over RoboDojo and RoboLab. $21.1 is the step-wise agent's cost on 50 RoboDojo episodes. The same-episode comparison that is clean is calls (154 → 36) and success (26% → 74%).
>
> Also, the notes cost something too: writing them takes 15 rollouts per task plus merge calls, and that is not in the per-episode price.

> [!claude] RoboDojo uses a demo, just not as training data
> RoboDojo runs read an LLM-written guide of one demonstration per task (except Open). The guide alone is worth ~8 episodes of 49 in Table 9. "Training-free" is accurate; "demonstration-free" is true only on RoboLab, Open and the real robot.

> [!claude] Where it should break
> Every failure analysis points at contact: slipping grasps, misaligned placement, a peg released before seating. With 11.7 s per call and no force sensing, dynamic or contact-rich tasks are out of reach. The authors say as much; the interesting follow-up is exactly their suggestion of keyposes for free space plus a learned contact policy.

> [!question] Which RoboLab entry is the leaderboard leader?
> The [[robolab]] note records an agentic LM leading the live leaderboard at 86.0% (2026-12-09). SOLVE reports 84.5% and lists 57.1% as the best entry. It is unclear whether the 86.0% entry is SOLVE under another name, a later submission, or a different system.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- Show-Harness (arXiv 2609.10522): a VLM agent using discrete motion units of a few centimetres, cited as the closest direct-policy alternative.
- ReKep and PIVOT: training-free keypoint/visual-prompting methods SOLVE contrasts with.
- SenseNova, "Has GPT-6-Astra achieved embodied intelligence?" (arXiv 2610.22471): the best RoboLab entry in SOLVE's table.

## TODO

- [ ] Check whether the RoboLab leaderboard's 86.0% agentic entry is SOLVE
- [ ] Compare SOLVE's keypose interface with HexaShell's and PyRUA-Lean's code cells on the same RoboDojo dimensions
