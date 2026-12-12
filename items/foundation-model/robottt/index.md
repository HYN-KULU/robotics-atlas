---
type: paper
title: "RoboTTT: Context Scaling for Robot Policies"
short: RoboTTT
authors: [Yunfan Jiang, Yevgen Chebotar, Ruijie Zheng, Fengyuan Hu, Yunhao Ge, Jimmy Wu, Tianyuan Dai, Scott Reed, Li Fei-Fei, Yuke Zhu, Linxi "Jim" Fan]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2607.15275
website: https://research.nvidia.com/labs/gear/robottt/
code:
categories: [foundation-model]
keywords: [VLA, test-time training, fast weights, long-context policy, robot memory, in-context learning, DAgger, bimanual manipulation, flow matching, GR00T]
tldr: "Adds test-time-training layers across timesteps to GR00T N1.7's action head, keeping up to 8K timesteps of history in fast weights at constant per-step cost. On three real bimanual assembly tasks it scores 79.4% vs 42.4% (single-step GR00T) and 56.2% (Gated DeltaNet memory); 1K → 8K pretraining context lifts it from 43.9% to 71.5%."
status: to-read
tier: B
tier_why: "TTT layers for long history in a VLA action head; cousin of WAM-TTT"
idea: world-action-models
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: wam-ttt
    note: Same fast-weight TTT layers, different job; WAM-TTT writes a human video into a world action model's video expert with one test-time step, RoboTTT writes the robot's whole rollout history step by step
  - id: pld
    note: Also from NVIDIA GEAR and also about improving a pretrained policy from its own deployment experience; PLD uses residual RL plus distillation, RoboTTT distills DAgger corrections into fast weights
  - id: cleo
    note: Uses DAgger loops to train a deployed VLA student; RoboTTT's DAgger Distillation is a different way to use the same kind of correction data
---

## Summary

### Problem

Most robot foundation models see only the current observation or a few recent frames.

Long visuomotor history would help with:

- one-shot imitation from a demonstration video,
- improving from the robot's own mistakes,
- tracking progress in long multi-stage tasks.

Attention over history gets slower as context grows. Recurrent states are cheap but small.

### Idea

Use **Test-Time Training (TTT) layers** as the memory along the time axis.

- The memory is the weights of a small MLP (**fast weights**).
- Each timestep, the MLP takes one gradient step to map keys to values, then answers a query.
- State size is fixed, so per-step cost does not grow with history.

### Contributions

1. A way to insert TTT layers into a VLA (GR00T N1.7) without breaking the pretrained model.
2. A training recipe that scales context to **8K timesteps**: sequence action forcing plus truncated backprop through time.
3. Loss masking to learn from context: **one-shot imitation from a human video** and **DAgger Distillation**.
4. Evidence that closed-loop performance grows with pretraining context length.

![](figs/fig1-overview.webp)
*Paper Fig. 1: long-horizon assembly, one-shot imitation from a human video, on-the-fly recovery and perturbation robustness.*

## Method

![](figs/fig2-architecture.webp)
*Paper Fig. 2: TTT layers after the attention layers in the DiT action head; training over sequences (left), inference propagating fast weights (right).*

### Architecture

| Part | Choice |
|---|---|
| Base model | GR00T N1.7 (Eagle VLM + 16-layer DiT action head, 538M) |
| Added | One TTT layer per DiT layer, ~10M each, 690M total |
| Fast model | Two-layer MLP with GeLU, plain gradient descent |
| TTT loss | Key–value binding: $\lVert f_W(K_t) - V_t \rVert^2$ |
| Tokens through TTT | 16 register tokens, proprioception, noised action tokens |
| Not through TTT | VL tokens (for cost; registers carry VL information) |

- **Attention works within a timestep; TTT works across timesteps.**
- A learned **tanh gate** (initialized at 0.001) scales the TTT output, so training starts from the unchanged pretrained model.

### Training over sequences

{{viz: viz/sequence-masks.html height=470 caption="Which timesteps write fast weights, get a loss, or share a gradient segment in each training mode (Illustrative · not paper data)"}}

- Each training example is a whole trajectory (or a long sub-trajectory).
- Fast weights update inside the sequence. The loss is averaged over all timesteps.
- Projections and the initial fast weights $W_0$ are learned by the outer loss ("gradients of gradients").

**Sequence action forcing.**

- Each action chunk gets its own flow-matching noise level.
- With one shared level, training was unstable.

**Truncated backprop through time (TBPTT).**

- The sequence is split into segments; gradients stay within a segment.
- Fast weights carry over across segments, detached.
- GPU memory depends on segment length, not context length.

### Learning from context by masking the loss

| Mode | Writes fast weights | Imitation loss |
|---|---|---|
| Normal robot steps | Yes | Yes |
| Human video before a robot trajectory | Yes | No |
| DAgger: robot's own actions (incl. mistakes) | Yes | No |
| DAgger: human corrections | Yes | Yes |

- **One-shot imitation**: trained on (human video, robot trajectory) pairs of the same Circuit configuration. The prompt is always "assemble circuit", so the goal is only in the video.
- **DAgger Distillation**: the model sees its failures as context and learns to produce the correction. The authors frame it as Algorithm Distillation for robots.

### Training setup

| Stage | Setting |
|---|---|
| Pretraining data | Tabletop bimanual robot data + egocentric human data (EgoScale) |
| Pretraining | Only TTT (or GDN) layers trained; context grows to the target; 30K steps; 16 GB200 |
| Post-training | All parameters; 1K context; 20K steps per task; 8 GB200 |
| Deployment | YAM bimanual, 4 RealSense D405 cameras, RTX 5090, 30 Hz |

## Key Results

{{viz: viz/results.html height=540 caption="Main scores, context scaling and long-context capabilities (Paper Figs. 7–8, Tables 1–3; exact values from the project page chart data)"}}

### Tasks

| Task | Real data | Avg. episode | Notes |
|---|---|---|---|
| Pup Go Car | 8 h | 2 min | Roof + wheel assembly with a drill, handoffs, a car flip |
| Circuit | 6 h | 1 min | 80 configurations; train on 20, test on 60 unseen |
| Gear Bot | 5 h | 5 min | Ten stages, two chassis flips |

Baselines:

- **GR00T N1.7**: current observation only.
- **GR00T N1.7 Hist.**: one extra history frame.
- **GDN**: same model with TTT replaced by Gated DeltaNet (fixed-size recurrent state, no test-time gradient step).

### Main scores (task completion %)

| Method | Avg. | Pup Go Car | Circuit (unseen) | Gear Bot |
|---|---|---|---|---|
| **RoboTTT** | **79.4** | **89.25** | **78** | **71** |
| GDN | 56.2 | 56.75 | 52.94 | 59 |
| GR00T N1.7 Hist. | 49.3 | 39.5 | 54.26 | 54 |
| GR00T N1.7 | 42.4 | 57 | 23.15 | 47 |

Full successes: RoboTTT 9/20, 13/20, 2/10. No baseline completes Gear Bot.

### Context scaling (average score)

| Pretraining context | 128 | 256 | 512 | 1K | 2K | 4K | 8K |
|---|---|---|---|---|---|---|---|
| RoboTTT | 30.82 | 28.97 | 39.3 | 43.9 | 54.32 | 60.33 | 71.5 |
| GDN | 1.5 | 17.95 | 40.2 | 34.62 | 42.59 | 35.55 | 44.32 |

- References: GR00T N1.7 37.63, GR00T N1.7 Hist. 45.67.
- These runs predate the DAgger training in the main Pup Go Car numbers.

### Capabilities

| Test | RoboTTT | GDN | GR00T N1.7 | GR00T Hist. |
|---|---|---|---|---|
| One-shot imitation, Circuit (score) | 65% | 33% | n/a | n/a |
| One-shot imitation, full successes | 6/10 | 0/10 | n/a | n/a |
| Roof removed, recovers | 15/20 | 13/20 | 10/20 | 3/20 |
| Tire removed, recovers | 18/20 | 18/20 | 11/20 | 5/20 |

{{video: https://research.nvidia.com/labs/gear/robottt/videos/circuit-1.mp4 caption="Project page: one-shot imitation of an unseen Circuit configuration from a human video"}}

### DAgger Distillation (Pup Go Car)

- Data: 100 DAgger trajectories (50 from RoboTTT, 50 from GR00T N1.7), shared by all methods.
- Standard DAgger (corrections only): +9% on average over four methods, +13% on the two sequence models.
- DAgger Distillation: +36% for RoboTTT, +29% for GDN.
- GR00T N1.7 trained on full trajectories vs corrections only: 57% both. Robot actions add nothing as targets, only as context.

{{video: https://research.nvidia.com/labs/gear/robottt/videos/on-the-fly-roof.mp4 caption="Project page: on-the-fly recovery on the roof screw after DAgger Distillation"}}

![](figs/fig11-recovery.webp)
*Paper Fig. 11: drill progress over time; the policy misses the screw twice, re-aligns and succeeds.*

## What matters: Ablations

Pup Go Car, Fig. 12. The paper gives relative numbers only.

| Change | Effect |
|---|---|
| No sequence action forcing | Large drop; robot makes no meaningful progress |
| Linear fast model instead of MLP | 27% worse than MLP, still above GR00T N1.7 |
| State tokens → + action tokens | +23% relative |
| + register tokens (full model) | +18% relative |
| Register tokens added to GR00T N1.7 | No gain |

## Limitations (per the authors)

- Longer training context costs more training compute.
- The TTT objective is a generic key–value loss; robotics-specific objectives are unexplored.
- It does not fix every failure mode; RL on task success is a suggested next step.

## Claude's Take

> [!claude] The fair comparison is GDN, not GR00T
> GDN has the same placement, gating and parameter count; only the memory update rule differs.
> Against it, RoboTTT gains 23 points on average, 6/10 vs 0/10 on one-shot imitation, and ties on tire recovery.
> The "87% over single-step" headline mixes memory with everything else that differs from plain GR00T.

> [!claude] Pup Go Car main numbers include DAgger
> The main-table Pup Go Car scores match the post-DAgger bars of Fig. 10 (RoboTTT 89.25 with DAgger Distillation, GR00T N1.7 57 with standard DAgger).
> So part of the headline average comes from DAgger Distillation, which only sequence models can use.
> The cleaner memory-only comparison is the context-scaling figure, where everything predates DAgger.

> [!claude] The scaling claim rests on one curve
> Seven context lengths, one run each, three tasks averaged.
> The curve is not monotone at the low end (128 → 256 drops), and GDN's own curve zigzags (40.2 → 34.62 → 42.59 → 35.55).
> "Steady gains" is plausible from 1K to 8K but the variance per point is unknown.

> [!claude] Close cousin of WAM-TTT
> Both papers put TTT fast weights into a robot model and both read human video through them.
> RoboTTT trains the in-context use end to end over long sequences. [[wam-ttt]] meta-trains a memory and takes one gradient step at deployment.
> Notably, WAM-TTT's in-context baseline collapses in new scenes; RoboTTT shows in-context human video can work when trained for it.

> [!question] 62% or 63%? And from 1K or from 2K?
> The abstract says the 8K model beats the 1K model by 62%; the intro says 63%. The plotted values (71.5 vs 43.9) give 63%.
> The Fig. 8 caption says RoboTTT surpasses the best short-context baseline "from 1K onward", but at 1K it scores 43.9 vs 45.67.

> [!question] Does post-training at 1K limit the 8K model?
> Post-training uses a 1K context for every model, yet the scaling curve varies pretraining context only.
> It is unclear how much of the 8K benefit survives a 1K post-training window, or whether rollouts longer than 1K steps behave out of distribution.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- TTT layers: "Learning to (Learn at Test Time)" (Sun et al., 2024) and "Test-Time Training Done Right" (Zhang et al., 2025).
- Gated DeltaNet (Yang et al., 2024): the GDN baseline's memory.
- Algorithm Distillation (Laskin et al., 2023): what DAgger Distillation adapts.
- EgoScale (Zheng et al., 2026): the egocentric human data in the pretraining mix.

## TODO

- [ ] Watch the Gear Bot full-success rollout on the project page.
- [ ] Check whether code or weights get released.
