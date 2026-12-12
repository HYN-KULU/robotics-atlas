---
type: paper
title: "Force Policy: Learning Hybrid Force-Position Control Policy under Interaction Frame for Contact-Rich Manipulation"
short: Force Policy
authors: [Hongjie Fang, Shirun Tang, Mingyu Mei, Haoxiang Qin, Zihao He, Jingjing Chen, Ying Feng, Chenxi Wang, Wanxi Liu, Zaixing He, Cewu Lu, Shiquan Wang]
year: 2026
venue: RSS
arxiv: https://arxiv.org/abs/2602.22088
website: https://force-policy.github.io/
code: https://github.com/force-policy/ForcePolicy
categories: [force-tactile]
keywords: [contact-rich manipulation, hybrid force-position control, interaction frame, force feedback, imitation learning, peg-in-hole, real-time control, point cloud, teleoperation]
tldr: Splits a contact-rich policy in two. A frozen 5 Hz vision policy (RISE-2) handles free-space motion; on contact, a 50 Hz local policy predicts an interaction frame, a force/position selection mask and a reference wrench for a hybrid force-position controller. Frame labels are recovered from teleop demos with an energy-based rule plus a Gemini call. On three real tasks (four settings) it finishes 95% / 65% / 100% / 90% vs at most 62.5% / 10% / 80% / 20% for six baselines.
status: to-read
tier: A
tier_why: "Representative: the policy outputs an interaction frame, selection mask and wrench for hybrid control"
idea: force-as-output
added: 2026-12-09
reviewed:
cover: figs/fig1-teaser.webp
related:
  - id: foar
    note: Predecessor from the same group (Hongjie Fang co-first author). FoAR gates force features by predicted contact and nudges position; Force Policy hands control to a separate force policy with explicit hybrid control, and beats FoAR in every task here
  - id: force-modulated-dexterity
    note: Same classic idea (force along task-frame directions, position elsewhere). FOMO-Dex hand-picks the directions per task; Force Policy learns to predict the frame from demos. Force Policy is already on FOMO-Dex's reading list
  - id: pld
    note: Same structural pattern of a frozen generalist base plus a small specialist that takes over; PLD's specialist is an RL residual for a VLA, Force Policy's is a supervised 50 Hz force policy on top of RISE-2
  - id: fp2
    note: Successor from the same group; keeps hybrid force-position control but conditions the fast force policy on a frozen robot foundation model instead of RISE-2
  - id: mate
    note: Same group; composes a slow vision policy and a fast force policy asynchronously, close to Force Policy's two-rate setup
---

## Summary

### The problem

Contact-rich tasks need two things that pull in opposite directions:

- **Global**: decide where to go and how to align, and generalize across objects. Vision does this well.
- **Local**: once in contact, keep the right force in the right direction at high rate. Force feedback does this well.

The paper's complaint about prior work:

| Line of work | Problem |
|---|---|
| Monolithic vision-force policies (ForceVLA, TA-VLA, FoAR) | Force is noisy and useless in free space but still enters every decision; one network must be both general and fast |
| Slow-fast policies (RDP) | The slow policy depends on the fast tokenizer, so you cannot swap in any slow policy |
| Learned compliance (ACP, admittance gains) | Learns controller *parameters*; the interaction *structure* (which axes are force-controlled) is assumed |

### The idea

1. Define an **interaction frame (IF)** from physics: its z-axis is the direction you push against a constraint, its x-axis the direction you move along.
2. **Recover** that frame from teleop demos, using which kind of energy loss dominates (friction vs stiffness).
3. Train a **local force policy** that predicts the frame, which axes to force-control, and the target wrench.
4. Let a **global vision policy** drive until the local policy claims control.

![Force Policy teaser](figs/fig1-teaser.webp)
*Paper Fig. 1: humans plug in an EV charger with vision for global movement and force feedback for local contact; Force Policy mirrors this as a 5 Hz global vision policy and a 50 Hz local force policy.*

### Main claims

| Claim | Evidence |
|---|---|
| Better than vision-only and force-aware baselines | Table II, three tasks, six baselines |
| Tracks demo force profiles | Fig. 5 force curves, Table III pushed distance |
| Generalizes to unseen objects | Table IV, six objects |
| Energy-based frame recovery beats prior fits | Fig. 6, failure 3.6% vs 4.0–61.2% |
| Scheduler reduces jerk | Fig. 7 SPARC, Supp. Table V |

## Method

{{viz: viz/pipeline.html height=600 caption="Force Policy pipeline (click a block) and the four task modes with their selection masks from Paper Table I (drawn by Claude)"}}

### 1. Interaction frame: the physics

The environment near the contact point is modeled by a symmetric stiffness matrix $K_{env}$.

- Its stiff eigen-directions form the **constraint subspace** $\mathcal{U}$ (you push against these).
- Its soft eigen-directions form the **motion subspace** $\mathcal{T}$ (you move along these).
- The supplement proves (Hertzian contact, symmetric patch) that one rotation diagonalizes both translational and rotational stiffness, so a single frame works for all six axes.

The frame is anchored to the **task intent**:

- z-axis = direction of the dominant intended wrench $\mathcal{W}^*$.
- x-axis = intended twist $\xi^*$ projected orthogonal to z.
- Degenerate cases (static holding, screwing) fall back to a reference vector.

The scope is stated: locally conservative, topologically invariant contacts. Fracture and plastic deformation are excluded.

![Interaction frames for five tasks](figs/fig2-interaction-frame.webp)
*Paper Fig. 2: interaction frames for polishing, peg-in-hole, flipping, screwing and scraping. Red = constraint subspace / intended wrench, green = motion subspace / intended twist.*

### 2. Recovering the frame from demos

In an ideal frictionless rigid contact, power $P = \mathcal{W}^\top\xi = 0$. Real contacts add two parasitic terms:

$$P = \mathcal{W}_c^\top\xi^* + \mathcal{W}^{*\top}\xi_c$$

| Term | Where | Cause | Recovery rule |
|---|---|---|---|
| Dissipative residual $\mathcal{W}_c^\top\xi^*$ | motion subspace | friction, viscosity | Trust the twist; remove its direction from the wrench (Eq. 4) |
| Structural residual $\mathcal{W}^{*\top}\xi_c$ | constraint subspace | stiffness, compliant deflection | Trust the wrench; remove its direction from the twist (Eq. 3) |

**Which one dominates?** The paper argues the raw signals cannot tell: pushing a block against friction and compressing a spring look the same in force and velocity (Supp. Fig. 8).

So it asks **Gemini 3 Pro**, given the initial image and the task text, to pick the dominant source. Reported classification accuracy: 100.0%, 92.0%, 98.0% on the three tasks.

{{viz: viz/if-recovery.html height=580 caption="Illustrative · not paper data: a 2-D scraping toy showing why the measured force tilts with friction and how orthogonalizing against the twist fixes it (drawn by Claude)"}}

### 3. From frame to control labels

Each demo patch is classified into one of four **task modes** by IF-aligned force and velocity. The mode sets the 6-D selection mask $S$ (1 = force control) and reference wrench (Table I):

| Mode | Condition | Mask $S$ (Tx Ty Tz Rx Ry Rz) |
|---|---|---|
| Free | $\|\mathcal{W}\| \approx 0$ | 0 0 0 0 0 0 |
| Surface | $\|f_z\| \gg \|f_{xy}\|$ | 0 0 1 0 0 0 |
| Insertion | $\|f_x\| \gg \|f_{yz}\|$ | 0 1 1 0 1 1 |
| Rotation | $\|\omega_z\| \gg 0$, $\|f_z\| \gg 0$ | 0 0 1 0 0 0 |

### 4. The two policies

| | Global vision policy | Local force policy |
|---|---|---|
| Rate | 5 Hz | 50 Hz |
| Model | RISE-2 (frozen after its own training) | ResNet-18 (wrist image) + GRU (pose and wrench history), FiLM on the global feature |
| Inputs | Global RGB-D point cloud | Wrist image, EE pose and wrench history, global feature $\phi(I_{t'})$ |
| Outputs | Actions in free space; a 512-d feature always | IF, mask $S$, reference wrench, 50 Hz action chunk (MIP head) |

**Router.** No extra module: the local policy's predicted $S$ is the switch. Any force-controlled axis → the local policy takes over. Unintended contacts do not set $S$, so the global policy keeps control.

### 5. Deployment

- **Asynchronous scheduler**: both policies run in their own threads; outputs are resampled to 50 Hz.
- **DTW chunk alignment**: a new chunk is aligned to the recent executed trajectory, and waypoints before the best entry point are dropped. DTW takes ~20 ms, so 1–2 more steps are dropped.
- **Acceleration-continuous planning**, then a non-real-time hybrid force-position controller from Flexiv [79].

![Architecture and scheduler](figs/fig3-architecture.webp)
*Paper Fig. 3: global vision policy (5 Hz), local force policy (50 Hz), and the dual-policy asynchronous scheduler with DTW chunk alignment.*

## Key Results

{{viz: viz/results.html height=560 caption="Stage-wise success, force regulation, unseen objects, frame recovery and scheduler results (redrawn by Claude from Paper Tables II–VI and Figs. 6–7, hoverable, with table views)"}}

### Setup

| Item | Value |
|---|---|
| Robot | Flexiv Rizon 4, Flexiv GN-02 gripper, 6-DoF F/T at the flange |
| Cameras | Two RealSense D415 (global + wrist) |
| Demos | 50 per task, arm-to-arm teleop with force feedback (Flexiv TDK) |
| Logging | RGB-D 15 Hz; pose, velocity, F/T 1000 Hz |
| Trials | 20 for Push and Flip, 10 for the others |
| Baselines | RISE-2, π0.5 (vision only); RDP, FoAR, ForceVLA, TA-VLA (force-aware) |

All baselines get the same 6-DoF flange F/T signal.

![Tasks](figs/fig4-tasks.webp)
*Paper Fig. 4: Push and Flip (push a box to a ~20 kg block, then flip it), Plug in EV Charger (~160 N insertion), Scrape off Sticker (Easy: contact only; Hard: ~35 N press on the glued side).*

### Final-stage success (Paper Tables II and VI)

| Policy | Flip | EV charger | Sticker Easy | Sticker Hard |
|---|---|---|---|---|
| RISE-2 | 42.5 | 0.0 | 80.0 | 10.0 |
| π0.5 | 52.5 | 0.0 | 70.0 | 20.0 |
| RDP | 57.5 | 5.0 | 70.0 | 20.0 |
| FoAR | 60.0 | 10.0 | 40.0 | 20.0 |
| ForceVLA | 30.0 | 0.0 | 0.0 | 0.0 |
| TA-VLA | 62.5 | 0.0 | 50.0 | 10.0 |
| **Force Policy** | **95.0 ± 7.2** | **65.0 ± 24.1** | **100.0 ± 0.0** | **90.0 ± 22.6** |

Values in %, ± = 95% CI (Table VI). Partial flips and half insertions count 0.5.

What the stage-wise table adds:

- **Reaching contact is easy.** Most policies hit 100% on the first stage of every task.
- **The force stage separates them.** EV charger "match" is 90% for both RISE-2 and Force Policy, but "plug in" is 0% vs 65%.
- **Sticker Hard** is the clearest case: all baselines touch the surface, then drop to 10–20% full removal.

### Force regulation (Paper Table III, Fig. 5)

Demos flip the box with ~15 N; the heavy block moves at ~45 N. Average distance the block was pushed:

| Policy | d (cm) ↓ |
|---|---|
| Force Policy | 0.00 |
| π0.5 | 0.00 |
| FoAR | 0.25 |
| ForceVLA | 0.50 |
| RISE-2 | 0.86 |
| RDP | 1.13 |
| TA-VLA | 1.25 |

![Force profiles on Scrape off Sticker (Hard)](figs/fig5-force-profile.webp)
*Paper Fig. 5: effective force vs task progress. Baselines oscillate or stay well below the demo force (gray dashed); Force Policy follows it.*

{{video: https://force-policy.github.io/assets/videos/sticker_force.mp4 caption="Project page: Scrape off Sticker force video"}}

### Unseen objects (Paper Table IV)

Push and Flip, 5 trials per unseen object (color, shape and stiffness changes):

| Policy | Total successes |
|---|---|
| Force Policy | 23/30 |
| π0.5 | 12/30 |
| TA-VLA | 11/30 |
| RISE-2 | 6/30 |
| ForceVLA | 3/30 |
| RDP | 2/30 |
| FoAR | 1/30 |

Totals summed by Claude from Table IV.

The paper notes RISE-2 usually reaches the near-contact region on novel objects. It fails at the free-motion → contact transition, which is exactly what the local policy takes over.

{{video: https://force-policy.github.io/assets/videos/generalization.mp4 caption="Project page: generalization video"}}

## What matters: Ablations

### Frame recovery (Paper Fig. 6, Scrape off Sticker)

Failure = recovered force axis more than 20° from the true one (world z):

| Method | Failure rate |
|---|---|
| Power-based [63] | 61.2% |
| Analytic [58] | 37.6% |
| Wrench-only [25, 53] | 4.9% |
| Twist-only | 4.0% |
| **Ours (adaptive)** | **3.6%** |

The downstream effect is larger than the label error suggests. Force Policy trained on **wrench-only** labels reaches **50%** on this task, vs **90%** with the adaptive labels.

### Scheduler (Fig. 7, Supp. Table V)

- SPARC smoothness (higher = smoother): linear −4.515 → −2.640, angular −3.935 → −2.967.
- Plugged into vision-only policies on Push and Flip, it raises flip success:

| Policy | Flip, no scheduler | Flip, with scheduler |
|---|---|---|
| RISE-2 | 42.5% | 62.5% |
| π0.5 | 52.5% | 77.5% |

The authors attribute this to dropping "retreating" waypoints that would break contact.

### Disturbances

Under human pushes during the contact phase, the policy moves the end effector to keep the target wrench (Supp. Fig. 16). This is shown qualitatively only.

{{video: https://force-policy.github.io/assets/videos/robust.mp4 caption="Project page: robustness video"}}

## Limitations (per the authors)

- **IF scope**: stable, locally conservative contacts. Fracture and non-conservative transitions are out of scope.
- **Evaluation scope**: two task classes (surface interaction, peg-in-hole), three tasks.
- **No contact-point estimate**: the frame origin sits at the end effector, so true torque control is not supported.
- **Force not used for high-level decisions**, e.g. tugging to check a connector is seated.
- **EV charger** insertion force is close to the arm's torque limits; small errors trigger hardware protection. Force Policy also fails this way.

## Claude's Take

> [!claude] The real contribution is the output space, not the network
> The local policy is small (ResNet-18 + GRU). What changes is *what it predicts*: a frame, a mask and a wrench, executed by a classic hybrid controller.
>
> The strongest evidence is the label ablation: same policy, wrench-only frame labels, 90% → 50%. Frame quality matters more than architecture.
>
> This addresses the limitation [[force-modulated-dexterity]] states (directions hand-picked per task), at least for a parallel gripper.

> [!claude] Part of the Push and Flip gap is the scheduler, not force
> Supp. Table V shows RISE-2 with the async scheduler flips 62.5%, vs 42.5% without. The 42.5% is the Table II baseline number.
>
> So the baselines appear to run without the scheduler, and about 20 of the 52.5-point gap over RISE-2 on flip may come from deployment, not force control.
>
> Sticker Hard (90% vs ≤20%) and EV charger (65% vs ≤10%) are the cleaner force results; there the scheduler alone was not tested.

> [!claude] Read the numbers with 10 trials in mind
> Most tasks have 10 trials. The 95% CIs are wide: EV charger 65 ± 24.1, Sticker Hard 90 ± 22.6.
>
> The big gaps survive this (Sticker Hard 90 vs 20; EV charger 65 vs 10). Small ones do not: Sticker Easy 100 vs RISE-2's 80 ± 30.2 is within noise.

> [!claude] "Learned structure" still has hand-made parts
> - The menu of four task modes and their masks (Table I) is designed by hand.
> - The Insertion mask force-controls axes that the theory puts in the motion subspace, "to cope with high friction and prevent jamming".
> - The dissipative-vs-structural switch comes from a VLM prompt, not from the signals.
>
> What is learned is which mode applies when, the frame orientation and the force target. That is a real step, but it is a selection among templates, not discovery of arbitrary structure.

> [!claude] Lineage: from gating force to handing over authority
> [[foar]] (same group, Nov 2024) keeps one policy and down-weights force when no contact is predicted. Its future work was "hybrid force/position control".
>
> Force Policy is that step: force is not a feature to fuse but a separate controller that takes over. FoAR is one of the baselines and finishes at 10–60%.
>
> The frozen-base-plus-specialist pattern also appears in [[pld]], with an RL residual instead of a supervised force policy.

> [!question] How is the frame labeled per patch?
> §IV-A says Gemini 3 Pro sees "the initial visual context $I_t$" of a Δt patch. It is unclear whether Gemini is called once per patch or once per task, what Δt is, and what the 100.0% / 92.0% / 98.0% accuracies are measured against.

> [!question] Unseen-object column order
> Table IV labels objects only with thumbnails. The order used in the results viz (purple box, vertical box, wooden block, sponge, square box, cup) is matched by eye to Supp. Fig. 17 and could be wrong for the third and fourth columns.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

| Group | Papers |
|---|---|
| Slow-fast / force-aware policies | RDP (Reactive Diffusion Policy); ForceVLA; TA-VLA; [[foar]] |
| Learned compliance | Adaptive Compliance Policy (ACP); EquiContact; TacDiffusion |
| Hybrid control from demos | ForceMimic; Conkey & Hermans 2019 |
| Frame identification | Overbeek et al. 2025 (power-based); Mohammadi et al. 2026 (statistical fusion) |
| Classic control | Raibert & Craig hybrid control; Bruyninckx & De Schutter task frame formalism |
| Backbone | RISE-2 / AirExo-2; MIP ("Much Ado About Noising") |

## TODO

- [ ] Check the released code for the Gemini prompt, patch length Δt and how the router hysteresis is set
- [ ] Watch the EV charger clips to see how the half insertions fail (torque limit vs wrong frame)
