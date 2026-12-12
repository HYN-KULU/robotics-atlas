---
type: paper
title: "ODE Policy: Robot Learning via Action Dynamics, Not Actions"
short: ODE Policy
authors: [Jindou Jia, Jingliang Li, Kuangji Zuo, Tuo An, Yuxuan Hu, Mengfei Zhao, Bofan Lyu, Jiaqi Bai, Daoyuan Zhu, Hengyu Dai, Junpeng Zhang, Jianfei Yang]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.01729
website: https://ntumars.github.io/ODE/
code: https://github.com/NTUMARS/ODE-POLICY
categories: [foundation-model, reinforcement-learning, world-action-model]
keywords: [neural ODE, action representation, action chunking, imitation learning, flow matching, VLA, world action model, reinforcement learning, real-time control, LIBERO]
tldr: "Instead of predicting action values, the policy learns a vector field ȧ = f(a, s, z) and integrates each action from the previous one (chunks of 8 steps, trained through the solver, with a contractive perturbation and a small multi-modal 'diversity head'). On LIBERO it reaches 79.2% after one epoch vs 13.5% for a matched flow-matching DiT and ≤ 43.2% for any baseline, passes 85% at epoch 2 (FM-DiT: 30), and as a 13.7M head on π0.5 hits 96.0% after one epoch (FM expert 88.0% pretrained, 75.5% from scratch). It wins all 14 real tasks on four robots and lifts SuperMimic's RL return (0.885 vs 0.845)."
status: to-read
tier: B
tier_why: "Policy integrates its own previous command; curious cross-lab dexterous results, early"
added: 2026-12-10
reviewed: 2026-12-10
cover: figs/fig1-overview.webp
related:
  - id: dap
    note: Same MARS Lab (NTU) group (Jingliang Li, Daoyuan Zhu, Jindou Jia, Tuo An, Yuxuan Hu, Jianfei Yang), same Sharpa North robot and SharpaDex data; DaP needs no training, ODE Policy is a training recipe
  - id: roboagentlab
    note: Shares Jindou Jia and Jianfei Yang as co-authors; agentic layer above a policy vs a new low-level policy formulation
  - id: frs
    note: Also integrates an ODE through π0.5's action head, but in denoising time (noise → action); ODE Policy's ODE runs in the robot's physical time and replaces the flow expert altogether
  - id: mate
    note: Also attacks multi-rate execution of chunked policies, by composing diffusion policies at the fast rate; ODE Policy gets arbitrary rates by changing the integration step
  - id: rdp
    note: Slow planner + fast decoder at 24 Hz is another answer to chunk-level latency and reactivity; ODE Policy streams each integrated action as soon as it is computed
  - id: fp2
    note: Keeps π0.5 / GR00T and adds a fast controller on top; ODE Policy instead swaps the action head of π0.5, ImageWAM and GR00T N1.7
  - id: robottt
    note: Another modification of GR00T N1.7's action head (test-time-training layers for long context); ODE Policy replaces it with a ~5M vector field
---

## Summary

**Problem.** Almost every robot policy, whether trained by imitation or by RL, maps observations to *action values* at discrete control steps. The continuity of the motion has to be learned implicitly from data, and it breaks where action chunks meet.

**Idea.** Learn the *dynamics* of the action instead. A neural ODE learns a vector field over the robot's physical time:

$$\dot{a}(t) = f_\theta\big(a(t),\, s_t,\, z_t\big)$$

Each action is integrated from the previous one, so the executed trajectory is continuous by construction.

![Paper Fig. 2: direct-action policies output values per step and jump between chunks (left); ODE policy integrates a learned vector field, so chunks join into one curve (right).](figs/fig2-direct-vs-ode.webp)

**Contribution.** One formulation used in four roles, against 14 baselines:

| Role | Where it plugs in | Headline |
|---|---|---|
| Visuomotor policy | ~24M head on ResNet-18 + CLIP | LIBERO 79.2% after 1 epoch (FM-DiT 13.5%) |
| VLA action head | Replaces π0.5's 430M expert with 13.7M | 96.0% after 1 epoch (FM-R 75.5%) |
| WAM action head | ImageWAM, keeps its action transformer | 82.6% after 1 epoch (original head 24.6%) |
| RL actor | SuperMimic on a simulated G1 | Return 0.885 vs 0.845 after 3 h |

Real robots: Franka, dual-arm Galaxea R1 Lite, Sharpa North with Sharpa hands, Unitree G1 with Inspire hands (GR00T N1.7). Highest success on all 14 tasks.

![Paper Fig. 1: the four embodiment settings and the four model roles.](figs/fig1-overview.webp)

## Method

### The core contrast

{{viz: viz/action-dynamics-toy.html height=840 caption="Illustrative toy (not paper data): direct-action chunks vs an integrated field. Change the control rate, the error level, the chunk start and the contraction"}}

### Pieces

| Piece | What it does | Detail |
|---|---|---|
| Vector field | 4-layer FiLM-MLP (width 1732 on LIBERO) | Input: the current action + proprioception. Modulated by the condition $z_t$ |
| Condition | Encoder output, computed **once per chunk** | Proprioception goes into the field, not the condition (best early, Fig. 17D) |
| Chunked integration (Eq. 5) | $\hat a_{t+k} = \hat a_{t+k-1} + \int f_\theta\,dt'$, k = 0…H−1 | H = 8, RK4, one control step per integration interval |
| Path loss (Eq. 6) | MSE between the integrated path and the demo | Backprop through the solver; no adjoint, no velocity labels |
| Contractive perturbation (Eq. 7) | Shift the chunk start by δ, target $a_{t+k} + \rho^{k+1}\delta$ | ~1 cm / 0.03 rad, ρ = 0.7, half of the segments |
| Seamless chunking | Each chunk starts from the last *commanded* action | Not from the measured state, which lags behind |
| Diversity head | Samples one velocity offset ε per chunk from a K = 12 Gaussian mixture | Reads stop-gradient field features; adds $\lambda_k \odot \varepsilon$ |
| Gripper (LIBERO) | Separate 0.27M classification head | Binary signals don't suit an ODE (Sec. 9.3) |

The integrated state is the **desired action**, i.e. the target sent to the low-level controller. On LIBERO it is the current pose plus 0.05 m / 0.5 rad times the normalized command, so the command is recovered exactly.

### Training vs inference

- **Training:** start from the demonstrated $a_{t-1}$ (plus δ), integrate 8 steps, match the path. The contraction target makes the field pull nearby states back to the demonstration. Direct-action policies don't take the commanded action as input, so they have no equivalent of this.
- **Inference:** each action is sent as soon as it's integrated (streaming). The next chunk continues from the last action. The step size is chosen at deployment, so any control rate is possible.

### Multi-modality

A deterministic field averages modes, e.g. it drives straight into an obstacle between two routes. The diversity head picks a direction at the start of each chunk, and the field carries it through.

![Paper Fig. 3: the plain field averages two routes (A); the head samples an offset ε and per-step rates λ (B), tilting the whole field toward one route (C).](figs/fig3-diversity-head.webp)

Its loss uses a closed-form best offset $\varepsilon^* = (\sum_k \Lambda_k \odot e_k) \oslash (\sum_k \Lambda_k \odot \Lambda_k)$ and never sends gradient into the field. On uni-modal LIBERO it uses the component mean.

### RL variant

H = 1 and one Euler step per control step: $\hat a_t = \hat a_{t-1} + f_\theta(\hat a_{t-1}, s_t, z_t)$. SuperMimic's actor network is unchanged; its output is just read as a velocity.

Because $\partial \hat a_t / \partial \hat a_{t-1}$ contains the identity, the return's gradient reaches early actions in the 32-step imagined rollout without decaying.

## Key Results

![Paper Fig. 4: training (A), data (B) and parameter (C) efficiency on LIBERO vs FM-DiT.](figs/fig4-learning-efficiency.webp)

{{viz: viz/results.html height=660 caption="Simulation results: LIBERO learning speed, data/size grids, VLA/WAM heads, inference speed, RL actor (paper Fig. 4–8, Tables S1–S4, S7)"}}

### Visuomotor (LIBERO, 4 suites, 3 seeds)

| | Epoch 1 | Epoch 10 | Epoch 100 | Epochs to 85% |
|---|---|---|---|---|
| **ODE policy** | **79.2** | **93.9** | **93.8** | **2** |
| A2A-DiT | 42.2 | 86.9 | 85.6 | 4 |
| FM-DiT | 13.5 | 80.1 | 85.4 | 30 |
| FM-UNet / DDPM-DiT / DDPM-UNet | — | — | — | 50 / 50 / 60 |
| ACT | — | — | — | > 100 |

- **Data:** with 20 demos/task, 87.7% at epoch 100, above FM-DiT on all 50 demos (85.4%).
- **Size:** the 1.5M head reaches 92.5% at epoch 10; the 48M FM-DiT never exceeds 87.5%.
- **Speed:** a chunk of 8 in 5.7 ms with Euler, 10.8× faster than FM-DiT and ~100× faster than DDPM.
- **Generalization (LIBERO-plus, zero-shot):** 30.1% vs 22.6% after one epoch, then on par with the best baselines.
- **Multi-modality (2D, 4 routes):** 3.9× FM-DiT's mode balance after one epoch; A2A-DiT only learns the two inner routes.

### At scale

| Model | ODE head | Original head | Note |
|---|---|---|---|
| π0.5, epoch 1 | **96.0** | 88.0 (pretrained) / 75.5 (random) | 13.7M vs 430M; head 2.2 vs 31.8 ms |
| π0.5, LIBERO-plus, epoch 1 | **71.5** | 69.2 / 52.6 | 2008 shared instances |
| ImageWAM, epoch 1 | **82.6** | 24.6 | ~4× faster per chunk |
| ImageWAM, LIBERO-plus | **89.9** (ep. 10) | 81.9 (ep. 8) | best checkpoints |

### Real robots

{{viz: viz/real-and-ablations.html height=780 caption="Real robots (14 tasks), chunk-boundary smoothness, ablations, and control-rate / label-free experiments (paper Fig. 11–19, Tables S5–S8)"}}

| Robot | Tasks | ODE vs best baseline |
|---|---|---|
| Franka (40 demos, 50 epochs) | box, key, sock, block | 95/75, 90/75, 75/40, **70/20** |
| Galaxea R1 Lite | flowers, microwave, two flowers, drawer | 60/40 (dahlia), **75/20**, 55/20, 60/0 |
| Sharpa North + hand | can; cup, pills, cubes trained only on SharpaDex | 90/70; **85/0**, 85/50, **65/0** |
| Unitree G1 + GR00T N1.7 | toy to sofa, microwave | 60/35, 70/30 |

Chunks are 3.5–27× faster to generate than the diffusion and flow baselines. At chunk boundaries the commanded acceleration stays at or below the human demonstrations on the dual-arm robot and the hand.

## What matters: Ablations

| Change (LIBERO, epoch 1) | Success | Default |
|---|---|---|
| Restart each chunk from the measured state | 47.8 | 79.8 |
| No contractive perturbation | 58.4 | 79.8 |
| Full sampling in the diversity head | 52.1 | 79.8 |
| No diversity offset (plain ODE) | **85.3** | 79.8 |
| Transformer field (matched size) | 77.2 (ep. 100: 91.2, 3.5 vs 17.1 it/s) | 79.2 |
| RK2 / Euler instead of RK4 | < 1 pt at ep. 100 | — |
| H = 1 (no chunking) | 76.4 at ep. 100 | H ≥ 4: > 91 |

- Seamless chunking and the perturbation account for the early lead. Both gaps close by about epoch 20.
- The solver hardly matters. Even Euler wins, so the gain is the formulation, not accurate integration.
- **Control rate:** one 20 Hz model run at 40 / 80 Hz gives 93.3 / 92.5% (94.8% at 20 Hz).
- **No action labels:** trained on measured poses only, feeding the field's velocity into the PD controller lifts Long from 51% to 72% (FM-DiT 24%) but drops Spatial from 90% to 80%.

## Limitations (per the authors)

- **Discrete signals:** integrating the binary gripper with the field drops LIBERO from 79.2/95.0/92.8% to 74.5/91.8/92.2% (epochs 1/5/10), mostly on Long. Event functions or jump terms might fix it.
- **Model-free RL:** in early experiments it "brought little gain and sometimes even hurt", likely because continuity also smooths exploration. It suits settings where the commands themselves should be smooth.
- **Training stability:** occasional loss spikes for H ≥ 12; one H = 16 seed diverged.
- **RL bounds needed:** without bounds on the per-step change and on each joint, an early world-model error became an action drift and collapsed one run.
- **Velocity trade-off:** the label-free velocity trick speeds up motion but hurts precise placement (Spatial 90 → 80%).
- The π0.5 comparison is "not at matched capacity" (13.7M vs 430M).

## Claude's Take

> [!claude] The real contribution is "the policy takes its own last command as input"
> Strip away the ODE vocabulary and the field is a residual network on the previous commanded action, rolled out 8 times per observation. Two things then become possible that a direct-action head can't express. The **contractive perturbation** trains recovery from its own errors, and **seamless chunking** removes boundary jumps for free. The ablations agree: removing either one costs 21–32 points at epoch 1, while swapping RK4 for Euler costs < 1 point. "Neural ODE" is a fine framing, but the leverage is in the state-dependent residual plus the off-trajectory supervision.

> [!claude] The "one epoch" numbers mostly measure learning speed
> 79.2% vs 13.5% (5.9×) is at epoch 1, where flow and diffusion heads have "barely started". At epoch 100 the gap is 93.8 vs 85.4. It's still a solid lead, but 8 points, not 6×. The same pattern holds at scale: the pretrained π0.5 expert catches up from epoch 2, and all ImageWAM heads converge from epoch 6. The durable claims are the epochs-to-85% ratio (2 vs 30), the data-efficiency grid and the speed, not the epoch-1 multipliers.

> [!claude] Watch which baseline each multiplier uses
> - "5.9× success" is vs FM-DiT, not vs the best baseline (A2A-DiT: 42.2%, under 2×).
> - "10.8× faster" is Euler on shared evaluation GPUs. On an idle 4090 the default RK4 is 4.8× faster than FM-DiT, and A2A-DiT and ACT are faster still.
> - A2A-DiT, the group's own earlier method, is the strongest baseline almost everywhere. It also starts from the previous actions and comes closest on the Franka.
>
> So part of the gain is shared with any "start from past actions" design. The ODE-specific part is the contraction and the per-step integration.

> [!claude] The cross-lab dexterous results are the most surprising
> Cup reorientation 85% vs 0% and cube stacking 65% vs 0%, trained only on Sharpa's SharpaDex data and deployed in another lab with other objects. FM-DiT "never grasps the cup", and DDIM-UNet hovers with the hand jittering at the chunk period. That looks like baselines failing on a 22-DoF hand at 15 Hz with chunk jumps, rather than a fine margin. It's consistent with [[dap]] (same lab, same robot), where π0.5 fine-tuned on all of SharpaDex also got 0% on its tasks.

> [!claude] The continuous-time field opens real deployment knobs
> Running one 20 Hz model at 80 Hz with −2.3 points, and recovering the demonstrated pace from label-free (measured-pose) data by feeding $\dot a$ into the PD damping term, are both things a direct-action head can only fake by interpolation. These are one-seed, 10-episode experiments, but they're the most distinctive uses of the formulation. Compare [[mate]] and [[rdp]], which need two policies to get multi-rate control.

> [!question] Project page numbers differ from the arXiv v1
> The project page reports 75.8% after one epoch (5.6×), "18/18 real-robot tasks" including towel folding, card dealing, basket-to-desk and pillow-to-sofa, a tomato (not apple) drawer task, and 3.3× mode balance. The paper v1 has 79.2% (5.9×), 14 tasks and 3.9×. The repo README says the default config changed after the paper (75.0% after one epoch). This note uses the paper v1 throughout. Which configuration is the current reference is unclear.

> [!question] Who is the 43.2% baseline?
> The text says the best of the six visuomotor baselines reaches "at most 43.2%" after one epoch. Table S7 gives A2A-DiT 42.2%, FM-DiT 13.5%. The other baselines' epoch-1 values are only plotted, so I can't tell which one hits 43.2%, or whether it's A2A-DiT under a different evaluation pass.

## Discussion Log

- **2026-12-10**: Initial write-up.

## My Notes

## Related Work to Read

- **A2A: Action-to-action flow matching** (Jia et al., RSS 2026): the same group's predecessor and the strongest baseline. Flow from past actions in one step.
- **MARS policy** (Jia et al., 2026): the group's adaptive multi-modal policy, the navigation baseline.
- **Streaming Flow Policy** (Jiang et al., CoRL 2025): treats action trajectories as flow trajectories, but regresses velocity labels. ODE Policy argues against that.
- **SuperMimic** (Liao et al., 2026): the world-model RL tracker used as the RL host.
- **Real-time chunking** (Black et al., NeurIPS 2025): the inference-time fix for chunk-boundary jumps in flow VLAs.
- **ImageWAM** (Zhang et al., 2026): the WAM host. Not in the library.

## TODO

- [ ] Check the repo README's post-paper default config (75.0% at epoch 1) against v1 before citing numbers
- [ ] Read A2A to see how much of the lead it already has (it also starts from past actions)
