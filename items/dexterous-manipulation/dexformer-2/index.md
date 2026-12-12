---
type: paper
title: "DexFormer 2.0: Towards a Cross-Embodiment Foundation Policy for Dexterous Grasping"
short: DexFormer 2.0
authors: [Lixin Xu, Ke Zhang, Xinyu Liu, Jie Tan, Senming Tan, Jiaju Yin, Yating Feng, Xiaoyi Lin, Xiyue Dong, Renjing Xu]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.20273
website: https://davidlxu.github.io/dexformer2-web/
code: https://github.com/DavidLXu/dexformer2
categories: [dexterous-manipulation, reinforcement-learning]
keywords: [dexterous hand, cross-embodiment, multi-embodiment, reinforcement learning, PPO, morphology-aware policy, sim-to-real, teacher-student distillation, DAgger, zero-shot transfer]
tldr: "One PPO grasping policy (Isaac Lab) for 4 arms × 6 dexterous hands. Every robot is mapped to 29 canonical joint slots with validity masks and 16-D per-joint morphology descriptors; attention is biased by kinematic-tree distance, and a 16-step Transformer-XL memory infers dynamics. Trained on 18 of the 24 arm–hand pairs: 89.0% stable success on seen pairs and 51.2% on the 6 held-out pairs (GRU 31.3%, DexFormer 1.0 14.2%). Brand-new hands get 17% zero-shot. A distilled depth student on a real Flexiv arm grasps 23/25 with LEAP and 17/25 with the held-out Revo3."
status: to-read
tier: B
tier_why: "One grasping policy across 4 arms × 6 hands; the coverage curve is the result"
idea: object-goal-dex-rl
added: 2026-12-11
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: davidxulixin-dexformer-2
    note: First author's announcement thread (post 1/5) with the demo video
  - id: omniact
    note: Same week, same question from the arm side; OmniAct trains on a million procedurally generated arms, DexFormer 2.0 on 24 real arm–hand products with per-joint descriptors
  - id: dexgo
    note: Same week; another single dexterous RL policy that runs on several hands (MANO and Sharpa), but by retraining one recipe per hand rather than sharing one network
  - id: simduoreal
    note: Also sim RL + DAgger distillation to a perception student for Sharpa-class hands, but one fixed embodiment per policy
  - id: opendexgrasp
    note: Dexterous grasping from a different angle (generate a task-oriented grasp pose); DexFormer 2.0 is a closed-loop grasp-and-lift controller with no task semantics
  - id: sala
    note: Cross-embodiment through a shared latent action space for a VLA; DexFormer 2.0 does it with explicit per-joint morphology tokens in an RL policy
---

## Summary

**Problem.** Dexterous grasping policies are trained for one arm plus one hand. With $A$ arms and $H$ hands you need $A \times H$ policies, and nothing is shared between them.

**Question.** Can one policy control many arm–hand combinations and transfer to pairings, and even hands, it has never seen?

**Approach.** Give every robot the same interface: **29 joint slots** (7 arm + 22 hand) with validity masks. Describe each joint by its physical properties, let attention use the kinematic tree, and add a short memory to infer dynamics. Train with PPO on a mixture of 18 arm–hand pairs.

**Result.**

| | Stable success |
|---|---|
| 18 seen arm–hand pairs | **89.0%** |
| 6 held-out pairs (arm and hand both seen, never together) | **51.2%** |
| Held-out pairs + unseen YCB objects | 48.9% |
| 4 brand-new hand types (mean) | 17.5% |
| Real Flexiv + LEAP / + Revo3 (held-out pair) | 23/25 / 17/25 |

![Paper Fig. 1: training pairs, held-out pairs and new embodiments, and the real robot](figs/fig1-overview.webp)

{{video: https://davidlxu.github.io/dexformer2-web/cases/flexiv-revo3-continuous.mp4?v=20261115-baked3x caption="Flexiv + Revo3 continuous grasping (project page)"}}

## Method

**Embodiments.** 4 arms (Flexiv, Franka, KUKA, xArm7) × 6 hands (Revo3, Sharpa, LEAP, Allegro, RAPID, Shadow) = 24 pairs. Fixed split: 18 train, 6 held out (Franka–LEAP, Franka–Sharpa, KUKA–Allegro, KUKA–Shadow, xArm7–RAPID, Flexiv–Revo3).

**Canonical interface.** Absent joints are padded and masked out of observations, normalization, actions and the policy loss.

**Per-joint descriptor (16-D).**

| Part | Dims |
|---|---|
| Joint axis in parent frame | 3 |
| Attachment position | 3 |
| Position-limit center and half-range | 2 |
| Velocity limit | 1 |
| Semantic role (arm or which finger) | 6 |
| Normalized kinematic depth | 1 |

**Network (shared across all robots).**

1. **MorphNode** spatial encoder: arm/hand/mount MLPs (the "body" path) plus a **MorphAttention** residual over 29 joint tokens and 5 context tokens. Attention logits get learned biases from tree distance and joint-role relation, and a gated residual (α starts at 0.1) fuses the two paths.
2. **Transformer-XL** (3 layers, 16-step memory per environment) on the spatial code.
3. A task encoder for object/goal/contact observations bypasses the memory.
4. **Actor head** outputs a masked Gaussian over 29 relative joint targets.

**Training.** PPO in Isaac Lab, 60 Hz policy, gravity curriculum, domain randomization. The training objects are 10 primitive shapes.

**Sim-to-real.** A student that sees depth from two stereo cameras plus joint feedback is distilled with online DAgger and deployed zero-shot. Once it holds the object near the target, a **scripted routine** lifts it into a basket.

![Paper Fig. 2: DexFormer 2.0 architecture](figs/fig2-architecture.webp)

## Key Results

Mean ± sd over 5 seeds, 1,000 episodes per embodiment and condition:

| Policy | Seen pairs | Held-out pairs | Held-out pairs, YCB objects |
|---|---|---|---|
| GRU | 64.8 | 31.3 | 33.2 |
| DexFormer 1.0 | 66.0 | 14.2 | 11.5 |
| **DexFormer 2.0** | **89.0** | **51.2** | **48.9** |

- **Unseen hand types** (Revo2, Wuji 1, Tesollo DG-5F-M, XHAND1): means 14.1 / 27.2 / 11.8 / 16.8%. Some arm combinations stay in single digits (Franka + Revo2 4.6%).
- **Parallel grippers**: 7.6–16.6% mean, but only through a virtual LEAP hand whose thumb–index distance sets the jaw opening. The authors say this shows retargeting, not gripper transfer.
- **Joint faults**: a finger joint stuck from the start costs 7.27 pp on seen pairs and 5.65 on held-out pairs. Training with faults reduces that drop but lowers held-out success to 34.75%, so the main model is trained without them.

{{viz: viz/results.html height=700 caption="Main split (Table 1), ablations and pairing coverage (Tables 2–3), unseen hands and grippers (Table 4), joint faults and real-robot trials (Tables 5–6)"}}

![Paper Fig. 7: real Flexiv arm with Revo3 (top) and LEAP (bottom)](figs/fig7-real.webp)

## What matters: Ablations

| Change | Seen | Held-out |
|---|---|---|
| Full | 89.01 | **51.18** |
| No memory (cache length 0) | 79.14 | 24.45 |
| No tree-distance bias | 78.43 | 24.15 |
| No MorphAttention residual (MLP + TXL) | 73.69 | 18.90 |
| Train on 12 pairs instead of 18 | 61.07 | 5.65 |
| Train on 6 pairs | 56.58 | 0.07 |

- Memory and the tree bias each **halve** held-out success.
- **Pairing coverage is the steepest curve**: 6 → 12 → 18 training pairs gives 0.07 → 5.65 → 51.18% on the same 6 held-out pairs, at a matched interaction budget. Every arm and hand type is present even with 6 pairs.

## Limitations (per the authors)

- **Unseen-hand transfer is low** (17.45% mean), and the gripper results depend on a virtual LEAP hand.
- **Real-world tests are small** (5 trials × 5 objects × 2 hands) and use a scripted lift-and-place after the policy reaches the target. They are not comparable to sim numbers.
- Fault-aware training trades held-out success for robustness.

## Claude's Take

> [!claude] The coverage curve is the most important result in the paper
> Going from 12 to 18 training pairs lifts held-out success from 5.65% to 51.18%, with all arm and hand *types* already present at 12. So "zero-shot to a new pairing" works only once you've seen most of the pair grid (18 of 24). That reads more like dense interpolation in pair space than open-ended embodiment generalization, and it suggests the gains will keep coming from more pairs rather than from the architecture.

> [!claude] DexFormer 1.0 is a weak held-out baseline, GRU is the honest one
> DexFormer 1.0 drops to 14% on held-out pairs, below the plain GRU (31%), because it has no morphology input at all and must infer the robot from history. The fair margin for the new architecture is GRU → 2.0: +20 pp on held-out pairs and +24 pp on seen pairs.

> [!claude] "Foundation policy" is a stretch for grasp-and-lift
> The task is reach, grasp and hold an object near a target position for 0.5 s, trained on 10 primitive shapes. It's a useful cross-embodiment grasping controller, but the title oversells breadth: there is no in-hand manipulation, no task conditioning, and the real-robot lift is scripted.

> [!claude] The demo films are replays of selected successes
> The code repo states that the website films replay selected successful recordings in staged scenes and that "nothing here measures a success rate"; training code and weights are not released yet. Judge the method by Tables 1–6, not the videos.

## Discussion Log

- **2026-12-11**: Added. Main points: pairing coverage (12 → 18) drives held-out transfer; GRU is the meaningful baseline; grasp-and-lift scope vs "foundation policy" title; demo videos are curated replays.

## My Notes

## Related Work to Read

- DexFormer 1.0 (Zhang et al., arXiv 2602.08278): history-conditioned cross-embodiment transformer, same group.
- GET-Zero (Patel & Song, ICRA 2025): graph embodiment transformer for zero-shot cross-hand rotation.
- CrossDex (Yuan et al., ICLR 2025) and DexGrasp-Zero (Wu et al., RSS 2026): cross-hand grasping via eigengrasps or morphology-aligned graphs.
- URMA / "One Policy to Run Them All" (Bohlinger et al., CoRL 2024): the locomotion analogue.

## TODO

- [ ] Check the supplement for per-embodiment numbers (Supp. Table 7): which held-out pairs drive the 51% mean?
- [ ] Revisit when training code and weights are released
