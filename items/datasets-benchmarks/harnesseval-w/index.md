---
type: paper
title: "HarnessEval-W: Agentifying the Evaluation of Visual Worlds"
short: HarnessEval-W
authors: [Weiliang Chen, Haowen Sun, Jun Gao, Jiawei Chi, Hanyang Wang, Qiyu Dai, Yihao Li, Hao Li, Jingnan Gao, Yi-Hsin Hung, Xingzhuo Guo, Shangchen Miao, Zhiyuan Shi, Xiang Li, Fengrui Tian, Weihua Du, Ziqi Huang, Shenyuan Gao, Siqiao Huang, Mingyu Liu, Yifei Li, Shizun Wang, Xi Wang, Tianqi Zhang, Xue Luo, Yixin Ren, Jinshan Ren, Xiaoyang Shen, Xiaobo Hu, Zhiyang Dou, Mingyu Ding, Yichao Yan, Xinchao Wang, Yizhou Wang, Shilong Liu, Wenzhao Zheng, Yueqi Duan, Yuan Gong, Ziwei Liu, Ming-Yu Liu, Jialong Wu, Jiangran Lyu, Fangfu Liu]
year: 2026
venue: arXiv (MirroS technical report)
arxiv: https://arxiv.org/abs/2608.16859
website: https://mirros-lab.github.io/HarnessEval-W/
code: https://github.com/mirros-lab/harnesseval-w
categories: [datasets-benchmarks, world-action-model]
keywords: [benchmark, world model, interactive world model, video generation, agentic evaluation, VLM-as-judge, harness, subagents, human alignment, physical plausibility]
tldr: A world-model benchmark whose judge is an agent harness. A planner routes each of 330 auto-authored cases to skills from an 11-skill library, VLM sub-agents answer narrow sub-questions, and every score comes with an evidence tree. Over 18 models, text-prompted video generators lead (Seedance 2.0 75.5 overall) while interactive world models win exploration and revisit but score ≤57 on commanded transitions. Against human A/B choices it reaches ρ = 0.93 / 0.87 and lifts Physical pairwise accuracy from 31.9% (WBench protocol) to 71.7%, mostly by cutting ties.
status: to-read
tier: B
tier_why: "World-model benchmark judged by an agent harness"
idea: agent-benchmarks
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: agentgarten
    note: Companion MirroS report; AgentGarten's neural renderer is the kind of visual world this benchmark judges, but its fidelity is only shown qualitatively there
  - id: code-as-world
    note: Same MirroS group; Code-as-World verifies generated worlds by executing them, HarnessEval-W verifies generated video by decomposed VLM questioning
  - id: ctrl-world
    note: An action-conditioned video world model of the kind evaluated here (not itself in the 18); it is validated by policy-rollout agreement instead of a judge
  - id: vpp2
    note: Also scores video-model predictions with a GPT judge (instruction-following success vs Cosmos3-64B); HarnessEval-W is a far more structured version of that idea
---

## Summary

### Problem

World-model benchmarks give a number with no reasoning behind it.

- Fixed metrics (VBench-style) cannot tell whether physics, causality or world state evolved correctly.
- Single-prompt VLM judges compress a whole rollout into one coarse score that cannot be audited.

### Core idea: an evaluation harness

Borrow the "harness" idea from LLM agents and make the judge an agent workflow.

1. **Route**: a planner reads the case (initial image, action prompt, setting) and picks applicable skills, with a reason for each skill it skips.
2. **Decompose**: each skill splits its question into narrow sub-questions answered by sub-agents or tools.
3. **Validate and aggregate**: the parent checks the evidence and combines it into a score plus an evidence tree.

Routing depends only on the case, so every model gets the same questions.

![Paper Fig. 1: data construction, evaluation pipeline and a three-model example with per-sub-agent scores.](figs/fig1-overview.webp)

### Contributions

- An agentic evaluation pipeline with an extensible skill library (11 skills in the appendix).
- An agentic case-construction pipeline and a 330-case benchmark.
- A leaderboard of 18 world models, plus checks of the evaluator against humans and against WBench.

## Method

### What to test: three axes, eight settings

The axes come from factoring a world model into observation $S(o_i \mid s_i)$, transition $T(s_i \mid s_{i-1}, a_{i-1})$ and the state sequence.

| Axis | Setting | Core question | Cases |
|---|---|---|---|
| Observation | Render Quality (Obs-R) | Is the video coherent and readable as evidence? | all 330 |
| Observation | Physical Observation (Obs-P) | Is each frame structurally and physically plausible? | all 330 |
| Transition | Exploratory (Trans-E) | Does the requested viewpoint change happen? | 108 |
| Transition | Intentional (Trans-I) | Does the target change while protected state stays? | 51 |
| Transition | Physical (Trans-P) | Does an intervention give the right dynamics? | 66 |
| Persistence | Drift Resistance (Pers-D) | Do invariant objects survive a long rollout? | 34 |
| Persistence | Revisit Consistency (Pers-R) | Is a place the same after leaving and returning? | 34 |
| Persistence | Offscreen Evolution (Pers-O) | Does an unseen process keep going? | 37 |

Case counts are from Fig. 5c.

### How to test: route, decompose, aggregate

![Paper Fig. 2: skill routing, sub-agent reasoning and the final score for one case.](figs/fig2-pipeline.webp)

**Not every skill is a VLM agent.** The appendix defines each skill's score.

| Skill | How it scores |
|---|---|
| Render Quality Inspector | LAION aesthetic, MUSIQ, HPSv3, flicker (VBench-style) |
| Motion Quality Inspector | RAFT flow magnitude + AMT-S frame-interpolation predictability |
| Appearance Consistency Inspector | CLIP ViT-B/32 similarity to previous and first frame |
| Physical Plausibility Inspector | PAVRM reward model (from WBench) + VLM causal-fidelity score 0–3 |
| Viewpoint Trajectory Verifier | MegaSAM camera poses vs requested trajectory (WBench protocol) |
| Physical Law Validator | Optical-flow checks for projectile, bounce, settling, etc. |
| Drift Degradation Analyzer | Per-chunk quality trend, retention, worst case, CLIP drift |
| Return Consistency Verifier | Pixel, histogram, edge and CLIP similarity of paired frames |
| Intentional Change Verifier | Analyze agent + Verify agent, 8 VLM sub-questions |
| Physical Response Verifier | Analyze agent + Verify agent, 8 VLM sub-questions |
| Offscreen Evolution Verifier | Analyze agent + Verify agent, 8 VLM sub-questions |

![Paper Fig. 3: the skill library and the eight sub-questions of the Intentional Change Verifier.](figs/fig3-skill-subagents.webp)

### How a sub-agent score becomes a case score

The three VLM verifiers combine eight answers in {0, 0.25, 0.5, 0.75, 1} with fixed weights. Two answers multiply the result as gates.

{{viz: viz/scoring.html height=560 caption="The Intentional Change Verifier's scoring formula, with illustrative inputs (formula from Appendix C.1)"}}

### Case construction

| Step | Agent | Job |
|---|---|---|
| 1 | Sampler | Pick one value on each of six taxonomy axes (environment, foreground, midground, density, appearance, perspective) and a probe family; reject incompatible combos |
| 2 | Image generator | Text-to-image initial observation |
| 3 | Image-grounded planner | Write the action (instruction, camera trajectory or controls) using only what is in the image |
| 4 | Case validator | Check visibility, feasibility, outcome specificity and evidence sufficiency; failed cases are resampled |

### Running 18 models on one case set

- An adapter (following WBench) translates each case into the model's native interface.
- Prompt-I2V models get the image + a text instruction; camera-pose models get a 6-DoF trajectory; native-action models get keyboard/control sequences.
- Sub-agents use one VLM backend; GPT-5.5 is named for the WBench comparison and the robustness runs.

## Key Results

### Leaderboard

{{viz: viz/leaderboard.html height=640 caption="Paper Table 2 by axis, colored by conditioning interface, plus the base → fine-tune shifts (click the axis buttons and tabs)"}}

| Rank | Model | Interface | Trans-I | Trans-P | Pers-R | Overall |
|---|---|---|---|---|---|---|
| 1 | Seedance 2.0* | Prompt I2V | 81.8 | 63.5 | 76.8 | 75.5 |
| 2 | Wan 2.7* | Prompt I2V | 83.6 | 71.1 | 68.5 | 75.0 |
| 3 | Kling 3.0* | Prompt I2V | 82.6 | 63.2 | 75.4 | 74.4 |
| 4 | MiniMax H3 | Prompt I2V | 81.7 | 66.9 | 72.3 | 74.3 |
| 9 | LingBot World v2 | Camera pose | 56.8 | 49.8 | 75.8 | 68.8 |
| 10 | SANA-WM | Native action | 50.6 | 47.6 | 78.8 | 68.7 |
| 12 | HY-WorldPlay 1.5 | Camera pose | 49.9 | 45.5 | 81.9 | 67.1 |
| 18 | InSpatio-World | Camera pose | 48.6 | 45.6 | 77.0 | 61.4 |

\* closed source. Full table in the viz.

### Findings the paper draws

- Different models lead different axes: Wan 2.7 on Trans-I and Trans-P, Seedance 2.0 on drift, HY-WorldPlay 1.5 on revisit, SANA-WM on offscreen.
- Intentional and Physical transition correlate at r = 0.98 across models; Exploratory is nearly unrelated to them (r = −0.15, −0.18).
- Render Quality and Physical Observation are uncorrelated (r = −0.04).
- Turning a video generator into a world model "redistributes" capability: better revisit and exploration, worse commanded transitions.

![Paper Fig. 10: per-axis change from Wan 2.2 → DreamX-World and HunyuanVideo 1.5 → HY-WorldPlay 1.5.](figs/fig10-finetune-shift.webp)

### Evaluating the evaluator

Human reference: 5,000 A/B judgments over nine models, turned into Bradley–Terry strengths. Only Trans-I and Trans-P are checked.

| Check | Intentional | Physical |
|---|---|---|
| Spearman ρ / Kendall τ with humans (9 models) | 0.93 / 0.82 | 0.87 / 0.74 |
| Pairwise accuracy, WBench → HarnessEval-W | 60.2% → 77.8% | 31.9% → 71.7% |
| Draw rate, WBench → HarnessEval-W | 36.1% → 11.1% | 52.2% → 1.8% |
| Brier score, WBench → HarnessEval-W | 0.119 → 0.108 | 0.235 → 0.185 |

Repeat runs (three, GPT-5.5, temperature 0): fit slopes 9.6–10.8 vs 11.2–21.0 for WBench, correlations 0.928–0.964 vs 0.646–0.780, envelope 4.9× narrower.

{{viz: viz/alignment.html height=620 caption="Agreement with human A/B choices (Paper Fig. 6b), with a derived accuracy-on-decided-pairs view"}}

## Limitations (per the authors)

The paper has no limitations section. Points it concedes elsewhere:

- The fine-tune comparison is "descriptive comparisons between released systems, not controlled ablations" (Fig. 10 caption).
- Optical-flow physical-law checks assume a static camera and background, so they are only auxiliary.
- Routing can find no skill for out-of-distribution cases; future work is a self-extending skill library.

## Claude's Take

> [!claude] Overall rewards the interface as much as the model
> 117 of 330 cases (35%) are intentional or physical transitions, and every camera-pose or native-action model scores 45–57 there, against 53–84 for text-prompted generators.
> A camera trajectory or a keyboard sequence may simply be unable to say "lift the spoon". If so, part of "video generators lead" is the adapter, not world-modeling ability.

> [!claude] The headline accuracy gain is mostly tie-breaking
> Pairwise accuracy appears to count draws as misses: WBench's 31.9% on Physical is below a coin flip, with 52.2% draws.
> On pairs where each evaluator actually picks a side, WBench Event Edit agrees with humans 94.2% of the time vs 87.5% for HarnessEval-W on Intentional (derived). Breaking ties is useful for a benchmark, but it is not the same as judging better.

> [!claude] "Agentic" is mostly in three skills
> Seven of eleven skills are fixed formulas over classic tools (MUSIQ, HPSv3, RAFT, CLIP, MegaSAM); Physical Plausibility adds one VLM 0–3 score to a reward model. The agentic part is the routing and three VLM verifiers with fixed weights.
> That is a sensible design, but the human-alignment study covers only the VLM-judged axes, so the fixed-metric axes are not validated here.

> [!claude] A frozen video scores 25 on intentional change
> In the Intentional Change formula, a rollout where nothing happens keeps "anchors preserved" and "no extra event" perfect, which is 0.25 of the score.
> So Trans-I effectively starts near 25, not 0. The world models' 48.6–56.8 are only 24–32 points above "do nothing", which makes the gap to prompt-driven models look larger in relative terms.

> [!claude] Small n behind the rank correlations
> ρ = 0.93 and 0.87 are rank correlations over nine models, and Trans-I has 51 cases per model. With nine points, one swapped pair moves ρ noticeably; the pairwise metrics on 5,000 judgments are the stronger evidence.

> [!question] Fine-tune deltas: text and figure disagree
> Sec. 5.4.2 says DreamX-World gains 7.8 on Revisit and loses 11.9 on Intentional, and HY-WorldPlay gains 8.4 on Revisit and loses 24.2 on Intentional.
> Fig. 10 and Table 2 give +6.5 / −12.1 and +12.5 / −23.3. Which run does the text describe? Fig. 10 also says the derived models were "re-generated at a matched 2s per action", but its values match Table 2.

> [!question] What do camera-pose and native-action models receive on intentional and physical cases?
> Appendix A.1 says camera-pose models get a 6-DoF trajectory and native-action models a control sequence. It does not say how "make the gripper lift the spoon" is encoded for them, or whether those cases should count for them at all.

> [!question] How are draws counted in pairwise accuracy?
> The paper defines accuracy as preferring the same model as the humans, but not what happens on a tie. The derived decided-pair numbers above assume a tie counts as a miss.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- WBench (the protocol compared against; also the source of PAVRM and the trajectory metric)
- VBench / VBench-2.0 (the fixed-metric baselines the Render Quality skill reuses)
- RewardHarness (cited as the reusable skill-library evaluation framework)
- WorldArena and World-in-World (benchmarks of world models by downstream utility)

## TODO

- [ ] Check the public set on Hugging Face for which cases each interface actually receives
- [ ] Recompute decided-pair accuracy if the repo releases the raw A/B judgments
