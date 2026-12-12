---
type: paper
title: "ABC: Scalable Behavior Cloning with Open Data, Training, and Evaluation"
short: ABC
authors: [Arthur Allshire, Himanshu Gaurav Singh, Ritvik Singh, Adam Rashid, Hongsuk Choi, David McAllister, Justin Yu, Yiyuan Chen, Huang Huang, Pieter Abbeel, Xi Chen, Rocky Duan, Phillip Isola, Jitendra Malik, Fred Shentu, Guanya Shi, Philipp Wu, Angjoo Kanazawa]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2606.27375
website: https://abc.bot
code: https://github.com/amazon-far/abc
categories: [datasets-benchmarks, foundation-model]
keywords: [behavior cloning, teleoperation, bimanual manipulation, dataset, VLA, diffusion policy, flow matching, DAgger, sim-and-real evaluation, policy evaluation]
tldr: "An open behavior-cloning stack from Amazon FAR, UC Berkeley, MIT and XDOF: ABC-130K (3,553 h, 134,806 teleop episodes, 195 tasks on one ~$8k bimanual YAM station), 400 h of sim teleop in MuJoCo, training/inference code, and >100 h of released eval rollouts. Real-world ablations pick a pooled-adaLN Gemma-3 VLA and a DINOv3 cross-attention DiT (61.4% / 67.5% mean progress vs 11.7% for plain VLA cross-attention); validation action error (r = −0.89) and sim (r = 0.85–0.91) predict real success, validation loss does not (r ≈ 0)."
status: to-read
tier: B
tier_why: "Open BC stack and dataset from Amazon FAR; 'trust action error, not validation loss' is the takeaway"
added: 2026-12-11
reviewed: 2026-12-11
cover: figs/fig1-teaser.webp
related:
  - id: far-1
    note: Same lab (Amazon FAR); FAR-1 is the closed-recipe omni-model side, ABC the fully open behavior-cloning side
  - id: dap
    note: Also reuses a large public teleop corpus (SharpaDex, 300 h) — but as a snippet library for a coding agent rather than BC pretraining data
  - id: tempo
    note: ABC lists history conditioning as an open problem and diagnoses stage aliasing in t-shirt folding; TEMPO attacks exactly that with a proprioceptive-history token
  - id: ode-policy
    note: Both find that conditioning each chunk on executed actions (RTC prefix vs ODE seeded from the last command) matters; ABC shows a long prefix can make the policy ignore vision
  - id: robodojo
    note: Another sim+real bimanual evaluation effort; ABC instead measures sim-to-real correlation directly (r = 0.85–0.91, 12 checkpoints)
  - id: robolab
    note: Sim benchmark for real-data-trained policies; ABC-Sim plays the same "proxy before real eval" role on its own tasks
  - id: real2sim-eval
    note: Another route to cheap real-world proxies (digital twins); ABC uses hand-built MuJoCo replicas + sim teleop co-training
---

## Summary

**Problem.** Frontier behavior-cloning recipes (π0.5, LBM, GR00T) are trained on closed data with undisclosed details. Outsiders cannot tell which design choices actually matter.

**What ABC releases.** A whole stack on one cheap robot, a bimanual I2RT YAM station (~$8,000):

| Piece | What it is |
|---|---|
| **ABC-130K** | 3,553 h, 134,806 teleop episodes, 195 tasks in 7 primitive categories; operator IDs, timestamps, subtask labels on a 1,552 h subset ([dataset on Hugging Face](https://huggingface.co/datasets/XDOF/ABC-130k)) |
| **ABC-Models** | ABC-DiT (2B) and ABC-VLA (4.3B, Gemma 3) plus training and inference code |
| **ABC-Sim** | MuJoCo replicas of 10 tasks, a VR teleop stack, 400 h of sim teleop data |
| **ABC-Eval** | >100 h of real policy rollouts with scores and rubrics |

**Main findings.** These come from real-world ablations, mostly run on an internal 7,000 h corpus:

- The VLA needs a **compact adaLN interface** to its action head. Cross-attention to VLM tokens works worst.
- **DINOv3** beats CLIP as the DiT's vision encoder.
- **Bigger batches** help the VLA more than the DiT. The DiT is more FLOP-efficient.
- **Validation action error and simulation** predict real success. Validation loss does not.
- **Pretraining on more data** improves single-task finetuning.
- **DAgger** fixes box folding where plain finetuning stalls.

![ABC teaser](figs/fig1-teaser.webp)
*Paper Fig. 1: policies trained on ABC-130K (box folding, bag packing, dish loading, LEGO sorting, …).*

## Method

![The ABC stack](figs/fig2-stack.webp)
*Paper Fig. 2: ABC-130K, ABC-Models, ABC-Sim and ABC-Eval.*

**Shared setup for all models:**
- Inputs: three 224×224 images (top camera + two wrist cameras) and a 14-D joint state.
- Output: a 30-step chunk of absolute joint targets.
- Runs at 30 Hz with training-time Real-Time Chunking (RTC), so each chunk is conditioned on a prefix of already-executed actions.

**ABC-DiT (2B):**
- DINOv3 ViT-B (85.7M) feeds a large 32-layer DiT head (1.93B).
- 12 learned query tokens per image are cross-attended from every DiT block.
- Language and proprioception go through adaLN.
- The head is made large on purpose: the vision encoder is cheap in parameters but expensive in FLOPs, so extra parameters are cheapest in the head.

**ABC-VLA (4.3B):**
- Gemma 3 4B (SigLIP) is finetuned end-to-end (a frozen backbone "performs poorly").
- The final-layer tokens are attention-pooled into 8×512 vectors, which drive a 45M DiT head through adaLN.
- **Multi-draw trick:** one VLM pass is reused for k = 8 noise/timestep samples. This lowers gradient variance into the VLM at almost no cost (1.346 → 1.366 s/step).

**Training and deployment:**
- Global batch 9,216 on 8–12 H200 nodes, 200k steps, constant LR 1e-4.
- Operator ID, subtask label and prefix length (0–7) are randomly dropped in and out during pretraining, so they can be used as test-time knobs.
- **Passive-leader DAgger:** when the operator takes over, the SE(3) change of the passive GELLO leader arm is applied on top of the follower's current pose through IK (mink). No active leader arm or VR headset is needed. On hand-back, the intervention's last actions become the RTC prefix.

{{viz: viz/stack.html height=470 caption="ABC-130K composition by primitive category (Appendix A), hours vs other open datasets (Secs. 2, 6.1), and inference latency after compilation (Appendix D)"}}

## Key Results

**Architecture (Table 1).** These runs are trained on the internal 7k h corpus, with 50 real trials per task:

| Variant | Mean strict | Mean progress | Latency |
|---|---|---|---|
| VLA, pooled adaLN (kept) | 32.8% | 61.4% | 17.2 ms |
| VLA, FAST + cross-attn | 3.6% | 32.6% | 19.2 ms |
| VLA, cross-attn | 0.0% | 11.7% | 19.2 ms |
| DiT, DINOv3 cross-attn (kept) | 32.9% | 67.5% | 37.4 ms |
| DiT, CLIP cross-attn | 24.5% | 58.8% | 37.5 ms |
| DiT, CLIP adaLN (LBM-style) | 13.4% | 47.3% | 27.5 ms |

**Cheap proxies for real-world success** (16 checkpoints for offline metrics, 12 for sim):

| Proxy | r vs real strict | r vs real progress |
|---|---|---|
| Validation action error | −0.89 | −0.85 |
| Training loss | −0.84 | −0.78 |
| Validation loss | −0.04 (n.s.) | +0.14 (n.s.) |
| ABC-Sim | +0.85 | +0.91 |

**Pretraining and DAgger** (Figs. 13–14, values read from bars):
- Finetuning from the 7k h checkpoint beats finetuning from ABC-130K, which beats training from scratch, on average over 4 dexterous tasks (≈0.61 / 0.43 / 0.24 mean progress).
- Box folding goes from 24% after finetuning on 10 h of strict-procedure data to ≈85% after DAgger.

**Test-time conditioning on t-shirt folding** (Tables 4–5, 10 trials each):
- Filtering the data to the best operator: 2/10 completions.
- All operators: 4/10.
- All operators with operator-ID tags, prompted as the best operator, with a 1-step prefix: 8/10.

{{viz: viz/findings.html height=560 caption="Real-world architecture ablation (Table 1), offline and sim proxies vs real success (Figs. 8–9), and operator-ID / prefix conditioning on t-shirt folding (Tables 4–5)"}}

![Finetuning and DAgger](figs/fig13-14-finetune-dagger.webp)
*Paper Figs. 13–14: single-task finetuning from scratch, from ABC-130K, or from the 7k h corpus; box folding before and after DAgger.*

## What matters: Compute, conditioning and DAgger

- **Batch size.** At batch ~1.5k the DiT beats the VLA. At 9.2k the VLA overtakes it in real performance, but the DiT reaches its performance with fewer FLOPs (Fig. 5). The DiT costs 0.68 training TFLOPs/sample vs 7.0 for the VLA (Table 2).
- **Action prefix.** A 4-step RTC prefix makes motion smooth but can make the policy keep following its old path after a missed grasp, ignoring what the cameras show (Fig. 26). Cutting the prefix to 1 step raised t-shirt completions from 5/10 to 8/10.
- **Subtask prompts.** These fix stage aliasing, where the policy re-flattens an already-folded shirt. That happened in 5/10 trials without them and 0/10 with a SARM-style subtask classifier setting the prompt.
- **DAgger data mix.** Each round mixes 80% previous data, 10% interventions and 10% the rest of the episode. Training on interventions alone was worse: the interventions were collected outside the cage, so the policy picked up cage-vs-no-cage cues.

![Box folding after DAgger](figs/fig15-box-folding.webp)
*Paper Fig. 15: autonomous box folding after DAgger rounds.*

## Limitations (per the authors)

- The cage with white walls narrows background diversity. Some policies still transfer to in-the-wild scenes.
- Offline metrics cannot predict actual success rates or show failure modes. Validation action error only works with a fixed number of diffusion steps.
- The prefix-vs-responsiveness trade-off is only addressed by shortening the prefix. A fuller fix is left to future work.
- Open questions they list: history conditioning, scaling laws for BC, and RL finetuning of the base models.

## Claude's Take

> [!claude] The release is the contribution; the ablations were run on different data
> Every architecture comparison (Table 1, Fig. 5, Figs. 7–8) uses the **internal 7,000 h corpus**, not ABC-130K. Only the final models, the sim correlation and the finetuning results touch the released data. The 7k h checkpoint also beats the ABC-130K one downstream. So an outsider who reruns Table 1 on ABC-130K is running a different experiment. The recipe is open, but the evidence behind it is not fully reproducible.

> [!claude] "Pooled adaLN beats cross-attention" is a training-signal finding, not an attention finding
> Plain cross-attention with diffusion gradients flowing into the VLM gets 11.7% progress. Blocking those gradients and training the VLM on FAST tokens instead lifts it to 32.6%. AdaLN, which also lets diffusion gradients through, reaches 61.4%. My reading: what goes wrong is how the denoising gradient reaches a 4B backbone through many tokens. The multi-draw variance trick, used for adaLN and cross-attention but not the FAST variant, may be part of the story, and the paper doesn't separate it from the connector choice.

> [!claude] The most reusable result is "trust action error, not validation loss"
> Validation flow-matching loss has r ≈ 0 with real success. A full 10-step sample's L2 error has r = −0.89, and validation loss can even rise while real progress improves (Fig. 7). That's cheap to adopt in any diffusion/flow policy pipeline. The caveat: n = 16 checkpoints from one lab on 3 tasks, and success averaged over tasks.

> [!claude] Operator-ID conditioning beats data filtering, a cheap and general lesson
> Throwing away all but the best operator's data hurts (3.3/5 vs 3.8). Keeping everyone and tagging operator IDs, then prompting for the best one, gives 4.6. With n = 10 per row the gaps are noisy. But the direction matches the classifier-free-guidance intuition: keep the data and steer the policy at test time.

> [!question] Is ABC-130K the same data used to train the released models?
> The paper trains final models "on ABC-130K" but also co-trains ABC-DiT checkpoints on internal 7k h + sim data for the sim-correlation study. Of the 12 sim-vs-real checkpoints, 4 are internal-data checkpoints, and the paper doesn't say whether they are among the released weights. The license and exact split are on the dataset page, which I didn't read.

## Discussion Log

- **2026-12-11**: Initial write-up.

## My Notes

## Related Work to Read

- LBM — "A careful examination of large behavior models for multitask dexterous manipulation" (arXiv 2507.05331): the CLIP-adaLN baseline ABC starts from
- MolmoAct2 (arXiv 2605.02881): closest open dataset on the same YAM platform (720 h)
- Training-time RTC (arXiv 2512.05964): the action-prefix scheme ABC trains with
- SARM (ICLR 2026): stage-aware reward model reused as ABC's subtask classifier

## TODO

- [ ] Check the Hugging Face dataset card: license, the exact release split vs the 7k h internal corpus, and whether model weights are out
- [ ] Watch the passive-leader DAgger video on abc.bot to see how smooth the hand-back is
