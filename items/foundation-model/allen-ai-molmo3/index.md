---
type: tweet
title: "Ai2 announces Molmo 3: 3D perception and grounding for an open VLM"
short: Molmo 3 launch (Ai2)
authors: [Ai2]
source: "@allen_ai on X"
url: https://x.com/allen_ai/status/2128523607835807865
date: 2026-12-03
categories: [foundation-model]
keywords: [VLM, open-weight models, 3D perception, spatial grounding]
tldr: "Ai2's launch post for Molmo 3: a VLM family that adds 3D perception and grounding to Molmo's image and video understanding, released as 4B and 8B models with training data and code. Full technical details are in the tech report note."
status: to-read
tier: B
tier_why: "Launch post for Molmo 3"
added: 2026-12-11
reviewed: 2026-12-11
related:
  - id: molmo3
    note: "The tech report this tweet announces (full note with results)"
---

## Gist

Ai2 introduced Molmo 3 with a demo video:

> Introducing Molmo 3: a vision-language model family that adds 3D perception & grounding to Molmo’s image and video understanding.
>
> We’re releasing 4B + 8B models, training data, and code so researchers can inspect, customize, and build on them.

The post links the Hugging Face collection (huggingface.co/collections/allenai/molmo3). Only this first post was fetchable; any follow-up posts in the thread are not covered here.

{{video: https://video.twimg.com/ext_tw_video/2128523531071680512/pu/vid/avc1/1280x720/21zurotKKT_DqdnW.mp4?tag=12 caption="Ai2 launch video for Molmo 3"}}

## Why It Matters

A small, fully open model that answers with metric depth, normals, cross-view points and 3D boxes is directly usable as a robot perception tool. See [[molmo3]] for the numbers: the big wins are low-level 3D geometry, while frontier APIs still lead on embodied QA and planning.

## My Notes

## TODO

- [ ] Watch the demo video against the report's qualitative examples.
