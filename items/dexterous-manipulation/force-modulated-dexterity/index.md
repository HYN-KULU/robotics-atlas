---
type: paper
title: "Force-Modulated Dexterity: Unified Compliance for Contact-Rich Manipulation"
short: FOMO-Dex
authors: [Ying Yuan, David Held, Jitendra Malik, Haozhi Qi]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2610.17161
website: https://yingyuan0414.github.io/fomo-dex/
code:
categories: [dexterous-manipulation, force-tactile]
keywords: [dexterous hand, compliance control, admittance control, force feedback, teleoperation, tactile sensing, contact-rich manipulation, tool use, behavior cloning, diffusion policy]
tldr: A robot-side controller for glove teleoperation of a 22-DoF hand on a 7-DoF arm. Operator commands are treated as nominal actions, and force errors along hand-picked task/contact directions are turned into admittance corrections, leaving all other directions stiff. Screwdriving goes from 4.2 to 34.7 turns per teleop episode, and BC policies trained on the corrected actions beat stiff-control demonstrations (bolt-nut 60.8 vs 24.5 turns, screwdriving 6.3 vs 0.6).
status: to-read
tier: B
tier_why: "Admittance corrections for glove teleop of a hand"
idea: force-as-output
added: 2026-12-09
reviewed:
cover: figs/fig1-teaser.webp
related:
  - id: grasps-to-dexterity
    note: Same first author; that paper scales the data for dexterous tool use (grasp pretraining), this one improves the quality of contact-rich teleop demos
  - id: wm-craftnet
    note: Same 22-DoF Sharpa Wave hand with fingertip tactile sensing; WM-Craftnet learns contact state for in-hand rotation with RL, FOMO-Dex regulates contact force with a hand-designed controller
  - id: play2perfect
    note: Both target contact-rich dexterous work; Play2Perfect gets force robustness from sim RL with random force perturbations, FOMO-Dex from an explicit force-feedback layer on real hardware
---

## Summary

### The problem

Glove teleoperation lets an operator command finger and arm *motion*, but they cannot feel the robot's contacts.

- Small motion errors during contact turn into large, inconsistent forces.
- Results: cracked chips, torn cuts, a screwdriver slipping out of the screw.
- Demonstrations collected this way are hard to collect and inconsistent in force.

### The idea

**FOMO-Dex** treats the operator's (or a policy's) command as a *nominal action*. Force feedback is allowed to change only selected components of it.

- Which components: chosen from the task geometry and current contacts (a task frame).
- How: a direction-wise admittance law turns force error into a motion correction.
- Everything else (e.g., the cutting direction, the commanded rotation) stays stiff.

The control ideas are classic (hybrid position/force, task-frame formalism, admittance). The authors say so explicitly; the contribution is applying them to multi-finger teleoperation and using the corrected actions as BC targets.

### Main claims

| Claim | Evidence |
|---|---|
| Less excess force than stiff control | Table 2, four tasks |
| Better task progress in screwdriving | 34.7 vs 4.2 turns/episode (Table 2) |
| More successful demo data per hour after practice | User study, 4 participants (Table 3) |
| Imitate corrected actions, not raw commands | Card-picking lift 67% vs 0% (Table 4a) |
| FOMO-Dex demos train better policies | Bolt-nut 60.8 vs 24.5 turns, screwdriving 6.3 vs 0.6 (Table 4b) |

![FOMO-Dex vs stiff control on three tasks](figs/fig1-teaser.webp)
*Paper Fig. 1: nominal command (gray) and force-driven correction (green). FOMO-Dex avoids the chip cracking, lateral cut and screwdriver slip seen with stiff control.*

{{video: https://yingyuan0414.github.io/fomo-dex/videos_web/teaser.mp4 caption="Project page: autonomous policy rollout trained only on FOMO-Dex teleop demos"}}

## Method

### Hardware

| Part | Model |
|---|---|
| Arm | 7-DoF Tianji Marvin, impedance control |
| Hand | 22-DoF Sharpa Wave |
| Arm-level sensing | Six-axis wrist force-torque sensor |
| Finger-level sensing | Fingertip tactile + joint torque |
| Finger tracking | Sharpa Avatar glove |
| Hand pose tracking | HTC Vive Tracker on the glove |

![System overview](figs/fig2-system.webp)
*Paper Fig. 2: glove + tracker give the nominal action; the FOMO controller modulates it with force sensing before it reaches the arm and hand.*

### The controller in four steps

The command sent to the robot is $u^{cmd}_t = u^{nom}_t \oplus \Delta u_t$ (addition for finger joints, pose composition for the end effector).

1. **Pick interaction directions** $a_i$ from task geometry and contacts. Directions meant to stay stiff are left out of the modulated set $\mathcal{C}$.
2. **Project force** onto each direction: $f_i = a_i^\top F_i$.
3. **Compute a force error.** Two kinds:
   - Bilateral (track a target): $e_i = f_i - f_i^\star$.
   - Unilateral (only cap the load): $e_i = [f_i - f_i^{max}]_+$, zero below the limit.
4. **Admittance law** per direction: $m_i\ddot\xi_i + d_i\dot\xi_i + k_i\xi_i = e_i$, then $\Delta x_i = \xi_i a_i$.

Details of the admittance step:

- Full second-order form: used for directional tool motion (cutting).
- $m_i = k_i = 0$: a pure integrator, used for the other interactions.
- The state $\xi_i$ follows its contact as the direction rotates.
- The state resets when a contact is made or lost, or when its direction enters or leaves $\mathcal{C}$.

**Mapping to the robot.**

- Arm: summed corrections shift the Cartesian equilibrium pose of the arm impedance controller.
- Hand: per-fingertip displacements go through damped least-squares IK to a joint correction $\Delta q$.

![FOMO-Dex controller](figs/fig3-controller.webp)
*Paper Fig. 3: (a) task-frame directions per realization, (b) bilateral vs unilateral force error, (c) direction-wise admittance mapped to the arm or the fingers.*

{{viz: viz/controller.html height=640 caption="The three realizations with their Table 1 settings (click), plus an illustrative 1-D simulation of unilateral vs bilateral force modulation (drawn by Claude)"}}

### Three realizations

| Realization | Task | Directions | Error | Acts through |
|---|---|---|---|---|
| Unilateral load relief | Card picking | Away from the support surface | Unilateral (cap 3.0 N) | Finger joints |
| Translational tool compliance | Paper cutting | Lateral + surface normal; cutting direction stiff | Lateral bilateral, normal unilateral | Arm |
| Multi-contact force regulation | Bolt-nut, screwdriving | Fingertip contact normals | Bilateral, target 0.5–2.4 N | Finger joints |

For multi-contact regulation, per-contact targets come from a shared **grip level** $g$.

- $g$ adapts slowly based on contact loss, friction utilization and excessive loading.
- It is split across active contacts favoring equal loading while minimizing the net wrench from the normal forces.
- The commanded rotation itself is never changed.

### Controller settings (Paper Table 1)

| | Card picking | Paper cutting | Bolt-nut / screwdriver |
|---|---|---|---|
| Rate | 90 Hz | 90 Hz | 90 Hz |
| Force target $f^\star$ | – | – | 0.5–2.4 N |
| Force limit $f^{max}$ | 3.0 N | 3.5 N | 3.0 N |
| Contact on / off threshold | 0.6 / 0.6 N | 5.0 / 2.0 N | 0.25 / 0.15 N |
| Max correction | 0.05 rad | 0.06 m | 0.10 rad |

![Hand configurations before and after modulation](figs/fig6-hand-corrections.webp)
*Paper Fig. 6: gray = nominal teleop command, blue = force-modulated command. Left: the pressing finger retreats from the surface. Right: only the index–thumb contacts change in a tripod grasp.*

### Policy learning

- Policy: diffusion policy on frozen DINOv2 features from a head ZED camera, plus proprioception and force.
- Output: joint-space actions.
- Targets: the **force-modulated** commands actually sent to the robot, not the operator's raw commands.
- Proprioception is randomly masked during training to push the policy toward vision and force.
- Data: 50 demonstrations per task–controller setting.

## Key Results

{{viz: viz/results.html height=600 caption="Teleop controller comparison, user study and BC results (redrawn by Claude from Paper Tables 2–4, hoverable, with table view)"}}

### Baselines

- **Stiff**: executes the operator command directly ($\Delta u = 0$): hand position control, arm impedance control.
- **Naive compliant**: same admittance parameters, applied isotropically instead of along selected directions.

All three share the same interface, rate, sensing, low-level control and safety limits.

### Teleoperation (Paper Table 2)

| Task | Metric | Stiff | Naive | FOMO-Dex |
|---|---|---|---|---|
| Card picking | Success (%) ↑ | 90.9 | 37.5 | **93.8** |
| | Duration (s) ↓ | 22.1±4.2 | 17.2±2.4 | **16.9±4.2** |
| | Exc. frames (%) ↓ | 13.0±5.4 | 7.4±7.9 | **5.9±2.8** |
| | Force exceedance (N) ↓ | 0.32±0.29 | 0.10±0.13 | **0.05±0.03** |
| Paper cutting | Cut rate (cm/s) ↑ | 2.47±0.15 | **3.16±1.12** | 2.63±0.41 |
| | Lateral force (N) ↓ | 2.00±0.41 | 1.61±0.43 | **1.41±0.14** |
| | Normal force (N) ↓ | 4.39±0.94 | 5.28±0.77 | **3.62±0.18** |
| Bolt-nut | Turns/ep ↑ | **23.7±1.2** | 17.0±2.1 | 20.3±1.2 |
| | Exc. frames (%) ↓ | 27.4±4.1 | **8.0±2.0** | 23.3±4.3 |
| | Force exceedance (N) ↓ | 0.64±0.18 | **0.09±0.03** | 0.57±0.21 |
| Screwdriving | Turns/ep ↑ | 4.2±2.2 | 14.6±6.9 | **34.7±5.7** |
| | Slip events/ep ↓ | 1.00±0.00 | 0.75±0.43 | **0.28±0.46** |
| | Exc. frames (%) ↓ | 0.4±0.9 | **0.2±0.2** | 0.3±1.2 |
| | Force exceedance (N) ↓ | 0.186±0.073 | **0.001±0.001** | 0.002±0.009 |

Force exceedance is the time-averaged force above the task's safe threshold (Eq. 12).

What the table says:

- FOMO-Dex wins clearly on card picking and screwdriving.
- In paper cutting it lowers lateral and normal force at a similar cut rate to stiff.
- In bolt-nut it sits *between* stiff and naive on both turns and force; it does not dominate.
- Naive compliance has the lowest force numbers in bolt-nut and screwdriving, but at the cost of progress (and 37.5% card success).

### Paper cutting forces (Paper Fig. 5)

| | Mean axial press | Mean lateral force |
|---|---|---|
| Stiff | 4.72 N | 2.08 N |
| FOMO-Dex | 3.61 N | 1.40 N |

### User study (Paper Table 3)

Protocol: 4 participants, 3 tasks, both controllers, randomized order. 10 trials zero-shot, 10 minutes of practice with both controllers, then 10 more trials each.

Successful demonstration minutes per hour of teleoperation:

| Task | Stiff zero-shot | FOMO zero-shot | Stiff +10 min | FOMO +10 min |
|---|---|---|---|---|
| Card picking | 11.9±5.2 | 20.6±4.0 | 24.3±9.4 | **29.3±5.6** |
| Bolt-nut | 41.0±1.1 | 40.7±1.0 | 30.3±12.8 | **50.2±7.0** |
| Screwdriving | 11.8±6.4 | 17.9±15.2 | 12.4±4.7 | **30.7±10.9** |

- Bolt-nut episodes are all capped at 60 s, so episode length does not separate the controllers there.
- Screwdriving mean episode length after practice: 6.4 s stiff vs 10.4 s FOMO-Dex (longer = more sustained rotation of the long screw).

### Behavior cloning (Paper Table 4)

**(a) Card picking: which action to imitate?** 18 trials each, stage success (%).

| Training target | Reach | Retrieve | Lift |
|---|---|---|---|
| Stiff demos | 100 | 100 | 56 |
| Raw commands + FOMO-Dex at inference ("Comp. Raw") | 100 | 89 | **0** |
| Force-modulated actions ("Comp. Applied") | 100 | 89 | **67** |

**(b) Stiff vs FOMO-Dex demos.** Turns per episode over 10 trials.

| Task | Stiff demos | FOMO-Dex demos |
|---|---|---|
| Bolt-nut | 24.5±4.2 | **60.8±4.5** |
| Screwdriving | 0.6±0.8 | **6.3±2.2** |

Note that "Comp. Applied" is deployed with the *stiff* controller: the policy has absorbed the corrections into its own actions.

## Limitations (per the authors)

- Interaction directions and force targets are specified per task; inferring them online is future work.
- No uncertainty-aware contact estimation yet.
- Broader tasks and objects remain to be evaluated.

## Claude's Take

> [!claude] "Unified" means one formulation, not one controller
> Each task gets its own hand-picked directions, error types, limits, contact thresholds and max correction (Table 1). Even the admittance order changes between tasks.
>
> What is shared is the template: project force onto chosen directions, admit the error, leave the rest stiff. That moves the burden from the operator to whoever configures the task.
>
> The authors list online inference of directions and targets as future work. That is where "unified" would really be earned.

> [!claude] The most interesting result is Table 4a, not Table 2
> Training on raw operator commands and turning FOMO-Dex on at deployment gives **0%** lift. Training on the corrected actions gives 67%.
>
> So the corrections are not a safety layer you can bolt on later. They carry contact information the policy has to learn, in line with DexForce and Contact-Grounded Policy, which the paper cites.
>
> Caveat: 67% vs 56% for stiff demos is 12 vs 10 of 18 trials, a small gap.

> [!claude] Bolt-nut: no teleop gain, large policy gain
> In teleop, FOMO-Dex does slightly *fewer* turns than stiff (20.3 vs 23.7) with similar excess force (23.3% vs 27.4% of frames). Yet BC on its demos does 60.8 vs 24.5 turns.
>
> The paper does not explain this gap. My guess (not a finding): smoother, more consistent finger forces make the demos easier to imitate.
>
> Screwdriving shows the other side: teleop reaches 34.7 turns, the BC policy 6.3. Autonomy is still far from the operator.

> [!claude] Treat the user study as a pilot
> Four participants and standard deviations as large as 17.9±15.2 make per-cell numbers fragile. The cleanest signal is after practice, where FOMO-Dex leads in all three tasks.
>
> Odd detail: with stiff control, bolt-nut throughput *drops* after practice (41.0 → 30.3, std 12.8). With four people that may be noise more than an effect.

> [!claude] Low force can mean the task stopped
> The paper says it itself: "Lower force exceedance alone therefore does not imply better manipulation performance."
>
> Stiff screwdriving has almost no excess-force frames (0.4%) but one slip per episode (1.00). Losing the tool likely also removes the contact that would register force. Read force metrics next to the progress metric.

> [!claude] Two ways to get force-robust dexterity
> [[play2perfect]] gets contact robustness in simulation: RL with random external forces in domain randomization and no force sensing at test time. It keeps >75% success at its largest 10 N disturbance.
>
> FOMO-Dex gets it on the real robot from explicit sensing (wrist F/T, fingertip tactile, joint torque) and a hand-written feedback law, then distills it into BC.
>
> [[wm-craftnet]] uses the same Sharpa Wave hand but only binary touch, learned inside a world model. The same-author [[grasps-to-dexterity]] attacks the data-quantity side of the same tool-use problem.

> [!question] Trial counts and BC episode length
> Table 2 says "over 50 trials" without saying whether that is per task–controller cell or overall, and card success rates like 90.9% and 37.5% do not look like fractions of 50 (e.g. 10/11 and 3/8). Also, the BC bolt-nut policy reaches 60.8 turns per episode while teleop episodes (capped at 60 s) reach about 20; the BC episode length is not stated.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

| Group | Papers |
|---|---|
| Force-informed actions | DexForce; Contact-Grounded Policy; Compliant Residual DAgger |
| Learned compliance | Adaptive Compliance Policy (ACP); UMI-FT; VIDP; Force Policy |
| Compliance on position robots | Minimalist Compliance Control |
| Dexterous teleop / data | DexScrew; DexTeleop-0; DexUMI; DOGlove; Bunny-VisionPro |
| Force from human demos | OSMO; ForceBand |
| Classic control | Raibert & Craig hybrid control; Bruyninckx & De Schutter task frame formalism |

## TODO

- [ ] Watch the stiff vs FOMO-Dex BC rollouts for screwdriving on the project page to see where the policy loses the 34.7 → 6.3 turns
- [ ] Check the code release (marked "Coming Soon") for how the grip level $g$ adapts
