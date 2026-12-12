---
type: paper
title: "Reactive Diffusion Policy: Slow-Fast Visual-Tactile Policy Learning for Contact-Rich Manipulation"
short: RDP
authors: [Han Xue, Jieji Ren, Wendi Chen, Gu Zhang, Yuan Fang, Guoying Gu, Huazhe Xu, Cewu Lu]
year: 2025
venue: RSS
arxiv: https://arxiv.org/abs/2503.02881
website: https://reactive-diffusion-policy.github.io/
code: https://github.com/xiaoxiaoxh/reactive_diffusion_policy
categories: [force-tactile]
keywords: [tactile sensing, visuotactile, force feedback, contact-rich manipulation, diffusion policy, slow-fast policy, imitation learning, teleoperation, real-time control, bimanual manipulation]
tldr: A slow latent Diffusion Policy plans action chunks at 1–2 Hz, and a fast GRU decoder turns each latent chunk into actions at 24 Hz using the newest tactile or force reading. Demos come from TactAR, a $499 Quest 3 teleop setup that shows touch in AR. On Peeling, Wiping and Bimanual Lifting, RDP raises the overall score from 0.44 / 0.57 / 0.00 (Diffusion Policy) to 0.95 / 0.87 / 0.70 with force input.
status: to-read
tier: A
tier_why: "Representative: slow diffusion planner, fast decoder that reacts to fresh touch inside the chunk"
idea: fast-touch-loop
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: t-rex
    note: Same slow-fast split moved inside one denoising trajectory of a dexterous VLA; T-Rex uses RDP as a baseline (6 vs 65 avg on 12 tasks)
  - id: force-policy
    note: Same SJTU lab (Cewu Lu); uses RDP as a baseline, notes its slow policy is tied to its fast tokenizer, and beats it most on force-dominated stages (EV charger 5% vs 65%)
  - id: mate
    note: Composes separately trained slow vision and fast force diffusion policies instead of RDP's coupled latent design; RDP is a baseline (35% vs 60% on Flip)
  - id: omnivta
    note: Slow-fast visuo-tactile policy with a tactile world model; RDP is the strongest older baseline there (mean 0.50 vs 0.64 over 15 cells)
  - id: omnitactune
    note: Learns the fast tactile correction with real-world residual RL instead of imitation; RDP is a baseline (65% vs 90% on Peg-in-Hole)
  - id: foar
    note: Same lab, earlier force-aware policy; RDP cites FoAR's costly haptic-device teleop as the motivation for TactAR
  - id: fp2
    note: Realizes RDP's stated future work in a different way, a fast force policy downstream of a frozen VLA instead of an asymmetric tokenizer inside it
  - id: adaptive-compliance-policy
    note: The other route to reactivity, a compliance controller with learned stiffness instead of a learned fast loop; both do vase wiping under human perturbation
  - id: 3d-vitac
    note: Normal-pressure-only tactile points in a point-cloud Diffusion Policy; RDP's "normal force only" ablation mimics it (Peeling 0.95 → 0.48)
---

## Summary

**Problem.** Action chunking (Diffusion Policy, ACT, π0) runs each chunk open loop. In contact-rich tasks that means the robot cannot react to touch until the next chunk.

Most visuo-tactile policies add touch only to the *observation*, so they still cannot react inside a chunk. Teleop without force feedback also produces shaky contact data.

**Idea.** Split the policy like human motor control: feedforward planning plus fast sensory correction.

- **Slow policy (LDP):** a latent Diffusion Policy predicts a *latent* action chunk at 1–2 Hz from images, touch and proprioception.
- **Fast policy (AT decoder):** a small GRU decodes the latent chunk step by step at 24 Hz, each step conditioned on the newest tactile/force reading.

**Contributions.**

1. **TactAR**, a teleop system that renders tactile deformation or force as 3-D arrows in AR on a Meta Quest 3.
2. **RDP**, the slow-fast policy above.
3. Real-robot results on three tasks with three different sensors (GelSight Mini, MCTac, joint-torque F/T).

![TactAR and RDP overview](figs/fig1-overview.webp)
*Paper Fig. 1: TactAR (left) collects demos with AR touch feedback; RDP (right) pairs a slow latent diffusion policy with a fast tactile/force decoder.*

## Method

{{viz: viz/pipeline.html height=600 caption="RDP pipeline (click blocks), an illustrative toy simulation of why slow-fast beats open-loop chunks, and the paper's timing numbers (drawn by Claude)"}}

### Two-stage training

| Stage | What is trained | Input → output | Loss |
|---|---|---|---|
| 1 | Asymmetric Tokenizer (AT) | encoder: action chunk A → latent Z; decoder: Z + tactile F → Â | L1 + KL (weight 10⁻⁶) |
| 2 | Latent Diffusion Policy (LDP) | observation O → latent Z | DDPM noise MSE |

The key design is the **asymmetry**: the encoder never sees touch, but the decoder does.

- So Z only has to carry the plan ("high-level feedback strategy").
- The touch-dependent fine positioning is left to the decoder.
- Ablation: putting touch into the encoder too drops Peeling from 0.95 to 0.58.

![RDP training and inference](figs/fig6-architecture.webp)
*Paper Fig. 6: (a) two-stage training, AT first, then LDP in the AT's latent space; (b) inference, where the slow policy emits Z every chunk and the fast decoder emits one action per tactile frame.*

### Tactile representation

- **Optical sensors:** marker flow (7×9 dots GelSight, 5×7 MCTac) → **15-dim PCA feature**.
- The PCA is fit on 30–40 min of random poking at 20 objects, separate from task data.
- The first PCA components read as shear (C1, C3), torsion (C2) and normal force (C4).
- **Force:** just the 6-D TCP wrench, estimated from Flexiv joint torques.

### Two implementation details that matter

| Detail | What it does | Effect (Peeling, perturb. after contact) |
|---|---|---|
| Relative trajectory | Actions are EE poses relative to the last observed frame (as in UMI) | Absolute actions: −59.5% |
| Latency matching | Drop the predicted steps that are already in the past when inference finishes | No matching: −50.6% |

### Sizes and rates

| Item | Value |
|---|---|
| Slow policy | CNN Diffusion Policy with FiLM, ~100 ms per call (RTX 4090), 8 inference denoising steps |
| Fast policy | 1D-CNN encoder + GRU decoder, < 1 ms per step |
| Chunk | 32 steps at 24 Hz, latent 4× downsampled, latent dim 4 (Peeling) or 8 |
| Robot | Flexiv Rizon 4 + Grav gripper, actions interpolated to > 500 Hz |
| Demos | 60 Peeling, 80 Wiping, 50 Bimanual Lifting (all via TactAR) |

## Key Results

{{viz: viz/results.html height=860 caption="Main results per task and condition, ablations, TactAR data quality, and RDP as a baseline in later library papers (paper Tables II–VI, Figs. 10–14; hover, with table views)"}}

### Tasks

| Task | What it tests | Conditions (10 trials each) |
|---|---|---|
| Peeling | mm precision, fast response; human holds the cucumber in midair | no perturbation / perturb. before contact / after contact |
| Wiping | force tracking on a curved vase with rotation | same three |
| Bimanual Lifting | squeeze a paper cup between two handles without crushing it; two lift modes in demos | soft cup / hard cup |

### Overall scores (the "All" column)

| Method | Peeling | Wiping | Lifting |
|---|---|---|---|
| DP (vision only) | 0.44 | 0.57 | 0.00 |
| DP w. tactile emb. | 0.39 | 0.50 | 0.08 |
| RDP (GelSight) | 0.90 | 0.77 | — |
| RDP (MCTac) | 0.88 | — | — |
| RDP (GelSight + MCTac) | — | — | 0.48 |
| **RDP (Force)** | **0.95** | **0.87** | **0.70** |

Takeaways:

- **Adding touch to DP's observation does not help.** It changes the failure mode: vision-only DP presses too hard, tactile DP gets stuck oscillating near contact.
- **The gain is in reacting.** Peeling after contact: DP w. tactile emb. 0.15 vs RDP (GelSight) 0.80.
- **Force beats both optical sensors** on all three tasks, even though the joint-torque estimate is noisy. The authors guess lower latency and lower dimension.
- **Mixed sensors work.** MCTac on one gripper and GelSight on the other still lifts the cup.

![Fast-policy corrections](figs/fig9-reactive-corrections.webp)
*Paper Fig. 9: green arrows (scaled up) are the fast policy's corrections to the slow chunk: lift on sudden contact, press down at the cucumber's end, open outward when clamping the cup. The paper says the real corrections are sub-millimeter.*

{{video: https://reactive-diffusion-policy.github.io/static/videos/experiments/peel.mp4 caption="Project page: RDP Peeling rollouts"}}

## What matters: Ablations

### Why not just shorter chunks or temporal ensembling? (Table V, Wiping, perturb. after contact)

| Variant | Grasp | Score |
|---|---|---|
| DP w. tactile emb., chunk 8 | 100% | 0.15 |
| DP w. tactile emb., chunk 2 | 20% | 0.10 |
| + temporal ensemble τ = 0.2 / 0.5 / 0.8 | 30% / 0% / 100% | 0.05 / 0.00 / 0.15 |
| **RDP (GelSight), chunk 8** | **100%** | **0.50** |

- Short chunks get stuck on demo pauses before grasping.
- Temporal ensembling is very sensitive to τ, and at τ = 0.8 it over-smooths and stops reacting.

### Which parts of RDP matter (Table VI, Peeling, RDP Force)

| Variant | All |
|---|---|
| RDP (default) | 0.95 |
| Symmetric tokenizer (touch also into encoder) | 0.58 |
| Normal force only (no shear / torque) | 0.48 |
| DP | 0.44 |

### TactAR and data quality

- 10 users × 10 peels with and without AR feedback.
- Normalized peel length 0.72 → 0.91; ratio of stable force 0.58 → 0.87.
- RDP (Force) trained on 60 feedback-free VR demos scores **30.3–43.9% lower** than on 60 TactAR demos.

## Limitations (per the authors)

- AR feedback is less intuitive and efficient than direct hand manipulation; sensor and system latency could be lower.
- TactAR is built for two-finger grippers; dexterous hands with touch are future work.
- The fast policy reacts only to touch/force, not to fast visual changes.
- Single-task only. They propose putting an asymmetric tokenizer inside a VLA as future work.

## Claude's Take

> [!claude] The real idea is where touch enters, not "slow-fast"
> Slow-fast hierarchies are old. What is new is making the *tokenizer* asymmetric, so the latent the diffusion model learns is touch-free and the reaction is learned by a tiny decoder.
>
> The ablation backs this: symmetric tokenizer 0.58 vs 0.95. That single row is the paper's strongest evidence.

> [!claude] The fast loop is imitation, so it only knows reactions the demos show
> The decoder learns "given this touch, shift the chunk like this" purely from demos. The authors "proactively recorded some reactive behaviors" to make this work.
>
> That explains the TactAR result: with shaky VR demos, the score drops 30–44%. It also explains later papers' framing: [[omnitactune]] learns the correction with real-world RL, and [[force-policy]] makes force an explicit control target.

> [!claude] The headline "> 35%" is relative, and Wiping is the weak task
> Peeling and Lifting are large absolute gains (+0.51 and +0.70 overall). On Wiping, RDP (GelSight) is 0.77 vs DP 0.57: +0.20 absolute, and unperturbed only +0.10.
>
> Each cell is 10 trials. Wiping and Lifting are scored 0 / 0.5 / 1, so one trial changing by one step moves a cell by 0.05.

> [!claude] Later papers show where RDP stops working
> When re-implemented by others, RDP does well on reactive, light-contact tasks but collapses when the task needs a large *sustained* force. Force Policy's EV charger is 5% for RDP vs 65%; T-Rex's dexterous tasks average 6%.
>
> RDP outputs only positions. Force comes out indirectly through position offsets, so it is limited by how stiff the controller is. Compare [[adaptive-compliance-policy]], which learns the stiffness instead.

> [!question] Are Fig. 10 and Fig. 14 labels relative drops?
> Fig. 10 and Fig. 14 print only percentages. Fig. 12's labels fit "(high − low) / high" (20.9% and 33.3%), so the viz assumes the same rule and back-computes ≈0.32 / ≈0.39 for Fig. 10. The Fig. 14 absolute scores remain unknown.

> [!question] What does "1–2 Hz" mean with a 0.67 s chunk?
> App. F says the slow policy re-plans "at time intervals determined by the action chunk", and the default chunk is ~0.67 s. How many steps are executed before replanning (with latency matching dropping some) is in the code, not the paper.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **ImplicitRDP** (implicit-rdp.github.io, RA-L 2026): the authors' end-to-end follow-up, linked from the project page.
- **FA-RDP** and **LIFT**: related works listed on the project page.
- [[3d-vitac]] (Huang et al., CoRL 2024): normal-force-only tactile policy, now in the library; RDP's "normal only" ablation mimics it.
- **HATO** (Lin et al., 2024): source of the temporal-ensembling baseline.

## TODO

- [ ] Read ImplicitRDP and check how it removes the two-stage training
- [ ] Look up in the code how many steps of each chunk are executed before replanning
