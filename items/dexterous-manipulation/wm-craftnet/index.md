---
type: paper
title: "WM-Craftnet: World Synesthesia Model for Generalizable and Robust Dexterous In-Hand Manipulation"
short: WM-Craftnet
authors: [Jie Yin, Zeyuan Zhao, Xiaojing Tan, Yang Liu, Chiyu Wang, Xinyang Gu]
year: 2026
venue: CoRL 2026 (Spotlight)
arxiv: https://arxiv.org/abs/2609.07002
website: https://wmcraftnet.github.io/
code: https://github.com/sharpa-robotics/WM-Craftnet
categories: [dexterous-manipulation, world-action-model]
keywords: [dexterous hand, in-hand rotation, world model, RSSM, visuotactile, tactile sensing, depth denoising, asymmetric actor-critic, PPO, sim-to-real]
tldr: Trains a Dreamer-style RSSM ("World Synesthesia Model") on proprioception, binary touch, noisy wrist depth and actions, reconstructing clean depth and predicting reward, and feeds its detached recurrent state to a PPO in-hand rotation policy on a 22-DoF Sharpa hand. With the WSM pretrained on nine objects, z-axis return rises to 753.3 vs 236–387 for reimplemented baselines (414.3 when trained from scratch), and the real hand succeeds in 175/200 rotation trials over 20 objects vs 33–53/200.
status: to-read
rating:
added: 2026-12-06
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: play2perfect
    note: Both train multi-fingered in-hand policies with RL in simulation and transfer to a real hand; Play2Perfect pretrains a play policy, WM-Craftnet pretrains a world model as a reusable prior
  - id: code-as-world
    note: Both build a "world" representation, but Code-as-World verifies an executable MuJoCo scene against pixels, while WM-Craftnet learns a latent world state from touch, depth and proprioception
---

## Summary

In-hand rotation policies trained on a few objects tend to memorise an object-specific finger gait. They break when the start pose shifts, someone pushes the object, or the real wrist-depth camera is noisier than simulation. The policy has to infer object pose, geometry, contact and incipient slip from partial, noisy observations. Simply concatenating sensor streams leaves PPO to learn that temporal inference itself.

**WM-Craftnet** (Sharpa Robotics) puts a **Dreamer-style recurrent state-space model** in front of the policy, called the **World Synesthesia Model (WSM)**. Its inputs are proprioception, binary fingertip contact, a noisy wrist-depth image and the previous action. It is trained to reconstruct **clean** depth (from noisy input), proprioception and touch, to predict reward, and, via auxiliary heads, to predict object pose, value and shape. Unlike Dreamer, the world model is **not used for imagination**. Its deterministic state $h_t$ is detached, projected to 16 dims and concatenated to the actor's observation, so it is effectively a learned, predictive state estimator.

Main claims:
- A WSM **pretrained** on nine z-axis objects gives the best z-axis policy (return 753.3 vs 236.1–386.9 for reimplemented visuotactile baselines). The same WSM also serves as a reusable prior for a **49-object** policy (9.37 vs 3.28 rad per episode).
- It also helps the harder **y-** and **x-axis** rotations and **held-out objects** in simulation.
- On the real **22-DoF Sharpa Wave hand** it achieves **175/200** successful z-axis rotations over 20 objects (11 unseen), vs 33–53/200 for baselines.

![WM-Craftnet overview](figs/fig1-overview.webp)
*Paper Fig. 1: WSM pretraining (left), reuse as a prior (middle), WSM-conditioned asymmetric actor–critic (right)*

The [project page](https://wmcraftnet.github.io/) has real-robot and simulation videos, including failure cases (depth noise, slip, a duck drifting after 5 spins). A trained model is on [Hugging Face](https://huggingface.co/SharpaIT/WM-Craftnet).

## Method

{{viz: viz/pipeline.html height=720 caption="What runs in training vs on the real hand; click boxes for details (drawn by Claude from Sec. 3 and Appendix A)"}}

- **Task.** Continuous rotation around a commanded axis $a \in \{\pm x, \pm y, \pm z\}$. Progress per step is the rotation increment projected onto the axis, $\Delta\theta_t = \mathrm{proj}_a(\log(R^o_{t+1}(R^o_t)^{-1}))$. The reward adds many stability terms (drift, off-axis motion, torque/work, contact and hand-pose shaping) and resets on falls, axis deviation or stalled rotation.
- **Deployable observation.** $o_t = (p^\text{stack}_t, c^\text{stack}_t, D_t, u_{t-1})$: stacked proprioception, binary contact, noisy wrist depth (RealSense L515, 96×72, ≤ 0.4 m) and the previous command. The 10 Hz control rate is the same in sim and on hardware.
- **WSM.** Encoder (MLPs + depth CNN) → RSSM with $h_t \in \mathbb{R}^{512}$ and a 32×32 discrete stochastic state. Loss: $\mathcal{L}_\text{wm} = \mathcal{L}_\text{img} + \mathcal{L}_\text{prop} + \lambda_c\mathcal{L}_\text{tac} + \lambda_r\mathcal{L}_\text{reward} + \text{KL terms} + \mathcal{L}_\text{aux}$, with auxiliary heads for object pose, value and BPS shape that use simulator labels.
- **Noisy-in, clean-out depth.** The WSM input depth gets temporally correlated dropout, Gaussian noise and small rotations; the decoder target is the clean, cropped simulator depth (Fig. 4 below).
- **Decoupled training.** PPO rollouts (1024 envs) fill a replay buffer; after each PPO epoch, 32-step chunks update the RSSM. The actor input is $\psi(\text{stopgrad}(h_t))$, a 512 → 64 → 32 → 16 MLP. The critic additionally gets privileged state.
- **Prior reuse.** The encoder, RSSM, decoders and reward predictor are pretrained in the nine-object z-axis setting, then transferred and kept adapting while a new actor–critic learns the target distribution.
- **Sim-to-real.** Joint Kp/Kd are fitted to 1 Hz sinusoidal excitation (mean tracking error below 0.2°). Domain randomization covers mass (train 0.2–0.4 kg, test 0.1–1.4 kg), friction ×0.5–2.0, PD gains, sensor noise and latency, reset poses, external forces and a gravity-direction curriculum.

![Depth reconstruction](figs/fig4-depth-reconstruction.webp)
*Paper Fig. 4: (c) noisy wrist depth fed to the WSM, (d) the WSM's reconstruction, (b) the clean target*

## Key Results

{{viz: viz/results.html height=820 caption="All reported simulation, hardware and transfer numbers (redrawn by Claude from Tables 1–6, 9, 10 and Sec. 4.3; hoverable, with table views)"}}

| z-axis, nine objects (sim, 128 eps) | Return ↑ | RotR ↑ | OffAxis ↓ | AngVar ↓ |
|---|---|---|---|---|
| Touch Dexterity (best baseline return) | 386.9 | 1.018 | 1.601 | 1.764 |
| In-Hand Rotation (depth + touch) | 236.1 | 0.882 | 1.986 | 2.487 |
| WM-Craftnet, from scratch | 414.3 | 0.742 | 1.285 | 1.735 |
| LSTM history, no predictive losses | 621.0 | 1.186 | 1.297 | 1.392 |
| **WM-Craftnet, full WSM (pretrained)** | **753.3** | **1.293** | 1.225 | 1.324 |

*Paper Tables 1 and 9.*

| Real z-axis (SR over 10 trials) | Duck | Cross | Corner | Double-notched (unseen) |
|---|---|---|---|---|
| Open-loop replay | 6/10 | 6/10 | 7/10 | 0/10 |
| Touch Dexterity | 4/10 | 2/10 | 0/10 | 0/10 |
| In-Hand Rotation | 5/10 | 1/10 | 1/10 | 0/10 |
| In-Hand Rotation + WSM-denoised depth | 8/10 | 8/10 | 10/10 | 0/10 |
| **WM-Craftnet** | **10/10** | **10/10** | **10/10** | **8/10** |

*Paper Table 3. RR (radians in 20 s) for WM-Craftnet: 16.179 / 8.01 / 8.48 / 4.32.*

- **Large-scale hardware** (Table 6): 20 objects × 10 trials (9 training + 11 unseen), **175/200** vs 41 (blind), 33 (Touch Dexterity), 45 (depth-only RL), 53 (In-Hand Rotation).
- **Other axes** (Tables 4, 5): y-axis RotR 1.025 vs best baseline 0.545, fall rate 0.049 (lowest). x-axis return 432.8 vs 295.1 for In-Hand Rotation; fall rate 0.020.
- **Held-out objects** (Table 6, four per axis): highest RotR on every axis (x 1.002, y 0.715, z 0.842).
- **Perturbation recovery** (sim): 14.1% ± 6.0% vs 6.2% ± 4.2% for the best baseline; mean recovery time 2.56 s.
- **Prior transfer** (Sec. 4.3): 49 new objects, 9.37 ± 0.13 vs 3.28 rad/episode without the prior. Five-block diagnostic RotR: scratch 1.10 / 9-object prior 1.34 / 49-object prior 1.46.

![Stress tests](figs/fig6-stress-tests.webp)
*Paper Fig. 6: unseen objects, recovery from difficult starts, and adjustment after force perturbations (sim and hardware)*

## What matters: WSM ablations (z-axis)

- **Predictive losses vs plain recurrence** (Table 9): LSTM 621.0 and GRU 497.8 vs 753.3 return with the same observation histories.
- **Clean-depth target** (Table 2): reconstructing noisy depth instead gives 708.0. **Recurrent feature** vs per-step encoder latent $z_t$: 667.6. Removing $h_{t-1}$ gives 705.4 return but the *best* OffAxis/AngVar (1.125 / 1.185), a stability vs rotation-speed trade-off.
- **Auxiliary heads** (Table 10): none 688.1; value head alone 737.0 (most of the gain); pose alone 690.0 (lowest AngVar); shape alone 689.2.
- **Modalities in the WSM** (Table 1): prop-only 684.5, prop+tactile 698.9, full 753.3. **Test-time tactile masking:** 25% dropout 743.4, all-zero 724.9.
- **Latent diagnostics:** t-SNE of $h_t$ shows partly object-specific regions with shared interaction phases (Figs. 3, 8). This is qualitative only.

## Limitations (per the authors)

- Tasks are short-horizon; severe-perturbation recovery remains limited (14.1% in sim).
- Failures occur when objects exceed the hand workspace, large offsets leave the recovery basin, or drift and jamming disrupt stable contacts.
- Future work: broader object distributions and more complex tool use (screwdriver translation/rotation in Appendix B.3 is qualitative only).

## Claude's Take

> [!claude] The headline gain is mostly pretraining, not "having a world model"
> The baselines are compared against the **pretrained** full WSM (753.3), and its pretraining data is the same nine-object z-axis task it is then evaluated on. The same architecture trained **from scratch** gets 414.3 return and RotR 0.742, the *lowest* RotR of any learned policy in Table 1 (Touch Dexterity: 1.018). An LSTM with no predictive losses reaches 621.0, well above WSM-from-scratch. The paper doesn't say whether the LSTM/GRU, aux-head and Table 2 variants also got a pretraining stage, or what the total training budget is per row. So "WSM > LSTM" may be a fair comparison, but "WM-Craftnet > baselines" is partly "two training stages > one". Fig. 2's reward curves can't settle this either, because they don't show compute-matched baselines.

> [!claude] Weak reimplemented baselines inflate the hardware gap
> All baselines are reimplemented on the 22-DoF hand. In simulation, In-Hand Rotation (depth + touch, Robot Synesthesia) scores **below the blind policy** (236.1 vs 304.1). On hardware, Touch Dexterity and In-Hand Rotation are mostly **worse than open-loop replay** (corner block 0/10 and 1/10 vs 7/10). Baselines that lose to replaying a fixed trajectory likely didn't transfer at all, so 175/200 vs 33–53/200 mostly measures their sim-to-real failure, not the method's margin over a tuned competitor. There is also no HORA-style proprioceptive-adaptation baseline (RMA [4] is cited and the compact grasp is HORA-inspired), which is the canonical z-axis rotation recipe.

> [!claude] The error bars are much tighter than the evidence
> Simulation CIs are over 128 evaluation episodes of what appears to be a single trained policy; no training seeds are reported. That's why ObjVel CIs are ±0.0001 and every row looks "significant". Several ablation gaps (tactile dropout 743.4 vs 753.3; value-head-only 737.0 vs full 753.3) are well within typical seed-to-seed RL variance. Recovery is 14.1% ± 6.0% vs 6.2% ± 4.2%: the intervals overlap, and if n ≈ 128 (my inference from the CI width) that's about 18 vs 8 recovered episodes. Hardware is z-axis only; x/y rotation is never tested on the real hand. Touch also turns out to matter little at test time (all-zero tactile still gives 724.9). Its role, if any, is during training.

> [!claude] The genuinely useful part: a denoising, predictive state you can bolt on
> The cleanest experiment in the paper is **In-Hand Rotation + WSM-denoised depth** on hardware: same baseline policy, only the depth input swapped, and seen-object success goes 5/1/1 → 8/8/10 out of 10. That isolates the noisy-in / clean-out reconstruction trick as a real sim-to-real tool. The broader design is also practical: train the world model only as a representation (detached, no imagination, 16-dim interface), supervise it with whatever privileged simulator labels you have (pose, shape, value), and reuse it across object sets. Code and weights are released.

## Connection to My Research

> [!question] A WSM-style state for insertion: what should it reconstruct?
> Here the decoder targets are clean depth plus privileged pose/shape/value, and the value head alone gave most of the gain. For 6-DoF insertion, the natural targets are the peg-in-hole relative pose, contact state and clearance or contact-normal labels from simulation, with noisy wrist depth + F/T/tactile as input. Would an RSSM trained to predict those make contact parameters recoverable in a way that pixel-level verification cannot (cf. the identifiability point in [[code-as-world]])? Or would it just learn the same pose estimate a feed-forward network would? The LSTM/GRU vs WSM comparison (621.0/497.8 vs 753.3) suggests the predictive losses, not just the memory, are what matter.

> [!question] Pretraining the world model on play, then reusing it for precise insertion
> WM-Craftnet transfers its world model from 9 to 49 objects (3.28 → 9.37 rad/episode). [[play2perfect]] instead transfers a *play policy* to 0.5 mm-clearance assembly. Would a WSM trained on Play2Perfect-style random-goal play data give a better starting state for sparse-reward insertion fine-tuning than the play policy's own features? With a sparse insertion reward, the reward and value heads would carry almost no signal; would the reconstruction heads alone still help?

> [!question] Is binary touch at 10 Hz enough for tight clearances?
> The tactile here is binary contact at 10 Hz, and zeroing it at test time costs only ~4% return. Rotation tolerates that; jamming and wedging in tight insertion may not. Does the WSM framework still help when the signals that matter are high-rate forces (shear, F/T), or does the 10 Hz recurrent update become the bottleneck?

## Discussion Log

- **2026-12-06**: Initial write-up.

## My Notes

## Related Work to Read

- **In-hand rotation baselines**: Rotating without Seeing / Touch Dexterity (Yin et al. 2023); In-Hand Object Rotation via Rapid Motor Adaptation (HORA); Robot Synesthesia; AnyRotate; RotateIt; DexNDM
- **World model as representation, not imagination**: World Model-based Perception for visual legged locomotion (Lai et al. 2024); DreamMimic; DreamerV3
- **Visuotactile state estimation**: NeuralFeels; ViTacFormer

## TODO

- [ ] Check the code release: are the Table 2/9/10 variants (LSTM, GRU, aux-head ablations) WSM-pretrained like the full model, and what is the per-row training budget?
- [ ] Watch the project-page failure-case videos (depth noise, slip, jamming) and note which failure modes would carry over to insertion
