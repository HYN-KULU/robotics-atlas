---
type: blog
title: "Astranomy: An empirical study of GPT-6 Astra as a native robot policy"
short: Astranomy
authors: [Jenai Xuning Yang, Ashna Khetan, Shun Zhang]
source: NVIDIA Seattle Robotics Lab (CoRL 2026 LBR)
url: https://research.nvidia.com/labs/srl/projects/astranomy/
date: 2026-10-14
categories: [agentic-robotics]
keywords: [frontier VLM, robot-use agent, RoboLab, end-effector control, action representation, in-context learning, policy orchestration, real-time control, API cost, prompt engineering]
tldr: NVIDIA SRL runs GPT-6 Astra zero-shot on all 120 RoboLab tasks in three roles; a persistent Codex session reaches 74.8%, 23.8 points above the best leaderboard entry (Lakeside, 51.0%). Each decision takes 11–22 s and inference is ~97% of episode time.
status: to-read
tier: B
tier_why: "Same finding on RoboLab (74.8%); adds the latency/cost gap. Remember the number, skip the details"
idea: frontier-as-policy
added: 2026-12-09
reviewed:
cover: figs/three-views.webp
related:
  - id: unexpected-robot-policy
    note: Cited by the post as prior evidence that Astra can generate robot actions zero-shot (RoboDojo)
  - id: galbot-astra-policies
    note: Cited by the post for Astra on navigation and humanoid whole-body control
  - id: fast-rua
    note: Same benchmark (RoboLab-120, same leaderboard baselines). Fast-RUA's open 27B agent gets 50.8% at <1 s per decision; Astra gets 66.3–74.8% at 13–19 s. Different harnesses and seed counts
  - id: pear
    note: Same benchmark; PEAR's harness-free open RUA gets 37.3% on RoboLab-120, vs 66.3% for Astra's stateless Direct Policy
  - id: agentic-robotics-behind-schedule
    note: The essay's "real-time control" open problem, quantified; also shows how much of the capability sits in the prompt and harness
  - id: cleo
    note: Also measures Astra-as-controller cost (74.2 s inference per successful sim pickup) and argues for distilling instead; Astranomy's yogurt episode needs 232.6 s of inference for 5.2 s of motion
---

## Summary

A web-only technical report from NVIDIA's Seattle Robotics Lab, presented as a CoRL 2026 Late Breaking Result (arXiv "coming soon").

It asks whether a general-purpose model can act as a **native robot policy**: no robot fine-tuning, with the action interface, robot geometry and history supplied in the prompt at inference time.

### Setup

| | |
|---|---|
| Benchmark | **RoboLab-120** (pick-and-place) |
| Robot | DROID Franka arm, three 384×216 camera views, 15 Hz |
| Protocol | 5 seeds per task; simulation paused during inference |
| Model | GPT-6 Astra, medium reasoning effort |

### Three roles for Astra

| Role | How it works | RoboLab-120 |
|---|---|---|
| **Direct Policy** | Stateless API call; returns a chunk of 3–15 actions from the last three observations | 66.3% |
| **Agentic Policy** | Persistent Codex session with full history; one end-effector target per turn (held 1–5 steps); motion-error feedback; planning instruction; optional tools off | **74.8%** |
| **Orchestrated Policy** | Astra reviews 15-step proposals from Cosmos3-Nano-Policy (a DROID-finetuned WAM) and accepts, edits or overrides them | 66.5% |

All three beat every trained policy on the leaderboard:

- Best entry: Lakeside 51.0%
- Cosmos3-Nano-Policy 36.8%
- π0.5 28.0%

### The cost

- **18.56 s per Direct call.**
- Inference is 94.9–97.8% of estimated episode time.
- A successful Agentic episode uses ~30.9M tokens (**$36.40**).

![Three camera views given to Astra](figs/three-views.webp)
*Post, Fig. 13: the left-shoulder, right-shoulder and wrist views Astra sees (block-stacking demonstration frame)*

## Key Points

{{viz: viz/results.html height=780 caption="RoboLab-120 vs the library's open RUAs, the 30-task ablations, and latency/cost (redrawn by Claude from the post; hoverable, with table views)"}}

### The prompt is half the policy (Direct)

All numbers below are on the 30-task subset.

| Ablation | Setting | Success |
|---|---|---|
| Geometry in prompt | Base prompt | 19.3% |
| | + camera geometry only | 62.7% |
| | + gripper + camera | **72.7%** |
| Observation history | Current frame only | 49.3% |
| | Three recent frames | 72.7% |
| Action space | Absolute EEF poses | 72.7% |
| | Joint positions | 48.7% |
| | Joint-space B-splines | 37.3% |

- Longer or denser history adds nothing beyond three frames.
- Absolute actions beat delta or relative ones.
- Astra can emit B-spline control points natively, but they are not a good interface for it.

### History matters for the agent; scaffolding doesn't

Most knobs move Agentic success (default 86.0%) by only a few points:

| Change | Success |
|---|---|
| No geometry in prompt | 83.3% |
| Joint-position actions (vs EEF 86.0) | 84.0% |
| Vague instructions | 85.3% |
| Motion-error feedback removed (vs 85.9) | 85.2% |
| Optional tools on (19.7 tool calls per episode) | 88.0% |
| Planning instruction removed | **90.0%** (highest) |

What does matter is keeping its own text history. On a 23-task subset:

| History kept | Successes |
|---|---|
| Full history | 23/23 |
| Text history + current images | 20/23 |
| Image history only | 13/23 |

### Model and reasoning effort

Same Direct configuration:

| Model | Success |
|---|---|
| GPT-6 Astra | 72.7% |
| GPT-6 Sol | 33.3% |
| Claude Opus 5.5 | 25.3% |
| GPT-6 Luna | 2.0% |

- Astra at xhigh effort gives 74.5%.
- That costs 2.6× the latency (44.91 vs 17.06 s) and 2.2× the money.

### In-context learning works but doesn't help

- Input: a 36-frame (1 Hz) video of a successful rollout instead of language.
- Result: 87.9% vs 90.0% on 28 tasks.
- It needs 8.8% more control steps.

### Supervising a WAM (Orchestrated)

- Astra intervenes on 14.5% of simulation steps.
- 4,254 intervention blocks were classified by Qwen3.5-35B-A3B.
- 64.4% address grasping failures; 20.2% wrong targets or plans.
- Result 66.5%: no better than Astra alone (66.3%), at 9× the cost.

### Latency

| Configuration | Per call |
|---|---|
| Direct EEF | 18.56 s |
| Agentic | 13.37 s |
| Orchestrated | 11.50 s (Astra) + 2.74 s (Cosmos) |
| π0.5 (Black Forest Labs median, H200) | 46.96 ms |
| Cosmos 3 Nano (same source) | 713.76 ms |

One successful YogurtInBowl episode is 5.2 s of motion plus 232.6 s of inference across 12 calls.

### Failure modes

Converting an attempt into a completed grasp or placement:

- repeated re-adjustment around an object
- objects dropped in transport
- wrong receptacle
- unsuccessful recovery

{{video: https://research.nvidia.com/labs/srl/projects/astranomy/article/videos/YogurtInBowl/realtime-rollout.mp4 caption="Post, Fig. 23: a successful YogurtInBowl episode at 5× speed with the recorded inference pauses inserted"}}

### Comparability with the library

RoboLab-120 is shared with [[fast-rua]] (50.8%) and [[pear]] (37.3%). The Cosmos3-Nano-Policy (36.8) and π0.5 (28.0) numbers are identical across all three, so the task set and leaderboard baselines line up.

Protocols still differ:

- Astranomy uses 5 seeds per task, Fast-RUA 2.
- Each uses its own harness and action interface.
- These are benchmark-level comparisons, not controlled ones.

Not comparable (different benchmarks and harnesses):

- [[pear]]'s Astra LIBERO number (80.6% at max effort)
- [[cleo]]'s Astra sim pickup (65.7%)
- [[vpp2]]'s RoboDojo leaderboard entry (22.48%)

## Claude's Take

> [!claude] The headline 74.8% and the ablation baselines are different interfaces
> The 120-task Agentic run used the **original interface**. All agentic ablations use an **expanded interface** (joint positions, quaternions, gripper geometry, camera calibration, planning request, IK details).
>
> On the same 30 tasks the original scores 80.0% and the expanded 86.0% (McNemar p = 0.108).
>
> - The Direct benchmark run is also mixed: 3–15-action chunks on 90 tasks, "historical" 1–15 chunks on the other 30.
> - The 30-task subset is easier than the full set (Direct 72.7% vs 66.3%).
>
> None of this undermines the main finding. But every ablation delta (mostly 2–5 points, 150 episodes, no confidence intervals) should be read as "no detectable effect", which is what the authors themselves say in their limitations.

> [!claude] Cross-paper "GPT-6 Astra scores X" numbers depend heavily on the harness
> Geometry text alone moves Direct Astra from 19.3% to 72.7% on the same tasks.
>
> So when other papers quote Astra as a baseline (PEAR's 80.6% on LIBERO, VPP2's 22.48% on RoboDojo, Cléo's 65.7% sim pickup), the number says as much about that paper's prompt and interface as about the model.
>
> The model comparison has the same problem. The prompt was developed with Astra, then reused unchanged for Sol, Luna and Claude Opus 5.5 (25.3%). That is a fair "drop-in" test, but not evidence that Opus 5.5 is a weaker robot policy under its own best prompt.

> [!claude] The real result is the gap between capability and deployment
> With simulation paused during inference, a 97%-waiting policy is scored as if it were real-time. On a real robot the scene would not wait 18 s per decision.
>
> Against the open RUAs on the same benchmark, the trade-off is stark:
>
> | | RoboLab-120 | Per decision |
> |---|---|---|
> | [[fast-rua]] (27B, local) | 50.8% | <1 s |
> | Astra Direct Policy | 66.3% | 18.56 s, ~$2 per success |
>
> The useful framing for this line of work is success per second and per dollar, not success alone. This is exactly the "real-time control" problem in [[agentic-robotics-behind-schedule]], with measurements attached.

> [!claude] Tools help weak models, not Astra; history helps Astra
> Optional Python tools barely move Astra (86.0 → 88.0), even though it uses them in every episode (stereo triangulation, IK, crops).
>
> Fast-RUA found the opposite for an open model: its 3D tool harness lifts untrained Qwen3.8-27B on RoboLab-120 from 5.4% to 20.0%.
>
> My reading: Astra already does that geometry internally from the prompt and its own history, and the harness is mainly a crutch for weaker models.
>
> The one thing that clearly matters for Astra is keeping its own plans and actions in context. That is also why the agentic policy's bill is dominated by cached input: 30.5M of its 30.9M tokens and $30.50 of its $36.40 per successful episode.

> [!claude] Orchestration result is under-sold in one direction and over-sold in the other
> Astra reviewing Cosmos3-Nano-Policy (66.5%) lifts Cosmos by ~30 points over its leaderboard 36.8%. That is a strong result for "frontier VLM as supervisor".
>
> But it ties Astra alone (66.3%) at 9× the cost. On this benchmark the WAM adds nothing beyond lower per-call latency (11.5 s instead of 18.6 s).
>
> Whether delegation pays off would need tasks where Astra's own motions are the bottleneck, e.g. contact-rich or dynamic tasks, which the study explicitly excludes.

> [!question] Which 30 tasks ran with the "historical 1–15" chunk setting?
> Table 2 says the Direct benchmark used 3–15-action chunks on 90 tasks and "historical 1–15 chunks on 30 tasks". The post doesn't list which 30.
>
> If they are the 30-task ablation subset, the Direct results on those tasks come from an earlier configuration (the Fig. 6 header also says "1–15 targets").

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## TODO

- [ ] Read "GPT 6 Astra as an Embodied Policy" (Su et al.), cited as the source of 10 of the 30 ablation tasks and the motion-feedback design
- [ ] Check the arXiv version when it appears for confidence intervals and the list of "historical 1–15" tasks
