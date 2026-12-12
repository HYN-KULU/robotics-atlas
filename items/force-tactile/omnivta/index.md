---
type: paper
title: "OmniVTA: Visuo-Tactile World Modeling for Contact-Rich Robotic Manipulation"
short: OmniVTA
authors: [Yuhang Zheng, Yujie Zang, Yupeng Zheng, Weize Li, Songen Gu, Shuai Tian, Xiang Li, Ce Hao, Chen Gao, Si Liu, Haoran Li, Yilun Chen, Shuicheng Yan, Wenchao Ding]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2603.19201
website: https://mrsecant.github.io/OmniVTA
code: https://github.com/MrSecant/OmniVTA
video: https://youtu.be/oAKubQORCW0
categories: [force-tactile, world-action-model]
keywords: [visuotactile, tactile sensing, world model, contact-rich manipulation, diffusion policy, slow-fast policy, tactile representation learning, UMI, robot pretraining data]
tldr: Releases OmniViTac (21,879 visuo-tactile-action trajectories, 86 tasks, 6 contact patterns) and OmniVTA, a slow-fast policy. A diffusion world model predicts the next ~0.4 s of touch, a diffusion policy plans from the gap between predicted and current touch, and a 0.1M-param 60 Hz reflex corrects actions. It is best or tied in 13 of 15 real-robot conditions; the reflex lifts perturbation scores from 0.20–0.25 to 0.40–0.63.
status: to-read
tier: B
tier_why: "Touch predictor as a feature + reflex; the dataset is the bigger release"
idea: fast-touch-loop
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: omnitactune
    note: The opposite way to add touch. OmniTacTune uses no tactile demos and learns a tactile residual with real-world RL; OmniVTA learns from 21k visuo-tactile demos and a tactile world model
  - id: wm-craftnet
    note: Also a world model with touch, but a Dreamer-style RSSM in simulation whose latent state feeds an RL policy; OmniVTA's model predicts real tactile fields to condition an imitation policy
  - id: vpp
    note: Same pattern of using a predictive model's outputs as policy features (VPP predicts video, OmniVTA predicts touch); OmniVTA finds that adding predicted video barely helps
  - id: force-modulated-dexterity
    note: Another fast contact-correction layer on top of a slower action source; FOMO-Dex uses a hand-designed admittance law on force errors, OmniVTA's RLTC a learned MLP on predicted-vs-actual touch
  - id: ctrl-world
    note: An action-conditioned visual world model for policy evaluation; OmniVTA's world model is instead used inside the policy and predicts touch
---

## Summary

**Problem.** Visuo-tactile manipulation is held back on two fronts:

- **Data:** existing visuo-tactile-action datasets are small and cover few tasks.
- **Method:** most policies use touch as just another input, and they execute action chunks open-loop, so they can't react to slip or lost contact in time.

**Core idea.** Copy the human recipe: *predict* what contact should feel like, then *react fast* when reality differs.

**Contributions.**

1. **OmniViTac dataset:** 21,879 trajectories, 86 tasks, 100+ objects, six "physics-grounded" contact patterns, four tactile sensors, two collection embodiments.
2. **OmniVTA policy:** four modules:
    - a tactile VAE;
    - a two-stream visuo-tactile world model;
    - a gated fusion diffusion policy;
    - a 60 Hz reflexive tactile controller (RLTC).
3. **Real-robot evaluation** on six task types, under object variation, unseen heights or tools, and perturbations.

![OmniVTA overview](figs/fig1-overview.webp)
*Paper Fig. 1: dataset (left), world-model-based slow-fast policy (center), real-robot inference (right).*

**Version note.** You linked v1 (March 2026); these notes follow **v5 (1 Dec 2026)**. The two differ:

| | v1 | v5 |
|---|---|---|
| Author list | 15 names, including Ruihai Wu | 14 names, reordered (list above) |
| Baselines | DP, DP+tactile, KineDex, ForceMimic, RDP | + Dream-Tac, T-Rex |
| Main claim | "best performance across all six tasks" | best outright in 11 of 15 conditions |
| w/o RLTC at unseen heights | "already surpasses RDP" | beats RDP only on wiping |

OmniVTA's own Table IV numbers are the same in both versions.

**Release status (checked 2026-12-09).** The dataset is public on Hugging Face (`tars-robotics/OmniVitac`, CC-BY-NC-4.0). The GitHub code repo exists, but its main branch has only a LICENSE file.

## Method

{{viz: viz/pipeline.html height=750 caption="OmniVTA architecture and timing (click a module; drawn by Claude from Sec. IV and Tables III, X)"}}

### OmniViTac dataset

![OmniViTac](figs/fig2-dataset.webp)
*Paper Fig. 2: two collection embodiments with identical grippers, six patterns, a scale comparison, and the data pipeline.*

| | |
|---|---|
| Embodiments | xArm7 (kinesthetic teaching or GELLO teleop) and **TacUMI** (handheld, FastUMI-style, T265 tracking at 200 Hz) |
| Tactile sensors | Xense (main), GelSight Mini, Tac3D, Daimon |
| Vision | Wrist + third-person RealSense RGB-D at 30 Hz |
| Sync | Native rates kept, aligned by timestamp to < 10 ms |
| QA | TacUMI trajectories with > 8 mm drift dropped; spot-checks every 50 trajectories |

Pattern statistics (Sec. III-C):

| Pattern | What touch shows | Effective contact ratio |
|---|---|---|
| Adjustment | Torsion and shear, slip | 0.67 (highest) |
| Wiping | Normal pressure + planar shear | 0.49 |
| Peeling | Coupled shear + normal | 0.41 |
| Cutting | Rising normal force, then a sudden drop | 0.27 (lowest) |
| Assembly, Grasping | Small, localized contacts | not given in text |

Grasping is the largest subset (9,200 trajectories). The other patterns have "approximately 3,000 or 1,000" each.

### The policy, module by module

![Slow policy](figs/fig7-slow-policy.webp)
*Paper Fig. 7: (a) two-stream visuo-tactile world model; (b) adaptive fusion policy with the LTD encoder and gate.*

**1. TactileVAE (1.96 M params).**

- Input is 3D marker displacement, not tactile images. This keeps it small and fast.
- Causal 3D convolutions compress time by 4×.
- An implicit (coordinate-MLP) decoder reconstructs a continuous deformation field.

**2. Visuo-tactile world model (271.57 M).**

- Two spatio-temporal DiTs, one for image latents and one for tactile latents, with a shared condition.
- The condition includes past end-effector positions *projected into the current image*. This beats 3D positions at unseen object locations.
- The loss up-weights tactile regions that change fast or press hard.
- At run time it predicts **touch only**, 6 latent frames ahead (24 tactile frames).

**3. Adaptive fusion policy (326.89 M).**

- **LTD encoder:** concat(current touch, predicted touch, predicted − current).
- **Gate:** predicts contact probability, then per-channel weights $W_v + W_t = 1$ for vision vs touch.
- A **diffusion policy** (1D U-Net, FiLM) outputs a chunk of 6 actions at 15 FPS.

**4. Reflexive Latent Tactile Controller, RLTC (0.10 M).**

- A 3-layer MLP running at 60 Hz (3.5 ms).
- Inputs: current touch vs predicted touch (via LTD) and recent delta actions.
- Executed action = chunk action + a fixed coefficient × RLTC correction.

**How RLTC is trained without RL.** Recovery segments are mined from the expert demos. A segment counts if touch leaves its normal band (mean ± 1σ) and returns within 1 s, then stays there for 0.5 s.

- On recovery segments, the target is *expert action − slow-policy action*.
- On normal-contact segments, the target is zero.
- They are mixed 1:1 and trained with plain MSE.

![Gating](figs/fig14-gating.webp)
*Paper Fig. 14: predicted contact probability (purple) drives the tactile weight (red) up and the visual weight (blue) down during contact.*

## Key Results

{{viz: viz/results.html height=560 caption="Real-robot scores, fusion-policy ablation, tactile-prediction accuracy, TactileVAE reconstruction (paper Tables IV, V, VII, IX)"}}

### Real-robot evaluation

Setup: xArm7, wrist D435, two Xense-Photon fingertips. Scores are completion fractions for wipe/peel/cut and success rates for the rest.

| Setting | OmniVTA | Best baseline | Notes |
|---|---|---|---|
| Object diversity (O) | 0.55–0.90 | T-Rex wins Grasp (0.95 vs 0.90) | Ties RDP on Assembly (0.60) |
| Generalization (G) | 0.48–0.83 | T-Rex wins Peel (0.50 vs 0.48) | Unseen knife: 0.83 vs T-Rex 0.60, Dream-Tac 0.35 |
| Perturbation (P) | 0.40–0.63 | Best on all four tasks | Without RLTC: 0.20–0.25 |

*Ranges are over tasks, from Table IV.*

Contact gentleness: mean / max tangential deformation is **0.35 / 0.72** for OmniVTA vs **0.56 / 1.1** for RDP. v1 says RDP's strong contacts "damage the sensors".

**Reflex speed.** In a plate-wiping test where a shim is pulled out from under the plate:

- RLTC's correction begins **76 ms** after contact is lost.
- Deformation is back to 90% of its peak at **0.217 s**.

### Components

| Question | Answer (table) |
|---|---|
| Is TactileVAE a good encoder? | Lowest reconstruction L2 on all six patterns (V) |
| Does the world model predict touch well? | Lowest L2 on all six tasks vs UVA, exUMI, KineDex, ForceMimic (VII) |
| Do joint video + touch generation and the dynamic-weighted loss help? | Yes: L2 0.041 → 0.038 (joint generation) → 0.035 (+ weighting), seen positions (VIII) |
| Best action-history encoding? | 2D image projection + depth: L2 0.037 at unseen positions vs 0.075 for absolute 3D (VIII) |
| Does a worse world model hurt the policy? | Yes: checkpoints at 80/60/40/20% of the best prediction quality give progressively lower success (Fig. 17) |

## What matters: the fusion-policy ablation

On wipe + peel with RLTC off (Table IX):

| Step | Avg score |
|---|---|
| Current touch only, no gate | 0.09 |
| + 2 / 4 / 6-step predicted touch (gated concat) | 0.33 / 0.38 / 0.40 |
| Predicted touch used only as a contact state | 0.37 |
| LTD encoder, no gate | 0.47 |
| **LTD + gate (default)** | **0.53** |
| + generated video features | 0.54 (480 ms vs 230 ms per call) |

**The single biggest jump is adding predicted touch at all.** The encoding (LTD) and the gate add about 0.13 more. Predicting video is not worth the 2× latency.

## Limitations (per the authors)

- TactileVAE is for fast feedback only. It "cannot directly infer object category or function from touch" (unlike AnyTouch 2 or FG-CLTP).
- The world model shows "a certain level of recovery" after a perturbation, but only within one generation chunk; no quantified failure analysis.
- No explicit limitations section; the conclusion says OmniVTA "ranks among the best-performing policies in most test conditions".

## Claude's Take

> [!claude] The "world model" is a touch predictor used as a feature
> The world model isn't used for planning or imagined rollouts. At inference it generates ~0.4 s of future touch, and the policy is conditioned on the difference between that and current touch.
>
> Same pattern as [[vpp]] (predicted video as a representation), moved to touch. The ablation backs this framing: predicted touch is worth +0.24 avg, and generating video on top is worth +0.01.

> [!claude] The reflex is the real win, and it's trained cheaply
> Perturbation is where OmniVTA separates from the field, and it's the RLTC doing it (0.20–0.25 → 0.40–0.63).
>
> The neat trick is supervision: recovery segments mined from ordinary demos, with targets "expert minus slow policy", so there is no RL and no extra data.
>
> Compare [[omnitactune]], which learns a similar touch-gated residual with 40–80 min of real-world RL per task. The question is how many recovery segments natural demos actually contain; the paper doesn't say.

> [!claude] The headline dataset is mostly not what the policy experiments use
> OmniViTac has 21,879 trajectories. But the world model and policies are trained per pattern on 5–6 objects × 150 trajectories (Table II), and the TactileVAE on 20% of the data plus extra pressing.
>
> No experiment shows that a policy benefits from the full 86-task corpus (no cross-task pretraining or scaling curve). Treat the dataset and the method as two separate contributions.

> [!claude] T-Rex is nearly as good, and only appeared in later versions
> In v5 the strong recent baseline T-Rex is within 0.05 of OmniVTA in 5 conditions and beats it in 2.
>
> T-Rex and RDP are the only baselines that hold up under perturbation (0.25–0.56 and 0.35–0.45). v1 compared only against older methods and claimed best across the board.
>
> Small samples (10 trials, or 5 per height) mean many of these gaps are within noise.

> [!question] Why does "current touch only" score exactly like DP?
> Table IX row 1 (current tactile observation, no prediction, no gate) scores 0.12 wipe / 0.06 peel, identical to vision-only DP's object-diversity scores in Table IV. DP+tactile gets 0.36 / 0.32. Either the row reuses the DP numbers or touch is effectively ignored in that variant; the text doesn't say which.

> [!question] Missing execution details
> The coefficient that scales RLTC's correction is called "predefined" but never given. The text also says "over 70 distinct manipulation tasks" in Sec. III-B but 86 tasks elsewhere, and "100+ objects" vs 126 in Table I.

## Discussion Log

- **2026-12-09**: Initial write-up from arXiv v5 (2603.19201v5, 1 Dec 2026), cross-checked against the v1 HTML you linked; project page and release status checked.

## My Notes

## Related Work to Read

- **T-Rex** (ref. [36]): tactile-reactive Mixture-of-Transformers policy, the strongest baseline here.
- **RDP / Reactive Diffusion Policy** (ref. [5]): slow-fast visuo-tactile policy; also a baseline in [[omnitactune]].
- **Dream-Tac** (ref. [37]) and **VT-WM** (ref. [39]): other visuo-tactile world-model approaches.
- **exUMI** (ref. [46]): tactile prediction with a latent diffusion model, plus a UMI-style dataset.

## TODO

- [ ] Check whether code and model weights land in the GitHub repo
- [ ] Look at the HF dataset's per-pattern trajectory counts and sensor mix
