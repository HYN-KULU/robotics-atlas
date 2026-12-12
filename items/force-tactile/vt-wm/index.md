---
type: paper
title: "Visuo-Tactile World Models"
short: VT-WM
authors: [Carolina Higuera, Sergio Arnaud, Byron Boots, Mustafa Mukadam, Francois Robert Hogan, Franziska Meier]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2602.06001
website: https://carolinahiguera.github.io/vtml
code:
categories: [force-tactile, world-action-model]
keywords: [world model, visuotactile, tactile sensing, contact-rich manipulation, latent dynamics, model predictive control, cross-entropy method, object permanence, zero-shot, tactile representation learning]
tldr: A multi-task latent world model that predicts next Cosmos (vision) and Sparsh-X (Digit 360 touch) latents from actions, then plans with CEM against a goal image. Compared with the same model without touch, imagined rollouts are ~33% better at object permanence and ~29% better at keeping untouched objects still; real-robot plan success is equal on reaching and 8–24 points higher on contact tasks (e.g. 69% → 93% on reach & push).
status: to-read
tier: B
tier_why: "Touch in a latent world model as a contact detector"
added: 2026-12-09
reviewed:
cover: figs/fig1-teaser.webp
related:
  - id: omnivta
    note: Also a visuo-tactile world model, but OmniVTA predicts future touch to drive a diffusion policy, while VT-WM predicts vision + touch latents and plans with CEM
  - id: wm-craftnet
    note: Touch-conditioned world model used as a state estimator for a PPO rotation policy (no imagination); VT-WM uses its world model as the simulator for planning
  - id: ctrl-world
    note: Vision-only action-conditioned world model for policy evaluation; the hallucinations VT-WM targets (vanishing or drifting objects under occlusion) are the same failure class
  - id: t2-z
    note: Another fix for vision-only world model errors; T2-z fits a per-environment latent, VT-WM adds a contact modality
  - id: t-rex
    note: Fingertip touch inside a VLA policy rather than a world model; both argue touch resolves states vision cannot see
---

## Summary

**Problem.** Vision-only world models (V-WMs) get robot kinematics right but hallucinate object interactions. Objects vanish when the hand occludes them, teleport, or move without being touched.

**Idea.** Add fingertip touch to the world model's state. Touch tells the model whether the hand is actually in contact, which an exocentric camera often cannot.

**What they built.**

- **VT-WM**: a 12-layer transformer that predicts the next vision latent (Cosmos tokenizer) and the next tactile latent (Sparsh-X on four Digit 360 fingertips) given actions.
- Trained on 8 teleoperated contact-rich tasks on a Franka + Allegro hand.
- Used for **zero-shot planning**: CEM in imagination, cost = distance to a goal image.

**Main claims (vs. the same setup without touch).**

| Claim | Number | Where |
|---|---|---|
| Object permanence (objects in motion) | ≈ 33% lower normalized Fréchet distance | Fig. 4 |
| Causal compliance (static objects stay still) | ≈ 29% lower | Fig. 6 |
| Real-robot planning | equal on reaching, up to 35% higher (relative) on contact tasks | Fig. 7 |
| New task from 20 demos | 77% success | Sec. 4.3 |

![VT-WM teaser](figs/fig1-teaser.webp)
*Paper Fig. 1: planning a cube stack in imagination. The V-WM (top) loses the blue cube in the hand; the VT-WM (bottom) keeps it and releases it on the yellow cube.*

The [project page](https://carolinahiguera.github.io/vtml) has the same figures. No code is linked.

## Method

{{viz: viz/pipeline.html height=540 caption="VT-WM training and CEM planning; click boxes for details (drawn by Claude from Sec. 3, App. B and Algorithm 1)"}}

### The model

| Part | Choice |
|---|---|
| Vision | Cosmos tokenizer (frozen), 9 frames at 6 fps = 1.5 s, 320 × 192 |
| Touch | Sparsh-X (fine-tuned), 2 frames per Digit 360 sensor = last 0.16 s, 4 fingertips |
| Actions | Δ wrist translation + quaternion, plus a **binary** hand open/close; 30 Hz chunked by 5 |
| Predictor | 12-layer transformer: spatial then temporal self-attention, then cross-attention to actions; RoPE |
| Size | 173M parameters, 96M trained |

**Why short touch, long vision.** Touch is fast and local, vision slow and global. So the model sees 1.5 s of video but only 0.16 s of touch.

**Tokens.** Vision and touch tokens are concatenated along the spatial axis. Spatial attention lets them talk within a timestep.

![VT-WM architecture](figs/fig3-architecture.webp)
*Paper Fig. 3: Cosmos and Sparsh-X latents go through projectors into the predictor, conditioned on actions.*

### Training

- **Loss** = L1 teacher forcing + L1 sampling loss, equal weights, on both vision and touch latents.
- The sampling loss rolls out H = 3–5 steps without gradients, then predicts from those states. This is the V-JEPA 2-AC recipe (Assran et al., 2025).
- **Data**: 124 teleoperated demos (112k datapoints, ~40 s each) over 8 tasks, successes and failures both kept. Validation: 26 demos.
- AdamW, peak lr 3e-4, 80k updates, batch 64 on 32 A100s.

### Planning

- CEM: 36 particles, 10 iterations, top 5 elites, 2 s horizon at 6 Hz, 7-D actions (wrist pose + gripper bit).
- **Cost uses vision only**: ℓ2 between the final predicted visual latent and the goal-image latent.
- Touch enters twice, indirectly: as **initial context** (am I already touching?) and through **better learned dynamics**.
- The best plan runs **open loop**; up to 3 CEM calls per attempt.

## Key Results

{{viz: viz/results.html height=560 caption="Real-robot planning success and per-task significance of the imagination metrics (redrawn by Claude from Fig. 7 labels and Sec. 4.1)"}}

### Imagination quality

Metric: CoTracker keypoints on objects, normalized Fréchet distance between imagined and real trajectories, under the real action sequence.

| Task | Object permanence (t) | Causal compliance (t) | CC reduction |
|---|---|---|---|
| Place fruits | 4.38, p < 0.001 | 3.66, p < 0.001 | 43.6% |
| Push fruits | 6.06, p < 1e-6 | 2.28, p < 0.05 | 16.4% |
| Wipe with cloth | n.s. | 2.99, p < 0.01 | 66.1% |
| Stack cubes | 2.40, p < 0.05 | 1.75, p = 0.09 | small |
| Scribble with marker | n.s. | −1.22, p = 0.23 | worse |

- Object permanence: reductions of 18–47% across all five tasks, mean ≈ 33%.
- Causal compliance: mean ≈ 29%, but **scribble gets worse**.

![V-WM hallucinations](figs/fig5-hallucinations.webp)
*Paper Fig. 5: hand hovering above a cloth (left) and a failed grasp (right). The V-WM moves the cloth and makes the marker vanish; the VT-WM keeps both in place.*

### Real-robot planning

5 trials per task, random initial conditions, same scene.

| Task | V-WM | VT-WM | Gap |
|---|---|---|---|
| Reach button | 100% | 100% | 0 |
| Push fruits | 83% | 92% | +9 |
| Reach & push | 69% | 93% | +24 |
| Wipe cloth | 70% | 92% | +22 |
| Stack cubes | 75% | 83% | +8 |
| New task: plate in rack (20 demos) | — | 77% (78% in Fig. 7) | — |

![Planning success](figs/fig7-planning-success.webp)
*Paper Fig. 7: success rates (left) and the goal images for each subgoal (bottom).*

### Why V-WM plans fail (App. D)

| Task | V-WM failure in imagination | Real outcome |
|---|---|---|
| Push fruits | fruit distorts when occluded | object topples or moves less |
| Reach & push | hand hovers just above the object | push misses, object stays |
| Wipe cloth | hand hovers above the cloth | cloth barely moves |
| Stack cubes | cube vanishes from the hand | cube not placed |

The common pattern: **without touch, "almost touching" and "touching" look the same**, so the planner happily chooses a hovering plan.

## Limitations (per the authors)

- Only one tactile sensor type (Digit 360), though any sensor with a pretrained encoder should work.
- Imagination is evaluated on unseen trajectories of **training tasks** only.
- Planning tests randomize the robot start but use the **same scene and objects**.
- CEM needs many autoregressive rollouts, so plans run **open loop** in chunks, unlike closed-loop policies.

## Claude's Take

> [!claude] The hand is used as a gripper, so this is touch-as-contact-detector
> Actions are wrist pose plus a **binary** open/close of pre-set hand configurations. The Allegro's 16 joints are never planned. Touch here answers "in contact or not, and where". That is exactly what the wins look like (hover vs touch, cube in hand or not). It says little yet about touch for dexterous finger control.

> [!claude] "Up to 35%" is relative; the absolute gap is 8–24 points on 5 trials
> 69% → 93% is +24 points, reported as ↑35.1%. With 5 trials per task and one scene, each gap is a handful of rollouts. The qualitative failure analysis in App. D is more convincing than the percentages.

> [!claude] Touch never appears in the cost, which is the clean part
> The planner still optimizes a pure image-goal distance. Touch only changes *which futures the model believes*. That isolates the claim nicely: better dynamics → better plans, with no tactile goal engineering.

> [!claude] Three ways touch enters a world model in this library
> - **VT-WM**: predict vision + touch latents, plan with CEM.
> - [[omnivta]]: predict future touch, a diffusion policy acts on the gap to the current touch.
> - [[wm-craftnet]]: an RSSM over binary touch + depth whose state feeds a PPO policy, no imagination at all.
>
> Only VT-WM tests whether touch improves *imagination* itself.

> [!question] How are 83%, 69%, 93% possible from 5 trials?
> Sec. 4.2 says success is "averaged over five trials per task". Single-goal push fruits shows 83% and 92%, which are not multiples of 20%. Maybe per-subgoal or partial credit, or more trials than stated. The protocol is not given.

> [!question] Is the V-WM the same network minus touch tokens?
> App. B says V-WM and VT-WM share the training data. It does not say whether the V-WM has the same size, losses and training length. This matters for reading every comparison.

> [!question] New-task number: 77% or 78%, and what is "↑250%"?
> The text says 77% over ten trials; the Fig. 7 bar says 78% with a "↑250.0%" label, but no V-WM baseline is shown for this task.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **V-JEPA 2 / V-JEPA 2-AC** (Assran et al., 2025): the vision-only latent world model + CEM planning recipe VT-WM extends.
- **Sparsh / Sparsh-X** (Higuera et al., 2024; 2025): the tactile encoders.
- **Digit 360** (Lambeta et al., 2024): the fingertip sensor.
- **RoboPack** (Ai et al., 2024): tactile-informed dynamics for dense packing.

## TODO

- [ ] Read V-JEPA 2-AC's planning section to see what VT-WM changed beyond adding touch
- [ ] Check whether a code or dataset release appears on the project page
