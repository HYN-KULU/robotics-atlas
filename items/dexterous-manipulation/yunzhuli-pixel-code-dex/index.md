---
type: tweet
title: "Pixel Code Policy on a dexterous hand: in-hand manipulation and ping-pong with no neural network"
short: Pixel Code Policy → dex hand
authors: [Yunzhu Li]
source: "@YunzhuLiYZ on X"
url: https://x.com/YunzhuLiYZ/status/2129981498837324268
date: 2026-12-07
categories: [dexterous-manipulation, code-as-representation]
keywords: [code as policies, coding agent, dexterous hand, in-hand manipulation, classical computer vision, visuomotor policy]
tldr: "Yunzhu Li shows Pixel Code Policy extended over a weekend (by Hanxiao Jiang) to a dexterous hand: in-hand object manipulation and dynamic ping-pong under external disturbances, still with no neural network at inference. Video only; no numbers, and this extension is not in the paper."
status: to-read
tier: B
tier_why: "Video-only extension of Pixel Code Policy to a dexterous hand"
idea: agent-as-engineer
added: 2026-12-11
reviewed: 2026-12-11
related:
  - id: pixel-code-policy
    note: The paper this thread extends; the paper itself only uses parallel-jaw grippers (ALOHA, YAM, xArm)
  - id: dap
    note: The opposite bet for dexterous hands with a coding agent. DaP refuses to code finger contact and retrieves recorded teleop snippets; this has the agent write the hand policy
  - id: string
    note: Also a coding agent producing dexterous behaviour, but via rehearsal in its own simulator
---

## Gist

Yunzhu Li (Dec 7, 2026) quote-posts his Nov 30 announcement of [[pixel-code-policy]]:

> "Since we released Pixel Code Policy, people have asked how much dexterity you can get **without a single neural network at inference time**. Over the weekend, @jiang_hanxiao pushed it further with a dexterous hand and a few new tasks."

The new clip shows **in-hand object manipulation** and **dynamic ping-pong under external disturbances**, and "shows exactly what each policy sees and which visual features guide its actions."

{{video: https://video.twimg.com/amplify_video/2129981429484593152/vid/avc1/1920x1080/_adM0V1cOPfV_ad4.mp4?tag=29 caption="Dexterous-hand clip from the Dec 7 post (no neural network at inference)"}}

His takeaway:

> "What surprised me is how far “CV from the ’80s” can go when a coding agent figures out from demonstrations what to look for and how to move."

The quoted Nov 30 post summarizes the paper: "No SAM, no Contact-GraspNet, no VLA or WAM. Just code that runs in milliseconds on a CPU." It closes with the question the dexterous clip is meant to probe: "If agent-written policies can offer better generalization, can we further push them to match the dexterity of today’s VLAs and WAMs?"

## Why It Matters

- **It is a demo, not a result.** The paper has no dexterous hand; this is a weekend extension with a video and no success rates, trial counts or demo counts.
- **It targets the obvious objection.** The paper's tasks are gripper tasks where colour masks and fitted trajectories plausibly suffice. In-hand manipulation and ping-pong under disturbance are the cases where a hand-written program should break, so a real evaluation here would say much more than the paper's tables.
- It sharpens the contrast with [[dap]], which argues coding agents should *not* write finger contact and should reuse teleop snippets instead.

## My Notes

## TODO

- [ ] Check whether a follow-up paper or project-page section reports numbers for the dexterous tasks.
