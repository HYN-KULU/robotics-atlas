---
type: paper
title: "Systematically Exploring the Capabilities of GPT-6 Astra as Embodied Policies"
short: Galbot Astra-as-policy study
authors: [Galbot Team, Xuchuan Chen, Xiaoqian Cheng, Yu Deng, Lihe Ding, Shaocong Dong, Xiangjun Gao, Haozhe Jia, Zekai Li, Zhoujian Li, Yunrui Lian, Sikai Liang, Chenghuai Lin, Dairu Liu, Jiahang Liu, Qingtao Liu, Yuxuan Ma, Zekun Qi, Jiayi Su, He Wang, Ruochen Xu, Tianyu Xu, Xudong Xu, Zhe Xu, Mi Yan, Siming Yan, Li Yi, Ruixi Yu, Jinlu Zhang, Yintianrun Zhang, Zhikai Zhang, Zhizheng Zhang, Yixin Zheng, Weiyi Zhu]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2609.38537
website: https://galaxygeneralrobotics.github.io/astra-policy/
code: https://github.com/anonymous-report-421/GPT-as-Policy
categories: [agentic-robotics, foundation-model]
keywords: [frontier VLM, robot-use agent, policy orchestration, VLA, dexterous hand, mobile manipulation, vision-language navigation, humanoid, whole-body control, RoboDojo]
tldr: Galbot tests GPT-6 Astra in six simulated domains, alone (Direct) or steering π0.5 / frozen whole-body controllers (Hybrid). Supervising π0.5 lifts RoboDojo-subset success to 48% (Direct 26%), and Astra alone gets 98% on 10 RoboLab tasks. Contact-rich control fails, e.g. in-hand rotation at goal 0.5–4.4% of steps vs 64–77% for RL.
status: to-read
tier: B
tier_why: "Direct vs hybrid split across six domains; confirms what STAGE shows more cleanly"
idea: planner-over-vla
added: 2026-12-09
reviewed:
cover: figs/fig2-gripper-results.webp
related:
  - id: astranomy
    note: Shares 9 of its 10 RoboLab tasks with Astranomy's ablation subset; on all 10, Astranomy's history-keeping Agentic Policy also scores 98% (stateless Direct 88%). Astranomy cites this paper for navigation and humanoid control
  - id: unexpected-robot-policy
    note: Cited as prior Astra evaluation ("uneven manipulation performance across tasks"); both use RoboDojo but different task sets and protocols
  - id: vpp2
    note: VPP2 lists GPT-6-Astra at 22.48% on the full RoboDojo leaderboard; this paper's 26% Direct / 48% Hybrid is a hand-picked 10-task subset, not comparable
  - id: cleo
    note: Opposite design choice. Cléo has the frontier agent build and distill a fast policy; here Astra stays in the loop and supervises π0.5 online at 12–40 s per call
  - id: agentic-robotics-behind-schedule
    note: Broad evidence for the essay's points; strong semantic/navigation decisions, weak contact and real-time control
  - id: pear
    note: PEAR cites Astra's 80.6% on LIBERO; this paper never runs LIBERO
---

## Summary

A 46-page Galbot technical report asking what GPT-6 Astra can do as an **embodied policy** across six simulated domains:

- gripper manipulation
- dexterous manipulation
- mobile manipulation
- navigation
- locomotion
- humanoid loco-manipulation

### Two control modes

| Mode | What Astra does | Executed by |
|---|---|---|
| **Direct** | Writes the robot commands: end-effector or joint targets, navigation moves, joint PD targets, motion references | IK, PD or primitives |
| **Hybrid** (manipulation) | Reviews **π0.5** action chunks; accepts a prefix or replaces it with a short correction (RoboCasa also lets it rewrite π0.5's instruction as a subgoal) | π0.5 + IK |
| **Hybrid** (humanoid) | Sends commands or references | **Frozen whole-body controllers** |

### Headline: "substantial but uneven"

Astra is strong at deciding *what* to do. It leads the local navigation comparison and solves nearly all of 10 RoboLab pick-and-place tasks.

When it supervises a learned policy, success rises well above the policy alone in manipulation.

But it cannot reliably produce coordinated contact or body motion. Decisions are slow and token-hungry:

- 1.13B tokens for 50 Direct RoboDojo episodes
- 39.86 s per locomotion call

There are no real-robot experiments.

![Control modes](figs/fig1-control-modes.webp)
*Paper Fig. 1: control modes, command interfaces and low-level controllers per domain*

## Method

There is no new method. The report is a set of six evaluation studies sharing one harness (Appendix A, Fig. 15).

### Inner loop

- Permitted observations, instruction and history go to Astra.
- Optional tools: code/calculation, files, notes.
- Astra issues a command or reviews a proposal; the robot moves; the next observation returns.
- Physics is paused during reasoning in every study.
- Most studies use **xhigh** reasoning.

### Outer "development" loop

- Between configurations, researchers and development agents revise prompts, tools, skills and controller calibration, then freeze and re-evaluate.
- Weights never change.
- The paper reports fixed-configuration evaluations and development trials separately.
- Several headline numbers (DexJoCo Hanoi, SIMPLE, HumanoidBench Walk/Push) involve guidance refined on the task.

### Hybrid manipulation

π0.5 proposes 50 steps. Astra executes the first 1–15 (1–16 for dexterous, 20-step segments on RoboCasa) or replaces them with a 1–5-step correction.

| Study | π0.5 checkpoint |
|---|---|
| RoboDojo | Task-finetuned |
| RoboLab | DROID-trained, zero-shot |
| Dexterous suite | Finetuned on 100 demos/task |
| RoboCasa | Frozen multitask checkpoint |

## Key Results

{{viz: viz/results.html height=720 caption="Direct vs Hybrid across manipulation studies, navigation, failure cases, and a cross-paper check (redrawn by Claude from the paper; hoverable, with table views)"}}

| Domain | Setting | Astra | Reference |
|---|---|---|---|
| Gripper | RoboDojo, 10 tasks × 5 (success / Score) | Direct 26% / 37.81 · **Hybrid 48% / 62.60** | π0.5 15.67% / 24.43 (published, reweighted) · best published Galaxea G0.5 30.95% / 38.26 |
| Gripper | RoboLab, 10 tasks × 5 | **Direct 98%** · Hybrid 92% | π0.5 36% · Cosmos3-Nano-Policy 36% · DreamZero 34% |
| Dexterous | 10 Sharpa tasks × 5 (subgoal score) | Direct 16.6 · **Hybrid 61.6** | π0.5 44.2 |
| Dexterous | DexJoCo Hanoi, experience-guided | Hybrid 5/10 (50%) | published DP-T 24.7% · π0.5 23.3% |
| Dexterous | In-hand rotation at-goal (cylinder / cuboid) | 0.51% / 4.40% | task-specific RL 76.90% / 63.50% |
| Mobile manip. | RoboCasa365, 15 tasks × 5 | Direct 33.3% · **Hybrid 38.7%** | π0.5 22.7% |
| Navigation | SR on R2R / RxR / MP3D / HM3D (50 eps each) | **78 / 92 / 56 / 82** | LightNav-0 58 / 72 / 20 / 66 |
| Locomotion | G1 obstacle course, 5 sequential attempts | 0 reach goal; best 2.598 m progress | PASSAGE reaches goal (8.622 m, 13.18 s) |
| Humanoid | HumanoidBench, 30 tasks (mean native return) | **581.9**; above best reference on 13 tasks | TD-MPC2 338.2 · SAC 42.7 · DreamerV3 −41.9 (published) |
| Humanoid | SIMPLE L2, 6 tasks × 10 scenes | 50/60 (83.3%) | no baseline numbers given |

*Paper Figs. 2, 4, 8, 10; Tables 2–9, 11–12, 14–15.*

### Astra edits only a small share of the motion

| Study | Unmodified π0.5 steps | Astra-authored steps |
|---|---|---|
| RoboDojo Hybrid | 85.6% | 14.4% |
| Dexterous | 88.0% | 12.0% |
| DexJoCo | 73.6% | 26.4% |
| RoboCasa | 55.2% | 44.8% |

On RoboCasa it also rewrites the instruction in 66/75 episodes.

### Hybrid isn't uniformly better

- On RoboDojo, Direct wins both classification tasks (Score 60 vs 38 and 100 vs 71).
- On RoboCasa, Direct wins unseen compositions (14/25 vs 9/25).
- Both Astra conditions fail every CoffeeSetupMug and WashLettuce case; π0.5 alone solves 3 and 2.
- Hybrid vs Direct on RoboCasa: McNemar p = 0.52.

### Navigation

- Input: one 512×384 front RGB view; no pose, depth or map.
- Actions: 0.25 m / 30° primitives.
- Object-search SPL is low (MP3D 22.43 at 56% SR): it finds the target but wanders.

### HumanoidBench depends on researcher calibration

- Returns depend on calibrated gait generators that researchers supplied.
- Changing the Walk gait clock from 1.2 to 1.8 Hz alone moves return from 705.72 to 746.60.
- Push succeeds only after contact-conditioned guidance (return −148.56 → 863.90 on one seed).

### Cost (Tables 13, 17)

| | Direct | Hybrid |
|---|---|---|
| RoboDojo total tokens, 50 instances | 1,132.3M (1,107.3M cached input) | 624.8M |
| RoboCasa median model requests per episode | 85 | 108 |

RoboCasa Hybrid makes more requests than Direct: delegating motion doesn't delegate reviewing it.

![Gripper manipulation results](figs/fig2-gripper-results.webp)
*Paper Fig. 2: RoboDojo Score and success on the ten-task subset (a, b), RoboLab success (c), and the share of Hybrid steps Astra corrects (d)*

## Limitations (per the authors)

The report has no limitations section. The discussion (Sections 9–10) names these:

- Direct in-hand control and dense-reference locomotion remain unreliable.
- Grasp acquisition and completion checking are the main failure sources.
- Policy assistance can fail on cases the standalone policy solves.
- Astra must also recognise when to hand control back.
- Feedback can fix a known case without making it reliable: a diagnosed Push procedure succeeds once and fails on the repeat.
- Token use and latency constrain practical control.
- Physics paused during inference hides the delay; "a physical scene cannot be assumed to wait".

## Claude's Take

> [!claude] The useful finding is the division of labor, and it depends on how good the prior is
> Across studies the pattern is consistent:
>
> | Learned prior | Effect of Astra supervision |
> |---|---|
> | Competent (task-finetuned π0.5 on RoboDojo, 100-demo dexterous π0.5) | +17–32 points, changing only 12–14% of executed steps |
> | Poor (DROID π0.5 zero-shot on RoboLab, 36%) | Just costs decisions; Astra alone does better (98 vs 92%) |
>
> This is a more useful framing than "Astra vs VLA".
>
> [[astranomy]] raises the same question with its Orchestrated Policy: Astra supervising Cosmos3 tied Astra alone (66.5 vs 66.3). [[cleo]] resolves the same tension the other way, by having the frontier model train the policy rather than supervise it.

> [!claude] Several headline numbers are development results, not fixed evaluations
> The paper is explicit about this, but the abstract isn't.
>
> - **DexJoCo "50%"**: ten trials with written guidance refined between pairs. Its comparison bars are published policies over 150 random-object episodes.
> - **HumanoidBench**: relies on researcher-calibrated gait generators and per-task guidance; Push needed a rewritten prompt to succeed.
> - **RoboLab**: allowed two Blocks-in-Bin attempts with a 500-decision budget instead of 180.
> - **RoboDojo**: the subset was chosen as "six tasks from the lowest [π0.5] interval"; baselines are published numbers reweighted to that mixture, not re-run.
>
> The cleanest comparisons are the **paired** ones: Direct vs Hybrid vs π0.5 on identical starts (RoboDojo, dexterous suite, RoboCasa) and the local navigation runs.

> [!claude] The RoboLab 98% cross-checks well with Astranomy
> The ten RoboLab tasks here overlap nine of [[astranomy]]'s 30-task subset. Averaging Astranomy's Table A1 over the same ten tasks (my calculation):
>
> | Same 10 tasks | Galbot | Astranomy |
> |---|---|---|
> | Astra with history, 1–5-step EEF targets | Direct **98%** | Agentic Policy **98%** |
> | Astra stateless | — | Direct Policy 88% |
> | π0.5 | 36% | 33% |
> | Cosmos3 | 36% | 42% |
>
> Two groups get the same Astra number on the same tasks. These RoboLab results look robust to harness details once history is kept. It also means these ten tasks are near-saturated and not very informative.
>
> Other overlaps are not comparable:
>
> - [[vpp2]]'s 22.48% for Astra is the full RoboDojo leaderboard; this paper's 26% is a hard-skewed 10-task subset with xhigh effort.
> - [[pear]]'s LIBERO 80.6% has no counterpart here.

> [!claude] Navigation is the most surprising result, but the baselines run off-protocol
> Astra beats every released navigation model locally (RxR 92% vs 72%, MP3D object search 56 vs 20%). But:
>
> - LightNav-0 and Uni-NaVid run with Astra's camera spec instead of their own.
> - OmniNav Flow runs without its exploration planner.
> - Outputs pass through local adapters.
>
> Published full-benchmark numbers (Tables 32–33) are closer (LightNav-0 73.6% RxR, 53.3% MP3D), and Astra's are on 50-episode subsets.
>
> "Astra leads our local comparisons" is the right wording, and the paper uses it. "Leads navigation" would overstate it.

> [!question] What reasoning effort and latency apply to the manipulation numbers?
> Appendix A.1 says RoboDojo Direct and Hybrid "use xhigh reasoning", and RoboCasa and SIMPLE also state xhigh. The RoboLab and HumanoidBench effort levels and per-call latencies are not given.
>
> The only latency reported is 39.86 s per locomotion call. This matters when comparing with [[astranomy]], which ran RoboLab at medium effort (18.56 s per call).

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **Frontier-model robot policies**: [[astranomy]]; [[unexpected-robot-policy]]; Su et al., "GPT 6 Astra as an Embodied Policy" (cited by Astranomy; Jiayi Su is on this paper's manipulation team)
- **Baselines / components**: PASSAGE (humanoid traversal); Humanoid-GPT and ScaleBFM whole-body controllers; LightNav-0; DexJoCo
- **Benchmarks**: RoboDojo, RoboLab, RoboCasa365, HumanoidBench, SIMPLE

## TODO

- [ ] Check whether Su et al. "GPT 6 Astra as an Embodied Policy" is a sub-report of this paper (same 10 RoboLab tasks?)
- [ ] Look at the GPT-as-Policy repo for the RoboLab prompt and effort level
