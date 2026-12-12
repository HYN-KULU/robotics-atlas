---
type: tweet
title: "Hui Zhang introduces DexGO: one RL policy that regrasps while relocating the object"
short: DexGO tweet
authors: [Hui Zhang]
source: "@Hui_Zhang_eth on X"
url: https://x.com/Hui_Zhang_eth/status/2127324035025404336
date: 2026-11-30
categories: [dexterous-manipulation, reinforcement-learning]
keywords: [dexterous hand, grasp transition, regrasping, goal-conditioned RL]
tldr: Co-first author Hui Zhang (ETH Zurich) announces DexGO, a single RL policy that reaches a target grasp while moving the object to a desired pose, trained from scratch without motion data. Full write-up in the DexGO paper note.
status: to-read
tier: B
tier_why: "Announcement tweet for DexGO"
idea: object-goal-dex-rl
added: 2026-12-11
reviewed:
related:
  - id: dexgo
    note: The paper this tweet announces
---

## Gist

> Different tasks need an object held in different ways, so we often regrasp while moving it into place.
>
> Introducing DexGO, a single RL policy that reaches a target grasp while relocating the object to a desired pose, trained from scratch without any motion data.

{{video: https://video.twimg.com/amplify_video/2127324014494298112/vid/avc1/1278x720/U2bPmUmEga1zHhgb.mp4?tag=14 caption="Video attached to the tweet"}}

Only this post could be fetched; any replies or follow-up posts in a thread were not.

## Why It Matters

- **"Without any motion data"** is the key claim: no human trajectories to track, only a final target grasp plus object pose. That separates it from tracking-based dexterous work like [[galatea]] and [[do-as-i-do]].
- The paper ([[dexgo]]) backs it with 67.8% success on grasp-type changes in sim, where the closest prior RL method gets 0.2%. It is simulation only.

## My Notes

## TODO

- [ ] Read the [[dexgo]] note
