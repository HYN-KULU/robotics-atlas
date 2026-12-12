---
type: paper
title: "MATE: Asynchronous Multi-Rate Diffusion Policy Composition"
short: MATE
authors: [Zihao He, Hongjie Fang, Shirun Tang, Cewu Lu, Hao-Shu Fang]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2607.17257
website:
code:
categories: [force-tactile]
keywords: [diffusion policy, policy composition, multi-rate control, asynchronous inference, force feedback, contact-rich manipulation, action representation, point cloud, real-time control]
tldr: Composes independently trained diffusion policies (a 5 Hz point-cloud vision policy and a 25 Hz force/torque policy) by fusing their noise predictions at the fast policy's rate. Stale predictions are cut to the overlapping horizon and rebased into the current end-effector frame with a derived rule (noise is only rotated; noisy samples get a √ᾱ-scaled offset). On real Flip and Polish Curve it reaches 60% and 55% vs 25% / 25% for synchronous composition and 35% / 45% for RDP.
status: to-read
tier: B
tier_why: "Fuse a slow vision and fast force policy at the noise level"
idea: fast-touch-loop
added: 2026-12-09
reviewed:
cover: figs/fig2-overview.webp
related:
  - id: fp2
    note: Same group and Flexiv rig, similar tasks. MATE's fast force policy re-generates actions and is fused in noise space; FP2's fast policy outputs only force-control parameters, and its ablation finds action re-generation hurts
  - id: force-policy
    note: Same group; Force Policy couples a slow global vision policy with a fast local force policy in one trained system, MATE gets the same slow-fast split from independently trained, composable policies
  - id: foar
    note: Same first authors' earlier vision-force policy; FoAR fuses force into one jointly trained policy, MATE instead composes separately trained vision and force policies at their own rates
  - id: t-rex
    note: Another slow-fast design MATE cites as coupled (slow action expert + fast tactile expert finishing the flow steps), vs MATE's modular composition
  - id: force-modulated-dexterity
    note: Both make fast force feedback correct a slower nominal motion; FOMO-Dex with a hand-designed admittance layer, MATE by fusing a learned force policy's denoising guidance
  - id: cfgrl
    note: Both combine diffusion/flow predictions by weighted mixing at sampling time (CFGRL mixes conditional and unconditional scores); MATE adds the time and frame alignment needed when the predictions come from different moments
---

## Summary

### The problem

Different policy components want different inference rates.

- A point-cloud vision policy is expensive but gives global, long-horizon guidance.
- A force/torque policy is cheap and should run often to react to contact.

Existing options force a trade-off:

| Family | Examples | Modular? | Keeps native rates? |
|---|---|---|---|
| Unified multimodal policy | [[foar]], TA-VLA, ForceVLA | ✗ | ✗ |
| Slow-fast / hierarchical | RDP, [[force-policy]], [[t-rex]], HiRT | ✗ (coupled) | ✓ |
| Policy composition | PoCo, GPC, Policy Consensus | ✓ | ✗ (synchronous) |
| **MATE** | | ✓ | ✓ |

### The idea

Run each independently trained diffusion policy at its own rate. Whenever the fast policy runs, fuse its noise prediction with the **latest cached** prediction of the slow one.

Two things make this consistent:

- **Temporal selection**: only the part of the slow policy's horizon that overlaps the fast one is used.
- **Reference-frame rebasing**: actions are relative to the end-effector pose at query time, so the stale prediction is transformed into the current frame before fusion.

### Main results (20 trials each)

| | Flip (final) | Polish Curve (score) |
|---|---|---|
| RISE (vision only, 5 Hz) | 30% | 35% |
| Synchronous composition (5 Hz) | 25% | 25% |
| RDP (24 Hz) | 35% | 45% |
| TA-VLA (5 Hz) | 30% | 47.5% |
| **MATE (25 Hz)** | **60%** | **55%** |

![MATE's place among multimodal and composition methods](figs/fig1-teaser.webp)
*Paper Fig. 1: methods placed by modularity and rate preservation (left); a standalone force policy on the flip stage succeeds more often at higher inference rates (right).*

## Method

{{viz: viz/rebase.html height=720 caption="Illustrative: why rebasing matters, and the real timing and weight schedule (drag the sliders)"}}

### 1. Start from synchronous composition

Each policy m predicts noise ε⁽ᵐ⁾ for the same noisy action a_k. Synchronous composition takes a normalized weighted sum of the ε's and does a DDIM step. It needs all policies queried at the same time in the same frame.

### 2. Rebase diffusion variables between frames

Actions are relative to the end-effector pose at query time, 10-D: 3D translation, column-wise 6D rotation, gripper.

Going from frame T1 to T2 is an affine map a′ = A·a + b, where A = blockdiag(R, R, R, 1) is orthogonal and b carries the translation.

| Variable | Rule | Why |
|---|---|---|
| Clean action a₀ | A·a₀ + b | Plain frame change |
| Noisy sample a_k | A·a_k + √ᾱ_k·b | Keeps the x̂₀ estimator consistent |
| Predicted noise ε_k | A·ε_k | No offset, so ε stays standard Gaussian |

The 6D rotation representation is chosen because its frame change is linear.

### 3. Compose asynchronously

At composition time (each fast-policy query):

1. Select the slow policy's noisy segment that overlaps the fast horizon; rebase it into the current frame.
2. Run the fast policy's denoiser on it.
3. Select and rebase the slow policy's guidance the same way.
4. Fuse with per-step weights; map back; replace that segment of the full-horizon guidance; DDIM step.

![Pairwise asynchronous composition with rebasing](figs/fig3-rebase.webp)
*Paper Fig. 3: Policy 1 (queried at t1, frame T1) and Policy 2 (queried later, frame T2); the overlapping segment is rebased to T2, fused, and mapped back to T1.*

### Vision–force instantiation

| Component | Setting |
|---|---|
| Vision policy | RISE (point cloud), actions made relative to the end effector; 5 Hz; 100 steps at 50 Hz (2 s) |
| Force policy | 1 s of F/T at 100 Hz (TCP frame) → MLP 600→256→16 → U-Net diffusion; 25 Hz; 50 steps at 50 Hz (1 s) |
| Diffusion | DDPM 100 training steps, DDIM 10 inference steps |
| Weights | Vision weight 0.8 → 0.2 linearly along the force horizon; force = 1 − vision |
| Runtime | ≈ 40 ms per composed inference (enables 25 Hz) |
| Robot | Flexiv Rizon 4 + FT03S F/T sensor; 50 demos per task via arm-to-arm teleop with force feedback |

![MATE framework overview](figs/fig2-overview.webp)
*Paper Fig. 2: a 5 Hz vision policy and a 25 Hz force policy feed a diffusion composition head running at 25 Hz.*

## Key Results

{{viz: viz/results.html height=580 caption="Tables I–II and Figs. 5 and 11 redrawn (hover for per-object and per-metric values)"}}

![The two contact-rich tasks](figs/fig4-tasks.webp)
*Paper Fig. 4: Flip (box from lying to upright) and Polish Curve (erase drawn curves on a curved wooden surface).*

### Vision + force (Q1)

- MATE has the best final-task numbers on both tasks: Flip 60%, Polish Curve 55%.
- First-stage metrics (Push, Contact) are near-saturated for most methods (90–100%), so the gap is in finishing.
- Synchronous composition at 5 Hz (25% / 25%) is *below* vision-only RISE (30% / 35%).
- Policy Consensus (learned router, fine-tuned components) reaches 40% / 42.5%. The authors report its router tends to overfit to one modality.

### Rebasing and relative actions (Q2)

| Variant (all async, 25 Hz) | Flip | Polish score |
|---|---|---|
| Absolute actions | 12.5% | 21.25% |
| Relative, no rebasing | 47.5% | 37.5% |
| Relative + rebasing (MATE) | 60% | 55% |

- Absolute actions fail because the force policy gets no proprioception, so it cannot know the absolute pose.
- Skipping rebasing is "mathematically inconsistent", but the drop is moderate. At 5 Hz vision the robot moves little between queries.

### Rate (Q4, Fig. 5)

| Force-policy rate | Flip | Polish Curve |
|---|---|---|
| 5 Hz | 32.5% | 40% |
| 10 Hz | 42.5% | 42.5% |
| 25 Hz | 60% | 55% |

### 3D + 2D vision (Q3)

On occluded pick-and-place, a global 3D policy (2 Hz) is composed with a wrist RGB policy (5 Hz).

- RISE alone: Place 10%.
- Any fusion: 75–80%.
- MATE: 85%, a 5-point gain over the best baseline.

## Limitations (per the authors)

- There is still room to improve success and control stability.
- Diffusion only; flow matching and other generative action models are future work.
- Only parallel grippers; dexterous hands are future work.

## Claude's Take

> [!claude] The rate story rests on the 10 Hz-input case
> Fig. 11 (standalone force policy, pre-contact start) shows a big rate effect only when force input is 10 Hz: 38% → 89% from 2 to 25 Hz inference. At 100 Hz input, which MATE uses, it is flat: 96% at 2 Hz vs 97% at 25 Hz.
>
> The Fig. 1 teaser bars appear to be the mean over all three input rates (my calculation gives 95.3 / 87.7 / 73.7). The full-task sweep in Fig. 5 is better evidence for rate mattering inside MATE.

> [!claude] Not all of MATE's gain is from the rate
> At a matched 5 Hz, MATE scores 32.5% / 40% (Fig. 5) vs 25% / 25% for synchronous composition (Table I). So something besides the rate helps: the overlap selection, or the 0.8 → 0.2 per-step weights, which synchronous composition may not use. The paper does not ablate the weight schedule.

> [!claude] Rebasing is worth ~12–18 points, and gets more important with slower slow-policies
> Without rebasing: 47.5% / 37.5%; with it: 60% / 55%. The authors say the error is small at 5 Hz because the robot moves little in 200 ms. The rule should matter more for a 1–2 Hz VLA as the slow policy, which is the motivating example in the intro but is not tested.

> [!claude] Small trial counts, one rig
> Each cell is 20 trials, so 5 points is one trial (and Flip counts half-flips). Differences like PnP Place 85% vs 80% are within noise. TA-VLA was run on a remote 4×A100 node, so its latency (and thus its 5 Hz rate) is not comparable to the local policies.

> [!idea] Tension with FP2
> MATE's fast force policy predicts full actions and is fused with vision in noise space. [[fp2]]'s ablation (Table II) finds that letting the fast policy re-generate actions hurts and triples latency; it outputs only force-control parameters instead. The two are complementary designs from the same group for the same problem.

> [!question] What exactly runs at 25 Hz?
> Fig. 2 and Eq. 10 suggest the vision *encoder* runs at 5 Hz, but the vision *denoiser* is re-evaluated at every 25 Hz composition with its cached condition. The text says MATE "maintains the latest denoising guidance", which could also mean cached ε. My reading is the first, but the paper does not state it.

> [!question] Other unclear points
> - Weights 0.8 → 0.2 are given for vision–force only; the PnP weight schedule is not stated.
> - The arXiv metadata abstract (and FP2's citation) still calls the method "LAG-Fusion"; v2 renamed it MATE.
> - Fig. 11 says 10 trials per object, but some cells are 5% or 45%. That fits half-credit flips, but it is not stated for this experiment.

## Discussion Log

- **2026-12-09**: Initial write-up from arXiv v2 (6 Nov 2026).

## My Notes

## Related Work to Read

- Reactive Diffusion Policy (Xue et al., RSS 2025): the slow-fast visual-tactile baseline.
- Policy Consensus (Chen et al., ICRA 2026) and PoCo (Wang et al., RSS 2024): synchronous composition baselines.
- [[force-policy]]: global vision + local high-rate force policy, coupled.
- RISE (Wang et al., IROS 2024): the point-cloud vision policy used as the slow component.

## TODO

- [ ] Look for a project page or code release (none found on 2026-12-09)
- [ ] Compare with RDP's latent slow-fast design once RDP is in the library
