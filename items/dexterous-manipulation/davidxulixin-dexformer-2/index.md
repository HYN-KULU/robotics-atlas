---
type: tweet
title: "Lixin Xu introduces DexFormer 2.0: one RL policy across arms, hands and unseen pairings"
short: DexFormer 2.0 tweet
authors: [Lixin Xu]
source: "@davidxulixin on X"
url: https://x.com/davidxulixin/status/2126051050906108394
date: 2026-11-26
categories: [dexterous-manipulation, reinforcement-learning]
keywords: [dexterous hand, cross-embodiment, reinforcement learning, sim-to-real]
tldr: First author Lixin Xu announces DexFormer 2.0, one RL grasping policy trained on 18 arm–hand combinations (4 arms × 6 hands) with 89.01% stable success on seen combinations, 51.18% zero-shot on 6 unseen pairs, transfer to new hands and grippers, and sim-to-real on a Flexiv arm. Full write-up in the DexFormer 2.0 paper note.
status: to-read
tier: B
tier_why: "Announcement tweet for DexFormer 2.0"
idea: object-goal-dex-rl
added: 2026-12-11
reviewed:
related:
  - id: dexformer-2
    note: The paper this thread announces
---

## Gist

Post 1/5 of a thread:

> Most dexterous RL policies are locked to one arm + one hand. New hand? Retrain from scratch.
>
> Introducing DexFormer 2.0: one RL policy across arms, hands, and even unseen pairings and embodiments.
>
> Trained jointly on 18 arm–hand combinations (4 arms × 6 hands):
> • 89.01% stable success on seen combinations
> • 51.18% zero-shot on 6 unseen arm–hand pairs
> • Zero-shot transfer to 4 brand-new dexterous hands & 4 parallel grippers
> • Sim-to-Real on a Flexiv arm with BrainCo Revo3 (unseen pair!) & LEAP Hand

{{video: https://video.twimg.com/amplify_video/2126050966629937152/vid/avc1/1920x1080/nqyhAcWcNwFnS7MD.mp4?tag=29 caption="Video attached to the first post"}}

Only post 1 could be fetched; posts 2–5 of the thread were not.

## Why It Matters

- The headline numbers match the paper ([[dexformer-2]]). Two caveats the tweet leaves out:
  - **New hands:** "zero-shot transfer to brand-new hands" means 17% mean success.
  - **Grippers:** the gripper results go through a virtual LEAP hand, which the authors themselves call retargeting rather than gripper transfer.
- It is part of a cross-embodiment cluster from the same week, alongside [[omniact]] (a million procedurally generated arms).

## My Notes

## TODO

- [ ] Read the [[dexformer-2]] note
