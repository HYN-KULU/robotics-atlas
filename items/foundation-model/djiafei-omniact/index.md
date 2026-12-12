---
type: tweet
title: "Jiafei Duan: OmniAct — one policy for robot embodiments it has never seen"
short: "@DJiafei: OmniAct"
authors: [Jiafei Duan]
source: "@DJiafei on X"
url: https://x.com/DJiafei/status/2127414086187282552
date: 2026-11-30
categories: [foundation-model]
keywords: [cross-embodiment, procedural generation, embodiment scaling, zero-shot transfer]
tldr: "Jiafei Duan announces OmniAct: a single policy trained on a million procedurally generated arms that controls unseen real-world robots zero-shot. Only the first post of the thread was fetchable."
status: to-read
tier: B
tier_why: "Announcement thread for OmniAct"
added: 2026-12-11
reviewed: 2026-12-11
related:
  - id: omniact
    note: The paper this thread announces
---

## Gist

Jiafei Duan (a co-author) opens a thread announcing [[omniact|OmniAct]]:

> "Can one policy control robot embodiments it has never seen or trained on? 🤖
> OmniAct is a single robot policy trained on a million procedurally generated arms that controls unseen real-world robot embodiments zero-shot. 🦾 https://omniact.github.io Here’s how 🧵👇"

{{video: https://video.twimg.com/amplify_video/2127413732607471616/vid/avc1/1920x1080/QZwOpmZSHYoQ9U9h.mp4?tag=29 caption="Video attached to the first post of the thread"}}

Only this first post could be fetched; the rest of the thread (the "here's how" part) is not captured here.

## Why It Matters

- It pitches the result as "control robots it has never seen". The paper backs this on one real unseen arm (OpenYAM, 13/20 vs 7/20 for the YAM-trained MolmoAct2) plus a held-out sim benchmark.
- The paper's own ablations suggest most of the gain comes from the million-arm sim data; the kinematic-graph input matters mainly at the edge of the distribution. See [[omniact]].

## My Notes

## TODO

- [ ] Read the rest of the thread for anything not in the paper
