---
type: blog
title: "HiNT: Toward Robots That No Longer Need a Hint"
short: HiNT
authors: [Haozhan Li, Zhehao Kou, Zijie Qiu, Ning Ding]
source: Nature Will blog
url: https://www.naturewill.com/blog/hint
date: 2026-03-01
categories: [reinforcement-learning, foundation-model]
keywords: [real-world RL, human-in-the-loop, VLA post-training, pi0.5, flow matching, binary reward, DAgger, negative-aware fine-tuning, deformable object manipulation]
tldr: "Nature Will's early real-world RL recipe for π0.5: deploy, let operators correct for 1–3 s (every corrected run must end in success), label each trajectory 0/1, and train with Biased NFT, which weights failures 10× (β_neg = 10, β_pos = 1). Box folding goes 6.8% → 43.0% after one round (DAgger + HIL 20.0%) and 79.3% after three; dumpling wrapping and banana milkshake plateau at 51.5% and 21.9%, which the authors blame on π0.5."
status: to-read
tier: B
tier_why: "Another HIL real-world RL recipe for π0.5 (negative-weighted NFT with 0/1 reward); gains plateau quickly, and the authors say the base model is the limit"
idea:
added: 2026-12-12
reviewed:
related:
  - id: natura-1
    note: Same company; HiNT predates Natura-1 and is explicitly not built on it
  - id: live-imitation
    note: Also mixes human corrections with real-world RL updates on a pretrained policy
  - id: dex-dagger
    note: DAgger-style human-in-the-loop correction, the baseline HiNT beats
  - id: omnitactune
    note: Another real-world RL recipe for contact-rich manipulation
---

## Summary

An early real-world RL study by "several researchers at Nature Will" ([[nature-will]]). Experiments ran from October 2025 to February 2026, before [[natura-1]], on **π0.5** because few embodied foundation models were available.

HiNT = **H**uman-**i**n-the-loop **N**egative-aware **T**uning: Human-in-the-loop + Biased NFT + 0/1 reward.

## Key Points

**The loop:** deploy → collect autonomous and human-corrected rollouts → label by outcome → update → redeploy.

| Choice | Setting |
|---|---|
| Human correction | Operators step in "for 1–3 seconds"; every trajectory with HIL must end in success |
| Reward | Binary 1/0, no reward model |
| Objective | Biased NFT (from Diffusion NFT), β_pos = 1, **β_neg = 10** (best of the configs tried) |
| Batch per iteration | 256 trajectories: 128 success + 128 failure (NFT, RECAP); 256 successes (DAgger) |
| Evaluation | at least 50–100 trials per result |

{{viz: viz/results.html height=600 caption="Real-robot success rate per task and method (redrawn by Claude from the post; hoverable, with table view)"}}

| Task | π0.5 base | DAgger + HIL | Biased NFT + HIL (iter 1) | Best later iteration |
|---|---|---|---|---|
| Box folding | 6.8% | 20.0% | **43.0%** | **79.3%** (iter 3) |
| Dumpling wrapping | 25.7% | 29.9% (RECAP + HIL 30.8%) | **48.0%** | 51.5% (iter 2) |
| Banana milkshake | 9.1% | 12.1% | **20.3%** | 21.9% (iter 2) |

On box folding, online Flow-SDE RL (no human) peaks at 36.0% and drops to 31.8% over six iterations, and plain Diffusion NFT + HIL reaches only 17.2%; the negative weighting is what makes NFT work here.

> [!quote] From the post
> "We consider the capabilities of the π0.5 base model to be the main limitation."

## Claude's Take

> [!claude] Using failures is the useful part
> The interesting knob is β_neg = 10: failures carry ten times the weight of successes, while DAgger only learns from successes. That's the gap between 20.0% and 43.0% on box folding after one round. The idea is cheap to borrow for any flow/diffusion VLA.

> [!claude] Plateaus fast outside one task
> Only box folding keeps improving. The other two tasks gain one round and then stop (51.5%, 21.9%). It reads more like "one good round of HIL fine-tuning" than an RL loop that keeps climbing. The authors put it down to π0.5, which is probably why the company then trained its own model.

> [!question] Date
> The page shows no publication date; the blog index lists it as March 2026, so `date` is set to 2026-03-01.

## Discussion Log

- **2026-12-12**: Initial write-up.

## My Notes

## TODO

- [ ] Check whether HiNT gets re-run on Natura-1 (the post hints at a 99.99% success goal)
