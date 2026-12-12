---
type: tweet
title: "Tsung-Han (Patrick) Wu introduces InSync: RL that aligns System 2 planners with System 1 VLAs/WAMs"
short: InSync thread
authors: [Tsung-Han Wu]
source: "@tsunghan_wu on X"
url: https://x.com/tsunghan_wu/status/2128242201700548902
date: 2026-12-02
categories: [agentic-robotics]
keywords: [robot-use agent, policy orchestration, reinforcement learning, frozen VLA, world action model]
tldr: "Co-lead Tsung-Han Wu announces InSync, billed as the first RL framework that aligns a System 2 planner with System 1 policies (VLAs/WAMs), because the planner 'often loses track of what System 1 did'. Only the first post of the 6-post thread could be fetched."
status: to-read
tier: B
tier_why: "Announcement thread for InSync; read the paper note instead"
idea: planner-over-vla
added: 2026-12-11
reviewed: 2026-12-11
related:
  - id: insync
    note: The paper this thread announces (full note with results and viz)
---

## Gist

Post 1/6 of an announcement thread by InSync's co-lead (co-led with @yujunwei04):

> Dual-system agentic robots are the future: a System 2 planner on top of System 1 policies like VLAs/WAMs.
>
> But System 2 often loses track of what System 1 did.
>
> We introduce InSync, the first RL framework that aligns the two!

It links the project page (insync-robotics.github.io) and attaches a demo video. Posts 2–6 could not be fetched, so this card covers only the opening post.

{{video: https://video.twimg.com/amplify_video/2128226252880510976/vid/avc1/1920x1080/NU9lnxJnZcDonpZc.mp4?tag=29 caption="Demo video attached to the thread's first post"}}

## Why It Matters

The pitch names the failure precisely: in planner-over-VLA stacks, the planner's picture of the world drifts from what the policy actually did. The paper ([[insync]]) fixes it with a training-only state verifier and turn-level credit in GRPO, getting a 4B open planner to 30.3% on RoboLab-120 (vague) with π0.5 and 40.8% with Cosmos3.

## My Notes

## TODO

- [ ] Read the rest of the thread (posts 2–6) if it adds anything beyond the paper
