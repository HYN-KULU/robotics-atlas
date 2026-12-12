---
type: paper
title: "GRAIL: Generating Humanoid Loco-Manipulation from World Models"
short: GRAIL
authors: [Tianyi Xie, Haotian Zhang, Jinhyung Park, Zi Wang, Bowen Wen, Jiefeng Li, Xueting Li, Qingwei Ben, Haoyang Weng, Yufei Ye, David Minor, Tingwu Wang, Chenfanfu Jiang, Sanja Fidler, Jan Kautz, Linxi Fan, Yuke Zhu, Zhengyi Luo, Umar Iqbal, Ye Yuan]
year: 2026
venue: CoRL
arxiv: https://arxiv.org/abs/2606.05160
website: https://research.nvidia.com/labs/dair/grail/
code: https://github.com/NVlabs/GRAIL
categories: [world-action-model, datasets-benchmarks, simulation-real2sim]
keywords: [humanoid, whole-body control, video generation, human video, data generation, hand-object reconstruction, motion retargeting, PPO, sim-to-real, Isaac Sim]
tldr: "Builds a fully specified 3D scene (Infinigen room, object asset, a human shaped like a Unitree G1), lets an image-to-video model (Kling) act out the interaction, then reconstructs metric 4D human–object motion using everything known about the scene, retargets it to the G1 and trains task-general trackers on top of the SONIC controller. Over 20,000 sequences; tracking success 81.4% vs ~49% for HDMI/ResMimic; RGB policies trained only on this data reach 84% pick-up (80% unseen objects) and 90% stair-climbing on a real G1."
status: to-read
tier: B
tier_why: "Video generation → 4D human–object motion → humanoid; niche"
added: 2026-12-10
reviewed: 2026-12-10
cover: figs/fig1-overview.webp
related:
  - id: galatea
    note: Same recipe for a dexterous arm — generated video plans grounded by a sim-trained tracker; GRAIL does it for whole-body humanoid loco-manipulation
  - id: do-as-i-do
    note: Reconstructs human video (incl. generated) into robot hand trajectories; GRAIL avoids the hard part by fixing camera, scale and object before generation
  - id: dex-x
    note: Also human video → reconstruction → retarget → sim tracking policy → distilled student, for a dexterous hand
  - id: infinigen-sim
    note: Same Infinigen family; GRAIL uses the original Infinigen scene generator for its rooms, Infinigen-Sim adds articulated objects
  - id: robocasa365
    note: RoboCasa is one of GRAIL's four object-asset sources
  - id: robocodeverse
    note: Upstream problem — generating sim-ready assets; GRAIL's pipeline starts from assets like these
---

## Summary

**Problem.** Humanoid loco-manipulation data is expensive: teleop and mocap need a physical setup per object and terrain. Reconstructing in-the-wild video is cheap but ambiguous (camera, scale, object shape, body shape all unknown).

**Core idea.** Flip the order. First **specify the 3D scene completely** (object mesh, camera, metric scale, background depth, a human whose proportions match the G1), render one frame, and let a video model "roll out" the interaction from it. Then reconstruct the video *inside the known scene*, where most ambiguities are already fixed.

**Contribution.** A fully digital pipeline — no robot or physical scene until deployment — producing >20,000 G1 sequences (pick-up, whole-body manipulation, sitting, terrain traversal), two task-general tracking policies, and a real-G1 validation.

{{viz: viz/pipeline.html height=500 caption="GRAIL pipeline, stage by stage (drawn by Claude; click a stage)"}}

## Method

![Paper Fig. 2: asset-conditioned 4D HOI generation](figs/fig2-hoi-generation.webp)

| Stage | What happens | Off-the-shelf parts |
|---|---|---|
| Scene | Infinigen room (floor-only or with table), object settled by rigid-body sim, G1-proportioned human | Infinigen, XPBD, Blender |
| Video | VLM writes the prompt; image-to-video from the rendered frame, static camera | ChatGPT, Kling 2.5 Turbo Pro |
| 4D HOI | Body (shape fixed), hands, object pose estimated separately, then jointly optimized | GENMO, WiLoR, FoundationPose (RGB-only), MoGe-2, SAM2 |
| Retarget | SMPL-X → G1 joints; object trajectory kept as reference | GMR |
| Trackers | RL on top of the pretrained SONIC whole-body controller | Isaac Lab, PPO |
| Deploy | Distill to egocentric RGB policies, 10 Hz | — |

**Joint optimization.** Residuals on human and object poses, with five losses: 2D keypoints, object projection, **depth aligned to the known background depth** (this is what gives metric scale), **contact** on frames a VLM labels as in-contact, and foot-skate / velocity / smoothness regularizers.

**Filtering.** Sequences where the tracked object covers <80% of SAM2's mask are dropped. The paper says this removes "a non-trivial fraction" but gives no number.

![Paper Fig. 3: two ways to adapt the SONIC controller](figs/fig3-tracking.webp)

**Two trackers, one per task family** (not one per clip):

- **Object-aware adaptor** — a small MLP adds a 64-d residual (scaled by 0.1) to SONIC's frozen latent tokens and outputs **two binary hand signals** (open/close → 7 finger joints per hand). It sees object pose, BPS shape code, fingertip forces and the *delta* to the future reference object pose.
- **Scene-aware tracker** — fine-tunes SONIC end-to-end with an 11×11 height-map encoder for stairs, curbs, slopes and chairs.

## Key Results

{{viz: viz/results.html height=560 caption="GRAIL results: HOI quality, tracking and ablations, real G1, cost (paper Tables 1–4, 7, 8)"}}

**4D HOI quality** (20 ComAsset objects, Table 1):

| Method | Tracking SR ↑ | Obj Dev. ↓ | Penetration ↓ | VLM score (1–5) ↑ |
|---|---|---|---|---|
| HOIDiff | 15.8% | 0.335 | 2.07% | 1.79 |
| CHOIS | 10.5% | 0.364 | 3.74% | 2.47 |
| DAViD | 24.0% | 0.583 | 1.46% | 2.74 |
| **GRAIL** | **88.9%** | **0.085** | **0.90%** | **3.58** |

**Tracking** (124 motions, 43 objects, Table 2): GRAIL 81.4% vs HDMI 48.5%, ResMimic 49.2%.

**Real Unitree G1** (Table 3, Sec. 4.3):

- Pick-up: **84%** on 5 seen objects, **80%** on 5 unseen (10 trials each; Lint Roller lowest at 50%).
- Stair-climbing: **90%**.

![Paper Fig. 5: real G1 stair-climbing and pick-up](figs/fig5-sim-to-real.webp)

## What matters: Ablations

| Removed | Tracking SR | Reading |
|---|---|---|
| SONIC prior (train from scratch) | 45.0% | Body tracking collapses (MPJPE-L 243.5 mm) |
| Adaptor π_φ (vanilla SONIC) | **39.7%** | Best body tracking (37.1 mm) but worst success |
| Relative object observations | 57.9% | The "delta to future object pose" input matters |
| L_proj / L_depth / L_cont | 41.6 / 42.6 / 53.3% | Every reconstruction loss is worth 28–40 points downstream |
| (full) | 81.4% | |

The reconstruction-loss ablation (Table 8) is the more interesting one. Apart from L_proj (pixel MPJPE 16.7 vs 4.9), the *reconstruction* metrics move little and sometimes favor the ablation: without L_cont, penetration is lower (1.52% vs 1.81%); without L_depth, MPJPE is lower (4.35 vs 4.89). Yet each removal costs 28–40 points of tracking success. Reconstruction proxies are poor predictors of trackability.

## Limitations (per the authors)

- Needs 3D object assets, a simulator-ready scene and a video model that actually follows the prompt.
- Reconstruction degrades with occlusion, fast motion, or object appearance that drifts across frames; filtering discards a non-trivial fraction.
- Trackers amortize over a task family but need re-training or fine-tuning when the motion family changes.

## Claude's Take

> [!claude] The "world model" is a commercial image-to-video API
> Nothing here is action-conditioned. The "world model" is Kling 2.5 Turbo Pro, prompted with a rendered frame and a ChatGPT-written sentence. The real contribution is the **conditioning trick**: make the scene fully known before generation so reconstruction becomes a constrained fit instead of an inverse problem. That idea transfers to any video model — but it also means the pipeline depends on a closed API whose behavior can change.

> [!claude] The 88.9% vs 24.0% gap is about physical executability, not realism
> On the VLM score GRAIL is 3.58 vs 2.74, a modest gap. The big gap is under physics tracking (InterMimic). That is the right metric for robot data, and it is where knowing metric depth and object geometry pays off: baselines float or penetrate, and the tracker can't follow them.

> [!claude] Read the baseline comparison as "general vs per-task", with caveats
> HDMI and ResMimic train one policy per task and have **no finger DoFs**; GRAIL trains one policy per family on 2,000–4,000 motions and has (binary) hands. 81.4% vs ~49% is a fair system-level comparison, but not an apples-to-apples test of the adaptor. The cleaner evidence is the internal ablation: vanilla SONIC tracks the body best and moves the object worst (39.7%).

> [!claude] The real-robot claim is narrower than "fully digital loco-manipulation"
> Pick-up was trained on 200 approach-and-pick-up sequences for each of 5 objects; hands are binary open/close; inference runs off-board on an RTX 5090. Stair-climbing at 90% has no stated trial count. Still: zero teleop, zero mocap, and 80% on unseen objects is a real result.

> [!question] Two different "GRAIL (full)" rows
> Table 1 reports penetration 0.90% / contact 0.008 for GRAIL; Table 8 reports 1.81% / 0.015 for "Ours (Full)". They appear to be different benchmarks (20-object set vs 124-motion set), but Table 8 is only labelled "on the 124-motion benchmark" in the text, not in the caption.

> [!question] How much is filtered out?
> The yield of the Kling → reconstruction → mask-filter → tracker chain is not reported. "Over 20,000 sequences" is the output, not the success rate; at ~14 min per sequence on an A100 the yield matters for cost.

## Discussion Log

- **2026-12-10**: Initial write-up.

## My Notes

## Related Work to Read

- SONIC (Luo et al., 2025, arXiv 2511.07820): the pretrained whole-body controller both trackers build on.
- VIRAL (He et al., 2025, arXiv 2511.15200): the egocentric visual sim-to-real recipe used for deployment.
- DAViD (Kim et al., ICCV 2025): the closest training-free baseline (video diffusion for 4D HOI without a fixed 3D scene).
- HDMI (Weng et al., 2025) and ResMimic (Zhao et al., 2025): the per-task humanoid loco-manipulation baselines.
- [[galatea]]: the dexterous-hand analogue already in the library.

## TODO

- [ ] Check the GitHub release for the dataset size actually published and the filter yield
- [ ] Compare with [[galatea]]: both use generated video + a sim-trained tracker; GALATEA grounds unseen plans, GRAIL builds a dataset
