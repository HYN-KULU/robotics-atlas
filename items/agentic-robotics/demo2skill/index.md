---
type: paper
title: "Demo2Skill: Equipping Robo-Use Agents with Dexterous Skills through Demonstration and Simulation"
short: Demo2Skill
authors: [Zijian Xiao, Jinkun Hao, Yibin Liu, Zipeng Ye, Zilin Zhou, Zihan Gao, Yuchen Xie, Ran Yi]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.39453
website: https://orangerangeangenge.github.io/Demo2Skill/
code: https://github.com/OrangeRangeAngeNge/Demo2Skill
categories: [agentic-robotics, dexterous-manipulation, simulation-real2sim]
keywords: [coding agent, real-to-sim, egocentric video, human video, motion retargeting, dexterous hand, skill library, robot-use agent, data generation, sim-to-real]
tldr: "A coding agent turns one egocentric human video into a MuJoCo scene written as code (grounding, Blender edits, physics checks), adapts the human hand motion to a robot hand by editing per-operation control programs under simulation feedback, and packages the result as a callable skill. It reaches 83.3% sim task success on 12 EgoDex clips (Do as I Do 50.0%). π0.5 trained on 500 sim rollouts per task gets 8/11, 5/11 and 6/11 on real tasks, and one generated grasp skill lifts a Qwen 27B agent from 1/11 to 8/11 on thin-rimmed bowls."
status: to-read
tier: B
tier_why: "Agentic real-to-sim applied to dexterous human video; the new twist is a coding agent replacing trajectory optimization as the retargeter, on small evaluations"
idea: agentic-real2sim
added: 2026-12-12
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: do-as-i-do
    note: Main baseline for reconstruction, retargeting and EgoDex execution; Demo2Skill replaces its sampling-based retargeter with an agent editing programs
  - id: string
    note: "Same shape: a coding agent watches one human demo and rehearses it in simulation; STRING keeps physical schemas, Demo2Skill keeps callable skills"
  - id: dap
    note: "Another route to dexterous skills for an agent: DaP composes teleop contact snippets, Demo2Skill synthesizes trajectories from human video"
  - id: real2worlds2real
    note: Representative of agentic real-to-sim; Demo2Skill does the same video → sim → randomize → policy loop for dexterous hands
  - id: agentic-real2sim2real
    note: Agentic real-to-sim-to-real with a simpler gripper setup and ACT policies
  - id: code-as-world
    note: Scene as executable code recovered from video; Demo2Skill uses the same representation for interactive scenes
  - id: galatea
    note: "Video → hand–object trajectories → sim tracking, with an RL tracker instead of an agent"
  - id: dex-x
    note: Human video → retargeted Sharpa trajectories → RL teacher with simulated touch
  - id: rax
    note: Cited as skill-retaining robot agent; RAX compiles exploration into programs, Demo2Skill compiles demonstrations into skills
  - id: aspire
    note: Cited skill-discovery agent that Demo2Skill's skill library extends to dexterous motion
  - id: spar
    note: Same company (Meituan), unrelated approach (native robot model without a harness)
---

## Summary

**Problem.** Robot-use agents (an LLM writing robot programs) can store reusable skills, but dexterous motion is hard to write from scratch. Egocentric human videos contain the right priors (where to touch, how the object moves, what each hand does). Using them needs two things that existing pipelines struggle with:

- an **interactive scene** recovered from occluded video (scale, finger clearance, working joints);
- **cross-embodiment adaptation** when tracking the human hand directly fails.

**Core idea.** Represent both the **scene** and the **robot motion** as code, and let a coding agent edit them against two kinds of evidence: the video and simulation feedback. A failed contact becomes a specific program edit (move the wrist, bend one finger, fix a hinge), not a failed optimization.

**Contributions** (Meituan + SJTU):

| Stage | Output |
|---|---|
| Agentic code-based real-to-sim | Editable MuJoCo scene + a growing **physical modeling skill library** (bolt threads, hinges, springs, cords) |
| Agent-driven trajectory synthesis | Robot-hand trajectories that keep the demo's contacts and goal |
| Dexterous skill acquisition | A **callable skill** + randomized rollouts as VLA training data |

![Demo2Skill overview](figs/fig1-overview.webp)
*Paper Fig. 1. Overview: real-to-sim reconstruction, real-to-sim-to-real execution, π0.5 trained only on sim, and skill-assisted Qwen 27B inference.*

## Method

{{viz: viz/pipeline.html height=720 caption="Pipeline (drawn by Claude): click each stage and use for details"}}

**Stage 1: real-to-sim as code.**

- VGGT, MoGe3 and SAM3D give an initial camera, layout, shape and scale.
- In Blender, the agent compares renders with many video frames, zooms into the interaction region, and edits meshes and textures.
- In MuJoCo, it replays the demonstrated interaction. Collisions, missing finger clearance or wrong joints trigger more edits.
- Mechanism recipes that worked (helical coupling for a bolt, spring return torque for pliers) go into a skill library and are retrieved for later scenes.

![Agentic code-based real-to-sim](figs/fig2-real2sim.webp)
*Paper Fig. 2. Grounding, Blender refinement, MuJoCo verification, and the physical modeling skill library.*

**Stage 2: trajectory synthesis.**

- **Video orchestration** splits the demo into operations: reach → grasp → pull open. Each has hand roles, contacts to keep, and a goal (e.g. door hinge 90° ± 10°).
- **Hand transfer** fits 21 landmarks and maps them to robot wrist poses and joint targets. If the whole hand is off, the agent moves the wrist; if only one fingertip misses, it adjusts that finger.
- **Contact-aware refinement** closes fingertip gaps on the mesh, then replays physics trials, checking object state and grip slip.
- Each operation starts from the grasp the previous one actually produced.

**Stage 3: skills.** The verified program becomes a skill that keeps:

- the order of operations;
- the contact requirements;
- the success condition.

Wrist targets, grasp configuration and timing stay adjustable. The agent then randomizes object geometry, rolls the skill out, and edits it when it fails. Successful rollouts double as training data.

![Trajectory synthesis and skill acquisition](figs/fig3-trajectory-skill.webp)
*Paper Fig. 3. Video orchestration, hand trajectory transfer, contact-aware refinement, and randomized rollout.*

## Key Results

{{viz: viz/results.html height=450 caption="Results: retargeting/execution, real robot, and reconstruction (paper Tables 1–3, Figs. 6–7)"}}

| Result | Demo2Skill | Best baseline |
|---|---|---|
| Object reconstruction F-5, DexYCB / HOI4D / OakInk2 (25 videos each) | **57.46 / 66.80 / 61.99** | Any6D 46.30 / Do as I Do 65.00 / Do as I Do 49.84 |
| Retargeting success, OakInk2 (25 videos) | **92%** (23/25) | Do as I Do 88% (22/25) |
| Task success in sim, EgoDex (12 sequences) | **83.3%** | Do as I Do 50.0%, CHORD 41.6% |
| Motion generation time, EgoDex | 18.6 min | Do as I Do 21.1 min, CHORD 1618.8 min |
| Hand self-penetration rate, EgoDex | **15.29%** | CHORD 68.99%, Do as I Do 77.49% |
| Same EgoDex tasks on Wuji / Shadow / Sharpa Wave | 83.3% on all three | – |

**Real robot.** The robot is a Gento Luna V2.0 with two 22-DoF Sharpa Wave hands, and each task gets 11 trials.

- **π0.5 trained only on sim**: 500 rollouts per task, all started from a phone video. It gets 8/11 on pick & place, 5/11 on bimanual pouring and 6/11 on in-hand spraying.
- **Skill reuse**: Qwen 27B in a generic pick-and-place framework with a five-finger pinch. Adding the generated thin-rim grasp skill takes grasp success from 3/11 to 9/11 and full-task success from 1/11 to 8/11.
- **Direct replay**: six tasks (insertion, sweeping, squeezing, pouring, screwing, pick & place), shown as image sequences with no success rates.

{{video: https://orangerangeangenge.github.io/Demo2Skill/assets/qwen-unstack-3x.mp4 caption="Project page: Qwen 27B unstacking bowls with vs without the generated skill (3× speed)"}}

**Skill refinement in sim.** Four skills start at 11 of 61 randomized cases and reach 55 of 61. A separate 60-case test gives 33/60 with action references vs 0/60 without them.

![Skill coverage during refinement](figs/fig8-skill-coverage.webp)
*Paper Fig. 8. Coverage rises from 11 to 55 of 61 cases as the skills are updated (red markers).*

## Limitations (per the authors)

The paper has no limitations section. Two scoping statements:

- The 0/60 "without demo" result is "under the tested budget".
- Direct real-robot execution is shown only qualitatively.

## Claude's Take

> [!claude] The real idea: the agent is the retargeter
> Do as I Do, SPIDER and CHORD treat the human hand as a reference trajectory and optimize toward it. Demo2Skill gives the motion to a coding agent as a program split into operations. The agent edits whichever piece failed: wrist route, one finger, timing, or the scene itself.
>
> The self-penetration numbers fit this: 15% vs 69–77%, and 3–5% on Wuji and Shadow. Gap-closing on the mesh is an explicit step here. That is the transferable lesson, more than the skill library.

> [!claude] The baseline numbers don't match the Do as I Do paper
> Here SPIDER MJWP gets 24% on OakInk2 and Do as I Do 88%, on 25 videos. [[do-as-i-do]] reports SPIDER at 0.72 and its own full method at 0.81 on 1,352 OakInk2 clips.
>
> The protocols are clearly different: "task success" here vs retargeting success there, and 25 videos vs the full set. So the 92% vs 88% margin says little. The 24% SPIDER row looks low for the same optimizer.

> [!claude] "Robo-use agents get dexterous skills" rests on one skill, one object family
> The headline real agent result is a thin-rim bowl grasp, 1/11 → 8/11, against a deliberately generic pinch grasp.
>
> That shows a specialised grasp beats a generic one. It does not show that agents can now retrieve and compose many demo-derived skills. The four-skill coverage curve and the 33/60 vs 0/60 test are in simulation, and the paper never says how the "without demo" agent was budgeted.

> [!claude] The sim-only π0.5 result is the most useful number
> 500 sim trajectories per task, generated from a phone video, give 45–73% on real bimanual and in-hand tasks with no real data. That is the same claim as [[real2worlds2real]] and [[worldlabs-r2s2r]], now on 22-DoF hands.
>
> It has no baseline, though: no other data source and no real-teleop policy. With 11 trials, a 95% interval on 6/11 spans roughly 25–80%.

> [!question] Which model is the coding agent?
> Neither the paper nor the project page names the LLM behind the agent that edits scenes and trajectories. Only the downstream agent (Qwen 27B, "Qwen 3.8 27B" in Fig. 1) is specified.
>
> The agent model is what drives most of this pipeline, so the omission makes the results hard to reproduce or compare with [[string]] or [[real2worlds2real]].

## Discussion Log

- **2026-12-12**: Initial write-up.

## My Notes

## Related Work to Read

- **Video2Sim2Real** (Han et al., arXiv 2606.08828): full-stack dexterous skill acquisition from a single human video; the closest prior pipeline.
- **CHORD** (Zhu et al., arXiv 2607.00033): contact-wrench guidance from human demos; a baseline here.
- **MARC** (Yang et al., arXiv 2610.33060): the same group's articulated-object code generation, likely the base of the mechanism library.
- **Video2World** (Tang et al., arXiv 2610.04432): a benchmark for coding agents building interactive scenes from embodied video.

## TODO

- [ ] Check the released code for which LLM runs the agent and how many agent iterations a scene/trajectory takes
- [ ] Compare the OakInk2 protocol here with Do as I Do's 1,352-clip evaluation
