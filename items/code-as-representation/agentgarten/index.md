---
type: paper
title: "AgentGarten: Code Worlds for Evolving Agents"
short: AgentGarten
authors: [Jiawei Chi, Shangchen Miao, Zhiyuan Shi, Kailu Wu, Hanyang Wang, Weiliang Chen, Qiyu Dai, Chengyang Li, Jinshan Ren, Jun Gao, Mingsheng Long, Yueqi Duan, Jiangran Lyu, Jialong Wu, Fangfu Liu]
year: 2026
venue: arXiv (MirroS technical report)
arxiv: https://arxiv.org/abs/2610.12374
website: https://mirros-lab.github.io/agent-garten/
code: https://github.com/MirroS-Lab/AgentGarten
categories: [code-as-representation, world-action-model, agentic-robotics]
keywords: [executable world representation, neural renderer, world model, video diffusion model, autoregressive video generation, distribution matching distillation, playbook, self-improvement, frontier VLM, hide-and-seek]
tldr: Builds "code worlds" in which a simulator or game engine owns all state and rules, and a shared real-time neural renderer (Cosmos 3-Nano distilled with "Adversarial Forcing") turns the engine's depth or normal maps into the frames an agent sees, at 36.5 frames/s on one H100. A pretrained agent that sees only those frames and keeps Markdown playbooks between rounds builds shelters in hide-and-seek by round 4 and uses ramps by round 10 (self-play RL, ≈25M and ≈100M episodes), and improves from round 1 to 4 in four more worlds, with one episode per round.
status: to-read
tier: B
tier_why: "Engine owns state, a neural renderer makes it look real; an interesting architecture, thin evidence"
idea: assets-as-code
added: 2026-12-09
reviewed:
cover: figs/fig1-teaser.webp
related:
  - id: code-as-world
    note: Same MirroS group; Code-as-World recovers executable worlds from video, AgentGarten authors them and adds a neural renderer so agents can act inside them (cited as [40])
  - id: harnesseval-w
    note: Companion MirroS report on agentic evaluation of generated visual worlds; the renderer quality here is only judged qualitatively
  - id: ctrl-world
    note: The contrast case; Ctrl-World keeps world state inside generated video, AgentGarten keeps it in an engine and uses video only for appearance
  - id: robotuse
    note: Same "persistent Markdown playbook refined between episodes" mechanism, used there for robot control
  - id: hexashell
    note: Same idea of distilling earlier runs into short Markdown skill files for a frontier agent
  - id: aspire
    note: Also accumulates verified lessons in a shared Markdown skill library, but over robot programs and with a success check
  - id: embodied-turing-machines
    note: Same bet on explicit, code-held state instead of state implicit in a learned model
---

## Summary

### Problem

Agents learn only what their environments let them practice. The paper wants environments that are both **faithful** (consistent state, rules and dynamics) and **realistic** (observations that look like real video).

- Simulators and game engines are faithful but need expensive 3D assets to look diverse.
- Video world models look real, but their state lives in generated frames, so it cannot be inspected, edited or tested.

### Core idea: split state from appearance

A **code world** is a scene program run by an engine, plus a shared **neural renderer**.

- The engine holds the state and executes the rules.
- It exports only geometry (colorized depth or surface normals) to the renderer.
- The renderer paints frames from that geometry, an appearance reference image, a caption and its own visual history.

The transition never reads a rendered frame. Rendering errors can mislead the agent, but they cannot corrupt the world state.

![Paper Fig. 1: code worlds with diverse appearances and tasks (top) and evolving hide-and-seek agents (bottom).](figs/fig1-teaser.webp)

### Contributions

1. The **code-world framework**: engine state + structured conditions + one shared real-time renderer for any compatible engine.
2. **Adversarial Forcing**, a distillation recipe for a few-step, block-causal video renderer (exact replay + real-data GAN loss with exact R1/R2).
3. A study of **evolving agents**: a pretrained agent that sees only rendered frames improves over rounds by writing playbooks, in hide-and-seek and four more worlds.

## Method

{{viz: viz/pipeline.html height=820 caption="The code-world loop and the renderer's training stages, plus where the time goes in one served block (click the boxes; drawn by Claude from Fig. 2–7, Tables 2 and 5)"}}

### The loop

$$(s_{t+1}, \pi_{t+1}) = f_p(s_t, \pi_t, a_t), \quad c_t = h_p(s_t, \pi_t), \quad x_t = R_\theta(x_{<t}, c_{\le t}, x_0, y)$$

- $f_p$ is the engine transition; $h_p$ exports the visible geometry $c_t$.
- $R_\theta$ renders frame $x_t$ from history, conditions, reference $x_0$ and caption $y$.
- A recorded state trajectory can be re-rendered in another style or from another camera without changing what happened.

![Paper Fig. 2: interaction and rendering in a code world.](figs/fig2-code-world-loop.webp)

### Building a world

A coding agent writes the scene program.

| Input | How the world is built |
|---|---|
| Single image | SAM 3 masks, Depth Anything 3 depth and intrinsics, WildDet3D boxes, SAM 3D meshes; the agent fits them and extends unseen rooms. The image is $x_0$. |
| Text | The agent writes the scene from primitives and engine assets; an image editor turns the first render into $x_0$. |
| Both | Refinement loop: probe-camera rollouts plus engine checks (contact, collision clearance, occlusion), then repairs. |

Only coarse geometry is needed, because the renderer supplies materials and textures.

### Renderer backbone and conditioning

- Backbone: the video (GEN) stream of **Cosmos 3-Nano** (36 layers, width 4096); the text (UND) stream and the Wan VAE stay frozen.
- Geometry tokens and RGB tokens are concatenated in one sequence and share all Transformer layers (no channel concatenation, no ControlNet branch).
- Conditions are pooled 4× per axis: 28 condition tokens vs 390 RGB tokens per latent frame at 480 × 832.
- Training randomly keeps depth or normals, drops both with p = 0.1, blurs texture, warps alignment and adds latent noise, so engine maps and estimated maps look alike.

### Three training stages

| Stage | What it does |
|---|---|
| 1 · Geometry conditioning | Fine-tune bidirectional Cosmos 3-Nano on video + estimated depth/normals. Becomes the frozen teacher. |
| 2 · Teacher-forcing adaptation | Block-causal generation; each block has a clean copy (history) and a noisy copy (target) in one sequence. |
| 3 · Adversarial Forcing | Few-step student trained on its own rollouts (DMD) + exact replay + real-data GAN loss. |

Training data mixes DL3DV-10K scenes, OpenDV driving, internet gameplay/navigation/robot video and a few rendered scenes. All stages run on 32 H100s.

### Adversarial Forcing in detail

**Exact replay.** Self Forcing stores history in a detached KV cache, so later losses never train how history is written. A second differentiable pass fixes that.

- The prior method (Self Gradient Forcing) replays with one full-sequence FlexAttention call, which drifts numerically from the rollout.
- AgentGarten replays block by block with the same SDPA calls, shapes and grouping, so the replay is bitwise identical.

**Real-data adversarial loss.** A trainable head on frozen-teacher features (layers 11, 23, 35) acts as a discriminator with the R3GAN relativistic loss.

- R1/R2 penalties normally need double backward, which FlashAttention does not support.
- With the backbone frozen, one VJP plus one JVP plus an explicit head JVP give the exact penalty gradient, with no approximation.

### Serving

- Bounded KV cache: a permanent sink (starting with $x_0$) plus a FIFO window of recent frames (served: 5 sink + 44 recent latent frames).
- Past the 61-frame training horizon, cached keys are re-rotated (top-aligned RoPE).
- Custom Triton kernels, CUDA graphs and a distilled tiny decoder replace `torch.compile` and the full VAE decoder.

### Agents and playbooks

| | Hide-and-seek | Four further worlds |
|---|---|---|
| Agent | GPT-6 Astra (ref. [32]) | Not named per world |
| Sees | First-person rendered frames only | Rendered frames only |
| Acts | Short Python programs (move, grab) | Batches of fixed-duration actions |
| Memory | Per-role library of one-lesson Markdown skill files | Playbook per round |
| Round | 5 games | 1 episode |
| Rounds | At least 10 (total not stated) | 4 |

Each round starts fresh conversations that receive the task file plus every earlier playbook. No weights are updated.

## Key Results

### Renderer

| Measure | Result |
|---|---|
| Replay error vs rollout | 0 (bitwise) vs 3.99% relative L2 for SGF-style replay |
| Replay forward time | 2.79 s vs 2.95 s (−5.4%) |
| Replay peak memory | 50.92 vs 50.83 GiB (+0.2%) |
| One 16-frame block, wall time | 438.8 ms (Transformer 414.4 ms) |
| Throughput | 36.5 frames/s at 480 × 832, one H100 |
| Self Forcing vs Adversarial Forcing | Qualitative only (Fig. 8, 30 s rollouts) |

### Agents

{{viz: viz/rounds.html height=640 caption="Round-by-round outcomes in four worlds and the hide-and-seek milestones (Paper Tables 3 and 4)"}}

| World | Measure | R1 | R4 |
|---|---|---|---|
| Companion dog | Engagement score | 13 | 19 |
| One-lane bridge | Seconds until both cars arrive (lower is better) | 71 | 41 |
| Herding | Score out of 100 | 60 | 88.3 |
| Quarry loader | Score out of 100 | 30 | 90.9 |

Hide-and-seek: hiders built a shelter by round 4 and seekers crossed a wall with a ramp by round 10. Self-play RL in Baker et al. needed ≈25M and ≈100M episodes for those milestones.

![Paper Fig. 10: self-play RL vs pretrained agents in a code world, and three emergent behaviors.](figs/fig10-hide-and-seek.webp)

![Paper Fig. 12: round 1 vs round 4 in the four further worlds.](figs/fig12-four-worlds.webp)

## Limitations (per the authors)

### Conditioning interface

- Dense depth/normal videos are redundant; pooling them loses thin structures, narrow gaps and small contact changes.
- Geometry misses state: a symmetric object can spin with no change in depth or normals.
- Color, material and identity live only in visual history, which can forget them after long occlusions.
- Generated frames "need not perfectly realize the supplied state".

### Scaling

- Every world in the report was built one at a time.
- No automatic check yet that a new world is solvable from what the agent sees and worth practicing in.
- Playbooks are per world and short; many worlds would need keep/merge/drop decisions for lessons.

## Claude's Take

> [!claude] The architecture is the contribution, not the agent numbers
> Putting all state in an engine and making the video model "render only" is a clean answer to the main weakness of video world models.
> Rendering errors cannot corrupt the world, rollouts can be replayed and re-styled, and one renderer serves every engine. That design, plus the bitwise replay and exact R1/R2 tricks, is what will transfer.

> [!claude] "4 rounds vs millions" is not a sample-efficiency result
> The abstract calls it "a substantial gain in learning efficiency", but Sec. 5.2 says the opposite: different paradigms, "rather than a direct sample-efficiency ratio".
> The RL agents started from random weights; GPT-6 Astra already knows what ramps and walls are. The fair reading is "a frontier model can ground its priors through rendered frames within a few games".

> [!claude] The round curves are single episodes with no control
> Table 4 has one episode per round and no rerun, so it cannot separate playbook gains from luck. Quarry goes 30 → 0 → 30 → 90.9, herding 60 → 90.1 → 87.6 → 88.3.
> There is no "same agent, no playbook" baseline, and no rendered-vs-engine-view ablation. The trend is suggestive, not measured.

> [!claude] Renderer fidelity is never measured against the state
> The whole point is that the agent sees only rendered frames, yet there is no number for how often a frame misrepresents the state (a missing object, a wrong pose).
> Renderer quality is shown only as Fig. 8 side-by-sides. This is exactly what [[harnesseval-w]], from the same group, is built to evaluate.

> [!claude] "Real time" matters for humans more than for agents
> 36.5 frames/s is real throughput, but one 16-frame block still takes ~0.44 s, and the world pauses while agents think (all task files say so).
> So the speed matters for browser play by people and for wall-clock cost of agent runs, not for the agents' reaction time.

> [!question] Which agent ran the four further worlds, and how long was the hide-and-seek run?
> Only hide-and-seek names the agent (GPT-6 Astra, ref. [32]). The paper says the hide-and-seek run "contains several rounds of five games each" but not the total number of rounds, nor any win rates per round.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- Baker et al. 2019, "Emergent Tool Use from Multi-Agent Autocurricula" (the hide-and-seek reference point)
- Self Forcing and Self Gradient Forcing (the distillation this extends)
- DMD2 and R3GAN (the adversarial and R1/R2 ingredients)
- Code World Model, Programmable World Model, Oneira (other "agent writes the state, video model renders it" systems)

## TODO

- [ ] Check the GitHub repo for per-round playbooks and whether a no-playbook baseline exists
- [ ] Compare with [[harnesseval-w]] once read: can it score renderer fidelity to engine state?
