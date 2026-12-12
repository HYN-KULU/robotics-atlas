---
type: paper
title: "FP2: Equipping Robotic Foundation Models with Force Control"
short: FP2
authors: [Hongjie Fang, Shirun Tang, Junjian Hu, Shidong Zhang, Derek Zhang, Linhao Chen, Dehai Li, Mingyu Mei, Wanxi Liu, Cewu Lu, Shiquan Wang]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2609.37433
website: http://force-policy.github.io/fp2
code:
categories: [force-tactile, foundation-model]
keywords: [VLA, frozen VLA, VLA post-training, hybrid force-position control, force feedback, contact-rich manipulation, world action model, GR00T, pi0.5, real-time control]
tldr: Keeps a task-adapted robot foundation model (π0, π0.5, GR00T N1.7, LaWAM) as the frozen source of motion and adds a 50 Hz force-control policy that only outputs hybrid force-position parameters (interaction frame, selection mask, target wrench), conditioned on one compressed RFM token plus wrench/proprio history. On four real contact-rich tasks it lifts every backbone's average score (π0 LoRA 15% → 80%, π0.5 42% → 75%) and beats force-aware VLAs built on the same π0 (TA-VLA 40%, ForceVLA 27%).
status: to-read
tier: B
tier_why: "Force Policy on top of a frozen foundation model; the same idea"
idea: force-as-output
added: 2026-12-09
reviewed:
cover: figs/fig1-teaser.webp
related:
  - id: pld
    note: Same shape (frozen VLA + small per-task add-on that never retrains the VLA); PLD's add-on is a residual action policy learned with RL, FP2's outputs force-control parameters learned from demos
  - id: force-modulated-dexterity
    note: Same split of nominal motion vs force regulation along selected directions; FOMO-Dex hand-designs the admittance layer for teleop, FP2 learns frame, mask and wrench from data for a VLA
  - id: force-policy
    note: The direct predecessor (same first author); FP2 keeps its hybrid force-position formulation but drops its wrist camera and action re-generation and takes the motion from a frozen RFM
  - id: mate
    note: Same group and Flexiv rig, similar tasks (box flip, curved-surface wiping/polishing); MATE fuses a fast force policy with a slow vision policy in action-noise space, FP2 keeps actions from the RFM and lets the fast policy output only force-control parameters
  - id: robottt
    note: Another way to bolt a capability onto a frozen/pretrained VLA (GR00T backbone in both); RoboTTT adds memory via fast weights, FP2 adds force control
---

## Summary

### The problem

Robot foundation models (RFMs) such as π0, π0.5 and GR00T can produce a sensible *motion* for a contact-rich task. They still fail in contact.

- They lose contact while flipping a box.
- They push too weakly to seat an EV charger (needs >140 N).
- They jam a peg in a 0.02 mm-tolerance hole.

The obvious fix is to feed force into the VLA. That changes its input interface, and force is absent from pretraining.

### The idea

**Action-regulation decomposition.** Do not touch the RFM's action generation at all.

- The task-adapted RFM (frozen) keeps producing the motion.
- A separate **50 Hz force-control policy** decides *how* that motion is executed: which axes are force-controlled, in which local frame, with what target wrench.
- That policy sees the RFM's "intent" through **one compressed token** of its contextual hidden states, plus wrench and proprioception histories.

It builds directly on the same group's Force Policy (RSS 2026), but removes Force Policy's wrist camera and its action re-generation.

### Main results (25 trials per task)

| Backbone | Avg alone | Avg + FP2 | Gain |
|---|---|---|---|
| GR00T N1.7 | 12% | 39% | +27 pp |
| LaWAM | 25% | 39% | +14 pp |
| π0 (LoRA) | 15% | **80%** | **+65 pp** |
| π0.5 (full FT) | 42% | 75% | +33 pp |

![FP2 teaser: RFM alone vs RFM + FP2](figs/fig1-teaser.webp)
*Paper Fig. 1: the RFM alone has the right motion but loses contact or misses the hole; FP2 regulates the same actions with force commands.*

## Method

{{viz: viz/pipeline.html height=560 caption="FP2's multi-rate pipeline and 3-step training (click blocks; drawn by Claude)"}}

### Three rates

| Loop | Rate | What runs |
|---|---|---|
| Foundation policy | 2 Hz | RFM inference + compressor; chunk sampled at 15 Hz |
| Interaction regulation | 50 Hz | Spline-resampled RFM reference + force-control policy πF |
| Low-level control | 1 kHz | Hybrid force-position control law (Flexiv) |

The compressed token is cached between RFM calls. πF reuses it while its wrench/proprio histories update every step.

### What πF outputs

Only three structured parameters, never actions:

- **Σ — interaction frame**: local axes in which force and motion are decoupled.
- **S — selection mask**: which axes are force-controlled vs position-controlled.
- **Ŵ — desired wrench** along the force-controlled axes.

Training targets for these are recovered from demonstrations, following Force Policy.

### The context compressor

The RFM's hidden state is many tokens (S × D). Feeding that into a 50 Hz policy is too expensive.

- One learnable query cross-attends to the projected tokens → a single token z.
- Trained self-supervised: a decoder must rebuild all tokens from z (MSE + λ·cosine loss). The decoder is thrown away.
- Recipe follows RL Token (Xu et al. 2026).

### Training order

1. Adapt the RFM to the task the normal way, **without force**.
2. Freeze it; train the compressor.
3. Freeze both; train πF **with force**.

Force never updates the RFM. One πF is trained per task.

![FP2 framework and training procedure](figs/fig2-framework.webp)
*Paper Fig. 2: framework (top left), compressor trained by reconstruction (top right), three-stage training (bottom).*

### Setup

| Item | Value |
|---|---|
| Robot | Flexiv Rizon 4 + GN-02 gripper + FT-03S 6-axis F/T at the flange |
| Cameras | 2 × RealSense D415 (global + wrist) |
| Demos | 50 each for Flip Box, Wipe Curve, Insert EV Charger; 200 for Insert Peg (arm-to-arm teleop with force feedback) |
| Backbones | GR00T N1.7, LaWAM, π0 (LoRA), π0.5 (full FT) |
| Baselines | HybridIL, ACP, Force Policy (task-specific); TA-VLA, ForceVLA (force inside π0) |
| Eval | 25 trials per task, same pre-generated test configs; RTX 5090 |

## Key Results

{{viz: viz/results.html height=580 caption="Table I redrawn: average score, per-task success, force inside π0 vs downstream, and force error (hover for details)"}}

### FP2 helps every backbone

- All four backbones improve on average (+14 to +65 pp).
- The gains are mostly on interaction-limited tasks. π0 and π0.5 score **0%** on Insert EV Charger alone and **92% / 56%** with FP2.
- Where the RFM already succeeds, gains are small (π0.5 Wipe Curve 97% → 100%).
- Where the RFM's motion is wrong, FP2 cannot help (GR00T N1.7 Insert Peg 0% → 0%).

### Force inside the VLA vs downstream (same π0, same demos)

| Method | Flip Box | EV Charger | Insert Peg | Wipe Curve | Avg |
|---|---|---|---|---|---|
| π0 (LoRA) | 44% | 0% | 12% | 4% | 15% |
| TA-VLA | 32% | 72% | 4% | 51% | 40% |
| ForceVLA | 60% | 0% | 36% | 10% | 27% |
| **π0 + FP2** | **68%** | **92%** | **76%** | **84%** | **80%** |

- TA-VLA and ForceVLA each *lower* π0 on at least one task.
- To rule out LoRA as the cause, Insert Peg was re-run with full fine-tuning. π0 rises 12% → 60%, but TA-VLA (36%) and ForceVLA (32%) stay below it. FP2 reaches 76% under both.

### Force quality (NFE)

- NFE measures how far the 3D force leaves the demos' mean ± std band, normalized by that std. Lower is better.
- It is computed on **successful trials only**.
- π-series + FP2 has lower NFE than the task-specific force policies on 3 of 4 tasks (not Wipe Curve, where HybridIL's 0.276 is lowest).
- Largest drop: π0 on Insert Peg, 9.112 → 1.287. This is the "up to 85%" in the abstract.

### Where the remaining failures are (Fig. 5)

With FP2, failures shift away from interaction causes (no flip, half flip, insert halfway, robot error) toward **position errors** from the RFM's motion.

![Failure analysis on Flip Box and Insert EV Charger](figs/fig5-failure-analysis.webp)
*Paper Fig. 5: outcome breakdown over 25 trials for Flip Box and Insert EV Charger, w/o vs w/ FP2.*

![Rollouts and force profiles with and without FP2](figs/fig4-force-profiles.webp)
*Paper Fig. 4: rollouts and measured force profiles; the RFM alone loses contact or under-pushes, FP2 keeps contact and ramps insertion force.*

## What matters: Ablations

{{viz: viz/ablation.html height=500 caption="Table II redrawn: force-control policy design variants on Flip Box with π0.5 (training object, novel objects, latency)"}}

All on Flip Box with π0.5. Novel objects differ in color, texture, stiffness or geometry (10 trials each).

| Variant | Latency | Seen SR | Novel avg |
|---|---|---|---|
| z only (no force history) | 2.27 ms | 4% | 5% |
| W, P only (no RFM context) | 4.28 ms | 36% | 18% |
| AvgPool(tokens) + W, P | 4.49 ms | 84% | 75% |
| Action-expert latent + W, P | 4.46 ms | 88% | 80% |
| FP2 + wrist image | 5.97 ms | 92% | 73% |
| FP2 + re-generate actions | 13.03 ms | 76% | 53% |
| FP2 + wrist + re-generate (≈ Force Policy) | 14.44 ms | 88% | 73% |
| **FP2** | **4.48 ms** | **92%** | **88%** |

Takeaways from the paper:

- **Context and force feedback are complementary.** Either alone fails.
- **The learned token is the best context**: 92%, vs 88% for the action-expert latent and 84% for average-pooled tokens, at the same latency.
- **Wrist vision** adds nothing on the seen object and hurts the novel stiffness object (9/10 → 5/10).
- **Re-generating actions** (as in the concurrent UniReflex) hurts both seen and novel objects and roughly triples latency.

## Limitations (per the authors)

- FP2 assumes the RFM produces a viable motion. It cannot fix wrong actions or bad geometric reasoning.
- Force regulation is learned per task. A shared multi-task force-control policy is future work.
- The interface is one-way. Future RFMs could take summarized force feedback back in to adapt their actions.

## Claude's Take

> [!claude] The real result is "π0 + FP2 beats force-aware VLAs on the same π0"
> The headline +65 pp comes from the weakest baseline (π0 with LoRA at 15%). The cleaner evidence is the matched comparison.
>
> With the same backbone and demos, putting force into the VLA (TA-VLA, ForceVLA) is task-dependent and sometimes harmful, while regulating downstream helps everywhere. The full fine-tuning check on Insert Peg makes this hard to explain away as a LoRA artifact.

> [!claude] A badly conditioned force controller is worse than none
> The ablation rows are worth re-reading against Table I. π0.5 alone scores 40% on Flip Box. πF with only the RFM token scores 4%, and with only force history 36%. So FP2 is not a "safe plug-in": the force layer can actively break a working RFM. The contribution is the conditioning (RFM context + physical history), not the hybrid controller itself.

> [!claude] Read NFE with care
> NFE is averaged over successful trials only, so methods are scored on different rollout sets. A method that succeeds only on easy layouts can look gentle.
>
> Pairs where the baseline has no success are N/A, and the average score mixes three success rates with one completion rate. The success-rate gains are the solid part; the NFE gains are supportive, not independent evidence.

> [!claude] This is Force Policy with the action head removed
> Compared with the group's own [[force-policy|Force Policy]], FP2 drops the wrist camera and the action re-generation and borrows motion from an RFM. Table II's "wrist + re-generate" row is roughly Force Policy's design (88% seen, 73% novel), so the ablation doubles as a direct comparison.
>
> Notably, Force Policy alone gets 0% on Insert Peg (Table I), where π0 + FP2 gets 76%.

> [!question] Missing implementation details
> - The paper does not give the compressor size d, λ, history length H, or πF's architecture. Code is "coming soon".
> - π0 is LoRA-adapted but π0.5 is fully fine-tuned; the paper does not say why the two differ.
> - Wipe Curve NFE is N/A for GR00T (CR 1% → 3%) because only "successful continuous-wiping executions" count, which is not defined numerically.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- [[force-policy]]: the hybrid force-position formulation and interaction-frame recovery FP2 builds on.
- UniReflex (Huang et al., arXiv 2608.17432): concurrent fast-slow reflex module for frozen generative policies, which also re-generates actions.
- RL Token (Xu et al., arXiv 2604.23073): the token-compression recipe used for z.
- TA-VLA (CoRL 2025) and ForceVLA (NeurIPS 2025): the force-inside-the-VLA baselines.
- [[mate]]: same group's asynchronous vision + force diffusion composition; FP2 cites it for why the force loop should run faster than the RFM.

## TODO

- [ ] Check the project page's evaluation videos once they load (the page showed "Loading evaluation videos…" on 2026-12-09)
- [ ] Read [[force-policy]] to see how Σ, S, Ŵ targets are recovered from demos
