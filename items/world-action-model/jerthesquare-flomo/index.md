---
type: tweet
title: "FloMo announcement: a world action model that predicts 3D motion instead of video"
short: FloMo thread
authors: [Jeremy A. Collins]
source: "@jerthesquare_ on X"
url: https://x.com/jerthesquare_/status/2123124383707525142
date: 2026-11-18
categories: [world-action-model]
keywords: [world action model, scene flow, human video, video diffusion model]
tldr: "Jeremy Collins announces FloMo: world action models usually learn to act by predicting videos, but predicting how the scene moves in 3D works better, so FloMo uses 3D motion as the bridge between video pre-training and robot control. Only the first post was fetchable."
status: to-read
tier: B
tier_why: "Announcement thread for FloMo"
idea: world-action-models
added: 2026-12-11
reviewed: 2026-12-11
related:
  - id: flomo
    note: The paper this thread announces
  - id: vpp2
    note: Representative of the "predict future video" WAM design this thread argues against
---

## Gist

First author Jeremy Collins (Georgia Tech) announcing [[flomo]] on Nov 18, 2026:

> "Most world action models learn to act by predicting videos.
>
> We find that predicting how the scene moves in 3D performs better.
>
> Introducing FloMo: a world action model that uses 3D motion as the bridge between video pre-training and robot control."

{{video: https://video.twimg.com/amplify_video/2123120004338245632/vid/avc1/1920x1080/r-XYo0okQ-N-tI68.mp4?tag=29 caption="Video attached to the announcement post"}}

Only this first post could be fetched; any later posts in the thread are not covered here.

## Why It Matters

- It's a clean, testable claim about **what a WAM should predict**, not about architecture: same Wan 2.2 backbone, swap the video target for 3D scene flow.
- The paper's matched ablation backs it: 91% vs 40% in-distribution for motion vs video targets, and the out-of-distribution wins trace to egocentric human video (60% → 7% without it). See [[flomo]] for the numbers and caveats.

## My Notes

## TODO

- [ ] Read the rest of the thread (not fetchable) for any results not in the paper
