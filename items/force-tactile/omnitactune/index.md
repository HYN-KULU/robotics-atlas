---
type: paper
title: "OmniTacTune: Policy-Agnostic Real-World RL for Tactile Residual Adaptation of Visual Policies"
short: OmniTacTune
authors: [Kelin Yu, Haode Zhang, Harish Ravichandar, Yunhai Han, Ruohan Gao]
year: 2026
venue: CoRL
arxiv: https://arxiv.org/abs/2607.03723
website: https://colinyu1.github.io/omnitactune-site/
code:
video: https://www.youtube.com/watch?v=anRD7lhhwH4
categories: [force-tactile, reinforcement-learning]
keywords: [tactile sensing, residual RL, real-world RL, contact-rich manipulation, visuotactile, human video, reward shaping, peg-in-hole, pi0.5, soft actor-critic]
tldr: Keeps a vision-only policy (trained on human videos or teleop) frozen and learns a small tactile residual on top of it with real-world SAC. A 12-minute warm-start first trains the critic and tactile encoder on the base policy's own rollouts (no tactile demos). On four GelSight insertion and tool tasks, success goes from 5–40% to 85–100% in 40–80 minutes; PLD-style baselines reach 35–65%.
status: to-read
tier: B
tier_why: "Real-world SAC tactile residual with a warm start; the warm start is the contribution"
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: pld
    note: The residual-RL recipe OmniTacTune builds on (frozen base + small residual, scheduled residual scale) and its main baseline; OmniTacTune replaces PLD's offline-demo critic init with a warm-start on tactile rollouts
  - id: omnivta
    note: The other way to add touch to a policy. OmniVTA learns touch from 21k visuo-tactile demos plus a tactile world model; OmniTacTune uses no tactile demos and learns touch online
  - id: enpire
    note: Another real-world RL system for tight insertion on hardware; ENPIRE automates resets and rewards with coding agents, while OmniTacTune still needs manual resets and an operator-given success label
  - id: force-modulated-dexterity
    note: A different form of contact correction. FOMO-Dex corrects actions with a hand-designed admittance law on force errors; OmniTacTune learns the correction from touch with RL
  - id: wm-craftnet
    note: Another use of touch for policy learning, but in simulation with a learned touch world model; OmniTacTune learns from touch directly in the real world, with no model
  - id: play2perfect
    note: Also targets precise insertion with RL, but through massive sim pretraining and zero-shot sim-to-real instead of a short real-world residual phase
---

## Summary

**Problem.** Visual policies learned from human videos or teleop are cheap to scale, but they fail exactly at contact: insertion, levering, tool use. Tactile data is scarce and tied to one sensor and setup, so training visuo-tactile policies from scratch does not scale.

**Core idea.** Don't scale touch to the size of vision. Let vision supply the motion prior, and let touch learn a **small residual correction** through real-world practice.

**What OmniTacTune is.** A two-stage, real-world RL pipeline that works on top of any frozen visual policy:

1. **Warm-start (12 min).** Roll out the base policy, log touch, augment it with ControlTac, and pre-train the critic and tactile encoder. No policy update yet.
2. **Online residual RL.** SAC learns a contact-gated tactile residual $a = a_b + s_t a_r$ with a dense reward built from the generated object flow and from touch.

![OmniTacTune overview](figs/fig1-overview.webp)
*Paper Fig. 1: base policies from human videos or robot data (left), the two-stage residual RL (middle), the four tasks (right).*

**Headline.** On four real tasks (xArm7 + GelSight Mini), success goes from **5–40% to 85–100% in 40–80 min** of training. This holds for five different base policies (including π0.5) and four tactile encoders.

The project page lists the paper as **CoRL 2026** and notes a Best Paper Award at the RSS 2026 Tactile for Foundation Model workshop. No code link.

## Method

![System overview](figs/fig2-method.webp)
*Paper Fig. 2: data sources and base policies (left), the two RL stages (top right), the dense reward pipeline (bottom).*

{{viz: viz/pipeline.html height=600 caption="OmniTacTune pipeline (click a box for details; drawn by Claude from Sec. 3 and App. A)"}}

### The setting

| | |
|---|---|
| Robot | xArm7, parallel gripper with a **GelSight Mini** |
| Vision | One calibrated RealSense D435 third-view camera |
| Control | 10 Hz, ≤300 steps per episode, EE delta actions in [−1, 1] |
| Demos | 50 human hand demos per task (Quest headset + camera) |
| Default base policy | "Human flow policy": small MLPs over object-keypoint subgoals |

### Base policy: object flow from human video

The default base policy follows Im2Flow2Act / GenFlowRL / Dex4D:

- Track 32 object keypoints in each demo (DINOv2 + SAM + CoTracker 3).
- Fine-tune Im2Flow2Act's flow generator (LoRA) to predict the whole object flow from the first frame.
- Cut the flow into **L = 30 subgoals**. The policy moves the object to the next subgoal and switches when it is within 0.03.

The same generated flow is reused twice: as the **residual's task context** and as the **dense reward**.

### Stage I: warm-start without tactile demos

The design problem: the demos are visual only, so nothing can seed a *tactile* replay buffer or critic. PLD's trick (initialize the critic from offline demos) is impossible here.

What they do instead:

- **Roll out the frozen base policy** with zero residual and log touch.
- **Augment touch** with ControlTac: two synthetic tactile trajectories per real one, from force perturbations in [−3, 10] (markers inpainted out, then copied back).
- **Train twin critics** $Q(q, z^f, z^\tau, a)$ with a Bellman loss on these transitions.
- **Adapt the tactile encoder** (AnyTouch2 by default) with $L_E = L_Q + 0.1\,L_{rec}$, on contact frames only.

### Stage II: policy-agnostic residual

The residual actor never sees the base policy's internals. Its inputs are:

| Input | Why |
|---|---|
| Proprioception $q_t$ | State |
| Flow / keypoint-subgoal features $z^f_t$ | Shared task context for every base policy |
| Gated tactile latent $g_t \cdot z^\tau_t$ | Touch only after contact (marker displacement > 1.5 px) |
| Base action $a^b_t$ and chunk $a^b_{t:t+K}$ | The base policy's short-horizon intent |

This "interface-level agnosticism" is what lets one residual design sit on a flow MLP, ACT, Diffusion Policy or π0.5.

Safety comes from scaling. The residual scale $s_t$ steps **0.05 → 0.10 → 0.15**, once every 500 online steps (PLD-style).

### Reward

$r = \frac{1.0\,r^{reach} + 0.5\,r^{grasp} + 2.0\,r^{flow}}{3.5} - r^{safety}$, plus an operator-given +1 on success.

- **Reach:** distance from the end-effector to the object's initial centroid (normalized by 0.15 m).
- **Grasp (tactile):** 1 if the mean tactile depth exceeds 0.10.
- **Flow:** fraction of the 30 subgoals reached, plus partial credit toward the next one.
- **Safety:** marker displacement > 8 px ends the episode with a penalty and a reset.

{{viz: viz/reward.html height=430 caption="Reward explorer: Eq. 20–26 with the paper's constants (Illustrative · not paper data)"}}

## Key Results

{{viz: viz/results.html height=480 caption="Final success: vs RL baselines, across base policies, vs visuo-tactile imitation, across tactile encoders (paper Tables 1–2, Figs. 5–6)"}}

### Four tasks

![The four tasks](figs/fig3-tasks.webp)
*Paper Fig. 3: Peg-in-Hole (5 mm tolerance), Charger Insertion (1.5 mm prong in a 2 mm slot), Cap Opening and Box Opening (a lever on a 1.3 mm edge).*

| Task | Base | **OmniTacTune** | PLD* | PLD (visual) | ViTAL | Training time |
|---|---|---|---|---|---|---|
| Peg-in-Hole | 40% | **100%** | 65% | 60% | 50% | 50 min |
| Charger Insertion | 10% | **100%** | 60% | 30% | 50% | 40 min |
| Cap Opening | 5% | **90%** | 50% | 40% | 45% | 60 min |
| Box Opening | 5% | **85%** | 35% | 20% | 30% | 80 min |

*Paper Table 1 and Sec. 4.1. Final models are evaluated on 20 trials; intermediate checkpoints on 10. All times include the 12-min warm-start (ViTAL has none).*

![RL curves](figs/fig4-rl-curves.webp)
*Paper Fig. 4: success vs wall-clock training time. Note that the Box Opening label says "5% to 80%" while Table 1 says 85%.*

Baselines, briefly:

- **PLD\***: PLD with touch added, but the critic and encoder are not bootstrapped. It learns slower and less stably.
- **PLD (visual only)**: original PLD (critic initialized from offline visual demos). Starts best, ends worst.
- **ViTAL**: visuo-tactile residual RL from scratch, no warm-start. Least sample-efficient.

### Other axes

| Question | Result |
|---|---|
| Different base policies (Peg-in-Hole) | All five go from 15–50% to 75–100% in 50 min |
| vs visuo-tactile imitation (same 50 extra minutes as 40 more demos) | ACT+Tactile 60%, RDP 65%, π0.5+Tactile 45%, vs OmniTacTune on the same backbones: 80 / 90 / 75% |
| Different tactile encoders | Peg: all ≥ 90%. Charger: AnyTouch2 and markers 100%, Sparsh 80%, T3 70% |

## What matters: ablations and data quality

All ablations are on Peg-in-Hole and only shown as curves (App. C.2, Figs. 15–18). There are no tabulated numbers, so only the direction is reported here.

| Ablation | Effect |
|---|---|
| No encoder/critic warm-start optimization (= PLD*) | Unstable early, weaker overall |
| No ControlTac augmentation | Unstable |
| No critic loss or no reconstruction loss on the encoder | Lower final success |
| Per-step keypoint conditioning instead of trajectory-level | Over-constrains; breaks ACT as a base |
| Visuo-tactile observations instead of keypoints | Worse than keypoint conditioning |
| No contact gate | Worse |
| No scheduler, no scaling, or scale 0.5 | All worse than 0 → 0.15 |
| Remove any reward term | Slower and lower |

**Why human-video bases win.** App. C.1 measures smoothness of the object trajectory (higher is smoother):

| Source | M-SPARC ↑ | M-LDLJ ↑ |
|---|---|---|
| Human demos | −2.889 | −18.03 |
| Teleop demos | −7.320 | −19.70 |
| Human policy | −2.664 | −17.29 |
| Teleop policy | −9.521 | −20.89 |

Their explanation: teleoperators can't feel contact, so teleop data is jerky in the contact phase, and imitating it makes this worse. This is also why only Peg-in-Hole has teleop baselines at all.

## Limitations (per the authors)

- Inherits real-world RL costs: **manual resets** and **hardware wear**, which is worst for fragile gel-based tactile sensors.
- Motion priors and augmentation could be better; world models that generate visuo-tactile rollouts are named as future work.
- One embodiment and one sensor tested; the authors call extending to others "straightforward".

## Claude's Take

> [!claude] The contribution is the warm-start, not the residual
> Residual RL on a frozen policy with a scheduled scale is [[pld]]'s recipe.
>
> What is new is the cold-start fix: when the demos have no tactile channel, bootstrap the critic and tactile encoder from 12 minutes of base-policy rollouts plus ControlTac-synthesized touch.
>
> The cleanest evidence is PLD* (same inputs, no bootstrapping) at 35–65% vs 85–100%. That gap is the paper's real claim.

> [!claude] "Policy-agnostic" relies on the flow representation
> The residual sees keypoint-flow subgoals for every base policy, and the dense reward is also computed from the generated flow.
>
> So ACT, DP and π0.5 are "plugged in" on top of the same object-flow generator, which needs per-task fine-tuning on 50 demos.
>
> Agnostic to the action head, yes. But not to the task representation, and those baselines only ran on Peg-in-Hole.

> [!claude] How much is touch, and how much is reward shaping?
> PLD (visual only) has no tactile reward, no tactile input and a different critic init, so its 37.5% average mixes three differences at once.
>
> The clean "touch vs no touch" comparison would be OmniTacTune with the tactile input masked but the same reward and warm-start. That ablation is missing.
>
> The marker-MLP result (100% on both tasks) suggests a coarse contact signal is most of what's needed.

> [!claude] The imitation comparison favors the RL side
> Table 2 gives IL 40 extra teleop demos (50 → 90), the paper's own "too noisy for contact" data source. OmniTacTune's 100% uses human-video flow plus 50 min of on-robot RL with an operator labeling success. It's a fair *time* budget but not a fair *data-quality* budget. Still, RDP at 65% vs OmniTacTune on DP at 90% is a meaningful gap.

> [!claude] Small-n numbers with inconsistencies
> Final numbers are 20 trials each (checkpoints 10), with no seeds or error bars reported, so ±10 points is within noise. There are also a few internal inconsistencies:
>
> Box Opening 80% (Fig. 4) vs 85% (Table 1); ACT and π0.5 start at 20% (text) vs 25% / 15% (Fig. 5, Table 2); the safety term sits inside vs outside the normalization (Eq. 20 vs Sec. 3.4).

> [!question] How exactly are reach and flow rewards switched?
> Sec. 3.4 says reach applies "before grasping" and flow "after grasping", but Eq. 20 sums both with fixed weights. It is unclear whether the grasp event (binary gripper or tactile contact) zeroes one term. This matters for how dense the signal is during transport.

> [!question] What does "training time" include?
> The curves are plotted in wall-clock minutes with 12 min of warm-start. It isn't stated whether manual reset time and ControlTac generation (said to run asynchronously) are counted, nor how many episodes fit in 40–80 min.

## Discussion Log

- **2026-12-09**: Initial write-up from arXiv v1 (2607.03723, 29 pages incl. appendix) and the project page.

## My Notes

## Related Work to Read

- **ViTAL** (ref. [63]): the visuo-tactile real-world RL baseline.
- **ControlTac** (ref. [66]): force-conditioned tactile image generation used for augmentation.
- **RDP / Reactive Diffusion Policy** (ref. [10]): the slow-fast visuo-tactile IL baseline; also a baseline in [[omnivta]].
- **WSRL** (ref. [23]) and **HIL-SERL** (ref. [21]): the warm-start / async real-world RL lineage.
- **Im2Flow2Act** (ref. [27]) and **GenFlowRL** (ref. [33]): the object-flow base policy and flow reward.

## TODO

- [ ] Watch the full video for the one-take ~40-min training run and how resets are done
- [ ] Check whether a tactile-masked ablation (same reward, no tactile input) exists in a later version
