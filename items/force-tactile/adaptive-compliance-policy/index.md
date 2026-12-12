---
type: paper
title: "Adaptive Compliance Policy: Learning Approximate Compliance for Diffusion Guided Control"
short: ACP
authors: [Yifan Hou, Zeyi Liu, Cheng Chi, Eric Cousineau, Naveen Kuppuswamy, Siyuan Feng, Benjamin Burchfiel, Shuran Song]
year: 2025
venue: ICRA
arxiv: https://arxiv.org/abs/2410.09309
website: https://adaptive-compliance.github.io/
code: https://github.com/yifan-hou/adaptive_compliance_policy
categories: [force-tactile]
keywords: [compliance control, admittance control, force feedback, contact-rich manipulation, diffusion policy, imitation learning, kinesthetic teaching, bimanual manipulation]
tldr: A diffusion policy that outputs a reference pose, a virtual target pose and one stiffness value, which a high-rate admittance controller executes as a direction-dependent stiffness. Training labels come from a simple rule (soft only along the measured force, stiff elsewhere), proved to avoid large internal forces. On a UR5e it flips items 96% of the time (stiff / uniform-compliant Diffusion Policy 14% / 23%) and wipes a vase 93.75% (compliant 43.75%).
status: to-read
tier: B
tier_why: "Outputs stiffness for admittance control; the labeling rule is the contribution"
idea: force-as-output
added: 2026-12-09
reviewed:
cover: figs/fig2-method-comparison.webp
related:
  - id: rdp
    note: The other route to reactive contact; RDP learns a fast position correction from touch, ACP learns stiffness and leaves the fast reaction to the controller. Both do vase wiping under perturbation
  - id: force-modulated-dexterity
    note: Same structure (admittance along force directions, stiff elsewhere) for a dexterous hand at teleop time, but FOMO-Dex picks the directions by hand; ACP derives them from the measured force
  - id: fp2
    note: Re-implements ACP as a task-specific baseline; it gets the best average of those (57 vs 50 for Force Policy) but only 20% on EV-charger insertion
  - id: force-policy
    note: Treats force as an explicit target in an interaction frame instead of learning compliance parameters; names ACP as the learned-compliance line of work
  - id: foar
    note: Contemporary force-aware policy that gates its force input by predicted contact; it lists ACP as related force-in-IL work
---

## Summary

**Problem.** Contact-rich tasks need position and force control *at the same time*. Visuomotor policies such as Diffusion Policy output only positions, with either a stiff controller or one fixed uniform stiffness.

The right compliance changes over time, over directions and across tasks. In item flipping, the finger should be stiff before contact, then soft only in the pushing direction while staying stiff along the arc.

**Why it's hard.** One demo cannot identify a full stiffness matrix: you see one force-motion trajectory, not how the human would respond to pushes in every direction.

**Idea.** Don't estimate the human's true stiffness. Instead, label each demo with an *approximate* stiffness that is safe and tracks well:

- **low stiffness along the measured force direction,**
- **high stiffness in every other direction.**

A diffusion policy then learns to predict this compliance together with the motion.

![Compliance requirements](figs/fig1-compliance-requirements.webp)
*Paper Fig. 1: flipping needs low stiffness K2 in the pushing direction and high K1 elsewhere; vase wiping needs 3-D compliance changes in both arms.*

## Method

{{viz: viz/stiffness.html height=600 caption="ACP's labeling rule: drag the force magnitude and direction to see k_low (Eq. 7), the stiffness ellipse and the virtual target (paper equations; parameter values from the released repo)"}}

### Policy output (19-D per arm)

| Part | Dims | Meaning |
|---|---|---|
| Reference pose | 9 | Where the robot should be (position + top two rotation-matrix rows) |
| Virtual target pose | 9 | What the compliance controller actually tracks |
| Stiffness | 1 | Stiffness along the compliant direction |

- The compliant **direction** is not predicted separately. It is the direction from the reference pose to the virtual target.
- The full matrix is rebuilt as $K = S K_0 S^{-1}$, with $K_0 = \mathrm{diag}(k_{low}, k_{high}, k_{high})$ and the first column of $S$ along that direction (Eq. 6).
- A force target becomes a position target: tracking the virtual target with this $K$ reproduces the demo force when the robot sits at the reference pose. So a robot without an F/T sensor could execute it too.

![Method comparison](figs/fig2-method-comparison.webp)
*Paper Fig. 2: (a) visuomotor policy, (b) force-input policy with fixed compliance, (c) ACP. Right: predicted reference poses (yellow), virtual targets (orange) and compliance directions during a flip.*

### Labeling the demos

1. Collect demos by **kinesthetic teaching** with the robot in low-stiffness, low-damping admittance mode, so the human feels the contact directly.
2. Smooth the wrench with a **1 s moving average**. This also leaks a bit of "future contact" into the label, which the paper says helps contact engagement.
3. Set the stiffness direction to the force direction, and the magnitude by Eq. 7:

| \|f\| | $k_{low}$ |
|---|---|
| below $f_{min}$ | $k_{max}$ (fully stiff) |
| between | linear from $k_{max}$ down to $k_{min}$ |
| above $f_{max}$ | $k_{min}$ |

4. Compute the virtual target from a 3-D spring model.

The paper leaves $k_{max}, k_{min}, f_{min}, f_{max}$ "determined by the hardware". The released labeling script uses **5000 N/m, 200 N/m, 0.5 N and 5 N** (flip-up data).

### Why the rule is safe (Theorem 1)

Under three assumptions, a robot that does **not** control velocity along the feedback force always has a motion that satisfies the contact constraints. So one soft direction is enough to avoid huge internal forces.

| Assumption | Meaning | How they ensure it |
|---|---|---|
| I. Contact force dominates | inertia, gravity and friction are negligible | slow motions, light objects |
| II. Nonzero contact force | every contact actually pushes | demonstrate clear contacts |
| III. No pinching | the contact-normal cone lies in its dual cone | task choice (Fig. 4 examples) |

### Encoders

- **Images:** 2 frames, CLIP-pretrained ViT-B/16.
- **Force, ACP:** each 6-D wrench axis → spectrogram (6×30×17) from 1 s at 7000 Hz → ResNet-18 with CoordConv.
- **Force, ACP w.o. FFT:** 32 frames at 250 Hz → 5-layer causal conv.
- A transformer layer fuses image and force tokens. The result is concatenated with 3 past EE poses and conditions a Diffusion Policy head.

## Key Results

{{viz: viz/results.html height=560 caption="Item flipping and vase wiping per scenario, and ACP as a baseline in FP2 (paper Tables I–II, FP2 Table I; hover, with table views)"}}

**Setup:** UR5e, one GoPro (60 Hz), ATI mini-45 (up to 7000 Hz), pose commands at 500 Hz. Compliance is in 3-D translation only.

### Baselines

| Policy | Force input | Controller |
|---|---|---|
| Stiff policy | yes | position targets, stiff |
| Compliant policy | yes | uniform k = 500 N/m |
| ACP w.o. FFT | yes (causal conv) | learned compliance |
| **ACP** | yes (FFT) | learned compliance |

### Item flipping (230 demos on 15 items, 20 trials × 5 scenarios)

| Scenario | ACP | ACP w.o. FFT | Compliant | Stiff |
|---|---|---|---|---|
| Training items | 90 | 90 | 80 | 20 |
| Unseen items | 95 | 100 | 15 | 0 |
| Push & Flip | 95 | 100 | 15 | 5 |
| Fixture pose | 100 | 95 | 5 | 35 |
| Unstable fixture | 100 | 90 | 0 | 10 |
| **All** | **96** | **95** | 23 | 14 |

- FFT makes no difference here; the authors say flipping forces have little high-frequency content.
- The compliant baseline works on training items (80%) but fails once anything moves.

![Predicted stiffness during a flip](figs/fig6-flipping-stiffness.webp)
*Paper Fig. 6: predicted stiffness per world axis (0–5000 N/m). The policy first softens x while approaching, then shifts compliance to z, the contact normal.*

### Vase wiping (bimanual, 200 demos, 16 tests)

| Scenario (n) | ACP | ACP w.o. FFT | Compliant |
|---|---|---|---|
| Small mark (5) | 100 | 100 | 60 |
| Large mark (5) | 80 | 60 | 20 |
| Perturb. before contact (4) | 100 | 75 | 25 |
| Perturb. after contact (2) | 100 | 100 | 100 |
| **All (16)** | **93.75** | **81.25** | **43.75** |

- **Stiff policy** is left out of the table: it broke the wiping tool on its 4th test.
- **Compliant policy** keeps contact safely but slides poorly, because friction pulls it off the target.
- **FFT helps here.** The authors attribute it to better choice of the next wipe location, which they observed rather than measured.

![Wiping comparison](figs/fig8-wiping-comparison.webp)
*Paper Fig. 8: ACP keeps contact and follows the trajectory; the stiff policy breaks the tool; the compliant policy loses contact.*

{{video: https://adaptive-compliance.github.io/videos/video2.5_comparison.mp4 caption="Project page: ACP vs the stiff and compliant baselines"}}

## Limitations (per the authors)

The paper has no limitations section. The assumptions in the method are the stated scope:

- Contact force must dominate (slow motion, light objects).
- Contacts must have nonzero force and must not pinch the tool.
- Mass and damping are pre-selected, not learned. Damping and virtual mass are raised at test time for stability.

## Claude's Take

> [!claude] The contribution is a labeling rule, not a network
> The policy is a standard Diffusion Policy with extra outputs. What makes it work is that a 1-line rule ("soft along the force, stiff elsewhere") turns any kinesthetic demo into stiffness labels, with a proof that it is safe.
>
> It is the learned version of what [[force-modulated-dexterity]] does by hand: there the soft directions are hand-picked per task, here they come from the measured force.

> [!claude] The baselines are weak by construction
> Both baselines use a single uniform stiffness. Stiff fails because noisy positions cause huge forces; 500 N/m fails because it cannot track. Neither has a fast reactive loop.
>
> A fairer test is against methods built for contact. [[fp2]] did that: ACP was the best task-specific force policy on average (57%) but 20% on EV-charger insertion, which needs large sustained force. A low stiffness along the force is the opposite of what pushing hard needs, though FP2's re-implementation settings are not in the note.

> [!claude] Small samples in wiping
> Wiping is 16 tests per method. "Perturb. after contact" has n = 2 and every method scores 100%, so it says nothing.
>
> The 93.75 vs 81.25 FFT gap is 15/16 vs 13/16: two tests.

> [!claude] ACP vs RDP: two answers to "react inside the chunk"
> [[rdp]] keeps a position controller and learns a 24 Hz correction from touch. ACP keeps the policy slow and lets the high-rate admittance controller (pose interface at 500 Hz) react, shaped by the predicted stiffness.
>
> ACP's reaction needs no learning but can only "give way" along one direction. RDP's can do any learned correction but only what demos show. Both test vase wiping under human perturbation, with different robots and metrics.

> [!question] Where is the force-and-position baseline?
> The paper says a policy that predicts force and position "is less robust without a suitable compliance profile" and points to the website. The project page (checked 2026-12-09) has no numbers for it, only the stiff/compliant comparison video.

> [!question] Which stiffness parameters were used for wiping?
> The repo's labeling script sets 5000 / 200 N/m and 0.5 / 5 N with the flip-up dataset active and the vase dataset commented out. Whether vase wiping used the same values is not stated.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **Hou & Mason, "Robust execution of contact-rich motion plans by hybrid force-velocity control"** (ICRA 2019): the model-based stiffness selection ACP replaces with a learned rule.
- **Kamijo et al., variable compliance from few demos with haptic teleop** (IROS 2024): compliance specified by the demonstrator.

## TODO

- [ ] Check the repo's VirtualTargetEstimator for how the virtual target is computed in 3-D (sign convention, characteristic length)
- [ ] Compare ACP's and RDP's vase-wiping protocols side by side
