---
type: paper
title: "Code as Worlds: Agentic Discovery of Executable World Representations for Physical Reasoning"
short: Code-as-World
authors: [Hanyang Wang, Yimo Cai, Weiliang Chen, Jiawei Chi, Haowen Sun, Qiyu Dai, Yi-Hsin Hung, Xingzhuo Guo, Jinshan Ren, Runmao Yao, Ziwei Liu, Mingsheng Long, Yueqi Duan, Jun Gao, Jiangran Lyu, Fangfu Liu, Jialong Wu]
year: 2026
venue: arXiv (MirroS technical report)
arxiv: https://arxiv.org/abs/2608.27549
website: https://mirros-lab.github.io/code-as-world/
code: https://github.com/mirros-lab/code-as-world
categories: [code-as-world, world-action-model]
keywords: [executable world representation, code as world model, agentic discovery, real-to-sim, inverse simulation, MuJoCo, quantitative physical reasoning, VLM, GRPO, QuantiPhy]
tldr: Represents a physical scene as executable code (objects and physical parameters, dynamics, camera/appearance) and recovers it from text or real video with an LLM agent that proposes, simulates in MuJoCo, renders, verifies and refines the world. The verified worlds then label world-space VQA for training a VLM, which reaches 55.4 MRA on QuantiPhy at 9B (vs 54.8 for Gemini-3.1 Flash) and 58.6 with a 27B reasoning variant.
status: to-read
rating:
added: 2026-12-06
reviewed: 2026-12-06
cover: figs/fig1-teaser.webp
related:
  - id: quantiphy
    note: The benchmark all of its physical-reasoning results are reported on (validation split, MRA)
  - id: aspire
    note: Cited as agentic discovery for robotics; same propose-execute-verify loop, but over robot programs instead of world models
  - id: play2perfect
    note: Both get their training signal from MuJoCo worlds; Play2Perfect builds them from CAD, this paper builds them from video or text
---

## Summary

VLMs can describe physical events but don't hold an explicit model of **what is there, how it evolves, and why**: object states, physical parameters, governing dynamics. The paper argues that each common world representation misses part of that: pixels have detail but no structure, 3D reconstruction has geometry but no mechanism, and language has semantics but no continuous quantities.

**Code-as-World** proposes **executable code** as the representation: a scene file plus a simulator SDK that together specify

- **Composition** $\mathcal{C}$: objects, geometry, metric size, mass, friction, gravity, static structures;
- **Evolution** $\mathcal{E}$: initial states, forces, events, duration;
- **Appearance** $\mathcal{A}$: camera, background, lighting, rendering / video-generation settings.

Because it runs, it can be checked against observations and edited for counterfactuals (change a velocity, a mass, the camera).

Recovering such a world from text or a real video is an inverse problem, so the paper frames it as **agentic discovery** ("abductive reasoning"): an LLM agent proposes a world, runs it in MuJoCo, renders it, compares against the evidence, and revises, for up to $K=5$ rounds. As the application, verified worlds produce **exactly labeled world-space VQA** (size, displacement, velocity, acceleration), used to train **Code-as-World-VL** with GRPO for quantitative physical reasoning on QuantiPhy.

![Code-as-World overview](figs/fig1-teaser.webp)
*Paper Fig. 1*

Also: [blog post](https://mirros.ai/blog/representing-physical-world) (MirroS).

## Method

{{viz: viz/pipeline.html height=640 caption="Evidence → discovery loop → executable world → VLM training (drawn by Claude, clickable)"}}

- **Evidence adapters.** Text → LLM extracts entities, spatial relations, events and intended outcomes; missing geometry and parameters come from physical priors and defaults. Video → SAM3 masks and tracks, VGGT-Omega depth and camera, SAM3D meshes per object. Videos come from WISA-80K, filtered to rigid-body motion and collisions with little camera motion, then manually reviewed.
- **Discovery loop** (Algorithm 1): Propose/Update $p=(\mathcal{C},\mathcal{E},\mathcal{A})$ → Instantiate to simulator parameters $\theta$ → Execute to a state trajectory $\tau$ → Render (and, for video, project to depth/masks/tracks) → Verify at key frames. Discrepancies $\Delta$ drive a **local** revision of the relevant component. Accept when the world explains the evidence "sufficiently well and parsimoniously"; reject when the budget runs out.
- **Two engines** behind one interface (Appendix B.2): an **animation engine** that is kinematic (time-varying poses) and a **physics engine** (forces, contacts, constraints). The main-paper discovery results use the animation engine.
- **Sim-to-real re-rendering** for text-driven worlds: Wan2.2-VACE plus an internal video model, conditioned on the simulator render.
- **VLM training**, two phases:
  1. SFT on 73,335 pixel-space QA pairs built from RefCOCO/+/g, RefCLEF and GOT-10K (sizes, positions, pixel velocities/accelerations).
  2. GRPO on world-space VQA from verified worlds: 1,585 text-driven + 988 video-driven samples. Reward $r = \exp\!\big(-\tfrac{|\hat y - y|}{|y|+\epsilon}\big) + \lambda_u r_\text{unit} + \lambda_f r_\text{fmt}$.

![Agentic discovery loop](figs/fig3-discovery-loop.webp)
*Paper Fig. 3*

![Controllable resimulation](figs/fig4-resimulation.webp)
*Paper Fig. 4: edited simulator rollouts (left) and their re-rendered realistic videos (right)*

## Key Results

{{viz: viz/results.html height=620 caption="QuantiPhy, data-source ablation, pixel-space and sim-to-real results (redrawn by Claude from the paper's tables, hoverable, with table views)"}}

| QuantiPhy-validation (MRA, %) | 2S | 2D | 3S | 3D | Avg |
|---|---|---|---|---|---|
| Gemini-3.1 Flash (best proprietary) | 49.4 | 47.5 | 61.4 | 61.1 | 54.8 |
| Qwen3-VL-32B (best open-weight) | 38.1 | 39.7 | 39.8 | 43.0 | 40.2 |
| Code-as-World-VL-4B | 45.4 | 55.4 | 45.8 | 56.0 | 50.6 |
| **Code-as-World-VL-9B** | 55.0 | 52.9 | 55.6 | 58.1 | **55.4** |
| Code-as-World-VL-27B (Reasoning) | 48.7 | 62.4 | 60.5 | 62.8 | 58.6 |

*Paper Table 1. MRA scores a prediction at ten relative-error thresholds (Appendix B.4); e.g. 10% error → 0.8.*

- **Data-source ablation** (Table 4): the image-space-only stage already gives 44.2 (4B) / 50.9 (9B). Adding both world sources brings these to 50.6 / 55.4, i.e. **+6.4 / +4.5**. Either source alone helps; together is best on average.
- **Pixel-space measurement** (Table 3): world-space RL also *raises* pixel-space scores. The 9B goes from 63.7 → 68.3 on RefCOCO and 47.2 → 61.9 on RefCLEF.
- **Sim-to-real re-rendering** (Table 2): realism improves a lot (JEDi 3.000 → 1.484, TRAJAN 406.9 → 185.3) while Traj-ADE stays put (1.682 → 1.677 %D). Velocity-ADE rises from 0.404 to 0.472 %D/step.
- **Discovery loop vs Best-of-5** (Fig. 5, animation engine): iterating beats independent sampling on Visual Alignment, Object IoU and Accuracy@2%D by round 4–5. It **roughly ties on Traj-ADE and stays worse on Velocity-ADE** for all five rounds. With the physics engine (Fig. 11), the loop beats Best-of-5 on all five metrics by round 5.

![Discovery loop across rounds](figs/fig5-loop-rounds.webp)
*Paper Fig. 5*

## Limitations (per the authors)

- Simulators can't capture the full range of real physics; rigid-body motion is already sensitive to terrain, contact geometry and materials. Outside the simulator's scope, the loop "may converge to a locally plausible EWR without recovering a mechanistically accurate explanation."
- QuantiPhy covers a narrow slice of physics: monocular scale calibration for size, displacement, velocity and acceleration under constrained motion. There is no rotation, deformation, occlusion, fluids or long-horizon multi-object dynamics.
- The VLM learns from the *outcomes* of discovery. Hypothesis construction, simulation, diagnosis and revision stay outside the model.
- The current implementation is rigid-body only. Fluids, cloth, fracture, etc. would need agents that can drive other simulators.

## Claude's Take

> [!claude] "Fits the video" is not "recovered the mechanism"
> Fig. 13 is the paper's own worked example: a bouncing soccer ball fitted with mass ≈ 3.68 kg (a real one is ~0.43 kg), gravity ≈ 9.23 m/s² (gravity is an *optimized* parameter in the SDK code shown), floor and ball friction 0, restitution ≈ 0.81. For a ball in free flight with no drag, mass doesn't affect the trajectory at all, and gravity trades off against launch velocity and timing. So the fit can be excellent while the parameters are wrong. That's fine for what the paper uses the worlds for (kinematic quantities like size and velocity), but it undercuts the "mechanism" framing. Verification against pixels can't make unobservable parameters observable.

{{viz: viz/fit-vs-mechanism.html height=640 caption="Illustration: two parameter sets, one trajectory (drawn by Claude; not paper data)"}}

> [!claude] The main-paper reconstructions are kinematic
> The discovery results in Fig. 5 use the **animation engine**, which describes motion as time-varying poses rather than deriving it from forces and contacts. Read off the plots, the physics-engine runs (Fig. 11) end round 5 at Traj-ADE ≈ 26 %D, Velocity-ADE ≈ 25 %D/step and Accuracy@2%D ≈ 48%. The animation engine reaches ≈ 1.7 %D, ≈ 0.46 %D/step and ≈ 75%. The velocity gap is ~55×, so large that the two experiments may use different video sets or units; the paper doesn't say, so the comparison isn't controlled. Still, the "executable mechanism" that matches real video best is, in the main results, closer to a fitted animation than a physical model.

> [!claude] Where the QuantiPhy gain actually comes from
> The headline is "beats proprietary models", but:
> - the 9B's lead over Gemini-3.1 Flash is **0.6 points** on a validation set of **159 questions** (~40 per subset) drawn from only **24 videos**, so the questions aren't independent (see [[quantiphy]]);
> - the **image-space-only** 9B already scores 50.9, far above every open-weight baseline (best: 40.2). Most of the margin comes from plain pixel-measurement SFT on 73k QA pairs. Executable worlds add +4.5 (9B) / +6.4 (4B) from only ~2.6k samples, which is real and data-efficient, but it's the smaller part;
> - per-subset ablation numbers are non-monotone (9B 3D: video-only 61.5 > full 58.1), consistent with noise at this sample size;
> - the 27B result is one sampled run at training step 60, evaluated on the same validation set. The paper doesn't say how step 60 was chosen.

> [!claude] The genuinely useful idea: a verifiable, editable world as a data and reward source
> Setting the claims aside, the pipeline (evidence adapters → LLM proposes scene code → simulate → render → compare → local edit) is a practical **real-to-sim** recipe. Its output is a simulator scene you can re-run with interventions (Fig. 4) and query for exact labels. The data-efficiency of the world-space RL stage (2.6k samples for +4.5–6.4 MRA) suggests simulator-verified labels are a strong signal. The iteration-vs-Best-of-N comparison under a matched budget is also the right control for an agentic loop. Note that the loop needs ~4 rounds before it pulls ahead.

## Connection to My Research

> [!question] Real-to-sim for insertion environments
> Could a loop like this build insertion training environments from a few demo videos (part poses, fixture geometry, rough friction) instead of hand-built CAD scenes like [[play2perfect]]? The catch: insertion success depends on clearance, friction and contact stiffness. Those are exactly the parameters that pixel-level verification can't pin down (see the identifiability point above). What extra evidence (F/T traces, tactile, joint torques) would the verifier need to make contact parameters identifiable?

> [!question] Is a kinematic "world" enough for my use?
> Their best reconstructions use the animation engine. For insertion, a kinematic replay of a demo is useless as a training environment because the policy needs contact dynamics. Does their physics-engine variant (much worse trajectory fit) degrade gracefully with small rigid parts, or does it break down exactly where precise insertion lives?

> [!question] Executable worlds as verifiable rewards
> They list "verifiable reward construction" as a use. For a general insertion framework, could an LLM write a per-task scene-and-success-check program (as code) that serves as both the sim environment and the sparse reward, similar to Play2Perfect's assembly-by-disassembly waypoints but generated from a task description?

## Discussion Log

<!-- After each discussion with Claude, append conclusions here with the date -->

- **2026-12-06**: Initial write-up.

## My Notes

## Related Work to Read

- **Code as world models**: Code World Models for general game playing; WorldCoder; Executable World Models for ARC-AGI-3
- **Code-driven physical simulation / reconstruction**: VisPhyWorld; MPMWorlds; PhysCodeBench; SceneCode; Code-as-Room; Vision-as-inverse-graphics agent
- **Physical reasoning benchmarks**: QuantiPhy; PhysBench; CLEVRER; PHYRE; Apple-pi
- **Agentic discovery**: AlphaEvolve; ASPIRE (agentic skill discovery for robotics); autoresearch
- **Perception stack**: SAM3; SAM3D; VGGT-Omega

## TODO

- [ ] Check the code release: does the video-driven world-space VQA come from the animation or the physics engine?
- [ ] Read ASPIRE (agentic skill discovery for robotics), the closest robotics follow-up in their references
