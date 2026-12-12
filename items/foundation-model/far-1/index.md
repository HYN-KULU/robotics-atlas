---
type: paper
title: "FAR-1: a robotics-native omni-model"
short: FAR-1
authors: [Ali Athar, Georgia Gkioxari, Vitor Hadad, Eric Jiang, Yang Liu, Nikhil Mishra, Venkat Santhanam, Yaotian Wang, Mark Weber, Samuel Gundry, Eldar Insafutdinov, Nikita Karaev, Ziqi Lu, Zachary Teed, Andrea Vedaldi, Zhuang Xiu, Jenny Zhang, Adam Allevato, Cheng Bai, Laurynas Karazija, Jayson King'ori, David Noursi, Jay Thomason, Rangeesh Venkatesan, Zhengyang Wang, Yijia Weng, Qihang Yu, Xinyang Zhang, Qihao Liu, Xi Chen, Jie Liu, Xinyue Wang, Pieter Abbeel, Rocky Duan]
year: 2026
venue: Amazon FAR technical report
pdf: https://far.amazon/FAR_1_tech_report.pdf
website: https://far.amazon/
code:
categories: [foundation-model]
keywords: [omni-model, any-to-any, mixture of experts, discrete tokens, frontier VLM, open-vocabulary segmentation, metric depth, multi-view stereo, world model, GRPO]
tldr: A 62B robotics base model from Amazon FAR. A 1.1B ViT-g encoder feeds segmentation, geometry, image and text decoders, and its features are tokenized (up to 2^64-entry RGB codebook) for a fully discrete 60B any-to-any MoE that can call those decoders as tools while thinking. It sets state of the art on multi-view and dynamic depth and reaches 58.1 cgF1 on SA-Co/Gold in thinking mode (62.5 with a harness; Claude Fable 5.2 gets 46.4 without tools, 59.0 with SAM 3 as a tool), but trails frontier APIs on embodied reasoning by 7–21 points. Weights are not released.
status: to-read
tier: B
tier_why: "62B robotics base model; perception wins come from a 2B backbone"
added: 2026-12-06
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: pear
    note: PEAR fine-tunes Qwen3.8-27B into a robot-use agent; FAR-1 benchmarks that same backbone (≈10× its per-token compute) and roughly matches it on understanding
  - id: agentic-robotics-behind-schedule
    note: Both weigh frontier VLMs (GPT-6 Astra, Claude Fable) as robot brains; FAR-1 argues they are too slow and costly for dense perception and builds a robotics-specific base model instead
  - id: code-as-world
    note: Code-as-World's video pipeline chains SAM3 and VGGT-Ω, the specialists FAR-1 claims to unify; FAR-1's appendix also shows frontier VLMs estimating depth by writing programs that "draw" the scene
---

## Summary

Robots need perception at once semantic (what is this, which one), geometric (metric depth, camera pose, from one or many cameras) and temporal (tracking). Today that means a stack of specialists, such as SAM 3 for segmentation and DepthAnything3, FoundationStereo or MVSAnywhere for geometry, plus a VLM for reasoning. Frontier VLMs still can't output dense perception natively. **FAR-1** is Amazon FAR's first model and bets that one generalist can match the specialists:

- A **1.1B ViT-g vision encoder** with frame-agnostic multi-frame attention, shared by four light **decoders** (segmentation, geometry, image, mini text; about 1B together).
- A **learned discrete codebook** over the encoder features, including a very high bit-rate RGB codebook (vocabulary up to $2^{64}$).
- A **60B fully discrete any-to-any MoE Transformer** that reads and writes text, RGB, depth, mask and robot-action tokens. It can call its own decoders as tools while thinking.

The same weights run at several budgets: **fast** (encoder and decoders only, which the blog puts at about 2B parameters), **nothink**, **thinking** (with self tool calls), and a multi-stage **harness**. The report evaluates perception and visual understanding only. Robot navigation and manipulation results are deferred to "subsequent work", and the world-model generation results are qualitative.

![FAR-1 modalities and capability radar](figs/fig1-overview.webp)
*Paper Fig. 1: modalities (left) and a normalized capability radar against specialists and frontier VLMs (right).*

**Release status:** no weights or code. The [blog post](https://far.amazon/) says only "In the future, we hope to make our models generally available". What is released is the authors' cleaned versions of the understanding benchmarks ([amazon-far/far-1-cleaned-benchmarks](https://github.com/amazon-far/far-1-cleaned-benchmarks)). The blog also claims, without supporting data in the report, that Amazon FAR and Amazon Robotics "have shipped FAR-1 to power about 500 robots in production", and that it closes the loop "from a fresh camera image to a 34-token answer in under 200 ms".

{{video: https://far.amazon/media/demo-highlights.mp4 caption="Demo highlights video from the FAR-1 blog post"}}

## Method

{{viz: viz/architecture.html height=720 caption="FAR-1 components, inference modes and training stages (drawn by Claude, clickable)"}}

**Vision encoder (Sec. 2.1).** ViT-g, 1.1B parameters. Blocks alternate per-frame and multi-frame attention (as in VGGT), and the multi-frame pattern can be switched at inference between global (permutation-equivariant), frame-causal (streaming) and per-frame. Each frame gets a learnable register with an identical input value, so frames are told apart only by the attention pattern. The authors report this generalizes much better to longer sequences than a single shared class token.

**Decoders (Sec. 2.3).**
- *Segmentation:* a two-stage DETR-style detector. Text, image-exemplar and **track** prompts share one embedding space, and **all prompts go through one forward pass**. Tracking is re-prompting with the previous frame's instance embedding; temporal context comes from the encoder, with no memory bank. Latency is nearly flat in the number of prompts, while SAM 3's grows linearly (Fig. B1). On LV-VIS (1,196 categories) SAM 3.1 takes 240 s/frame vs 0.8 s/frame for FAR-1.
- *Geometry:* alternating-attention multi-view transformer → per-pixel **metric** depth, normals and confidence. Cameras come from an AlphaFold-3-style **Pairformer** head over pairs of register tokens: relative pose per pair, intrinsics per view, and a metric scale. Optional camera conditioning uses a 3D RoPE on each patch's viewing ray, where each token predicts $d/2$ depth phases $\psi_i$ instead of committing to one depth (App. B.2). There are no cost volumes or stereo-specific inductive biases.
- *Image decoder:* ViT-B, shared across RGB/depth/mask tokens (only the last linear head is modality-specific), trained with L1/L2 + LPIPS + GAN losses.
- *Mini text decoder:* a small LM trained jointly with the encoder (SigLIP2-style) for OCR and captioning, mainly to shape the encoder's features.

**Fully discrete MoE (Sec. 2.2).** FAR-1 does not use a Transfusion-style continuous-diffusion head. Every modality is a token range in a split vocabulary, which allows structured generation for RL and serving. To avoid the ~18-bit limit of a standard LM head, RGB tokens use **BSQ** with up to 64 bits and a **masked bit modeling** head. Masks and depth use 14-bit and 15-bit VQ codebooks with ordinary cross-entropy.

**Training (Sec. 3.1).**
1. Encoder + decoders, continuous and multi-task (segmentation, tracking, depth, pose, contrastive, OCR, captioning, VQA, reconstruction).
2. Freeze the encoder, insert the codebook, retrain the **same decoders through the quantized tokens**, so the tokens must keep semantics and geometry, not just pixels. A GAN loss is added here.
3. Pre-train the MoE on **~10T tokens** of all modalities, including robot actions and world-modeling data.
4. Mid-train on ~100B tokens: thinking/nothink toggle and self tool calls. A separate robot-video-heavy mid-train produces the world-model checkpoint.
5. One multi-task **GRPO** stage with rule-based rewards (e.g. mask overlap) for understanding, grounding and segmentation.

![Thinking with self tool calls vs standalone decoders](figs/fig2-inference-modes.webp)
*Paper Fig. 2: thinking mode calls the segmentation and geometry decoders as tools (left); fast mode runs the decoders directly on encoder features (right).*

Inference: an in-house single-request stack with persistent kernels. Experts are stored in FP8 or NVFP4 and dequantized in registers; NVFP4 "fit[s] the model on a single workstation-class GPU".

## Key Results

{{viz: viz/results.html height=660 caption="Results redrawn from Tables 1, 4, 5, 8 and C8 (drawn by Claude)"}}

| Capability | Benchmark (metric) | FAR-1 | Strongest baseline(s) |
|---|---|---|---|
| Open-vocab segmentation | SA-Co/Gold (cgF1 ↑) | 49.4 fast · 58.1 thinking · 62.5 harness | SAM 3 54.1 (saw 93% of prompts); Fable 5.2 46.4 no tools / 59.0 with SAM-3 tool; SAM 3 + Fable reviewer 65.8 |
| Reasoning segmentation | ReasonSeg (gIoU ↑) | 78.6 | Fable 5.2 78.8 (no tools), 81.3 (tools); Vision Banana 79.3 |
| Video object seg. | SA-V val (J&F ↑) | 80.5 | SAM 3 83.5; GPT-6 Astra + box2mask 75.7 |
| Video instance seg. | OVIS val (mAP ↑) | 48.5 | SAM 3 60.5 |
| Mono metric depth | 8-dataset AbsRel ↓ | 0.099 | UniK3D 0.087; Fable 5.2 0.105 |
| Rectified stereo | 5-dataset EPE ↓ | 0.77 | WAFT-Stereo 0.61, FoundationStereo 0.63; best GFM 3.05 |
| Multi-view stereo | RMVD all-views AbsRel ↓ | **0.020** | Fable 5.2 0.030 (subset); MVSAnywhere 0.034 |
| Dynamic depth | 7-dataset metric AbsRel ↓ | **0.105** | Fable 5.2 0.135; Kosmo-GFM 0.157 |
| 3D reconstruction | DA3 protocol F-score ↑ | **81.5** | DepthAnything3 81.2 |
| Camera pose | DA3-static AUC@3 ↑ | 52.5 | DA3-Nested 69.3; π4 68.2 |
| Visual understanding (thinking, reviewed) | ERQA / EgoPlan2 / RefSpatial acc. | 69.9 / 65.5 / 83.5 | Qwen3.8-27B 72.2 / 63.9 / 68.0; Gemini 4 Carbon 90.6 / 83.2 / 93.5 |

- **Robot-policy backbones (Table 7).** FAR-1 nothink beats every VLM used in popular VLAs (PaliGemma-3B in π0.5, Gemma-3-4B in π0.7, Cosmos-Reason2-2B in GR00T N1.7, Qwen3-VL-4B/8B, Molmo2-ER) on all six reviewed benchmarks, e.g. ERQA 55.1 vs 48.0 (Molmo2-ER). Those are 2–8B models, so this mainly shows the backbones are small.
- **Cost (Sec. 4.5, Fig. 8).** On SA-Co/Gold, FAR-1 (thinking) is within a point of Claude Fable 5.2 with tools at ~77× lower cost, and FAR-1 (harness) is ~3.5 points better at ~13× lower cost. On 3D reconstruction, the three best VLMs with tools cost 4–10 USD per scene and stay about ten points below FAR-1 (fast), which costs under one cent.
- **Scaling (Table 9, short SFT only).** MMBench 1.1 non-thinking goes from 83.0 at 0.2T tokens to 86.8 at 10T; it is non-monotone at 2T→5T (86.5→86.0). By size: 65.3 (2B), 79.1 (7B), 82.0 (14B), 86.8 (60B).

![Cost vs performance](figs/fig8-cost-vs-performance.webp)
*Paper Fig. 8: performance vs inference cost (USD, log scale) on SA-Co/Gold (top) and 3D reconstruction (bottom), without (left) and with (right) tools.*

## How the frontier VLMs were evaluated (App. D)

This matters for every "competitive with GPT-6 Astra / Gemini 4 Carbon / Claude Fable 5.2" claim.

- **Segmentation, no tools:** the VLM must output **polygons as text**, in each family's coordinate frame, which the authors fixed per family from pilot runs. **With tools:** the VLM outputs boxes, **SAM 3 box2mask** (SAM 2.1 on ReasonSeg/RefCOCO) converts them to masks, and the VLM reviews numbered overlays. **SAM 3 + reviewer:** SAM 3 proposes and the VLM keeps/drops/fixes, rephrases, and so on (prompts R0–R5). For each model and benchmark, the authors report the **best of several pipeline configurations** they explored. In segmentation, Gemini 4 Carbon was run at effort medium only (high was too slow and low was worse).
- **FAR-1 (harness):** an author-designed five-stage pipeline. Thinking and fast both segment, a six-signal presence score is thresholded at 0.5, and FAR-1 (nothink) reviews and recovers masks. It cost about 85 H200-hours for the benchmark vs 14.2 for thinking alone.
- **Geometry:** VLMs get a sandboxed Python with NumPy, SciPy, OpenCV, PIL and Matplotlib, and **no learned models and no network**. Budgets are tight for monocular depth (2 calls), stereo and MVS (4 calls) and pose (30 calls); 3D reconstruction allows 40 calls plus Blender. All run at effort xhigh, GPT and Claude inside their vendors' own agent harnesses (Codex CLI, headless Claude Code). The 3D-reconstruction prompt disables OpenCV's packaged stereo matchers.
- **What the VLMs actually do** (analysis of 19,759 GPT-6 Astra sessions plus all reconstruction sessions). For monocular depth Astra writes a program that **draws the scene**: planes for floor, walls and ceiling from vanishing points, a few dozen hand-typed object polygons, and metric scale from priors. It assumes a camera height in ~60% of sessions; on KITTI it picks exactly **1.65 m**, the real KITTI mount height, in more than half of those cases without being told the dataset. For 3D reconstruction, every session re-implements classical MVS (SIFT triangulation plus its own NCC plane sweep) and then hand-fits planes and boxes on textureless surfaces. That is why VLMs do well on textured DTU (CD 0.56 mm vs 0.66 mm for FAR-1) and poorly on rooms.
- **Cost accounting:** API list prices for closed models vs on-demand AWS EC2 GPU-hours for FAR-1 and open models (L4 for FAR-1 fast and SAM 3, H200 otherwise).
- **Understanding (D.4):** common 32,768-token generation budget; frontier models at effort xhigh "for reference"; answers extracted by rules and an LLM judge. **D.5:** the authors reviewed all six benchmarks. ERQA had 28 of 400 keys corrected, 18 questions rewritten and 8 dropped; EgoPlan2 was cut to a reviewed sample of 119 questions; MMBench and MMT-Bench use category subsets the authors say were fixed before any FAR-1 checkpoint was evaluated.

## Discrete tokens: what the ablations show (Sec. 4.7)

All three are **small-scale models, measured by validation loss** on non-image tokens, with no downstream benchmark numbers:
- **Semantic vs visual tokenizer (Fig. 9):** a tokenizer supervised by the semantic decoders gives lower VQA, segmentation and depth loss than a reconstruction-only one. The mixed recipe "closely matches" semantic-only while still allowing generation.
- **Bit rate (Fig. 10):** going 16 → 32 → 64 → 256 bits per image token steadily closes the gap to continuous features. Depth keeps the largest gap.
- **Joint generation training (Fig. 11):** naive joint training raises text loss by 2.5% and segmentation loss by 3.0%. "Ours" changes both by under 0.3% and lowers depth loss by 2.5%.

![World-model rollouts](figs/fig7-world-model.webp)
*Paper Fig. 7: action-conditioned multi-camera rollouts on ABC-130k (overhead + two wrist cameras), generated autoregressively from one context frame. Qualitative only.*

## Limitations (per the authors)

The report has no limitations section. These are the shortfalls it acknowledges in the text:
- Slightly below SAM 3 on video object/instance segmentation (attributed to having no tracking-specific components).
- A gap remains between zero-shot methods (including FAR-1, Box AP 52.6) and methods trained on COCO (up to 59.0), which they attribute partly to COCO labeling ambiguity.
- Camera pose: lags the best geometric foundation models in AUC@3; frontier VLMs with SfM tools are more precise on rendered and simulated scenes.
- Monocular depth: second to UniK3D; frontier VLMs (Fable 5.2, GPT-6 Astra) beat it in δ1 on ETH3D and DIODE.
- Frontier API models "lead on most" understanding benchmarks.
- Public understanding benchmarks are noisy, so the main tables use the authors' reviewed versions.
- Robotics applications (navigation, manipulation, locomotion) and world modeling are left to future releases.

## Claude's Take

> [!claude] The perception wins come from a 2B multi-task backbone, not the 60B omni-model
> Most of the headline perception wins come from **fast mode**, i.e. encoder plus decoders, which the blog puts at about 2B parameters. Fig. 8 labels the 3D-reconstruction point "FAR-1 (fast)" at the same 81.5 F-score as Table 4, and the segmentation-decoder design (all prompts in one pass, tracks as prompts) is what explains the VIS speedups. The 60B MoE is what you need for reasoning segmentation, VQA and the harness. The "robotics-native" parts are not evaluated: there are **zero robot-action results**, and world modeling is six qualitative rollouts. So the report establishes two things: a genuinely strong unified geometry + segmentation backbone (MVS 0.020 vs 0.034, stereo within 0.16 px of specialists with no cost volume, metric scale without alignment) and a decent mid-size VLM. The geometry decoder is the most convincing and most novel piece. The omni-model claim itself is still a promissory note, and with no weights released none of it can be checked externally.

> [!claude] "Competitive with frontier VLMs" mostly measures who has a perception head
> The frontier VLMs are asked to emit polygons as text, or to build depth maps from scratch in a NumPy/OpenCV sandbox with 2–4 calls and no learned models. That compares an output interface, not visual intelligence. Once given a single specialist tool (SAM 3 box2mask), Claude Fable 5.2 already edges FAR-1 (thinking) on SA-Co/Gold (59.0 vs 58.1). SAM 3 + a Fable reviewer (65.8) beats FAR-1's own harness (62.5); the paper sets that aside as non-zero-shot, which is fair. The comparison missing for a robotics reader is **frontier VLM + FAR-1 (fast) or SAM 3 + DA3 as tools** vs FAR-1 (thinking), i.e. whether the 60B MoE adds anything over a cheap perception backbone plus a strong reasoner. Two things count in the paper's favour: it reports VLM configs at their best of several explored variants, and its cost accounting is explicit. The D.3 finding that Astra "draws" monocular depth as hand-coded planes and assumes KITTI's real 1.65 m camera height is a nice piece of evidence about how VLMs fake dense geometry.

> [!claude] The understanding numbers are honest but small and self-curated
> The main-text understanding tables use benchmarks **the authors cleaned themselves**, MMBench/MMT-Bench category subsets they chose, and tiny sets (EgoPlan2 119 questions, Where2Place 100, so one question ≈ 1 point). To their credit they report the originals (Table C8), and the thinking-mode story mostly survives: RefSpatial 80.0 vs 64.6, EgoPlan2 59.5 vs 54.4 for the best open model. Two cautions. First, the "≈1× / ≈10× per-token compute" grouping is not checkable, because FAR-1's **active parameter count is never stated**. Second, against Qwen3.8-27B ("≈10×") FAR-1 thinking trails on ERQA (69.9 vs 72.2) and MMT-Bench, and the frontier APIs are 7–21 points ahead on ERQA and EgoPlan2. "Outperforms the VLM backbones of popular robot policies" is true but low-bar: those are 2–8B models.

> [!claude] The discrete-token bet is argued, not yet demonstrated at scale
> Going fully discrete with a 64-bit BSQ RGB codebook plus masked bit modeling is the boldest design choice, and the Stage-2 trick (train the codebook through the semantic and geometry decoders) is a sensible way to keep tokens from being pixel-only. But all three supporting ablations are small-scale models scored by **validation loss**, with no FAR-1-scale ablation and no downstream metrics. The key "ours" joint-training setting in Fig. 11 is never described. Generation quality has no metric at all (no FVD, no policy-evaluation use). Treat "generation without hurting understanding" as a preliminary result, as the blog itself calls it.

> [!question] Unclear protocol details
> (1) The active parameters per token of the 60B MoE, which underlie the whole Table 8 compute grouping, are not given. (2) Section 4.7.3 never explains what "ours" changes relative to "naive joint training". (3) The FAR-1 harness has hand-set components (six averaged presence signals, threshold 0.5, the "four or more objects" routing rule). The report doesn't say whether these were chosen on SA-Co/Gold itself or on held-out data. (4) Table 4 doesn't label which mode produced the geometry rows other than 3D reconstruction (Fig. 8 says fast).

## Discussion Log

- **2026-12-06**: Initial write-up.

## My Notes

## Related Work to Read

- **Specialists FAR-1 unifies**: SAM 3 / SAM 3.1; DepthAnything3; FoundationStereo / Fast-FoundationStereo; WAFT-Stereo; MVSAnywhere; MoGe-3; UniK3D
- **Geometric foundation models**: VGGT / VGGT-Ω; π3-X / π4; Kosmo-GFM; MapAnything
- **Generalist perception / VLM evaluation**: Vision Banana ("Image generators are generalist vision learners"); "Hard vision, easy vision: What GPT-6 Astra reveals across computer vision" (Rasheed et al., the VLM depth protocol)
- **Discrete unified models and tokenizers**: Binary Spherical Quantization; masked bit modeling; Transfusion; BAGEL; Janus
- **Camera-conditioned attention**: RayRoPE; URoPE; PRoPE ("Cameras as relative positional encoding")
- **Robot data**: ABC-130k ("Scalable behavior cloning with open data, training, and evaluation")

## TODO

- [ ] Look through the released cleaned benchmarks (amazon-far/far-1-cleaned-benchmarks) to see how many original items changed on RefSpatial / Where2Place, where FAR-1's lead is largest
- [ ] Read the forthcoming FAR-1 navigation/manipulation report when it appears: it should be the first evidence for the robot-action and world-model modalities
