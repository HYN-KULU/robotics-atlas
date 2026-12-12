---
type: paper
title: "T-Rex: Tactile-Reactive Dexterous Manipulation"
short: T-Rex
authors: [Dantong Niu, Zhuoyang Liu, Zekai Wang, Boning Shao, Zhao-Heng Yin, Anirudh Pai, Yuvan Sharma, Stefano Saravalle, Ruijie Zheng, Jing Wang, Ryan Punamiya, Mengda Xu, Yuqi Xie, Yunfan Jiang, Letian Fu, Konstantinos Kallidromitis, Matteo Gioia, Junyi Zhang, Jiaxin Ge, Haiwen Feng, Fabio Galasso, Wei Zhan, David M. Chan, Yutong Bai, Roei Herzig, Jiahui Lei, Li Fei-Fei, Ken Goldberg, Jitendra Malik, Pieter Abbeel, Yuke Zhu, Danfei Xu, "Jim(Linxi) Fan", Trevor Darrell]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2606.17055
website: https://tactile-rex.github.io/
code: https://github.com/ZhuoyangLiu2005/T-Rex
categories: [force-tactile, dexterous-manipulation, foundation-model]
keywords: [tactile sensing, visuotactile, VLA, dexterous hand, bimanual manipulation, mixture of transformers, flow matching, midtraining, egocentric video, contact-rich manipulation]
tldr: "A bimanual dexterous VLA (two 22-DoF Sharpa Wave hands) with three experts: a slow action expert does the first 6 of 10 flow-matching steps once per chunk, and a light tactile expert finishes the last 4 at ~20 Hz with fresh fingertip force and deformation. Trained as human-video pretraining → 100 h tactile mid-training → ~100 demos per task, it averages 65 vs 35 (EgoScale) on 12 real contact-rich tasks."
status: to-read
tier: B
tier_why: "Cascaded flow steps with a fast tactile expert; same split, dexterous hands"
idea: fast-touch-loop
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: force-modulated-dexterity
    note: Same 22-DoF Sharpa Wave hand and glove teleop; FOMO-Dex fixes force during teleoperation with admittance control, T-Rex instead feeds fingertip force and deformation into the policy
  - id: wm-craftnet
    note: Also uses Sharpa-hand touch, but in an RL world model for in-hand rotation instead of a VLA
  - id: simtoolreal
    note: Same Sharpa hand and human-video inspiration, but sim RL with object poses and no touch; T-Rex is real-data imitation with touch
  - id: exploratory-midtraining
    note: Both argue that what the mid-training data covers matters more than its size; β-DATA uses adversarial teleop, T-Rex uses object × motor-primitive coverage
  - id: robottt
    note: Overlapping NVIDIA GEAR authors (Yunfan Jiang, Ruijie Zheng, Yuke Zhu, Jim Fan); RoboTTT builds on GR00T N1.7, which T-Rex uses for its EgoScale baseline. RoboTTT adds memory, T-Rex adds touch
  - id: vpp2
    note: Also a mixture-of-transformers VLA with a future-prediction expert next to the action expert; VPP2 predicts video, T-Rex predicts visual latents and adds a tactile expert
  - id: pld
    note: Both add a fast correction on top of a slow VLA plan; PLD learns a residual policy with RL, T-Rex refines inside the denoising trajectory with touch
---

## Summary

**Problem.** VLAs mostly ignore touch. The paper names three reasons:

- There is little tactile robot data to pretrain on.
- VLM backbones run slowly, while touch needs fast reactions.
- Existing tactile encoders look at a single static frame.

**Idea.** Get visuomotor priors from human video, and add touch only later in a dedicated mid-training stage. At run time, split each action's denoising between a slow visual expert and a fast tactile expert.

**Contributions.**

| | What |
|---|---|
| T-Rex Dataset | 100 h of bimanual teleop with fingertip touch: 207 objects × 22 motor primitives → 502 object–primitive pairs, 7,755 episodes |
| T-Rex Model | Mixture-of-Transformers with latent, action and tactile experts; asynchronous cascaded flow matching; VQ-VAE force encoder |
| Benchmark | 12 real contact-rich tasks (flip a page, open a lock, extract one card, screw a bulb, …) with partial-credit rubrics |

**Headline.** 65 average score vs 35 for the best baseline (EgoScale), 30 points absolute.

{{video: https://huggingface.co/datasets/Beakerman0101/trex-visualizer/resolve/main/overview/trex_overview.mp4 caption="Project page overview video"}}

![Paper Fig. 1: human egocentric pretraining (left), the T-Rex model and dataset (middle), post-training tasks (right)](figs/fig1-overview.webp)

## Method

{{viz: viz/pipeline.html height=740 caption="The three experts (click), how the 10 denoising steps are split with paper Fig. 4 success at each split, and one action chunk in time (drawn by Claude)"}}

### Inputs and robot

- **Robot:** fixed-base Dexmate Vega-1, 2 × 7-DoF arms, two 22-DoF Sharpa Wave hands. Action = 62-dim (relative end-effector deltas for the arms, absolute finger joints).
- **Vision:** head ZED X Mini + two wrist ZED X One S, all 640 × 360.
- **Touch:** 10 fingertips, each with a 6-axis net wrench and a single-channel deformation depth map.

### Three experts on a shared-attention backbone

| Expert | Size | Role | Rate |
|---|---|---|---|
| Latent | 1.41B (Qwen3VL-2B) | Encodes images + language; predicts future visual latents (λ = 0.5) | per chunk |
| Action | 1.41B (Qwen3VL-2B) | Flow-matching steps τ: 1 → 0.4 (K<sub>slow</sub> = 6) | ~5 Hz |
| Tactile | 0.62B | Flow-matching steps τ: 0.4 → 0 (K<sub>fast</sub> = 4), using cached KV + touch | ~20 Hz |

### Cascaded flow matching: the key trick

Both experts regress **the same velocity target** $v^\star = \epsilon - A$ on disjoint parts of the noise schedule.

- The action expert is trained on the full τ ∈ (0, 1], so it can still act alone.
- The tactile expert is trained only on τ ∈ (0, 0.4]. It never sees raw images, only the detached KV cache from the slow pass plus tactile tokens.
- **Delay augmentation:** during training, the tactile frames are shifted by δ ∈ {0, 4, 8, 12} steps relative to vision, matching the staleness at deployment.

At inference, the slow pass runs once per 16-action chunk. The fast pass reruns at offsets {0, 4, 8, 12}, each time finishing the same intermediate state with the newest touch.

### Tactile encoder

Per finger, three pieces are concatenated into tactile tokens:

1. **VQ-VAE force token:** last 16 frames of 6-axis force → 1D conv → nearest of 64 codes. Weights shared across fingers, magnitude-weighted loss so contact frames aren't drowned by free-space frames.
2. **Current force:** projected directly.
3. **Deformation map:** ResNet-18-style CNN, pretrained as an autoencoder and frozen.

![Paper Fig. 3: MoT architecture, cascaded denoising and asynchronous execution](figs/fig3-architecture.webp)

### Three-stage recipe

| Stage | Data | Trains |
|---|---|---|
| Pretraining | 22,889 h egocentric human video (EgoScale recipe) | Latent + action experts |
| Tactile mid-training | 100 h T-Rex teleop data | All, incl. tactile expert |
| Post-training | ~100 demos per task | All |

Teleop uses Manus gloves + VIVE trackers at 30 Hz. Training ran on 24 H100s.

![Paper Fig. 2: object categories, motor primitives and long-tail object distribution of the T-Rex Dataset](figs/fig2-dataset-stats.webp)

## Key Results

{{viz: viz/results.html height=560 caption="Main results per task, ablations, mid-training data and data efficiency (paper Tables 1–3, Figs. 5–6; hover, with table views)"}}

### Main table (12 tasks, 16 rollouts each)

| Method | Pretrained? | Touch? | Avg |
|---|---|---|---|
| **T-Rex** | human video + 100 h tactile mid-training | yes | **65** |
| EgoScale (GR00T N1.7-3B) | human video | no | 35 |
| π0.5 | robot data | no | 17 |
| Tactile-VLA | VLA, reproduced per task | yes (F/T) | 15 |
| RDP | none (from scratch) | yes | 6 |
| π0.5 + tactile | robot data | yes (state concat) | 6 |
| ViTacFormer | none (from scratch) | yes | 3 |

- Best per-task: Flip Page 96, Split Cup 78, Acid-Base 76.
- Worst: Screw Bulb 35, Refill Tablet 41.
- Naively adding touch to π0.5 **halves its score** (17 → 6).

{{video: https://huggingface.co/datasets/Beakerman0101/trex-visualizer/resolve/main/task_videos/extract_card_head_2x.mp4 caption="Extract Card (head camera, 2×): slide out exactly one of two cards"}}

## What matters: Ablations

Six-task averages (Flip Page, Apply Toothpaste, Split Cup, Open Lock, Extract Card, Screw Lightbulb):

| Change | Avg | Δ |
|---|---|---|
| Full model | 65 | – |
| No human-video pretraining | 34 | −31 |
| No touch at all | 42 | −23 |
| No mid-training | 45 | −20 |
| Deformation only | 54 | −11 |
| No VQ-VAE force (MLP force + deform) | 58 | −7 |
| Force only (no deformation) | 59 | −6 |
| Synchronous instead of async refinement | 60 | −5 |
| Neither pretraining nor mid-training | 18 | −47 |

**Data organization (Fig. 6).** At a matched 100 h, primitive-organized T-Rex data beats a task-specific dataset from 11 tasks on all six post-training tasks. Zero-shot on four easy primitives, the gap is larger (Pick Cube 45 vs 15, Press Button 35 vs 10).

**Data efficiency (Fig. 5).** With mid-training, 20 demos beat 200 demos without it on Apply Toothpaste (51 vs 36).

**Split point (Fig. 4).** K<sub>slow</sub> = 6 is best on Split Cup and Extract Card and tied-best on Apply Toothpaste. The spread across splits is small (62–66, 71–78, 65–70).

## Failure modes (App. H)

| Failure | Task | What happened |
|---|---|---|
| Object collision | Screw Lightbulb | Bulb hits the base before insertion |
| Slipping | Open Lock | Key slides out of the grip |
| Imprecise position | Transfer Egg | Egg intact but misplaced |
| Multi-finger friction | Sort Mahjong | Thumb opens two lids at once |
| Excessive force | Apply Toothpaste | Squeezes out too much paste |
| Sliding misalignment | Extract Card | Uneven force in the slot |

## Limitations (per the authors)

- Long-horizon, tight-tolerance tasks are hard to teleoperate; they suggest adding RL or online refinement.
- Hardware: sensor distortion, calibration drift across devices, no palm sensing.
- Future work: unified representations across different tactile sensors.

## Claude's Take

> [!claude] "Over 30% higher" means 30 points, and the headline isn't data-matched
> 65 vs 35 is +30 points absolute (almost 2× relative). Only T-Rex sees the extra 100 h of robot teleop. The fair comparisons are internal: T-Rex without mid-training scores 45 on six tasks vs EgoScale's 36 on the same tasks (my average of Table 1).

> [!claude] The mid-training gain splits into "more robot data" and "better-organized data"
> Averaging Fig. 6 over the six post-training tasks (my arithmetic): no mid-training 44.7, task-specific 100 h 57.5, T-Rex 100 h 65.3. So roughly +13 from having 100 h at all and +8 from organizing it by object × primitive. That second number is the dataset's real claim, and it's a modest one.

> [!claude] Touch helps a lot here, but only when integrated carefully
> Removing touch from the full model costs 23 points, more than removing mid-training. Yet π0.5 + tactile drops from 17 to 6. The lesson the paper draws is "integration matters". It may also mean the naive baseline was under-tuned (single-step F/T appended to state).

> [!claude] The cascaded split is the most reusable idea
> Sharing one flow target across two experts lets a 0.62B model finish an action the 1.41B model started, without rerunning vision. It is like a slow-fast policy (RDP) but inside one denoising trajectory, so the slow expert still works alone. The direct evidence is thin, though: async vs sync is only 65 vs 60.

> [!claude] Small differences are inside the noise
> Each task is 16 rollouts scored with partial credit, and there are no error bars. Gaps of 5–7 points (async, VQ-VAE, split point) should be read as "not worse", not as proven gains. The large effects (touch −23, mid-training −20, pretraining −31) are safe.

> [!question] Inconsistent no-mid-training number
> Apply Toothpaste without mid-training at 100 demos is 34 in Fig. 5 but 40 in Fig. 6 and Table 3. The other two tasks agree (52, 46). Different runs, or a plotting error?

> [!question] Control timing
> A 16-action chunk with fast ticks every 4 actions at ~20 Hz implies ~80 actions per second, but data is recorded at 30 Hz and the low-level controller runs at 300 Hz. How much of each chunk is executed before the next slow tick is not stated.

> [!question] What was in the task-specific 100 h?
> The matched-budget baseline in Fig. 6 is "collected from 11 tasks". It isn't stated whether these overlap with the 12 benchmark tasks, which matters for how surprising the result is.

> [!question] Rubric type
> Sec. 5.1 says progress-based rubrics are used for multi-stage tasks; App. F lists additive rubrics for all 12 tasks.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- EgoScale (Zheng et al., 2026, arXiv 2602.16710): the pretraining recipe and strongest baseline; same group.
- Reactive Diffusion Policy (Xue et al., RSS 2025): the slow-fast visuo-tactile policy T-Rex's split most resembles.
- ViTacFormer (Heng et al., 2025) and Tactile-VLA (Huang et al., 2025): the tactile baselines.
- ForceVLA (Yu et al., NeurIPS 2025): force-aware MoE inside a VLA.

## TODO

- [ ] Check whether the T-Rex Dataset (planned MIT release) and model weights are actually out in the GitHub repo
- [ ] Read EgoScale to see how much of the 65 comes from its pretraining
