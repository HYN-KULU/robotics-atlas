---
type: paper
title: "Hybrid Particle-Voxel Dynamics for Multimodal 3D World Simulation"
short: 3D World Simulator
authors: [Jimmy Wang, Yifan Chou, Kaifeng Zhang, Yixuan Wang, Binghao Huang, Tao Yu, Saleh Nabi, Yunzhu Li]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.04492
website: https://jwang771.github.io/3dworldsimulator/
code: https://github.com/jwang771/3d-world-simulator
categories: [world-action-model, force-tactile]
keywords: [world model, interactive world model, point cloud, Gaussian splatting, visuotactile, novel view synthesis, policy evaluation, synthetic data, model predictive control, deformable object manipulation]
tldr: "An action-conditioned world model whose state is a small 3D voxel latent encoded from fused RGB-D + tactile point clouds. A 3D U-Net steps the latent forward and a particle-voxel decoder turns it into Gaussians (any camera view) and tactile particles, at 50 Hz. It beats 2D video and 3D particle baselines on all ALOHA metrics (PSNR 23.24 vs 20.59; object Chamfer 11.52 vs 15.97), and sim-vs-real policy scores correlate at r = 0.86–0.97."
status: to-read
tier: B
tier_why: "3D voxel latent state with touch; one state, many sensors"
idea: wm-evaluation
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: interactive-world-sim
    note: The 2D predecessor from the same lab (Yixuan Wang, Yunzhu Li); same recipe of latent dynamics + data generation + policy evaluation, now in a 3D voxel latent. IWS is a baseline here and scores worst on PSNR
  - id: 3d-vitac
    note: Same group's earlier idea of representing touch as 3D points next to vision points; here the world model predicts those tactile points
  - id: vt-wm
    note: Another visuotactile world model, but in 2D latent space (Cosmos + Sparsh-X) and used for CEM planning
  - id: omnivta
    note: Predicts future touch with a diffusion world model to drive a policy; 3D World Simulator predicts touch as spatially placed particles instead
  - id: ctrl-world
    note: 2D video world model used for policy evaluation and synthetic data; the 2D design this paper argues against
  - id: worldlabs-atlas
    note: Both end in 3D Gaussians you can render from any view; Atlas generates static scenes, this model rolls out action-conditioned dynamics in a fixed workspace
  - id: real2sim-eval
    note: Same lab's physics-based route to policy evaluation (Gaussian splats + PhysTwin spring-mass twins); r = 0.90–0.94 sim–real, vs 0.86–0.97 here with a learned 3D model
  - id: worldlabs-r2s2r
    note: World Labs' reconstructed-simulation engine for training and evaluating policies; the same goal with a non-learned dynamics core
  - id: code-as-world
    note: Opposite end of the explicitness scale; Code-as-World writes named physics into MuJoCo code, this model keeps an unnamed voxel latent
---

## Summary

### Problem

Most action-conditioned world models predict **2D video**. They look good, but nothing forces two camera views, or frame 10 and frame 200, to agree on the same 3D scene.

3D particle world models (PGND, PointWorld) do keep geometry, but they need **point tracking** for supervision and cannot render photorealistic images for a visuomotor policy.

### Idea

Make the world state a **3D voxel latent** and decode everything from it.

- Encode a fused RGB-D (+ tactile) point cloud into a small voxel grid.
- Learn dynamics directly on that grid, conditioned on robot actions.
- Decode the grid into particles that each carry a 3D Gaussian, so any camera can be rendered.
- Represent **touch as particles** too, sitting where the fingertip pads are.

### Contributions

1. **3D World Simulator**: an action-conditioned, multimodal 3D world model for long-horizon, interactive rollouts.
2. **Hybrid particle-voxel dynamics**: voxel latent for prediction, particles for detail, with no object slots or correspondences.
3. **Uses**: synthetic data for visuo-tactile, multi-view and novel-view policies; policy evaluation; MPPI planning with a model pre-trained on Deform360.

![](figs/fig1-overview.webp)
*Paper Fig. 1: one 3D rollout gives rendered RGB-D from any view, tactile signals at the fingertips, and covers six ALOHA tasks.*

## Method

{{viz: viz/pipeline.html height=640 caption="3D World Simulator architecture: autoencoder, latent dynamics, configs per dataset (click a block; drawn by Claude)"}}

![](figs/fig2-architecture.webp)
*Paper Fig. 2: (a) hybrid particle-voxel autoencoder; (b) 3D latent dynamics model rolled out autoregressively.*

### Input

- Each point has xyz, RGB and one **tactile channel** (7 values).
- ALOHA: FoundationStereo depth from 3 static RealSense D455 stereo cameras, plus 2 wrist D405s, fused and cropped to the workspace.
- Tactile points: FlexiTac pads, placed by forward kinematics.

### Autoencoder (trained first)

| Part | What it does |
|---|---|
| Sparse voxel encoder | Average points per voxel, strided sparse 3D convs → 8-channel latent (32 × 16 × 32 on ALOHA) |
| Voxel decoder | Transposed 3D convs; predicts occupancy at 3 resolutions |
| Particle head | Small MLP turns each occupied voxel into particles, 2 refinement stages |
| Each particle | Position + Gaussian (colour, anisotropic scale, rotation, opacity, SH degree 1) |

Loss = voxel occupancy (BCE) + local Chamfer and colour + rendering (L1, SSIM, LPIPS on RGB; L1 on depth) + **subsample consistency**. The last one asks two random subsamples of the same cloud to encode to the same latent.

### Dynamics (trained second, on frozen latents)

- **3D U-Net**: 3D convs downsample to an 8 × 4 × 8 grid, then 4 pairs of spatial attention and causal temporal attention.
- **Input**: 5 history latents + the action (MLP embedding; optional per-gripper heatmap channels).
- **Output**: the next latent in **one forward pass**. No diffusion, no flow matching.

Three tricks for long rollouts:

1. Train on **K-step autoregressive rollouts** with a discounted loss (γ = 0.95).
2. Grow K with a curriculum (like scheduled sampling).
3. Add noise σ ~ U(0, 0.4) to history latents and tell the model σ.

### Composition

The model covers only a fixed workspace (0.52 × 0.32 × 0.28 m on ALOHA). Around it they compose:

- a scanned room as background Gaussians,
- kinematic Gaussian robot models for arm parts outside the box,
- unseen arms, after fine-tuning a head that labels robot / object / table.

### Cost

About **16 h** each for the autoencoder and the dynamics model on **one RTX 5090**. The project page reports **50+ FPS** rollouts on an RTX 5090; the paper says 50 Hz.

## Key Results

{{viz: viz/results.html height=560 caption="Prediction metrics (Tables 1–2), policy training (Fig. 6, read off the figure) and sim–real correlation (Fig. 7)"}}

### Setup

| | ALOHA | Deform360 |
|---|---|---|
| Robot | ALOHA bimanual + FlexiTac on each fingertip | Bimanual tactile grippers |
| Tasks / data | 6 tasks, ~200 episodes (~2 h) each | 198 objects, 1,980 sequences, 215+ h, 41 cameras |
| Modelled | Robot + object + table + touch | Object points only |
| Eval horizon | 200 open-loop steps | 150 open-loop steps |

The six ALOHA tasks: Part Assembly, Cloth Folding, T Pushing, Box Packing, Rope Threading, Marker Insertion.

### Prediction quality (ALOHA, mean of 6 tasks)

| Method | PSNR ↑ | LPIPS ↓ | Depth δ<1.25 ↑ | Object CD ↓ | Tactile L1 ↓ |
|---|---|---|---|---|---|
| Cosmos | 18.51 | 0.441 | 0.833 | 16.64 | 0.135 |
| Robot4DGen | 20.59 | 0.340 | 0.790 | 15.97 | 0.128 |
| IWS | 12.59 | 0.562 | 0.791 | 17.69 | 0.207 |
| ParticleFormer (best particle) | – | – | – | 20.23 | 0.151 |
| **3D World Simulator** | **23.24** | **0.240** | **0.913** | **11.52** | **0.081** |

- Best on all 7 metrics in Table 1.
- On **Deform360 held-out objects**, it keeps the best geometry (CD 12.1 vs 13.4 mm) but is worse on images (PSNR 14.8 vs 15.6 for ParticleFormer). The authors' reason: particle baselines move pre-fitted splats; this model has to generate appearance.

![](figs/fig6-policy-training.webp)
*Paper Fig. 6: real-world success of policies trained on 100 real demos (dark) vs 100 simulator demos (light), mean over ACT, DP, π0.5 and Cosmos Policy.*

### Policy training on simulated data

Three tasks, each testing one capability:

| Task | Tests | Policy input |
|---|---|---|
| Part Assembly | Simulated touch | Right wrist camera + tactile |
| Cloth Folding | Multi-view consistency | Front + wrist cameras |
| T Pushing | Novel viewpoint | One camera never seen in world-model training |

Read off Fig. 6 (no table in the paper, ±0.02):

| Task | Real data | Simulator data |
|---|---|---|
| Assembly, with touch | ≈0.81 | ≈0.68 |
| Assembly, no touch | ≈0.17 | ≈0.18 |
| Cloth Folding | ≈0.95 | ≈1.00 |
| T Pushing, novel view | ≈0.84 | ≈0.68 |

### Policy evaluation

![](figs/fig7-correlation.webp)
*Paper Fig. 7: success in the simulator vs the real world, one point per policy checkpoint, 20 trials each.*

- Pearson r: **0.958** (Part Assembly), **0.965** (Cloth Folding), **0.859** (T Pushing).
- Policies: ACT, DP, π0.5 and Cosmos Policy, several checkpoints each.

### Planning on unseen objects

![](figs/fig8-planning.webp)
*Paper Fig. 8: MPPI with the Deform360-pretrained model on four unseen objects and an unseen single-arm ALOHA; final Chamfer distance to target 0.024–0.047.*

The paper shows one rollout per object. It reports no success rate.

## Limitations (per the authors)

The paper has no limitations section. Points it raises along the way:

- The model is **limited to a fixed workspace**; larger scenes need composed background assets.
- On held-out Deform360 objects, **image quality is worse** than particle baselines.
- Future work: more diverse environments, multi-room scenes and mobile manipulation.

The project page adds that cloth may look odd if the arms move into regions absent from the training data.

## Claude's Take

> [!claude] The real contribution is "one state, many sensors"
> The headline numbers are a modest PSNR win. The more useful thing is the interface.
> - One predicted 3D state can be rendered from a **wrist camera, a new camera or a tactile pad**.
> - So you can train a policy on a camera that never existed during data collection (the T Pushing novel view).
> - A 2D video model would have to be retrained per camera, or would drift between views.

> [!claude] "Comparable to real data" holds on 2 of 3 tasks
> Reading Fig. 6:
> - Cloth Folding is at parity (≈1.00 vs ≈0.95).
> - Assembly with touch is ≈0.68 vs ≈0.81, and T Pushing ≈0.68 vs ≈0.84.
> - The error bars nearly touch, but 100 demos and a mean over four policies is a small sample.
> - The appendix blames the novel view itself for the T Pushing drop, but the real-data policy saw the same novel view.

> [!claude] The IWS baseline number needs care
> IWS scores PSNR 12.59 here, worst of all, versus 25.82 in its own paper.
> - Here it was retrained to also predict depth and to concatenate a latent per view (Appendix C.3), on different tasks.
> - The two papers share authors (Yixuan Wang, Yunzhu Li), so this is not a hostile reimplementation.
> - Still, the gap says more about "2D model forced to do multi-view depth" than about IWS on its home turf. See [[interactive-world-sim]].

> [!claude] Deterministic dynamics, stochastic world
> The dynamics model regresses the next latent with MSE, a single prediction per step.
> - That is what makes 50 Hz possible.
> - But it cannot represent several possible outcomes (a rope that may or may not slip). IWS chose a consistency model partly for this.
> - Expect blur or averaging in genuinely ambiguous contact events. The paper does not test for it.

> [!claude] Touch is the most novel part, and the least measured
> Tactile prediction gets one number (L1 0.081 vs 0.128) and one policy experiment.
> - Assembly without touch drops to ≈0.17, so simulated touch clearly carries signal for that task.
> - There is no per-task tactile breakdown and no check that predicted contact timing is right.
> - Compare 2D-latent touch prediction in [[vt-wm]] and [[omnivta]].

> [!question] What does the "50 Hz / 50+ FPS" cover?
> The paper says "interactive, long-horizon, multimodal prediction at 50 Hz"; the project page says "50+ FPS ... on an RTX 5090".
> Neither says whether that includes Gaussian rendering of several views and the tactile decode, or only the latent step.

> [!question] Units and statistics in the tables
> - Table 1 does not give units for Chamfer distance; Table 2 says mm.
> - Fig. 7 uses Clopper-Pearson intervals, which assume binary success. Cloth Folding and T Pushing use mask IoU > 0.6 thresholds, so that fits; it is not stated how many checkpoints each r uses.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- Particle-Grid Neural Dynamics (PGND; Zhang, Li, Hauser, Li, RSS 2025): Kaifeng Zhang's particle-grid model, the closest 3D baseline, and the MPPI code used here.
- PointWorld: scaling 3D world models for in-the-wild manipulation (Huang et al., CVPR 2026).
- Deform360: a multi-view visuotactile dataset for deformable world models (Li et al., ECCV 2026).
- FlexiTac: low-cost open-source tactile sensing (Huang & Li, 2026): the sensor used.
- RoboPack: tactile-informed dynamics for dense packing (Ai et al., 2024).

## TODO

- [ ] Try the online demo (jwang771--3dws-demo.us-east.modal.run) and check behaviour outside the training distribution
- [ ] Check the code for what the 50 Hz figure includes (latent step vs full multi-view render)
