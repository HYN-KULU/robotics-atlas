---
type: paper
title: "Real2Worlds2Real: Scaling Self-Improving Agentic Real2Sim2Real for Robot Manipulation"
short: Real2Worlds2Real
authors: [Jinzhong Gu, Jiakai Chen, Xinyi Cao, Yan Shen, Hangke Sui, Shutian Zheng, Xiang Xiao, Haoran Lu, Fan Xu, Lu Shi, Daochen Shi, Ruihua Zhang, Wei Zhan, Masayoshi Tomizuka, Ruihai Wu]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.31098
website: https://real2worlds2real.github.io/
code: https://github.com/real2worlds2real/real2worlds2real
categories: [simulation-real2sim, agentic-robotics]
keywords: [real-to-sim, sim-to-real, coding agent, harness, digital twin, digital cousins, system identification, data generation, DAgger, skill library, self-improvement, dexterous hand]
tldr: "A GPT-6 Astra coding agent in a tool-orchestration harness turns RGB images or video into a digital twin, expands it into diverse 'digital cousins', calibrates physics against the video, then picks its own way to make a policy (code-as-policy, RL, MPC, ACT/Diffusion Policy + DAgger) and stores what worked as reusable skills. On 8 real tasks (Dexmate + Sharpa hands, 30 trials each) it beats PolaRiS/SimFoundry twins and ASPIRE/ENPIRE, e.g. Gear 93.3% vs 60.0% best Real2Sim baseline; physics-from-video error 4.2% vs 25.4% for Claude Opus 5.5 asked directly."
status: to-read
tier: A
tier_why: "Representative: an agent turns RGB into twins and 'digital cousins', then picks how to make the policy; Table 1(a) is the persuasive part"
idea: agentic-real2sim
added: 2026-12-11
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: jiakaichen-real2worlds2real
    note: Co-first author Jiakai Chen's announcement thread on X
  - id: agentic-real2sim2real
    note: Same idea and almost the same name, but a different group (Kaifeng Zhang / Yunzhu Li vs Ruihai Wu / Tomizuka, Berkeley + NVIDIA). That one has one coding agent, one MuJoCo twin, ACT, 5 zero-shot tasks; this adds cousins, physics calibration, multiple policy-learning routes and cross-task skills. Neither cites the other
  - id: cleo
    note: Same "agent builds the sim, trains the policy, leaves the loop" thesis; Cléo distills into π0.5 with sim + real DAgger, this one trains ACT/DP and uses sim-only DAgger from its own planners
  - id: robosimstudio
    note: Newton-based sim toolkit that a coding agent edits; this paper also uses Newton (with PhysX) but wraps the whole twin → cousins → policy pipeline in the agent
  - id: simsure
    note: Complementary; SimSure verifies that assets behave correctly in sim, while this harness checks its own assets with task-specific contact/joint/deformation tests
  - id: robocodeverse
    note: Also a coding agent writing Blender assets and verifying them in a physics loop; RoboCodeVerse scales generic articulated assets, this one rebuilds a specific observed scene
  - id: code-as-world
    note: Agent writes and verifies a simulated world from real video; here that is stage 1 of a longer pipeline that ends in a real-robot policy
  - id: aspire
    note: Baseline in Table 1(b); also a coding agent with a distilled skill library, but its output is the program itself
  - id: enpire
    note: Baseline in Table 1(b); agentic policy self-improvement on real hardware instead of in reconstructed sim
  - id: libero-pro
    note: The long-horizon skill-reuse experiment (52.9% → 82.2% as the library grows) is on LIBERO-Pro Long
  - id: cap-x
    note: CaP-Agent0 is the prior code-as-policy baseline that stays ≤ 8% on LIBERO-Pro Long
  - id: galatea
    note: Same corresponding author (Ruihai Wu) and Tomizuka, also Sharpa hands; GALATEA grounds generated videos in sim, this grounds real captures
---

## Summary

**Problem.** Real2Sim2Real usually means a fixed pipeline: reconstruct one scene, train in it, deploy. It breaks when geometry, physics or the task change, and one twin gives little diversity.

**Idea.** Hand the whole loop to a general coding agent (GPT-6 Astra) inside a *tool-orchestration harness*:

- **World building**: RGB images or video → editable digital twin (Blender-scripted objects + mesh/Gaussian-splat background) → many *digital cousins* (new objects, layouts, materials, lighting) → physics calibrated against the input video.
- **Policy development**: the agent chooses how to get a policy: code-as-policy with grasp optimization + cuRobo, state-based RL with agent-written rewards, MPC, or ACT / Diffusion Policy on generated demos, plus DAgger or an RL decorator.
- **Self-improvement**: procedures that passed verification are written down as "personal skills" and reused on later tasks.

**Main results.**

- On 8 precision tasks on a real Dexmate robot with Sharpa hands, it matches or beats refining with extra real-world interaction.
- Diversity scaling: success on unseen scenes keeps rising with the number of worlds.
- Skill reuse halves world-building tokens and lifts LIBERO-Pro Long from 52.9% to 82.2%.

{{video: https://real2worlds2real.github.io/assets/media/demo.mp4 caption="Project page overview video"}}

## Method

![Paper Fig. 1: the agent connects world building (twin, cousins, simulation, physics calibration) to policy development (data generation, RL, imitation learning, model-based planning).](figs/fig1-overview.webp)

The harness gives the agent a shared workspace and three levels of written guidance:

| Level | What it holds |
|---|---|
| Core principles | Prioritize the task, separate observed from inferred properties, verify against evidence |
| Task workflows | Procedures and acceptance criteria for twin / cousin / physics stages |
| Specialist skills | Geometry & cameras, shape & appearance, experiment design, functional checks |
| Personal skills | Written by the agent itself from past runs; loaded on later tasks |

There is no fixed order of tool calls. Tools include SAM3, COLMAP, VGGT, Blender, 3DGS, PhysX and Newton.

![Paper Fig. 3: world building. Left, digital twin (analysis, object modeling as Blender code, refinement with contact tests, scene construction); middle, digital cousins (keep joints and support, vary objects and scenes); right, physics calibration (recover motion, simulate trials, compare and refine).](figs/fig3-world-building.webp)

**Verification is execution-based.** A cap must actually thread, a lid must actually open, a container must keep its contents. Failures go back to the agent as diagnostics.

**Physics calibration.** When an interaction video exists, the agent designs simulation trials that vary friction, mass or damping, replays them, aligns the simulated trajectory with the observed one, and refines.

**Policy routes.** Planners (code-as-policy, RL, MPC) serve either as the policy or as an expert that generates demos. Because they plan from the current state, they can also label the states a learned policy visits. That makes DAgger possible in sim without a human.

![Paper Fig. 2: self-improvement. World and policy skills are refined by feedback and reused or composed on new tasks.](figs/fig2-self-improvement.webp)

## Key Results

{{viz: viz/results.html height=560 caption="Real-robot Table 1, Stack Cups scaling (Fig. 4), twin/seen/unseen generalization (Table S1) and physics-from-video (Table 3)"}}

**Real robot** (Table 1, 30 trials per cell; Dexmate + Sharpa hands):

| Comparison | Best baseline | Real2Worlds2Real |
|---|---|---|
| (a) Gear insertion | Real-world training 86.7%, PolaRiS 60.0% | 93.3% |
| (a) Tissue retrieval + wiping | Real-world training 60.0% | 70.0% |
| (a) Bottle-cap tightening | Real-world training 93.3% | 93.3% |
| (b) Nut tightening (5 turns) | ASPIRE 63.3% | 73.3% |
| (b) Cup stacking | ASPIRE / ENPIRE 80.0% | 100.0% |

**Scaling** (Stack Cups, Diffusion Policy in sim):

- Demos: 1,000 → 66% seen / 52% unseen; 2,000 → 76% / 49%. More demos plateau.
- DAgger from the 2,000-demo policy: 87% / 73%.
- Worlds at fixed 1,000 demos: 10 worlds → 17% unseen, 1,000 worlds → 71%.

**World fidelity** (Table 2, real captures from Fruits, HOPE-Video, ARKitScenes):

| Metric | PolaRiS | Ours w/o agent | Ours |
|---|---|---|---|
| PSNR ↑ | 21.5 | 12.3 | 23.8 |
| Visible-surface F@1cm ↑ | 0.037 | 0.002 | 0.108 |
| Stability ↑ | 0.28 | 0.10 | 0.63 |
| Support recall ↑ | 0.16 | 0.47 | 0.58 |

**Skill reuse** (Fig. 5):

- Lemon-cutting world: tokens to pass verification fall from 28.1M to 13.9M with 3 prior skills; SSIM 0.925 → 0.929.
- LIBERO-Pro Long (20 tasks × 50 initial states): 52.9% → 82.2% as the library grows from 0 to 136 skills. Mean over all candidate programs (no selection): 44.1% → 69.1%.
- π0.5 and CaP-Agent0 without a library stay ≤ 8%.

## Limitations (per the authors)

The paper has no limitations section. It does note two caveats itself:

- Task coverage differs across methods in the physics-calibration table, so the aggregates are not like-for-like.
- In Table S1 the baselines get no DAgger refinement because their generators cannot label policy-visited states; the comparison is of complete pipelines.

## Claude's Take

> [!claude] The real contribution is the planner-as-expert, not the "agent"
> The cleanest number in the paper is Table S1: MimicGen trains in the *same* scenes and still trails by 26–28 points. The authors attribute this to two things their control programs give: per-state grasp/placement planning (more diverse demos) and expert labels at policy-visited states (DAgger: 49% → 73% unseen). Both come from having a state-based planner inside a faithful sim. That is classic privileged-expert distillation; the agent's job is building the sim well enough for it to work.

> [!claude] Table 1(a) is an apples-to-apples test of world quality, and it is persuasive
> Same ACT init, same RL-decorator refinement, same data budget, twins only (no cousins) from the same videos. Under that control, beating PolaRiS on Gear by 33 points is about reconstruction of task-critical geometry (SimFoundry's gear has no teeth). Beating *real-world* refinement is plausibly the paper's own explanation: sim gives more object placements per unit of data.

> [!claude] Read the diversity curve carefully
> 17% → 71% unseen from 10 → 1,000 worlds is at fixed 1,000 demos, so at 10 worlds the same budget is spread over very few scenes, and the unseen-scene test is exactly where that should hurt. It shows diversity matters at this data budget; it does not show diversity beats more demos. Also, two of the five x positions on each curve are not stated in the text, only plotted.

> [!claude] The physics table compares an iterative loop to one-shot guesses
> 4.2% vs 25.4% (Claude Opus 5.5 asked once) is a loop with simulation replay against single-pass inference. The fair takeaway is "closing the loop with a simulator beats guessing", which is the same lesson as [[robocodeverse]] and [[simsure]]. Garcia et al.'s 3702% error suggests that baseline was not well suited to these tasks.

> [!claude] Same name, different lineage from Agentic Real2Sim2Real
> [[agentic-real2sim2real]] (Kaifeng Zhang, Chao-Yuan Wu, Yunzhu Li) is not cited and is not this group. The closest earlier work from this group is [[galatea]] (Ruihai Wu, Tomizuka, Sharpa hands). The overlap shows how fast "coding agent runs the whole Real2Sim2Real loop" became a crowded idea: also [[cleo]], [[code-as-world]], ARSTAG.

> [!question] Which policy route produced each real-robot result?
> Table 1(b) reports "Real2Worlds2Real" as one row, but the agent chooses among code-as-policy, RL, MPC and imitation per task. The paper says Nut benefits from "scripted execution plus a closed-loop policy", yet does not list which route (or which visuomotor model) was deployed on each of the 8 real tasks, nor the agent's token/compute cost for policy development.

## Discussion Log

- **2026-12-11**: Initial write-up.

## My Notes

## Related Work to Read

- ARSTAG (arXiv 2609.24563): staged-agent Real2Sim2Real, resamples layouts after failed rollouts
- Agentic Real2Sim (arXiv 2607.19190): episodic twins from robot recordings with stage critics
- PolaRiS (arXiv 2512.16881) and SimFoundry: the Real2Sim baselines in Table 1(a)
- DexAgent (arXiv 2609.35318): agentic human2sim2robot for dexterous hands with a self-evolving tool library

## TODO

- [ ] Check the released code for which policy route was used on each real task and the agent's cost per task
- [ ] Compare against [[agentic-real2sim2real]] and [[cleo]] on the same axis: what the agent builds vs what it trains
