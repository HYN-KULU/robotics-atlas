---
type: paper
title: "Rotating without Seeing: Towards In-hand Dexterity through Touch"
short: Rotating without Seeing
authors: [Zhao-Heng Yin, Binghao Huang, Yuzhe Qin, Qifeng Chen, Xiaolong Wang]
year: 2023
venue: RSS
arxiv: https://arxiv.org/abs/2303.10880
website: https://touchdexterity.github.io
code: https://github.com/YingYuan0414/in-hand-rotation
categories: [force-tactile, dexterous-manipulation]
keywords: [dexterous hand, in-hand rotation, tactile sensing, binary contact, sim-to-real, PPO, asymmetric actor-critic, domain randomization, system identification, shape reconstruction]
tldr: Covers one side of an Allegro hand (palm, links, fingertips) with 16 cheap force-sensing resistors, thresholds each to touch / no touch, and trains a PPO in-hand rotation policy in IsaacGym on touch + proprioception only. With no vision, the real hand turns seen objects 2–4.9 rounds and unseen ones (apple, soup can, duck) 1.1–4.3 rounds in 30 s, while no-touch and open-loop baselines mostly stay under half a round.
status: to-read
tier: B
tier_why: "Binary touch is enough for blind in-hand rotation; a 2023 sim-to-real argument"
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: wm-craftnet
    note: Same task (in-hand rotation with binary touch, sim RL, real hand) three years later; WM-Craftnet adds wrist depth and an RSSM world model on a 22-DoF Sharpa hand
  - id: vt-wm
    note: Opposite end of the touch spectrum; VT-WM uses high-resolution Digit 360 fingertip images, this paper 16 one-bit sensors over the whole hand
  - id: play2perfect
    note: Also sim RL on a multi-fingered hand transferred to the real world; Play2Perfect relies on object pose, this paper on touch alone
  - id: t-rex
    note: Fingertip touch in a dexterous VLA; contrasts rich continuous tactile signals with this paper's binary ones
  - id: omnivta
    note: Visuo-tactile world model for contact-rich manipulation; a later, data-driven take on using touch where vision is occluded
---

## Summary

**Question.** Humans can turn an object in their hand in the dark. Can a robot hand do the same with touch alone?

**Design choice.** Instead of a few high-resolution fingertip sensors, use **many cheap one-bit sensors**:

- 16 force-sensing resistors (FSRs), about $12 each, on the palm, finger links and fingertips of an Allegro hand.
- Each reading is thresholded to **touch / no touch**.
- The authors argue this keeps the sim-to-real gap small, so touch can be simulated with IsaacGym's built-in contact forces.

**Method.** PPO in simulation on diverse primitive objects, with asymmetric actor-critic and heavy domain randomization. The policy sees only joint positions, binary touch, the previous joint target and the rotation axis.

**Main results.**

- Real z-axis rotation on 5 seen and 5 unseen objects, no vision: the touch policy beats no-touch, continuous-touch and open-loop baselines on every object but one (Table I).
- In sim, touch matters most for **multi-object** training: without it, training fails.
- Removing either fingertip or palm sensors collapses performance (Table IV).
- Rotation also works about x and y, enabling keyboard-commanded reorientation (Fig. 8).

![Touch Dexterity overview](figs/fig1-overview.webp)
*Paper Fig. 1: 16 FSRs on an Allegro hand (left), rotation about x, y and z in simulation and on the real hand, including an unseen rubber duck.*

{{video: https://www.youtube.com/watch?v=TGOB_6ZSc2s caption="Project video (touchdexterity.github.io)"}}

## Method

### System

| Part | Choice |
|---|---|
| Robot | XArm + 16-DoF Allegro hand |
| Touch | 16 FSRs read by an STM32F microcontroller, binarized with threshold θ |
| Sim | IsaacGym, each sensor a fixed link; net contact force norm ‖F‖ > 0.01 N → 1 |
| Control | 10 Hz, PD to joint targets, in sim and real |

![Sensing roles](figs/fig2-sensing.webp)
*Paper Fig. 2: palm sensors locate the object; fingertip sensors confirm the pushing finger is really in contact.*

### Why binary?

- Real FSR readings are **nonlinear and noisy**, and hard to match to simulated force.
- A binary signal is calibrated by **tuning one threshold** per side.
- 16 bits still give up to 2^16 contact states.

{{viz: viz/binarize.html height=580 caption="Illustrative · not paper data: continuous sim and real readings disagree, thresholded contact events agree; a high threshold misses light touches"}}

### Policy and training

![Control loop](figs/fig3-control-loop.webp)
*Paper Fig. 3: stacked state (proprioception, binary contact, previous target) → policy → EMA-smoothed relative action → PD controller.*

| Item | Setting |
|---|---|
| Observation | joints $q_t \in \mathbb{R}^{16}$, touch $o_t \in \{0,1\}^{16}$, previous target, rotation axis $k$; current + 3 past states |
| Action | relative joint target, smoothed by EMA with η = 0.8 |
| Algorithm | PPO, 8192 envs; MLP actor [512, 256, 256], critic [512, 512, 256, 256] |
| Critic only | contact force per link, object pose, physical parameters (asymmetric) |
| Reward | clipped rotation angle (w = 20) + penalties for object velocity, falling (−50), work, torque + fingertip-distance bonus |

**Rotation reward.** Not angular velocity from the simulator (too noisy, causes vibrating behavior). Instead, track a random vector in the plane normal to the rotation axis and reward the finite-difference angle, clipped to ±0.157 rad.

**Sim-to-real.** Randomize object mass (0.2–0.6 kg), friction (0.3–3.0), scale, PD gains, random forces, sensor drop (0.1) and lag (0.25). Fit PD gains to impulse and sinusoidal responses; the authors call this step crucial.

## Key Results

{{viz: viz/results.html height=780 caption="Real-robot Table I, simulation Tables II–III, sensor ablation and other axes (redrawn by Claude; hover for mean ± std)"}}

### Real robot, z-axis, 30 s trials (Table I)

Cumulative rotation (rounds), mean over 3 seeds:

| Object | Open-loop | No-Sensor | CT-Sensor | **Ours** |
|---|---|---|---|---|
| C1 (seen) | 0.58 | 0.25 | 2.50 | **4.91** |
| C4 (seen) | 0.50 | 0.42 | 1.92 | **4.50** |
| Apple (unseen) | 0.67 | 0.33 | 0.42 | **2.67** |
| Soup can (unseen) | 1.5 | 0.08 | 2.08 | **4.25** |
| Rubber duck (unseen) | 0.33 | 0.33 | **1.50** | 1.42 |

- Time-to-fall for Ours is 26.67–30 s on every object.
- No-touch and open-loop policies "can at most rotate the object for 180 degrees" before sticking or pushing it off.
- **Continuous** touch (CT-Sensor) helps on some objects but has large variance, which the authors blame on the sim-real force gap.

### Simulation

| Test | Touch | No touch | Note |
|---|---|---|---|
| Unseen physics, single object (CRR) | 919.3 | 369.0 | touch barely drops from 963.8 |
| Unseen objects, multi-object (CRR) | 594.4 | 186.5 (touch zeroed) | No-Sensor fails to train here |
| Shape reconstruction MSE from 20 s rollouts | 0.22 | 0.45 | temporal CNN on 55,000 rollouts |

![Sim vs real contact signals](figs/fig7-contact-signals.webp)
*Paper Fig. 7: 400 steps of the 16 binary signals on a cuboid, real (top) vs simulation (bottom). Sim is denser, but the patterns look alike.*

### Ablations (Table IV)

| Sensors | Cuboid (rounds) | Duck (rounds) |
|---|---|---|
| All 16 | 4.91 | 1.42 |
| No fingertips | 0.17 | 0.42 |
| No palm | 0.42 | 0.42 |

Both groups are needed.

## What matters: sensitivity

The low-sensitivity baseline (LS-Sensor, threshold 0.2 N instead of 0.01 N) separates two things touch does.

| Setting | LS-Sensor result |
|---|---|
| Single object, training | lower reward than Ours, but matches its time-to-fall |
| Single object, unseen physics | CRR 796.5 vs Ours 919.3 |
| Multi-object, training | **fails** like No-Sensor |

Reading: coarse touch already makes grasps **safer**; feeling the **lightest** contacts is what lets one policy handle many shapes.

## Limitations (per the authors)

- x- and y-axis rotation is weaker: it depends on contacts on the **sides** of finger links, which have no sensors.
- Sensing is much sparser than a human hand; a denser array is future work.
- Only in-hand rotation is studied, a simplified version of full reorientation.

## Claude's Take

> [!claude] The contribution is a sim-to-real argument, not an RL method
> The learning side is standard PPO + asymmetric critic + domain randomization. What is new is choosing a sensor so dumb it is trivially simulable. The CT-Sensor row is the evidence: same sensors, continuous values, much worse and more variable on hardware.

> [!claude] Small tables, huge variances
> Three seeds, 30 s trials, and stds as large as the means on many baselines (e.g. CT-Sensor C1 2.50 ± 3.25). The ranking "Ours first" holds almost everywhere; individual gaps should not be read precisely.

> [!claude] The direct ancestor of WM-Craftnet's setup
> [[wm-craftnet]] keeps the same recipe (binary contact, PPO in sim, rotation about a commanded axis, real hand) and adds noisy wrist depth plus a world model. Comparing the two shows what three years bought: more DoF, depth, and a learned state estimator, but the binary-touch bet is unchanged.

> [!question] Are Table IV's DS-Sensor numbers really DS-Sensor?
> Table IV's DS-Sensor rows (cuboid 0.25 ± 0.25 / 7.67 ± 6.80, duck 0.33 ± 0.29 / 20.00 ± 17.32) are identical to Table I's **No-Sensor** rows for C1 and the duck. Either the same run is reused or a row was copied.

> [!question] Tables IV and V say "CRR", but the values look like rounds
> Table IV's "Sensor" row equals Table I's real CRA (4.91 rounds, 1.42 rounds). Table V is also labelled CRR with values of 1–3.4, so it is probably real-robot CRA too, but the paper does not say whether it is sim or real.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **In-hand object rotation via rapid motor adaptation** (Qi et al., CoRL 2022; [[haozhi-qi]]): the proprioception-only fingertip rotation this paper contrasts with.
- **Robot Synesthesia: In-Hand Manipulation with Visuotactile Sensing** (Yuan et al., arXiv 2312.01853; [[ying-yuan]], [[xiaolong-wang]]): the same group's follow-up that fuses these FSR readings with camera point clouds; the released code for this paper sits in Ying Yuan's GitHub.
- **DexPoint** (Qin et al., CoRL 2022): same group's point-cloud sim-to-real dexterous RL.

## TODO

- [ ] Compare the reward terms with [[wm-craftnet]]'s rotation reward
- [ ] Check whether the released code includes the sensor layout and thresholds
