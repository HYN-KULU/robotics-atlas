---
type: paper
title: "Pixel Code Policy: Discovering Simple Visuomotor Programs from Demonstrations"
short: Pixel Code Policy
authors: [Hanxiao Jiang, Chenhao Hong, Qinxi Yu, Yuwen Gong, Shenlong Wang, Yunzhu Li]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.40331
website: https://jianghanxiao.github.io/pixel-code-policy/
code: https://github.com/Jianghanxiao/pixel-code-policy-repo
categories: [code-as-representation, agentic-robotics]
keywords: [code as policies, coding agent, imitation learning, visuomotor policy, classical computer vision, interpretability, bimanual manipulation, RoboTwin, pi0.5, program synthesis]
tldr: "A coding agent (GPT-6.1 Sol) reads 50 teleop demos per task and writes a pure-Python visuomotor policy from classical vision (colour masks, PCA, optical flow, template matching) plus ridge-regression / nearest-demo motion fitting and explicit stage logic, with no neural network at inference (<19 ms per call on a CPU). On 15 real ALOHA/YAM/xArm tasks it gets 84.7% vs 41.7% for a per-task fine-tuned π0.5, and on RoboTwin 2.0 78.2% vs 70.7% for co-trained π0.5."
status: to-read
tier: A
tier_why: "Agent writes a no-neural-network visuomotor policy from 50 demos that rivals π0.5; a provocative result about what scenes actually need"
idea: agent-as-engineer
added: 2026-12-11
reviewed: 2026-12-11
cover: figs/fig1-overview.webp
related:
  - id: yunzhuli-pixel-code-dex
    note: Yunzhu Li's thread extending this to a dexterous hand (in-hand manipulation, dynamic ping-pong); that extension is not in the paper
  - id: code-as-policies
    note: The paradigm it rejects in one respect (cited). CaP composes predefined perception/motion APIs; here the agent writes the perception and fits dense motion itself
  - id: cap-x
    note: Cited as the fixed-API, fixed-primitive alternative that "abstracts away contact-rich movement details"
  - id: voxposer
    note: Same senior author (Yunzhu Li), earlier code-as-representation work (cited); VoxPoser composes VLM + perception models at run time, this has none
  - id: openrua
    note: Cited as the online-agent alternative. OpenRUA calls a VLM inside the episode; Pixel Code Policy compiles everything offline and makes zero agent calls at run time
  - id: aspire
    note: Cited "agentic imitation" contrast. ASPIRE discovers skills by online exploration with zero demos; this uses dozens of demos and never touches the robot while writing
  - id: rax
    note: Cited with ASPIRE as zero-demo online exploration
  - id: enpire
    note: Cited; coding agents tune how a neural policy is trained on real robots, rather than replacing the policy
  - id: robotwin-2
    note: Its simulation benchmark (all 50 tasks, Clean-to-Clean)
  - id: x-harness
    note: Opposite design point for agent-written code. X-Harness's code steers frozen VLAs; here the code is the whole policy and no network runs
  - id: code-as-dagger
    note: Also agent-written code distilled offline, but there the code generates perturbations to train a neural policy, here the code is the policy
  - id: embodied-turing-machines
    note: Another "the agent writes the program, nothing learned at run time" system
---

## Summary

**Question.** Do imitation policies need a neural network at inference time, or can a coding agent find a small program that does the same job?

**Answer here.** For a wide range of tabletop tasks, a program is enough. A coding agent gets about 50 demos and one task-agnostic prompt. It writes a Python policy that:

- **Perceives** with classical vision only: colour thresholds, PCA, optical flow, template matching, Hough circles, SIFT.
- **Moves** by fitting dense 16-step action chunks to the demos: ridge regression, kernel-weighted demo blending, or retrieving a demo and transforming it.
- **Plans** with explicit stages, outcome checks and memory (e.g. which cup hides the ball).

{{video: https://jianghanxiao.github.io/pixel-code-policy/assets/video/teaser.mp4 caption="Project teaser: every policy shown runs without any neural network"}}

| Setting | Pixel Code Policy | Best neural baseline |
|---|---|---|
| 15 real tasks (20 trials each) | **84.7%** | π0.5 fine-tuned per task: 41.7% |
| RoboTwin 2.0, 50 tasks | **78.2%** | π0.5 co-trained on all 50: 70.7% |
| Inference | < 19 ms per call on a CPU | GPU VLA |

![Paper Fig. 1: a coding agent turns 50 demos into visuomotor_policy.py; the resulting policies cover precision, deformable, dual-arm, long-horizon, memory, human-in-the-loop and tool-use tasks](figs/fig1-overview.webp)

## Method

The policy is a program $\pi_{c,\phi}$: code $c$ written by the agent plus a few fitted numbers $\phi$ (templates, colour thresholds, regression weights). Each call maps the current RGB, robot state and internal memory to the next 16 end-effector targets.

The agent splits each task into stages and writes three functions:

| Part | Role | Typical tools |
|---|---|---|
| Perceive $f$ | Extract only the features the motion needs | HSV/Lab masks, PCA axis, LK optical flow, NCC templates, Hungarian matching |
| Plan $g$ | Track the stage, check outcomes, keep memory | Stage machine, last-seen object memory, retry on failure |
| Move $h_k$ | Output a dense 16-step chunk per stage | Ridge regression, k-NN blend, nearest demo + rigid transform |

**Cross-demonstration validation is the training loop.** The agent fits $\phi$ on some demos, replays the program on held-out ones, and checks three things: is each feature extracted consistently, how far the actions are from the demo, and whether the stages are recovered. It revises the code until validation stops changing it, then refits on all demos. None of this touches a robot or a simulator.

![Paper Fig. 2: demos + task-agnostic prompt → coding agent with cross-demo validation → Perceive / Move / Plan examples](figs/fig2-method.webp)

{{viz: viz/programs.html height=560 caption="The program the agent wrote for each real task: size and the methods printed on each program card (paper Fig. 4, S1, S2)"}}

**Setup details that matter for the numbers:**

- Agent: GPT-6.1 Sol in Ultra mode; GPT-6.2 Sol for Knot Tying, Toast and the full Coffee sequence.
- Three candidate programs per task; **the best is picked on validation trials** (separate from test trials).
- Cost per selected ALOHA program: 3.8 h and 112M tokens on average, vs 7.4 h on one GPU to fine-tune π0.5.

## Key Results

{{viz: viz/results.html height=980 caption="Real robot by capability (Table II + Table I), RoboTwin per-task difference to π0.5 (Table S3), demo count and failure feedback (Sec. IV-B)"}}

**Real robot (Table II).** The code wins every one of the 15 tasks. The split by capability (paper text):

| Capability | Code | π0.5 |
|---|---|---|
| Precision (5 tasks) | 81% | 24% |
| Memory (4 tasks) | 91% | 34% |
| All 15 | 84.7% | 41.7% |

The closest tasks are Pour Milk & Move Cup (13 vs 12 of 20) and Garment Folding (19 vs 16). The biggest gaps are Mahjong (15 vs 1), Nested dolls (17 vs 1) and Reveal Ball (17 vs 2).

{{video: https://jianghanxiao.github.io/pixel-code-policy/assets/video/dive/reveal.mp4 caption="Reveal Ball deep dive from the project page: what the program sees and tracks while the cups are shuffled"}}

**RoboTwin 2.0 (Table III / S3).** Mean 78.2% vs 70.7% for co-trained π0.5, 55.2% DP3, 29.7% ACT, 28.0% DP. Per task it is 28 wins, 4 ties, 18 losses against π0.5. Some losses are large: Place Dual Shoes 32 vs 70, Turn Switch 32 vs 52.

![Paper Fig. 3: same initial states, π0.5 failure (red) vs program success (green) on six real tasks](figs/fig3-vs-pi05.webp)

## What the programs learn

**Generalization beyond the demos, without code changes:**

- Reveal Ball demos have 1–3 cup swaps; the program tracks much longer shuffles.
- Repeated Toy Placement demos have 1–3 cycles; the program kept going for ten minutes in one run, retrying failed grasps.

**Data still matters.** Small-pin Insertion with 1 / 10 / 50 demos: 0% / 50% / 95%. One demo cannot tell a robust feature from a lucky one; ten fixes perception but not the fine insertion motion.

**Feedback and adaptation are code edits:**

| Change | Input to the agent | Result |
|---|---|---|
| Failure feedback, Pour Milk | text or video of a failure | 65% → 80% |
| Failure feedback, Knot Tying | text or video of a failure | 0% → 55% |
| Dark room, moving light (Reveal Ball, Small-pin) | 1 new demo | works (qualitative) |
| New towel colour | 1 light-blue demo | folds light-blue and unseen green |
| Letters instead of digits | text only | copies all 11 letters of "Pixel Policy" |

![Paper Fig. 4: per-task view of extracted features, verbatim code excerpts, generated vs demo trajectories and internal state](figs/fig4-program-analysis.webp)

## Limitations (per the authors)

The paper has no limitations section. What it states along the way:

- One demonstration is not enough: the agent needs dozens to validate features and fit contact-rich motion.
- Two hard tasks needed failure feedback to work (Knot Tying 0% before it).
- Combining demo-based generation with feedback-driven self-improvement is left as future work.

## Claude's Take

> [!claude] The real result is "classical CV is enough for these scenes", and the scenes help
> Most programs key on colour: red cups, coloured doll shells, HSV markers on the rope, CIELAB masks for the toy. The scenes in the figures are uncluttered, on plain tables, with fixed cameras. That is exactly where 1980s-style vision works. The adaptation results (dark room, new towel colour) show the agent can patch a broken feature, but each patch needs a new demo and a new code edit. The open question is clutter and unseen objects, which the paper does not test.

> [!claude] The π0.5 comparison is fair on data, less so on selection
> Both sides get the same 50 demos and the same 20 placements. But the code side gets three candidates with **the best picked on validation trials**, and the hard tasks get extra failure-feedback rounds. π0.5 gets one fine-tuning run (10k steps, RTC) with no selection. Also, 50 demos per task is a small budget for fine-tuning a VLA; π0.5 does fine on the folding tasks (15/20, 16/20) and collapses on the precision and memory tasks.

> [!claude] RoboTwin's 78% vs 71% hides a large spread
> The losses are not noise: Place Dual Shoes (−38), Turn Switch (−20), Shake Bottle Horizontally (−19). Note the programs also get the benchmark's motion planner for free (end-effector targets), while DP/ACT/π0.5 output joint actions. And π0.5 there is one model co-trained across all 50 tasks, the programs are 50 separate ones.

> [!claude] Where this sits among agent-written robot code
> Most items in this library put the agent *at run time* ([[openrua]], [[x-harness]], [[hexashell]]) or have it write calls to perception models ([[code-as-policies]], [[cap-x]]). Here the agent works only offline and writes the perception itself, so the deployed artifact is ~300 lines of NumPy/OpenCV. That makes it the cleanest test so far of "agent as policy compiler", and the cost moves to compile time: 112M tokens and ~4 h per task.

> [!question] Reveal Ball program length
> Fig. 1 labels the Reveal Ball program "516 lines", Fig. 4 labels it "486 lines". Possibly two versions of the program; the paper does not say which one was evaluated.

> [!question] What "112 million tokens" covers
> "Generating the selected program takes an average of 3.8 hours and 112 million tokens". It is unclear whether this includes the two rejected candidates generated in parallel.

## Discussion Log

- **2026-12-11**: Initial write-up.

## My Notes

## Related Work to Read

- RAPID (arXiv 2609.30249): robot agentic programming from a single human video.
- ENCORE (arXiv 2609.37359): few-shot agentic discovery of manipulation strategies.
- ACE-CaP-0 (arXiv 2611.16872): code policies developed through trial and error, then frozen.
- On Agentic Manipulation Policies / AMP1 (arXiv 2611.09892): the online-agent extreme it argues against.

## TODO

- [ ] Look at one released program in the repo (e.g. Reveal Ball) to see how much is task logic vs fitted numbers.
- [ ] Check whether the code release includes the three candidates and validation logs per task.
