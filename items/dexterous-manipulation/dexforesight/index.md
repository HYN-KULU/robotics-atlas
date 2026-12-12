---
type: paper
title: "DexForesight: Grounding Dexterous Policies with Implicit Spatial Foresight"
short: DexForesight
authors: [Zhongxi Chen, Yi Yang, Xinyi Chen, Mingzhe Ye, Yaping Li, Zhihong Liu, Congsheng Xu, Haonan Wang, Zhijie Deng]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.11166
website: https://dexforesight.github.io/
code:
categories: [dexterous-manipulation, world-action-model]
keywords: [dexterous hand, world action model, world model, VLA, GR00T, predictive visual representation, representation alignment, teacher-student distillation, bimanual manipulation, spatial grounding]
tldr: "Trains an action-conditioned 'spatial world model' on training-only signals (offline stereo depth, URDF hand points via forward kinematics, demonstrated future controls) to predict 3D hand-point flow and DINOv3 feature changes, then freezes it and aligns a VLA's learnable policy queries to its world queries; at deployment only the policy runs (RGB + language + state, +3 ms). It lifts GR00T N1.7 from 49.4% to 60.5% on 11 DexJoCo tasks and reaches 58.3% on three real Sharpa-hand tasks vs 50.0% for WLA."
status: to-read
tier: B
tier_why: "Distill a spatial world model into the policy instead of attaching it"
added: 2026-12-10
reviewed: 2026-12-10
cover: figs/fig1-overview.webp
related:
  - id: shape
    note: Same Sharpa / SJTU-Sharpa lab, same 22-DoF Sharpa Wave robot; SHAPE adds a training-only target (FAST tokens) to the backbone, DexForesight a training-only teacher (world queries). Both drop the extra signal at deployment
  - id: sala
    note: Same lab; SALA uses latent actions to bring human video into the policy, DexForesight uses a frozen world model to bring depth and hand kinematics into it
  - id: touchwam
    note: Also reports 11 DexJoCo tasks, but as a full world action model; its π0.5 row (36.7%) is close to DexForesight's (35.1%), which helps place 60.5% on a common scale
  - id: vpp
    note: Uses a video predictor's features to condition a policy; DexForesight distills predictive features into the policy so no predictor runs at test time
  - id: vpp2
    note: The explicit-future end of the spectrum (predict whole video events, then act); DexForesight is the implicit end
  - id: wam-ttt
    note: Another way to put predictive structure inside a dexterous policy (fast weights updated by video prediction at test time)
  - id: 3d-world-simulator
    note: Action-conditioned 3D world model on point clouds + touch used as a simulator; DexForesight's 3D world model is only ever a training-time teacher
  - id: wm-craftnet
    note: Sharpa; also feeds a world model's latent state into a dexterous policy (RSSM → PPO), but runs the world model at deployment
  - id: t-rex
    note: Same robot family (two 22-DoF Sharpa Wave hands); T-Rex attacks occlusion and contact with touch, DexForesight with kinematic hand points during training only
  - id: dap
    note: Same robot (Sharpa North); DaP needs no training at all, DexForesight is a training-time recipe for a VLA
---

## Summary

**Problem.** A dexterous policy needs *spatial foresight*: how the hand and the scene will change under its actions. Fingers are often hidden from the cameras during a grasp.

World action models (WAMs) learn this by predicting the future, but that costs two things:

| Cost | Why it hurts dexterity |
|---|---|
| Depth or 3D input at test time | Needs an online, temporally consistent depth pipeline |
| Decoding the future at every step | Compute spent on texture and background that don't matter for the grasp |

**Idea.** Learn the foresight in a separate teacher that is allowed to see everything (depth, hand kinematics, the future actions), then copy its features into the policy's latents. Only the policy is deployed.

**Contribution.**

- An action-conditioned spatial world model trained on ~370 h / 60 tasks, predicting **3D hand-point motion** (occluded fingers included, via forward kinematics) and **visual feature changes**.
- **Query alignment**: policy queries are pulled toward the frozen world queries and condition the action expert.
- 60.5% on 11 DexJoCo tasks (base GR00T N1.7 49.4%) and 58.3% on three real tasks (best baseline 50.0%), at +3 ms latency.

{{video: https://dexforesight.github.io/media/overview-original.mp4 caption="Project page: overview video"}}

## Method

![Paper Fig. 2: the spatial world model (left) learns action-conditioned hand flow and visual dynamics; its world queries supervise the policy queries (right), which condition the action expert.](figs/fig2-architecture.webp)

{{viz: viz/pipeline.html height=650 caption="Pipeline in three phases: train the world model, train the policy against it, deploy the policy alone. Click a box for details (drawn by Claude; numbers from the paper)"}}

### The teacher: spatial world model

| Part | What it is |
|---|---|
| Backbone | Initialized from RynnBrain; RGB, language, robot-state and hand-point history in |
| Depth (training only) | Real: StereoAnyVideo on recorded stereo, 100 h subset. Sim: MuJoCo render. OmniVGGT tokens enter by cross-attention after layers 2, 6, …, 26 |
| Depth routing | Token-wise softmax router before layers 4, 8, …, 28 mixes the current state with earlier injection outputs (after Attention Residuals) |
| Hand geometry | Fixed points on URDF links, placed by forward kinematics; encoded by Point-BERT |
| World queries | N learnable queries reading layers 12, 20, 28, then conditioned on the demonstrated controls |
| Future slots | K = 4 offsets, one per 4-frame bin of a 16-frame window; future-horizon dropout |
| Targets | Hand flow: F = P<sub>t+δ</sub> − P<sub>t</sub> per hand point. Visual: change in pooled frozen DINOv3 features |

The controls U<sub>t</sub> are inputs, not targets. They tell the teacher *which* future to model; hand motion and visual change are what it predicts. No future depth is ever needed.

$$L_{world} = L_{hand} + \lambda_v L_{visual} + \lambda_c L_{context}$$

### The student: policy queries

N learnable queries read the policy VLM's hidden layers and are projected into world-query space. Their projected copies are appended to the action expert's context.

$$L_{policy} = L_{action} + \lambda_{align}\big(L_{token} + \beta L_{relation}\big)$$

- **Token loss**: 1 − cosine between each policy query and its teacher counterpart.
- **Relation loss**: match the two N×N query-similarity matrices.
- The policy never sees U<sub>t</sub>, so this is an auxiliary target, not a reconstruction of the teacher.

### Data and training

![Paper Fig. 3: ~369 h of real-robot data in five categories, and the three training stages.](figs/fig3-data-training.webp)

| Category | Hours |
|---|---|
| Spatial arrangement | 167.5 |
| Tool use | 69.7 |
| Deformable objects | 56.8 |
| Assembly | 53.6 |
| Rotation | 21.4 |
| **Total** | **369** |

Three stages: warm-up → dynamics pretraining (no depth) → depth injection on a 100 h subset covering the three evaluated categories.

## Key Results

![Paper Fig. 4: real setup (Sharpa North, two 22-DoF Sharpa Wave hands) and sim setup (Franka + 16-DoF Allegro).](figs/fig4-setup.webp)

{{viz: viz/results.html height=560 caption="Results: DexJoCo (Table 1), real robot (Table 2 + no-depth row), ablations (Table 4), and the foresight probe on deployed features (Table 3)"}}

### Simulation: 11 DexJoCo tasks, 100 trials each

| Method | Single-arm | Bimanual | All |
|---|---|---|---|
| π0.5 | 53.0 | 13.6 | 35.1 |
| GR00T N1.7 (base) | 61.5 | 34.8 | 49.4 |
| Fast-WAM | 60.2 | 39.8 | 50.9 |
| Cosmos3 | 59.5 | 37.4 | 49.5 |
| **DexForesight** | **76.3** | **41.6** | **60.5** |

### Real robot: 3 tasks, 20 trials each, held-out positions

| Method | Screw On Lid | Close Box | Insert Battery | Overall |
|---|---|---|---|---|
| QwenVLA (base) | 40 | 15 | 35 | 30.0 |
| GR00T N1.7 | 40 | 35 | 70 | 48.3 |
| WLA | 50 | 30 | 70 | 50.0 |
| Fast-WAM | 15 | 5 | 10 | 10.0 |
| Cosmos3 | 25 | 15 | 50 | 30.0 |
| **DexForesight** | **50** | **45** | **80** | **58.3** |

- Latency: 230.4 ms vs 227.4 ms for QwenVLA (+3.0 ms). Cosmos3 needs 930 ms just to generate its 16-frame future video.
- On the real robot DexForesight sits on QwenVLA, not GR00T. Its own base gains +28.3 pts, but over the strongest baseline the gap is +8.3 pts (5 trials out of 60).

{{video: https://dexforesight.github.io/media/tasks/screw-on-lid.mp4 caption="Screw On Lid: finger occlusion while turning (project page)"}}

{{video: https://dexforesight.github.io/media/tasks/insert-battery-trimmed.mp4 caption="Insert Battery: alignment under partial object occlusion (project page)"}}

## What matters: Ablations

All on 11 DexJoCo tasks (base GR00T N1.7 = 49.4%).

| Question | Variant | All |
|---|---|---|
| Is distillation better than adding heads? | Hand-flow head on GR00T | 53.1 |
| | DINO future-residual head | 45.5 |
| | Both heads | 49.5 |
| | Depth + AttnRes in the policy | 47.4 |
| Does the teacher need the actions? | Pre-action world queries | 52.7 |
| | Shuffled action conditioning | **41.5** |
| Which world-model parts matter? | No offline depth | 49.7 (real: 43.3) |
| | Depth as context tokens instead of fusion | 42.0 |
| | Future actions as the target instead of hand flow | 48.4 |
| | **Full DexForesight** | **60.5** |

**Probe on the deployed policy.** A linear probe from frozen policy features to future hand-point displacement:

| Horizon | DexForesight | QwenVLA action-only | Zero-motion prior |
|---|---|---|---|
| 0.13 s | 3.92 mm | 4.12 | 5.08 |
| 0.27 s | 6.33 | 7.70 | 9.79 |
| 0.54 s | **10.01** | 13.59 | 18.48 |

The gap widens with horizon (−26.3% at 0.54 s). At 0.13 s the 95% CIs overlap.

## Limitations (per the authors)

The paper has no limitations section. What it states elsewhere:

- WLA and Fast-WAM differ in architecture and training, so they are **external comparisons, not one-variable causal controls**.
- Remaining real failures match the targeted challenges: finger occlusion in Screw, partial object occlusion in Insert, lid–box geometry in Close.
- Depth injection was only trained on the three categories evaluated on the real robot (100 of 369 h).

## Claude's Take

> [!claude] The real result is "distill, don't attach"
> The cleanest evidence is the ablation block, not the baseline tables. The *same* targets (hand flow, DINO residual, depth) bolted onto GR00T as heads or inputs top out at 53.1%, and combining both heads (49.5%) is no better than the base. Routed through a frozen teacher and query alignment, they reach 60.5%. That says the teacher's action-conditioned features are a better training signal than the raw targets, which is a stronger and more transferable claim than "beats WAMs".

> [!claude] The actions do the heavy lifting in the teacher
> Shuffling the conditioning controls drops the policy to 41.5%, *below* the untouched base (49.4%); removing them (pre-action queries) gives 52.7%. So most of the +11 pts needs queries that encode "what happens if you do *this*", and wrong pairings actively hurt. It's close to privileged-teacher distillation: the teacher sees the future controls, the student only the present.

> [!claude] Read the real-robot margin carefully
> 58.3 vs 50.0 is 35/60 vs 30/60 successes, with 20 trials per task and per-task differences of 0–2 trials. The baselines also run on different backbones (WLA on QwenVLA + Wan, GR00T N1.7 on its own). The +28.3 pts over the QwenVLA base is large, but QwenVLA alone is weak here (Close Box 15%), and GR00T N1.7 fine-tuned the standard way already gets 48.3%.

> [!claude] Where 60.5% sits on DexJoCo
> TouchWAM reports the same 11 DexJoCo tasks: π0.5 at 36.7% (DexForesight's table: 35.1%), ME-Dex 1.0 at 65.3%, TouchWAM at 80.4%. If the protocols match, DexForesight improves its base a lot but is not the benchmark's state of the art; the paper only compares to π0.5, GR00T N1.7, Fast-WAM and Cosmos3. The bimanual split is also where it barely moves: 41.6% vs 39.8% for Fast-WAM.

> [!question] Same DexJoCo protocol as TouchWAM?
> DexForesight uses 100 trials per task and doesn't name a DexJoCo configuration; TouchWAM uses 50 episodes per task under "rand-obj". The π0.5 rows are close (35.1 vs 36.7) but the per-group numbers differ (bimanual 13.6 vs 20.0), so cross-paper comparison is only indicative.

> [!question] How large is N, and which VLM layers do the policy queries read?
> The paper says "N learnable queries" and "selected hidden layers" without giving N, the layer indices for GR00T N1.7 / QwenVLA, or λ<sub>align</sub>, β, λ<sub>v</sub>, λ<sub>c</sub>. No appendix or code is available.

## Discussion Log

- **2026-12-10**: Initial write-up.

## My Notes

## Related Work to Read

- **FLARE** (Zheng et al., 2025): implicit world modeling inside a robot policy, the closest prior to "learn foresight without decoding it".
- **Fast-WAM** (Yuan et al., 2026): do WAMs need test-time imagination? A baseline here; it skips future generation at inference.
- **WLA** (Yang et al., 2026): world-language-action model from the same group; the strongest real-robot baseline.
- **Spatial Forcing** (Li et al., ICLR 2026): aligns VLA features with a 3D foundation model, the scene-only version of this idea.
- **DexJoCo** (Wang et al., 2026): the simulation benchmark.

## TODO

- [ ] Check whether DexJoCo's leaderboard lists DexForesight and under which configuration, to place 60.5% against TouchWAM's 80.4% and ME-Dex 1.0's 65.3%
- [ ] Read FLARE to see how much of query alignment is new versus implicit world modeling with a stronger teacher
