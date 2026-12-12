---
type: paper
title: "Fast-RUA: Post-Training a Real-Time Robot-Use Agent"
short: Fast-RUA
authors: [Yanjiang Guo, Haodong Yan, Zhide Zhong, Tun Ban, Xiang Ji, Haoang Li, Chenxin Liu, Yichen Liu, Qingzhou Lu, Yibo Ma, Chengming Shi, Qingyuan Yang, Puzhen Yuan, Shunkai Zhou, Xiang Zhu, Jianyu Chen]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2612.06021
website: https://roboterax.github.io/Fast-RUA/
code: https://github.com/roboterax/Fast-RUA
categories: [agentic-robotics, foundation-model]
keywords: [robot-use agent, VLM, tool use, 3D perception, supervised fine-tuning, reinforcement learning, GRPO, concise reasoning, real-time control, sim-to-real]
tldr: Post-trains Qwen3.8-27B into a robot-use agent that writes short Python tool calls (3D perception and motion tools) instead of long chains of thought. It first does SFT on concise GPT-6 Astra traces from four simulators, then binary-reward GRPO on LIBERO. The LIBERO training curve reaches 88.76% after 30 RL updates (≈650 GPU-hours, ~106 tokens and <1 s per decision vs PEAR's ~4.7k tokens), held-out RoboLab-120 rises from 20.0% (base + harness) to 50.8%, and a real Franka succeeds in 35/50 trials vs 9/50 for the base model with the same harness.
status: read
tier: S
tier_why: "The representative of 'distill frontier traces into an open model, then RL': concise code beats long CoT; PEAR, PyRUA-Coder, CaPtain, FlashRobo are variations"
idea: open-rua
added: 2026-12-07
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: pear
    note: Direct predecessor and main baseline. Same base model (Qwen3.8-27B) and simulator RL, but PEAR is harness-free with long reasoning; Fast-RUA adds tools, concise SFT and short RL, and re-runs PEAR's recipe with its harness as an ablation
  - id: agentic-robotics-behind-schedule
    note: The essay names real-time control as an open problem for frontier-VLM robot control; Fast-RUA's whole pitch is sub-second decisions from a local open model
  - id: rax
    note: Cited as the code-generation route (frontier coding agent compiles a task program) that the paper says takes hours and is task-specific; no numbers compared
  - id: aspire
    note: Cited among harness / code-library approaches with frozen frontier models; Fast-RUA instead trains an open model to use a fixed harness; no numbers compared
  - id: fast-rua-zhihu
    note: Zhihu walkthrough that documents the harness API and the full SFT/RL configs from the released repo
  - id: vpp2
    note: Same lead author and team; cited as a world action model (WAM) in the related work that Fast-RUA positions RUAs against
---

## Summary

**Robot-use agents (RUAs)** drive a robot like a computer-use agent: look at camera views, decide, issue an arm command. The strong ones are frontier APIs (GPT-6 Astra, Claude Fable 5.2), and they deliberate so long that one tabletop task can take tens of minutes. [[pear]] showed that RL in simulation can teach an open model (Qwen3.8-27B) to do this without any harness, but it needs thousands of reasoning tokens per move, a large RL budget, and its success collapses when reasoning effort is lowered (74.4% → 21.9% on LIBERO).

**Fast-RUA** (RobotEra RUA Team, led by Yanjiang Guo) makes the opposite design bet on the same base model:

1. **Give the model tools.** Frontier models were observed writing their own camera-matrix, triangulation and ray–plane code. A CodeAct-style **Python harness** with 3D perception (`find`, `measure`) and motion tools (`goto`, `gripper`, `look`) does that geometry instead.
2. **Teach it to be brief.** SFT in **non-thinking mode** on GPT-6 Astra traces whose plans are condensed to one sentence + code (~100–300 tokens per response), co-trained 50:50 with VQA to limit forgetting.
3. **Then RL.** Short binary-reward GRPO on LIBERO from the SFT checkpoint.

Headline claims: the LIBERO training curve hits **88.76% after 30 RL updates (~10 h, ≈650 GPU-hours)**, above the GPT-6 Astra reference of 80.6% that PEAR reported, with **~30× less RL compute than PEAR** and **<1 s per decision**. Zero-shot RoboLab-120 goes 20.0% → 42.1% (SFT) → **50.8%** (RL), versus 37.3% for PEAR. On a real Franka Research 3 it succeeds in **35/50** trials over five tasks vs 9/50 for the base model with the same harness. It also shows a handwritten-equation and a Tower of Hanoi demo. Code and checkpoints are released.

![Fast-RUA overview](figs/fig1-overview.webp)
*Paper Fig. 1*

## Method

{{viz: viz/pipeline.html height=640 caption="One turn of robot use, the post-training pipeline, and the interface compared with PEAR (drawn by Claude, clickable)"}}

- **Harness (Section 3.1).** Each episode gets a fresh, persistent Python session. At turn $k$ the model emits a reply $a_k$ containing one or more Python calls. The harness executes them and returns feedback $o_{k+1}$ (prints, errors, requested camera views), which is appended to the context. Variables persist, so a pose measured early can be reused by name later. `robot.measure` uses depth when available, or silhouettes and camera geometry in RGB-only simulators. The same Python API runs in simulation and on the real FR3, which is the whole sim-to-real story.
- **SFT data (Sections 3.2, 4.1).** GPT-6 Astra drives the same harness in four simulators and is told to reason concisely before each code block. Only successful trajectories are kept. The result is **2,793 trajectories, 306 task settings, 33,932 decision steps**: RoboDojo 594 / LIBERO-PRO 1,240 / RoboTwin 2.0 482 / RoboCasa 477 trajectories (breakdown on the project page).
- **SFT recipe.** Loss only on tokens after an empty thinking block. Equal numbers of robot-use and VQA examples (FineVision, LLaVA-OneVision-1.5), each source normalised separately (Eq. 2). The VQA targets are the base model's own thinking-mode answers, so the co-training keeps the model's original reasoning style for general questions.
- **RL (Section 3.3).** Rollouts on the four LIBERO suites with thinking still off. Reward 1/0 for task completion. Groups of 8 rollouts per task and initial state; only mixed-outcome groups are kept, and initial states that are already solved 8/8 are sampled less often. GRPO advantage $(R_i-\bar R_g)/(\sigma_g+\epsilon)$ applied to every policy token in the episode.

![Post-training and deployment](figs/fig3-pipeline.webp)
*Paper Fig. 3: a RoboDojo expert trace in the shared Python session (left), SFT + RL (middle), and real-robot deployment (right)*

## Key Results

{{viz: viz/results.html height=600 caption="Head-to-head with PEAR, RL cost and latency, RoboLab-120, real robot and general benchmarks (redrawn by Claude from the paper; hoverable, with table views)"}}

| Setting | Fast-RUA | Reference |
|---|---|---|
| LIBERO, **training** success after 30 RL updates | 88.76% | PEAR 74.4% (eval, step 225) · GPT-6 Astra max 80.6% (from PEAR) |
| RL compute on LIBERO | ≈650 GPU-h | PEAR ≈20,000 (Fig. 5c); PEAR+Harness ≈3,200; +length penalty ≈1,700 |
| Mean tokens / response | 106 | PEAR 4,670 · PEAR+Harness 4,574 · +length penalty 164 |
| Per-turn inference delay | ≈1 s (<1 s) | PEAR ≈14.6 s · PEAR+Harness ≈14.0 s · +length penalty ≈1 s |
| RoboDojo General Pickup (in-domain, after SFT only) | 90.0% (45/50; 36/40 on layouts unseen in SFT) | PEAR 71.2% after RoboDojo RL |
| RoboLab-120 zero-shot (base+harness → SFT → SFT+RL) | 20.0 → 42.1 → **50.8%** | PEAR 37.3 · Cosmos3-Nano-Policy 36.8 · π0.5 28.0 · direct RL (no SFT) 45.0 |
| Real FR3, 5 tasks × 10 trials | **35/50 (70%)** | Qwen3.8-27B + same harness 9/50 (18%) |
| MMMU / RealWorldQA / ERQA | 80.78 / 81.83 / 64.25 | Base 80.70 / 84.10 / 68.50 · PEAR 81.00 / 83.70 / 66.50 |

*Paper Figs. 1, 4, 5; Tables 1–2; Sections 4.1–4.4. All PEAR, π0.5 and Cosmos numbers are copied from PEAR or the RoboLab leaderboard, not re-run.*

![LIBERO RL performance and efficiency](figs/fig5-rl-efficiency.webp)
*Paper Fig. 5: (a) LIBERO training success, (b) response length (log scale), (c) estimated RL GPU-hours, (d) per-turn delay*

![Real-robot demos](figs/fig6-real-robot.webp)
*Paper Fig. 6: handwritten equation (A), Tower of Hanoi (B), and the five quantitatively evaluated tasks (C–G)*

{{video: https://roboterax.github.io/Fast-RUA/assets/demos/tower-of-hanoi.mp4 caption="Project page: zero-shot Tower of Hanoi on the FR3 (7 moves, ~3.5 min)"}}

## What matters: ablations and the PEAR comparison

- **Harness vs no harness, same RL recipe.** The most controlled experiment in the paper: PEAR's direct RL at xhigh effort, run with and without the Fast-RUA harness. At LIBERO update 30, PEAR + harness is at roughly 65% vs below 20% with PEAR's original interface, and RL compute drops from ≈20,000 to ≈3,200 GPU-hours. The harness alone also lifts the untrained base model from 5.4% to 20.0% on RoboLab-120 and from 1.6% to roughly 20% on LIBERO. **But the harness does not shorten reasoning**: responses stay at 4,574 tokens and latency at ≈14.0 s.
- **What actually makes it fast.** Either a CoT length penalty (penalise responses over 400 tokens) or concise SFT brings responses to 164 / 106 tokens and latency to ≈1 s. Per the paper, the penalty variant needs more updates (converged at 80 vs 30) and more compute (≈1,700 vs ≈650 GPU-h). Direct RL without SFT reaches 45.0% on RoboLab vs 50.8% for SFT → RL.
- **Scale.** Same SFT data, RoboLab-120: Qwen3.5-4B 18.3%, Qwen3.5-9B 30.8%, Qwen3.8-27B 42.1%. The 9B SFT model already beats π0.5 (28.0%) and LIBERO-only PEAR (22.1%).
- **Benchmarks in common with [[pear]].** LIBERO (but different metrics, see below), RoboLab-120 (comparable: 50.8 vs 37.3), RoboDojo General Pickup (different protocols), and MMMU/RealWorldQA/ERQA. Fast-RUA reports nothing on LIBERO-Pro, LIBERO-Plus or the full RoboDojo benchmark; it uses LIBERO-PRO as SFT data. The real-robot results are on a different robot (single-arm FR3 vs PEAR's dual-arm YAM) and different tasks, so they are not comparable.
- **Other agents.** Fast-RUA does not run [[rax]], [[aspire]], GPT-6 Astra or Claude Fable on any of its benchmarks. GPT-6 Astra appears as the SFT teacher, as the 80.6% LIBERO reference copied from PEAR, and as "≈10 s" response time in Fig. 1 (no source or setup given). Claude Fable 5.2, RAX and ASPIRE are cited only in the related work.

> [!question] Where does PEAR's "≈20,000 GPU-hours" come from?
> Figs. 1 and 5c put PEAR at ≈20k RL GPU-hours, the Introduction says "estimated to require 30,000 H100-equivalent GPU-hours", and PEAR itself reports ~50,000 H100-equivalent for its actual run (30,000 estimated with its current infrastructure). One possible reading is the LIBERO share (225 of 340 steps) of the 30k estimate, which is ≈19.9k (my calculation), but the paper doesn't say. Fast-RUA's own GPU type is also not stated.

> [!question] Which "direct RL" scores 45.0% on RoboLab?
> Section 4.3 says "direct RL achieves a success rate of 45.0% on RoboLab" right after describing the length-penalty variant; Fig. 4c labels it "Qwen3.8 27B direct RL". It is unclear whether this is the PEAR+Harness run (xhigh, ~14 s per turn) or the length-penalty run (≈1 s), which matters for whether SFT is needed at all.

## Limitations (per the authors)

- Concise non-thinking responses trade away deliberation; hard planning and failure recovery may need more reasoning. They propose per-turn adaptive reasoning.
- Discrete Python tool calls are poorly suited to continuous force control and dynamic or dexterous skills (e.g. deformables); learned low-level policies could be exposed as callable skills.
- Dependence on the 3D perception tools makes execution sensitive to RGB-D noise, occlusion, reflective surfaces and calibration drift.

## Claude's Take

> [!claude] The headline "88.76% vs 74.4% vs 80.6%" compares different metrics
> The 88.76% is a point on the **training** curve after 30 RL updates, from a model that was already SFT'd on **1,240 GPT-6 Astra trajectories from LIBERO-PRO** (perturbed LIBERO). In Fig. 5a the Fast-RUA curve already starts at about 70% at RL step 0. PEAR's 74.4% and GPT-6 Astra's 80.6% are **evaluation** numbers (2,000 episodes) from a model trained without any demonstrations. The section header calls LIBERO "Unseen Tasks", but the RL itself runs on the four LIBERO suites. The same applies to "30× fewer GPU-hours": it counts only the RL updates, not SFT training or the cost of collecting Astra traces, and it divides by a PEAR figure (≈20k) that matches neither Fast-RUA's own text (30k) nor PEAR's report (~50k). The like-for-like held-out number is **RoboLab-120: 50.8% vs PEAR's 37.3%**. That is still a solid gain at ~1/40 the tokens per move, and it's the number I'd quote.

> [!claude] "Zero-shot, unseen" real-world tasks: the released checkpoint says otherwise
> The paper describes the real-robot policy as "simulation-trained Fast-RUA" deployed zero-shot on "five unseen real-world tasks", and says the Tower of Hanoi shows "generalization well beyond simulation training". But the repo's `docs/real_robot.md` says the real-robot checkpoint is a **different model, Fast-RUA-27B-Real**. Its SFT mix adds **11 custom FR3-aligned simulation task families**, including Tower of Hanoi (14 episodes), marker in mug, solve tile equation, open/store/close drawer and object classification, plus RoboLab data. The repo also ships per-task **skill prompts** (`--task-skill hanoi_three_disks`, etc.) with step-by-step procedures. So "no real data" is true, but "unseen tasks" is not: these are sim-to-real transfers of trained task families with task-specific prompting. Whether the 9/50 base-model baseline got the same skill prompts isn't stated. Fifty trials with a single baseline is also thin. There is no PEAR, frontier-model or VLA comparison on hardware.

> [!claude] The real contribution is the harness result, and SFT matters less than the framing suggests
> The genuinely informative experiment is the controlled one: **PEAR's own RL recipe with and without the harness** (roughly 65% vs <20% at update 30; ≈3.2k vs ≈20k GPU-h). It is direct evidence against PEAR's harness-free thesis, at least for sample efficiency. On speed, though, Fig. 5 shows that a plain **length penalty** already gets ≈1 s latency and 164 tokens without any teacher. SFT's marginal value is about 1k GPU-hours and 45.0 → 50.8 on RoboLab (if that 45.0 is the penalty run; see the question above). Meanwhile SFT makes the "open, locally deployable" agent depend on **GPT-6 Astra traces**: the open model is distilled from the frontier model it is meant to replace. The fair summary vs [[pear]]: tools + short outputs buy a large speed/compute win and better held-out RoboLab, while PEAR remains the only one of the two with a demonstration-free recipe and robustness evaluations (LIBERO-Pro/Plus).

> [!claude] The forgetting claim is overstated
> The text says general performance "declines by less than 3%", but ERQA drops **4.25 points** (68.50 → 64.25, about 6% relative) and RealWorldQA 2.27. Both drops are roughly double PEAR's (−2.0, −0.4), and ERQA is the embodied-reasoning benchmark most relevant here. These numbers are from "a separate Fast-RUA SFT checkpoint" even though Table 1 and Fig. 1 label the row "Fast-RUA" and the caption says "SFT+RL pipeline". There are no confidence intervals (PEAR gives paired 95% CIs). Also note that "<1 s" depends on the serving stack: the repo's default is TP=2 vLLM, and sub-second decoding is listed as needing an optional DFlash2 drafter, the same kind of speculative decoding PEAR used to get its own ~4.3 s per round. The paper's PEAR latency of ≈14.6 s is a different measurement from PEAR's 4.3 s.

## Discussion Log

- **2026-12-07**: Initial write-up.
- **2026-12-09**: Finished reading. Verdict: interesting but low-hanging fruit. The ingredients (tool harness, concise teacher-distilled SFT, short binary-reward GRPO) are each standard, and the controlled harness-vs-no-harness RL comparison is the most informative result. Background on SFT/GRPO for this paper: [[sft-grpo-primer]].
- **2026-12-09**: Repo configs (via [[fast-rua-zhihu]], checked against the repo): the RL is PEAR's recipe (bypass-mode REINFORCE with GRPO advantages, DAPO filter, score centering, no KL, no clipping, token-mean, lr 1e-6, 128 × 8) plus an 80% skip of solved initial states; SFT drops every turn whose code raised an error.

## My Notes

## Related Work to Read

- **RUA harnesses**: Hexashell (universal harness for robot coding agents); RobotUse (allocating computation, context and decisions); "Democratizing robot-use agents: a unified harness with open models" (Yuan et al.); ORA; OpenRUA; Harness VLA; CaP-X; Embodied Turing Machines
- **Post-training robot agents (concurrent)**: [[pear]]; CaPtain; AgenticRoboRL; "Pretraining knows what, simulation teaches how" (ZAP); "Fewer tokens, better action" (concise GPT-6 Astra robot agents)
- **Frontier RUAs**: Astranomy; Galbot, "Systematically exploring GPT-6 Astra as embodied policies"; "An unexpected robot policy" (GPT-6 Astra on RoboDojo)
- **Code-generation agents**: [[rax]]; [[aspire]]; Code as Policies; VoxPoser; CodeAct
- **Reasoning-length control**: L1; O1-Pruner; Kimi k1.5
- **Benchmarks**: LIBERO, LIBERO-PRO, RoboLab, RoboDojo, RoboTwin 2.0, RoboCasa365

## TODO

- [ ] In the repo, check whether the Table 2 base-model baseline ran with the same `--task-skill` prompts as Fast-RUA-27B-Real, and whether a held-out LIBERO evaluation of Fast-RUA-27B-RL exists
- [ ] Read "Democratizing robot-use agents" (Yuan et al.) and CaPtain for harness-based post-training numbers on RoboLab/LIBERO
