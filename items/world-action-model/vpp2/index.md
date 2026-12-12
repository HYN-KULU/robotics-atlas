---
type: paper
title: "Video Prediction Policy 2: Predict Better, Act Better"
short: VPP2
authors: [Yanjiang Guo, Haodong Yan, Zhide Zhong, Zhongru Zhang, Qingyuan Yang, Qingzhou Lu, Xiaoyu Chen, Yen-Jen Wang, Shuying Deng, Chenghan Yang, Puzhen Yuan, Chenxin Liu, Tun Ban, Xiang Zhu, Yichen Liu, Kun Feng, Haoang Li, Jianyu Chen]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2610.10270
website: https://robert-gyj.github.io/video-prediction-policy-2/
code: https://github.com/roboterax/video-prediction-policy-2
categories: [world-action-model, foundation-model]
keywords: [world action model, video prediction policy, video foundation model, world model, detailed captions, consistency distillation, mixture of transformers, inverse dynamics, bimanual manipulation, LIBERO-Pro, RoboDojo]
tldr: "A world action model built by continuing to pretrain Wan2.1-I2V-14B on curated manipulation video with detailed captions to predict whole events, then post-training and distilling it into a one-step 8 s chunk predictor, and finally attaching a 0.9B action expert (mixture-of-transformers). Its video predictions follow instructions better than Cosmos3-64B (0.85 vs 0.74 GPT-judged success), it reaches 58.5% zero-shot on 10 real ALOHA task categories (π0.5 40.0%), and after benchmark post-training it scores 45.0% on LIBERO-Pro (best listed VLA: 11.0%) and 32.26% on RoboDojo (top of the leaderboard; GPT-6-Astra 22.48%)."
status: to-read
tier: B
tier_why: "Scaled-up VPP; data/target recipe with thin evidence"
idea: world-action-models
added: 2026-12-07
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: vpp
    note: Predecessor (Video Prediction Policy); VPP2 keeps the idea of acting from video-model predictions and scales up the video pretraining
  - id: rax
    note: Uses VPP2 as its learned-policy baseline (LIBERO 98.8, LIBERO-Pro position 42.3, matching VPP2's own Table 2) and also reports RoboDojo
  - id: pear
    note: Also evaluated on RoboDojo and LIBERO-Pro, from the opposite direction (a reasoning VLM outputting end-effector deltas, RL in sim)
  - id: agentic-robotics-behind-schedule
    note: Discusses GPT-6 Astra-style frontier VLMs as robot policies; VPP2 claims to beat GPT-6-Astra on the RoboDojo leaderboard average
---

## Summary

**World action models (WAMs)** start from a video generation model and add action prediction, hoping to inherit the video model's physical priors. The paper's claim is that existing WAMs often **predict the wrong motion** in new scenes, and the wrong actions follow. It names two causes:

1. base video models are tuned for aesthetics, not for following manipulation instructions;
2. adding action components and losses to a video model erodes its generalization (citing Mishra et al. 2026).

**VPP2** answers both. The main bet is on **data and the prediction target**, not on the action architecture:

- **Event-level video pretraining with detailed captions.** A large mix of robot, human egocentric and filtered general video is cut into 1–12 s subtask clips. A VLM captions each clip from a template that names the acting end effector, the exact target object and the camera motion. Wan2.1-I2V-14B is then trained to predict the **whole event** (first frame → subtask end) from the first frame and the caption. The argument (Fig. 1): "simple caption → short chunk" is a multimodal, unstable mapping; "detailed caption → complete trajectory" is close to one-to-one.
- **Post-train for control.** Retrain on fixed-horizon chunks (8 s for robots), then **consistency-distill** to a single denoising step (≈0.12 s).
- **Add actions last.** A 0.9B action DiT in a mixture-of-transformers setup reads the video model's latents and outputs 2 s action chunks. The video backbone is protected with LoRA early on.
- **A VLM planner** on top turns open-ended instructions into template-style subtasks.

![VPP2 overview](figs/fig1-overview.webp)
*Paper Fig. 1: headline numbers (top) and the motivation for detailed captions + complete trajectories (bottom)*

Code and weights are released ([GitHub](https://github.com/roboterax/video-prediction-policy-2), [Hugging Face](https://huggingface.co/Haodong082399/VPP2)). The successor of [[vpp]].

## Method

{{viz: viz/pipeline.html height=600 caption="Training stages and runtime of VPP2 (drawn by Claude, clickable)"}}

- **Data curation** (Sec. 2, App. A). Sources: nearly all public high-quality robot datasets, the authors' own robot and human egocentric data, and LVP-style filtered general video, spanning more than 20 robot embodiments. Clips are cut at hand/end-effector velocity minima and gripper open/close events, then refined by a VLM. The **total data size (hours or clips) is never given.**
- **Caption template** (Fig. 2). It removes four ambiguities. (1) How the task is done. (2) Which end effector acts; it must be visible in the first frame, otherwise the clip is trimmed. (3) Which object, using attributes or spatial relations when identical objects exist; the target must also be visible in frame 1. (4) Camera motion; strong ego-motion is filtered with optical flow, moderate motion is described.
- **Multi-view input**: a T-shaped composite image with the main view on the left and up to two auxiliary views stacked on the right (black if missing).
- **Unified action space** for bimanual data (ALOHA-style, humanoid, human egocentric; >80% of the data): a world-frame workspace alignment $A_d$ and an end-effector alignment $B_d$, aligned pose $\tilde T_d = A_d T_d B_d$.
- **Stage 1**: flow matching on $N$ frames sampled uniformly over the whole event, $y_\text{event} = (o_0, o_{\lfloor T/N\rfloor}, \dots, o_T)$. 49 frames at 416×240, 30k steps, batch 1,024, lr 1e-5.
- **Stage 2**: the same objective on fixed-duration chunks with frame spacing $\delta = fH/N$ (H = 8 s robot, 2 s human). The input is reduced to 17×416×240. Then consistency distillation, sampling $s'=1$ with probability 0.5 to favor one-step generation.
- **Stage 3**: a newly initialized 0.9B action DiT. Early on, the video DiT is frozen except for LoRA. The paper calls the result an implicit inverse dynamics model. **Latency** ≈ 0.12 s (video, 1 step) + 0.1 s (action, 5 steps) ≈ 0.22 s per chunk.

![Training stages](figs/fig4-training-stages.webp)
*Paper Fig. 4: event-level pretraining → fixed-length chunk post-training and distillation → action DiT, with the attention mask*

![Caption pipeline](figs/fig2-captioning.webp)
*Paper Fig. 2: clip trimming and template captioning*

## Key Results

{{viz: viz/results.html height=560 caption="Video prediction, zero-shot ALOHA, LIBERO family, RoboDojo per-dimension and subtask-planning results (redrawn by Claude from the paper's tables and figures, hoverable, with table views)"}}

| Setting | VPP2 | Strongest baseline | Source |
|---|---|---|---|
| Video instruction following, human / robot (GPT judge, 50 pairs each) | 0.80 / 0.90 | Cosmos3-64B 0.70 / 0.78 | Table 1 |
| Zero-shot real ALOHA, 10 categories (avg) | **58.5%** | π0.5 40.0% · Fast-WAM-14B 20.5% | Fig. 8 |
| LIBERO-ID (avg of 4 suites) | 98.8 | DiT4DiT 98.6 | Table 2 |
| LIBERO-Pro Position / Task / Overall | 42.3 / 47.8 / **45.0** | π0.5 20.8 / 1.3 / 11.0 | Table 2 |
| LIBERO-OOD Overall | **63.9** | Temporal Ratio 59.4 | Table 2 |
| RoboDojo sim, avg score / success | 39.26 / **32.26%** | GPT-6-Astra 28.97 / 22.48% | Table 3 |
| RoboDojo, 5 task groups, + VLM subtask planner | 57.6% (from 27.6%) | n/a | Fig. 9 |

- **Event-level vs fixed-step pretraining** is the one direct ablation: VPP2-Fixed-Step (predict a fixed-duration chunk during pretraining) gets 0.48 / 0.42 vs 0.80 / 0.90 (Table 1). It is measured on video prediction only, not on actions.
- **Human pairwise judgments** (Fig. 6) are less one-sided than the GPT judge. Against Cosmos3-64B, VPP2 wins 28% / ties 54% / loses 18% on human-hand videos, and 24 / 64 / 12 on robot videos. Against the base Wan-2.1-14B on robot videos it wins 96%.
- **Zero-shot ALOHA**: VPP2 is best in 9 of 10 categories (π0.5 wins Fold, 80% vs 70%). Pour is 40% vs 0% for both baselines. All three are trained on the same ALOHA data, with the embodiment seen in training.
- **RoboDojo per dimension** (Table 7, success %): VPP2 leads on Gen. Std (46.44), Precision (35.17), Long-Horizon (37.00) and Memory (55.56). GPT-6-Astra leads on Gen. Rand (28.33 vs 12.56) and **Open** (31.00 vs 4.08). For RoboDojo, the input gains the episode's first frame plus 8 past frames at 1 s intervals, which is what Memory tasks need.
- **Subtask planning** (Fig. 9): the largest gains are language-conditioned stacking (10 → 52%) and tic-tac-toe (0 → 38%).

{{video: https://robert-gyj.github.io/video-prediction-policy-2/media/videos/instruction-comparison/003-vpp2.mp4 caption="Project page: VPP2 prediction for \"Place the leftmost bottle in front of the cup.\" (the page shows Wan2.1 and Cosmos3-64B side by side)"}}

{{video: https://robert-gyj.github.io/video-prediction-policy-2/media/videos/open-environment/fig7/002.mp4 caption="Project page: robot-arm video prediction, \"Grasp the sponge and clean the whiteboard.\""}}

![Instruction following comparison](figs/fig6-7-instruction-following.webp)
*Paper Table 1, Fig. 6 and Fig. 7: GPT-judged success, human pairwise win rates, and two qualitative examples*

> [!question] Where does Fig. 1's "G0.5 14.88" RoboDojo bar come from?
> Fig. 1 panel (3) shows π0.5 6.93, G0.5 14.88, OpenWAM 11.92 and VPP2 32.26 for RoboDojo. G0.5 appears in neither Table 3 nor Tables 7–8, and Xiaomi-Robotics-1 (13.93) and GPT-6-Astra (22.48), both higher than OpenWAM, are left out of the teaser. Also unclear: the number of trials per ALOHA category, and whether the VLM planner was used in the ALOHA and LIBERO runs. Only RoboDojo states "no planner".

### Cross-check with RAX

[[rax]] lists VPP2 at LIBERO 98.8 and LIBERO-Pro position perturbation 42.3. Both match VPP2's own Table 2 exactly. RAX also lists "VPP2 24.9" on its RoboDojo comparison. That is RAX's own 7-task subset under a rubric score, so it can't be compared with VPP2's 32.26% leaderboard success rate over all 42 tasks.

## Limitations (per the authors)

The paper has no limitations section. Implicitly:
- High-level reasoning, semantics and memory are delegated to a VLM planner. VPP2 itself maps explicit subtask instructions to trajectories.
- The unified action space covers egocentric bimanual data only (>80% of the data). Other embodiments contribute video but no aligned actions.
- RoboDojo needs a modified input (history frames) and a re-run of post-training from the pre-distillation checkpoint.

## Claude's Take

> [!claude] The contribution is a data/target recipe, and its evidence is thin
> The architecture is standard in 2026 WAMs: Wan backbone, MoT action expert, consistency distillation, LoRA to protect the prior. What is new is the claim that **detailed captions + whole-event prediction** are what make a WAM generalize. The only ablation is VPP2-Fixed-Step, and it is scored on **video** instruction following (0.48/0.42 vs 0.80/0.90), not on actions. There is no ablation of caption detail on its own, none of event-level pretraining on downstream success, none of the LoRA freezing, and the dataset size is not disclosed. So the headline "predict better → act better" is plausible and consistent with the LIBERO-Pro Task gain (47.8 vs ≤6.8), but the causal link is asserted, not measured.

> [!claude] "Beats Cosmos3-64B" rests on 50 prompts and a GPT judge
> Table 1 uses 50 image–instruction pairs per split, partly sampled from prior work's test cases, scored by a GPT-based evaluator. The 0.85 vs 0.74 Fig. 1 number is the mean of the two splits. Human pairwise judgments against Cosmos3-64B are mostly **ties** (54% / 64%), with VPP2 winning 28 / 24 and losing 18 / 12. That is a modest edge, not a clear gap. It is also a manipulation-specialized 14B model against a general-purpose 64B model, so "outperforms a 4.5× larger model" shows domain adaptation, not scale efficiency.

> [!claude] The RoboDojo "SOTA over GPT-6-Astra" hides a split profile
> VPP2 is post-trained on RoboDojo's training data with added history frames. The 32.26% average comes from Memory (55.56), Gen. Std, Precision and Long-Horizon. On **Open** (unseen task specifications) it gets **4.08% vs 31.00%** for GPT-6-Astra, and on randomized generalization 12.56 vs 28.33. The paper does not say under what protocol Astra was evaluated. For an approach whose whole pitch is generalization, the dimension that tests novel instructions is where it is weakest. The planner experiment (27.6 → 57.6% on five hand-picked groups, with a retrained subtask-conditioned policy) suggests that gap is meant to be filled by the VLM, not the WAM.

> [!claude] LIBERO-Pro "45.0 vs 11.0" is only against VLAs and video policies
> The baselines are learned policies whose numbers are mostly copied from Harness VLA and Mishra et al. Methods in this library do far better on the same perturbations: on LIBERO-Pro position, [[rax]] reports 84.4 (ASPIRE 63.2), and on the task perturbation [[pear]] reports 57.4 for a reasoning VLM. Those use very different inputs (agents, depth, IK) and protocols, so this isn't a like-for-like comparison. Still, "highest among evaluated methods" is a statement about the chosen baseline set. Within that set, the improvement is large and real: 800 episodes for VPP2, and every listed VLA is under 7% on Task.

## Discussion Log

- **2026-12-07**: Initial write-up.

## My Notes

## Related Work to Read

- **Predecessor**: Video Prediction Policy (VPP, Hu et al. 2024); Prediction with Action (PAD)
- **Video models for manipulation**: LVP (Large Video Planner); Cosmos 3; Qwen-RobotWorld; Veo-Act
- **World action models compared**: Fast-WAM; Cosmos-Policy; DiT4DiT; OpenWAM-α; GE-Act 2.0; Motus
- **Generalization gap**: Temporal Ratio (Mishra et al. 2026); LIBERO-Pro; Harness VLA
- **RoboDojo**: RoboDojo benchmark; "An unexpected robot policy" (GPT-6 Astra on RoboDojo)

## TODO

- [ ] Check the released code/configs for the dataset size and composition, and whether the ALOHA/LIBERO runs used the VLM planner
- [ ] Read Temporal Ratio (Mishra et al. 2026), the source of the "action training erodes video generalization" premise and the LIBERO-OOD protocol
