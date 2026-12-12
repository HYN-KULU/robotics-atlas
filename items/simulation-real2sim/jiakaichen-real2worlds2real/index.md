---
type: tweet
title: "Jiakai Chen introduces Real2Worlds2Real (UC Berkeley × NVIDIA)"
short: Real2Worlds2Real thread
authors: [Jiakai Chen]
source: "@jiakai_chen3 on X"
url: https://x.com/jiakai_chen3/status/2127644936057065676
date: 2026-12-01
categories: [simulation-real2sim]
keywords: [real-to-sim, sim-to-real, coding agent, digital twin, digital cousins]
tldr: "Co-first author's announcement thread for Real2Worlds2Real: fixed Real2Sim pipelines break when geometry, physics or tasks shift, so a self-improving agentic framework turns an RGB input into diverse sim worlds and real-robot policies."
status: to-read
tier: B
tier_why: "Announcement thread for Real2Worlds2Real"
idea: agentic-real2sim
added: 2026-12-11
reviewed:
related:
  - id: real2worlds2real
    note: The paper this thread announces
  - id: agentic-real2sim2real
    note: Similar idea from a different group (Yunzhu Li's lab)
---

## Gist

Jiakai Chen (co-first author, UIUC) announces [[real2worlds2real|Real2Worlds2Real]] from UC Berkeley and NVIDIA. The opening post:

> [!quote]
> Fixed Real2Sim pipelines break whenever geometry, physics, or tasks shift, bottlenecking robot manipulation.
>
> Introducing Real2Worlds2Real (UC Berkeley × NVIDIA): a self-improving agentic framework turning an RGB input into diverse sim worlds & real-robot policies. 🧵👇

Only this first post of the thread could be fetched; the rest of the thread is not covered here.

{{video: https://video.twimg.com/amplify_video/2127644737012215808/vid/avc1/1920x1080/4qz4ZrzWiIKrHnUj.mp4?tag=29 caption="Video attached to the announcement post"}}

## Why It Matters

The pitch is that the agent, not a fixed pipeline, decides how to rebuild and vary the scene. The paper backs it with real-robot results on 8 tasks and a world-diversity scaling curve. It is one of several "coding agent runs Real2Sim2Real" papers from late 2026, alongside [[agentic-real2sim2real]] and [[cleo]].

## My Notes

## TODO

- [ ] Read the full thread for any numbers or demos not in the paper
